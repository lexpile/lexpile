"""Model adapters: a judge, a reader and a writer that call Claude through the Claude Code CLI.

Each adapter is a plain callable matching the interface the package already uses:

- ``claude_judge(...)``  ``Question -> Verdict``         (install with ``use_judge``)
- ``claude_reader(...)`` ``prompt -> list[dict]``         (pass to ``exegize``)
- ``claude_writer(...)`` ``paragraph -> str``             (pass to ``prose``)

Every call is one fresh ``claude -p`` child in print mode on the operator's subscription:
no tools, no MCP servers, no settings files, no session kept, the prompt on stdin, and every
API-key variable stripped from the child's environment so the CLI cannot bill a key. The
child runs in an empty folder.

Output is handled strictly. The answer must parse as the JSON the role asks for; a malformed
answer is retried once with a reminder, then ``ModelOutputError`` is raised. A judge that
cannot be parsed never counts as a pass. ``Verdict.by`` records the model the CLI reports
and the adapter's prompt version.

``panel_judge`` puts one question to several judges (doctrine: juries over single judges);
``prefetch`` fills the verdict cache in parallel; ``round_trip`` writes a response out with a
writer and reads it back with a reader, then lists what changed.

The ``runner`` argument of every adapter is the one seam to the outside world: a function
``(argv, stdin_text, timeout_s) -> RunResult``. Tests inject a fake; nothing else is sent.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from typing import Callable, Iterable

from . import judge as _judge
from .errors import PatentsError
from .judge import Question, Verdict
from .model import normalize

JUDGE_PROMPT = "adapt-judge/0.5"
# lane OBJ: the same judge prompt with the label-first answer line and the escalation (claude_judge(recheck=True)). Its
# own tag, so cache keys and measured-rate matching tell it apart from the measured adapt-judge/0.5.
RECHECK_PROMPT = "adapt-judge/0.5+recheck.1"
ESCALATION_MODEL = "claude-opus-5-5"
READER_PROMPT = "adapt-reader/0.1"
WRITER_PROMPT = "adapt-writer/0.2"  # lane INFER: locked spans listed, style guide or sample

DEFAULT_MODELS = {"judge": "claude-sonnet-5-5", "reader": "claude-opus-5-5", "writer": "claude-sonnet-5-5"}
MAX_CONCURRENT = 4  # model children at once across all adapters in this process

_slots = threading.BoundedSemaphore(MAX_CONCURRENT)
CALLS: list[dict] = []  # one record per CLI child started, for counting and cost notes
LOOKUPS: list[dict] = []  # one record per look-up a judge asked for and code served
_calls_lock = threading.Lock()


class ModelError(PatentsError):
    """A model call failed: the CLI errored, timed out, or was refused."""


class ModelOutputError(ModelError):
    """The model's answer could not be parsed, even after one retry."""


class ModelLimited(ModelError):
    """The subscription reported a usage or rate limit."""


@dataclass
class RunResult:
    returncode: int
    stdout: str
    stderr: str = ""
    timed_out: bool = False


Runner = Callable[[list, str, float], RunResult]

# ------------------------------------------------------------------ the CLI
_STRIP_EXACT = {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_USE_BEDROCK",
                "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY", "ANTHROPIC_PROFILE",
                "CLAUDE_CODE_OAUTH_TOKEN_FILE"}
_LIMIT_WORDS = ("rate limit", "usage limit", "limit reached", "overloaded", "session limit", "weekly limit")


def child_env() -> dict:
    """The environment for a child: no API keys, so the CLI uses the subscription login."""
    env = {}
    for k, v in os.environ.items():
        ku = k.upper()
        if (ku in _STRIP_EXACT or ku.endswith("_API_KEY") or ku.startswith("CLAUDECODE")
                or ku == "CLAUDE_CODE_ENTRYPOINT"):
            continue
        env[k] = v
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    return env


def cli_argv(model: str, system: str, effort: str | None = None) -> list:
    """The command line for one print-mode call with no tools and no outside configuration."""
    exe = shutil.which("claude") or "claude"
    argv = [exe, "-p", "--model", model, "--output-format", "json",
            "--tools", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence",
            "--disable-slash-commands", "--restricted", "--permission-prompts", "none",
            "--system-prompt", system]
    if effort:
        argv += ["--effort", effort]
    return argv


def _kill_tree(p: subprocess.Popen) -> None:
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            p.kill()
    except Exception:
        try:
            p.kill()
        except Exception:
            pass


def cli_runner(argv: list, stdin: str, timeout: float) -> RunResult:
    """Run one CLI child in an empty folder, at most MAX_CONCURRENT at once."""
    with _slots, tempfile.TemporaryDirectory(prefix="patents-adapt-") as room:
        p = subprocess.Popen(argv, cwd=room, env=child_env(), stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            out, err = p.communicate(stdin.encode("utf-8"), timeout=timeout)
            return RunResult(p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace"))
        except subprocess.TimeoutExpired:
            _kill_tree(p)
            try:
                out, err = p.communicate(timeout=30)
            except Exception:
                out, err = b"", b""
            return RunResult(-1, out.decode("utf-8", "replace"), err.decode("utf-8", "replace"), True)


@dataclass
class Answer:
    text: str  # the model's final text
    model: str  # the model the CLI reports having used
    secs: float
    usage: dict = field(default_factory=dict)


def image_argv(model: str, system: str, effort: str | None = None) -> list:
    """The command line for a call that shows images: the same call (still no tools at all), with the user
    message given on stdin as one stream-json line, so it can carry image blocks (lane FIGURE)."""
    argv = cli_argv(model, system, effort)
    i = argv.index("--output-format")
    argv[i + 1] = "stream-json"
    return argv[:2] + ["--input-format", "stream-json", "--verbose"] + argv[2:]


def image_message(prompt: str, images) -> str:
    """One stream-json user message: for each image a text line naming it, then the image (base64 PNG/JPEG);
    then the prompt. ``images``: ((label, path, sha256), ...). The file's sha256 is checked before it is sent."""
    import base64
    import hashlib
    content = []
    for label, path, digest in images:
        data = open(path, "rb").read()
        if digest and hashlib.sha256(data).hexdigest() != digest:
            raise ModelError(f"image {path} does not match its recorded sha256; not sent")
        mt = "image/jpeg" if str(path).lower().endswith((".jpg", ".jpeg")) else "image/png"
        content.append({"type": "text", "text": f"SHEET: {label}"})
        content.append({"type": "image", "source": {"type": "base64", "media_type": mt,
                                                    "data": base64.b64encode(data).decode("ascii")}})
    content.append({"type": "text", "text": prompt})
    return json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n"


def _envelope(stdout: str, streamed: bool) -> dict:
    """The CLI's result envelope: the whole stdout (json), or the last "result" line (stream-json)."""
    if not streamed:
        return json.loads(stdout)
    env = None
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") == "result":
            env = d
    if env is None:
        raise ValueError("no result line in the stream")
    return env


def call(prompt: str, *, model: str, system: str, role: str, runner: Runner | None = None,
         timeout: float = 300, effort: str | None = None, images=()) -> Answer:
    """One model call. Raises ModelError on anything but a clean, successful answer.
    ``images`` ((label, path, sha256), ...) are shown to the model as image blocks (lane FIGURE)."""
    runner = runner or cli_runner
    t0 = time.time()
    if images:
        res = runner(image_argv(model, system, effort), image_message(prompt, images), timeout)
    else:
        res = runner(cli_argv(model, system, effort), prompt, timeout)
    secs = round(time.time() - t0, 1)
    rec = {"role": role, "model": model, "secs": secs, "rc": res.returncode, "timed_out": res.timed_out}
    if images:
        rec["images"] = [x[2][:12] for x in images]
    try:
        if res.timed_out:
            raise ModelError(f"{role} call to {model} timed out after {timeout:.0f} s")
        try:
            env = _envelope(res.stdout, bool(images))
        except ValueError:
            low = (res.stdout + res.stderr).lower()
            if any(w in low for w in _LIMIT_WORDS):
                raise ModelLimited((res.stderr or res.stdout)[-300:])
            raise ModelError(f"{role} call to {model}: the CLI did not return JSON "
                             f"(rc {res.returncode}): {(res.stderr or res.stdout)[-300:]}")
        text = env.get("result") or ""
        if env.get("is_error") or env.get("subtype") not in (None, "success"):
            if any(w in text.lower() for w in _LIMIT_WORDS):
                raise ModelLimited(text[:300])
            raise ModelError(f"{role} call to {model} failed: {env.get('subtype')}: {text[:300]}")
        used = list((env.get("modelUsage") or {}).keys())
        reported = used[0] if len(used) == 1 else (",".join(used) if used else model)
        u = env.get("usage") or {}
        usage = {k: u.get(k) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                       "cache_creation_input_tokens")}
        rec.update(reported=reported, usage=usage, cost_usd_notional=env.get("total_cost_usd"))
        return Answer(text, reported, secs, usage)
    except ModelError as e:
        rec["error"] = str(e)[:300]
        raise
    finally:
        with _calls_lock:
            CALLS.append(rec)


# ------------------------------------------------------------------ parsing
def extract_json(text: str):
    """The JSON value in a model's answer: the whole text, a fenced block, or the outermost {...} / [...]."""
    t = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    candidates = [t] + ([fence[1].strip()] if fence else [])
    for open_, close in (("{", "}"), ("[", "]")):
        i, j = t.find(open_), t.rfind(close)
        if 0 <= i < j:
            candidates.append(t[i:j + 1])
    for c in candidates:
        try:
            return json.loads(c)
        except ValueError:
            continue
    raise ValueError("no JSON value found")


_RETRY = ("\n\nYOUR PREVIOUS ANSWER COULD NOT BE USED: {why}\n"
          "Answer again with the JSON only, exactly in the form asked for, and nothing else.")


def _ask_parsed(prompt: str, parse: Callable, **kw) -> tuple:
    """Call, parse; on a parse failure retry once with a reminder; then raise ModelOutputError."""
    why = ""
    for attempt in (1, 2):
        ans = call(prompt if attempt == 1 else prompt + _RETRY.format(why=why), **kw)
        try:
            return parse(ans.text), ans, attempt
        except (ValueError, TypeError, KeyError) as e:
            why = str(e)[:200]
    raise ModelOutputError(f"{kw.get('role')} answer from {kw.get('model')} could not be parsed after a retry: "
                           f"{why}. Last answer: {ans.text[:300]!r}")


# ------------------------------------------------------------------ the judge
JUDGE_SYSTEM = """You answer one narrow question about a patent office action response.
Use only what you are shown, and anything you look up from the record. Answer true only if the answer to the
question is yes on that material; if it cannot be told, answer false and say what is missing.
Answer with JSON only, in the form the question asks for (it always has "ok": true or false)."""
# adapt-judge/0.5 (8 Dec 2026, lane APPLY): the format clause defers to the question (a classification kind also
# returns "value"); the kind lines are the 0.2 lines of RULE-SENTENCES-PROPOSAL.md D.3.
# adapt-judge/0.4 (8 Dec 2026): the system line is neutral across kinds (RULE-SENTENCES-PROPOSAL.md D.3). The 0.3
# line asked the `supports` question ("bears out the statement as written") of every kind, which conflicted with
# the kind lines of guard, claimed, rationale-gap, combination, engages, cures, sufficient.

_GENERIC_ASK = "Decide whether the statement below is correct, judged only against the text below."


def judge_prompt(q: Question, label_first: bool = False) -> str:
    """The user prompt: the question's own prompt. A kind the package has no line for still gets asked.
    ``label_first`` (the recheck switch): the label-first answer line (``Question.prompt(label_first=True)``)."""
    try:
        return q.prompt(label_first=True) if label_first else q.prompt()
    except (KeyError, AttributeError):
        rubric = "".join(f"\n- {r}" for r in (q.rubric or ()))
        return (f"[question kind: {q.kind}] {_GENERIC_ASK}\n\nSTATEMENT:\n{q.statement}\n\nTEXT:\n{q.shown}\n"
                + (f"\nPOINTS TO TEST:{rubric}\n" if rubric else "")
                + ('\nAnswer with JSON: {"reason": "approve: ... or disapprove: ... (very brief)", "ok": true or false}'
                   + _judge.LABEL_FIRST_NOTE if label_first else
                   '\nAnswer with JSON: {"ok": true or false, "reason": "one sentence"}'))


class _Parsed(tuple):
    """(ok, reason), with the class chosen for a classification kind as ``.value``."""
    value = ""


def parse_verdict(text: str) -> tuple[bool, str]:
    v = extract_json(text)
    if not isinstance(v, dict):
        raise ValueError("the answer is not a JSON object")
    if not isinstance(v.get("ok"), bool):
        raise ValueError('"ok" is missing or not true/false')
    reason = v.get("reason", "")
    if not isinstance(reason, str):
        raise ValueError('"reason" is not a string')
    out = _Parsed((v["ok"], reason))
    out.value = str(v.get("value") or "").strip()
    return out


def parse_labelled(text: str) -> tuple[bool, str]:
    """Lane OBJ, the recheck format: a JSON object whose "reason" comes BEFORE "ok" and begins with the fixed prefix
    "approve:" or "disapprove:" (read by code as a prefix, never for meaning). Anything else is a malformed answer
    (the one-retry path). The label is kept as ``.label``; whether it matches ok is the caller's comparison."""
    v = extract_json(text)
    if not isinstance(v, dict):
        raise ValueError("the answer is not a JSON object")
    if not isinstance(v.get("reason"), str):
        raise ValueError('"reason" is missing or not a string')
    if not isinstance(v.get("ok"), bool):
        raise ValueError('"ok" is missing or not true/false')
    keys = list(v)
    if keys.index("reason") > keys.index("ok"):
        raise ValueError('"reason" must be written before "ok"')
    label = _judge.label_of(v["reason"])
    if label is None:
        raise ValueError('"reason" must begin with "approve:" or "disapprove:"')
    out = _Parsed((v["ok"], v["reason"]))
    out.value = str(v.get("value") or "").strip()
    out.label = label
    return out


LOOKUP_NOTE = ("\n\nRECORD you may consult, one passage per request, at most {n} request(s):\n{index}\n"
               'To see a passage, answer only {{"lookup": {{"doc": "<id>", "where": "<pinpoint or exact words>"}}}}.')
LOOKUP_FINAL = "\n\nNo more look-ups. Answer now with the verdict JSON."


def _index_entry(d) -> dict:
    """An index entry as a dict: CORE's Question.lookups holds tuples (id, kind, date, title, pinpoints)."""
    if isinstance(d, dict):
        return d
    if isinstance(d, (list, tuple)):
        return dict(zip(("id", "kind", "date", "title", "pinpoints"), d))
    return dict(getattr(d, "__dict__", {}))


def _index_lines(index) -> str:
    rows = []
    for d in index or ():
        d = _index_entry(d)
        pins = d.get("pinpoints") or []
        pin = (", ".join(map(str, pins[:12])) + (f", ... ({len(pins)} in all)" if len(pins) > 12 else "")) if pins else ""
        rows.append(f"- {d.get('id')}: {d.get('title') or d.get('kind') or ''}"
                    + (f" ({d['date']})" if d.get("date") else "") + (f"; pinpoints {pin}" if pin else ""))
    return "\n".join(rows)


def parse_step(text: str, verdict_parser: Callable = None) -> tuple:
    """A judge's answer in a look-up round: ("verdict", ok, reason, value[, parsed]) or ("lookup", doc, where)."""
    v = extract_json(text)
    if isinstance(v, dict) and isinstance(v.get("lookup"), dict):
        doc, where = v["lookup"].get("doc"), v["lookup"].get("where")
        if not isinstance(doc, str) or not isinstance(where, str) or not doc.strip() or not where.strip():
            raise ValueError('"lookup" needs string "doc" and "where"')
        return ("lookup", doc.strip(), where.strip())
    if verdict_parser is not None:  # lane OBJ: the recheck format keeps the parsed answer (its label)
        p = verdict_parser(text)
        return ("verdict", p[0], p[1], p.value, p)
    p = parse_verdict(text)
    return ("verdict", p[0], p[1], p.value)


def _verdict_with(ok, reason, by, lookups, value="", recheck=None):
    """Verdict, carrying the look-ups (and a classification's value, and the recheck record) if CORE's Verdict has
    fields for them."""
    import dataclasses
    names = {f.name for f in dataclasses.fields(Verdict)}
    kw = {}
    if "lookups" in names:
        kw["lookups"] = tuple(lookups)
    if "value" in names and value:
        kw["value"] = value
    if "recheck" in names and recheck:
        kw["recheck"] = recheck
    return Verdict(ok, reason, by=by, **kw)


def claude_judge(model: str | None = None, *, models: dict[str, str] | None = None,
                 runner: Runner | None = None, timeout: float = 300, effort: str | None = None,
                 system: str = JUDGE_SYSTEM, max_lookups: int = 3, recheck: bool = False,
                 escalate_to: str = ESCALATION_MODEL) -> Callable[..., Verdict]:
    """A judge for any question kind.

    ``model``   the default model (claude-sonnet-5-5).
    ``models``  per-kind routing, e.g. ``{"sufficient": "claude-opus-5-5", "supports": "claude-haiku-5"}``.
    ``recheck`` lane OBJ, OFF by default (operator's design): every answer is a very brief reason that begins
                "approve:" or "disapprove:", written before the verdict, then the verdict. Code reads the label as a
                fixed prefix and compares it with ok; a missing or other prefix is a malformed answer (one retry). A
                mismatch, and nothing else, sends the same question (same shown text, same format) to ``escalate_to``
                (claude-opus-5-5), whose answer is final unless its own label and ok disagree: then the question is
                not judged. The adapter prompt version is ``RECHECK_PROMPT``, so cache keys differ and the shipped
                measured rates (measured without this format) do not apply.

    The model sees only the question's statement, shown text and rubric, through
    ``Question.prompt()``; never the label, files or tools.

    Look-ups: called as ``judge(q, lookup=fn)``, with an index of the record available
    (``q.lookups`` once CORE adds it, else ``fn.index``), the model may answer
    ``{"lookup": {"doc", "where"}}`` instead of a verdict, up to ``max_lookups`` times
    (or ``fn.bound``). Code serves each request with ``fn(doc, where)`` and asks again with the
    text appended; the model never has tool or file access. A request for a document not in
    the index is answered "not in the record" and counted. After the bound a verdict is
    required. ``judge.log`` keeps every judgment's look-ups.
    """
    default = model or DEFAULT_MODELS["judge"]
    route = dict(models or {})
    vparse = parse_labelled if recheck else None  # lane OBJ: the label-first format, or the plain one

    def finish(q, kw, prompt_now, parsed, ans, by, served):
        """The verdict; under the recheck switch, the label is compared with ok and a mismatch goes to the
        escalation read (same question, same shown text, same format), whose answer is final unless its own label
        and ok disagree (then: not judged)."""
        value = getattr(parsed, "value", "")
        if not recheck:
            return _verdict_with(parsed[0], parsed[1], by, served, value)
        first = {"model": ans.model, "label": parsed.label, "ok": parsed[0], "reason": parsed[1],
                 **({"value": value} if value else {})}
        mismatch = (parsed.label == "approve") != parsed[0]
        rec = {"format": RECHECK_PROMPT, "reads": [first], "mismatch": mismatch, "escalated": False, "why": "",
               "escalation": None, "final_ok": parsed[0], "judged": True}
        if not mismatch:
            return _verdict_with(parsed[0], parsed[1], by, served, value, rec)
        rec["escalated"] = True
        rec["why"] = (f"the first read's label '{parsed.label}:' disagrees with its ok {str(parsed[0]).lower()}")
        p2, ans2, att2 = _ask_parsed(prompt_now, parse_labelled,
                                     **{**kw, "model": escalate_to, "role": f"judge-escalation:{q.kind}"})
        v2 = getattr(p2, "value", "")
        mismatch2 = (p2.label == "approve") != p2[0]
        rec["reads"].append({"model": ans2.model, "label": p2.label, "ok": p2[0], "reason": p2[1],
                             **({"value": v2} if v2 else {})})
        rec["escalation"] = {"model": ans2.model, "label": p2.label, "ok": p2[0], "mismatch": mismatch2}
        by2 = (f"{ans2.model} {judge.prompt_version} (escalation: {rec['why']} [{ans.model}])"
               + (" (retried)" if att2 > 1 else ""))
        if mismatch2:
            rec["judged"], rec["final_ok"] = False, None
            rec["not_judged"] = (f"not judged: {rec['why']}, and the escalation read ({ans2.model}) also gave label "
                                 f"'{p2.label}:' with ok {str(p2[0]).lower()}")
            return _verdict_with(False, rec["not_judged"], by2, served, v2, rec)
        rec["final_ok"] = p2[0]
        return _verdict_with(p2[0], p2[1], by2, served, v2, rec)

    def judge(q: Question, lookup: Callable | None = None) -> Verdict:
        m = route.get(q.kind, default)
        kw = dict(model=m, system=system, role=f"judge:{q.kind}", runner=runner, timeout=timeout, effort=effort)
        if getattr(q, "images", ()):  # the drawing sheets go with the question (lane FIGURE)
            kw["images"] = tuple(q.images)
        index = getattr(q, "lookups", None) or getattr(lookup, "index", None)
        if lookup is None or not index:
            prompt = judge_prompt(q, label_first=recheck)
            parsed, ans, attempts = _ask_parsed(prompt, vparse or parse_verdict, **kw)
            by = f"{ans.model} {judge.prompt_version}" + (" (retried)" if attempts > 1 else "")
            judge.log.append({"kind": q.kind, "lookups": [], "by": by})
            return finish(q, kw, prompt, parsed, ans, by, [])
        bound = int(getattr(lookup, "bound", max_lookups))
        known = {_index_entry(d).get("id") for d in index}
        prompt = judge_prompt(q, label_first=recheck) + LOOKUP_NOTE.format(n=bound, index=_index_lines(index))
        served: list[dict] = []
        retried = False
        while True:
            final = len(served) >= bound
            step, ans, attempts = _ask_parsed(
                prompt + (LOOKUP_FINAL if final else ""),
                (lambda t: parse_verdict_only(t, vparse)) if final else (lambda t: parse_step(t, vparse)), **kw)
            retried = retried or attempts > 1
            if final:
                step = ("verdict", step[0], step[1], getattr(step, "value", ""), step)
            if step[0] == "verdict":
                by = (f"{ans.model} {judge.prompt_version}" + (f" ({len(served)} look-up(s))" if served else "")
                      + (" (retried)" if retried else ""))
                with _calls_lock:
                    LOOKUPS.extend({"kind": q.kind, "model": ans.model, **x} for x in served)
                judge.log.append({"kind": q.kind, "lookups": list(served), "by": by})
                if recheck:  # the escalation read sees the same text, served look-ups included, and gives a verdict
                    return finish(q, kw, prompt + LOOKUP_FINAL, step[4], ans, by, served)
                return _verdict_with(step[1], step[2], by, served, step[3] if len(step) > 3 else "")
            _, doc, where = step
            if doc not in known:
                text, found = "not in the record", False
            else:
                try:
                    got = lookup(doc, where)
                except Exception as e:  # noqa: BLE001 - the model is told, the log keeps it
                    got = None
                    where = f"{where} (look-up failed: {type(e).__name__})"
                text, found = (got, True) if got else ("not found in the record", False)
            served.append({"doc": doc, "where": where, "found": found, "text": text[:2000]})
            prompt += f"\n\nLOOK-UP {len(served)} ({doc}, {where}):\n{text[:2000]}"

    judge.model = default
    judge.models = route
    judge.prompt_version = RECHECK_PROMPT if recheck else JUDGE_PROMPT
    judge.recheck = bool(recheck)
    judge.escalate_to = escalate_to if recheck else None
    judge.effort = effort  # lane EXEG: the configuration a measured record is matched against
    judge.system_sha256 = __import__("hashlib").sha256(system.encode("utf-8")).hexdigest()
    judge.log = []  # a question's images, if any, are shown; sees_images is set by claude_figure_judge (FIGURE)
    return judge


MEASURED_KINDS_SINGLE = ("supports", "absent")  # lane EXEG: the kinds with a measured single-read record


def with_measured(judge: Callable[..., Verdict], measured_judge: Callable[..., Verdict] | None = None, *,
                  kinds: tuple = MEASURED_KINDS_SINGLE, runner: Runner | None = None,
                  recheck: bool | None = None) -> Callable[..., Verdict]:
    """Lane EXEG: route the kinds that have a measured record (``supports``, ``absent``) to the measured
    configuration, ONE Sonnet read (``claude_judge()``, default system line, default effort, no look-ups), and every
    other kind to ``judge`` unchanged (a panel, say). Questions of the other kinds keep their cache keys; the routed
    kinds are keyed on the routed judge. The measured rates then apply to the routed kinds (judge.measured_record)."""
    if recheck is None:  # lane OBJ: the routed read follows the panel's recheck switch unless told otherwise
        recheck = bool(getattr(judge, "recheck", False))
    mj = measured_judge or claude_judge(DEFAULT_MODELS["judge"], runner=runner, recheck=recheck)
    routes = {k: mj for k in kinds}

    def route(q: Question, lookup: Callable | None = None) -> Verdict:
        return _call_juror(routes.get(q.kind, judge), q, lookup)

    for a in ("model", "prompt_version", "judges", "models", "rule", "effort", "system_sha256", "sees_images",
              "figure_judge", "figure_identity", "recheck"):
        if hasattr(judge, a):
            setattr(route, a, getattr(judge, a))
    route.routes = routes
    return route


def parse_verdict_only(text: str, verdict_parser: Callable = None) -> tuple[bool, str]:
    """After the bound: a verdict, nothing else (a further look-up request is malformed)."""
    v = extract_json(text)
    if isinstance(v, dict) and "lookup" in v:
        raise ValueError("no more look-ups are allowed; give the verdict")
    return (verdict_parser or parse_verdict)(text)


def _accepts_lookup(j) -> bool:
    import inspect
    try:
        return "lookup" in inspect.signature(j).parameters
    except (TypeError, ValueError):
        return False


def _call_juror(j, q, lookup):
    return j(q, lookup=lookup) if lookup is not None and _accepts_lookup(j) else j(q)


def matter_lookup(matter, bound: int = 3):
    """STOPGAP until CORE's ``Matter.record``: an index and a look-up function over the matter's
    references and specification. ``where`` is a pinpoint key or exact words; words return the
    line of the text that contains them."""
    docs = [r for r in list(matter.references.values()) + [matter.spec] if r is not None]
    index = [{"id": r.id, "kind": r.kind, "title": r.citation, "date": str(r.date) if getattr(r, "date", None) else "",
              "pinpoints": list(r.passages)} for r in docs]
    by_id = {r.id: r for r in docs}

    def lookup(doc: str, where: str) -> str | None:
        r = by_id.get(doc)
        if r is None:
            return None
        p = r.passage(where)
        if p:
            return p
        if r.text:
            for line in r.text.splitlines():
                if normalize(where) in normalize(line):
                    return line.strip()
        return None

    lookup.index = index
    lookup.bound = bound
    return index, lookup


def panel_judge(judges: list, rule: str = "all", *, parallel: bool = True) -> Callable[..., Verdict]:
    """Several judges on the same question.

    ``rule="all"``       passes only if every judge passes (the default; a jury, not a vote).
    ``rule="majority"``  passes if more than half pass.
    Any disagreement is kept in the reason, with each judge's own reason. A judge that raises
    makes the panel raise: an unanswered juror is never a pass.
    """
    if rule not in ("all", "majority"):
        raise ValueError("rule must be 'all' or 'majority'")
    if not judges:
        raise ValueError("a panel needs at least one judge")

    def panel(q: Question, lookup: Callable | None = None) -> Verdict:
        # each juror does its own look-ups
        if parallel and len(judges) > 1:
            with ThreadPoolExecutor(len(judges)) as ex:
                vs = list(ex.map(lambda j: _call_juror(j, q, lookup), judges))
        else:
            vs = [_call_juror(j, q, lookup) for j in judges]
        unjudged = [v for v in vs if (getattr(v, "recheck", None) or {}).get("judged") is False]
        if unjudged:  # lane OBJ: a juror whose escalation settled nothing leaves the panel not judged (never a pass)
            rc = {"format": RECHECK_PROMPT, "panel": True, "judged": False, "mismatch": True, "escalated": True,
                  "why": "a juror was not judged", "not_judged": unjudged[0].reason,
                  "reads": [r for v in vs for r in ((getattr(v, "recheck", None) or {}).get("reads") or [])]}
            return _verdict_with(False, unjudged[0].reason, "panel(" + rule + "): " + " + ".join(v.by for v in vs),
                                 (), "", rc)
        yes = sum(v.ok for v in vs)
        ok = yes == len(vs) if rule == "all" else yes * 2 > len(vs)
        each = " | ".join(f"[{v.by}] {'pass' if v.ok else 'fail'}: {v.reason}" for v in vs)
        head = (f"unanimous {'pass' if ok else 'fail'}" if yes in (0, len(vs))
                else f"SPLIT {yes}/{len(vs)} pass, rule {rule} -> {'pass' if ok else 'fail'}")
        looks = [x for v in vs for x in (getattr(v, "lookups", None) or ())]
        values = {getattr(v, "value", "") for v in vs}
        value = next(iter(values)) if len(values) == 1 else ""
        if len(values) > 1:
            ok, head = False, head + "; the jurors chose different values"
        rcs = [getattr(v, "recheck", None) for v in vs]
        rc = None
        if any(rcs):  # lane OBJ: the jurors' reads, and whether any escalated
            rc = {"format": RECHECK_PROMPT, "panel": True, "judged": True, "final_ok": ok,
                  "mismatch": any(r.get("mismatch") for r in rcs if r),
                  "escalated": any(r.get("escalated") for r in rcs if r),
                  "why": "; ".join(r["why"] for r in rcs if r and r.get("why")),
                  "reads": [x for r in rcs if r for x in r.get("reads") or []], "jurors": rcs}
        return _verdict_with(ok, f"{head}. {each}", "panel(" + rule + "): " + " + ".join(v.by for v in vs), looks,
                             value, rc)

    panel.judges = judges
    panel.rule = rule
    panel.recheck = any(getattr(j, "recheck", False) for j in judges)
    return panel


# ------------------------------------------------------------------ figures (lane FIGURE)
FIGURE_PROMPT = "adapt-figure/0.2"  # lane FIG2: three answers (shown / not-shown / cannot-tell), combined by code
FIGURE_MODELS = ("claude-sonnet-5-5", "claude-opus-5-5")  # two independent reads by default


def combine_figure_reads(vs: list) -> tuple[bool, str, str]:
    """Lane FIG2: the panel's answer from its reads' values, never a vote. Every read "shown": shown. Any read
    "not-shown": not-shown (the rule "all" as before; a read that says the sheets contradict the statement is never
    outvoted). Otherwise any "beyond-drawing": beyond-drawing. Otherwise (some read "cannot-tell", none against):
    cannot-tell, an undetermined reading. Returns (ok, value, head)."""
    vals = [_judge.figure_value(v) for v in vs]
    n = len(vals)
    yes = vals.count("shown")
    if yes == n:
        value = "shown"
    elif "not-shown" in vals:
        value = "not-shown"
    elif "beyond-drawing" in vals:
        value = "beyond-drawing"
    else:
        value = "cannot-tell"
    if len(set(vals)) == 1:
        head = f"unanimous {value}"
    else:
        head = f"SPLIT {yes}/{n} pass ({' / '.join(vals)}) -> {value}"
    return value == "shown", value, head


def figure_panel(reads: list, *, parallel: bool = True) -> Callable[..., Verdict]:
    """A panel of figure reads combined by ``combine_figure_reads``; the reason keeps each read's value and reason
    (the human review notice lists them)."""
    def panel(q: Question, lookup: Callable | None = None) -> Verdict:
        if parallel and len(reads) > 1:
            with ThreadPoolExecutor(len(reads)) as ex:
                vs = list(ex.map(lambda j: j(q), reads))
        else:
            vs = [j(q) for j in reads]
        ok, value, head = combine_figure_reads(vs)
        each = " | ".join(f"[{v.by}] {_judge.figure_value(v)}: {v.reason}" for v in vs)
        return _verdict_with(ok, f"{head}. {each}", "figure panel: " + " + ".join(v.by for v in vs), (), value)
    panel.judges = reads
    panel.rule = "all"
    return panel


def claude_figure_judge(model: str | None = None, *, models: tuple | list | None = None, runner: Runner | None = None,
                        timeout: float = 600, effort: str | None = None) -> Callable[..., Verdict]:
    """A judge for questions that carry drawing sheets (``Question.images``): by default a PANEL of two reads
    (Sonnet and Opus, each shown the same sheets, neither seeing the other's answer) that passes only when both
    pass; a split is reported as a split. ``model`` alone gives a single read (not the default).

    Each read is one ``claude -p`` child with no tools: the sheets travel inside the user message as base64
    image blocks (``--input-format stream-json``), each named by a "SHEET:" line; the model is never given a
    file path or a tool to open one. No look-ups: the sheets and the narrow text are the whole input."""
    ms = [model] if model else list(models or FIGURE_MODELS)
    reads = [claude_judge(m, runner=runner, timeout=timeout, effort=effort) for m in ms]
    for r in reads:
        r.prompt_version = FIGURE_PROMPT
    j = figure_panel(reads)  # lane FIG2: one read or several, the value decides ok (never a model's bare "ok")

    def figure(q: Question, lookup: Callable | None = None) -> Verdict:
        if not getattr(q, "images", ()):
            return Verdict(False, "no drawing sheet was attached to this figure question; not shown to a model",
                           by=f"figure judge {FIGURE_PROMPT} (not asked)")
        if len(reads) == 1:
            v = reads[0](q)
            value = _judge.figure_value(v) if q.kind == "figure" else getattr(v, "value", "")
            return _verdict_with(value == "shown" if q.kind == "figure" else v.ok, v.reason, v.by, (), value)
        return j(q)

    figure.judges = reads
    figure.sees_images = True
    figure.figure_identity = f"{' + '.join(ms)} {FIGURE_PROMPT}"
    return figure


def with_figures(text_judge: Callable[..., Verdict], figure_judge: Callable[..., Verdict] | None = None):
    """Route: a question that carries images, or of kind ``figure``, goes to ``figure_judge`` (default
    ``claude_figure_judge()``); every other question to ``text_judge`` with its look-ups, unchanged. The router
    keeps the text judge's identity, so verdicts cached for text questions stay valid."""
    fj = figure_judge or claude_figure_judge()

    def route(q: Question, lookup: Callable | None = None) -> Verdict:
        if getattr(q, "images", ()) or q.kind == "figure":
            return fj(q)
        return _call_juror(text_judge, q, lookup)

    for a in ("model", "prompt_version", "judges", "models", "rule", "routes", "effort", "system_sha256", "recheck"):
        if hasattr(text_judge, a):
            setattr(route, a, getattr(text_judge, a))
    route.sees_images = True
    route.figure_judge = fj
    route.figure_identity = getattr(fj, "figure_identity", "")
    return route


SHEET_PROMPT = 'Which figure labels (such as "FIG. 3" or "FIG. 4A") are printed on this drawing sheet? ' \
               'Answer with JSON only: {"figures": ["3", "4A"]} (numbers and letters only; [] if none).'


def claude_sheet_reader(model: str | None = None, *, runner: Runner | None = None, timeout: float = 300):
    """A narrow image question per sheet: which figure labels does it carry? path -> ["3", "4A"]."""
    m = model or DEFAULT_MODELS["judge"]

    def parse(text):
        v = extract_json(text)
        if not isinstance(v, dict) or not isinstance(v.get("figures"), list):
            raise ValueError('the answer is not {"figures": [...]}')
        return [str(x).upper().replace("FIG.", "").replace("FIG", "").strip() for x in v["figures"]]

    def read(path: str) -> list:
        import hashlib
        digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
        labels, ans, _ = _ask_parsed(SHEET_PROMPT, parse, model=m, system="Answer with JSON only.",
                                     role="sheet-reader", runner=runner, timeout=timeout,
                                     images=((os.path.basename(path), path, digest),))
        return labels

    read.name = f"{m} sheet-reader/0.1"
    return read


def claude_inventory_reader(model: str | None = None, *, runner: Runner | None = None, timeout: float = 600):
    """Lane FIG2: one narrow image question per sheet and per model: the sheet's orientation, its figure labels and
    every reference numeral printed in each figure (``load.inventory.INVENTORY_PROMPT``). path -> dict, held to the
    form by ``load.inventory.parse_inventory``. Two of these (Sonnet, Opus) make the inventory."""
    from .load.inventory import INVENTORY_PROMPT, INVENTORY_VERSION, parse_inventory
    m = model or DEFAULT_MODELS["judge"]

    def read(path: str) -> dict:
        import hashlib
        digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
        got, ans, _ = _ask_parsed(INVENTORY_PROMPT, lambda t: parse_inventory(extract_json(t)), model=m,
                                  system="You read patent drawing sheets exactly as printed. Answer with JSON only.",
                                  role="sheet-inventory", runner=runner, timeout=timeout,
                                  images=((os.path.basename(path), path, digest),))
        return got

    read.name = f"{m} {INVENTORY_VERSION}"
    read.model = m
    return read


def prefetch(questions: Iterable[Question], judge: Callable[..., Verdict] | None = None,
             workers: int = 4, lookup_for: Callable | None = None) -> dict[str, Verdict | Exception]:
    """Put many questions to a judge in parallel and fill the verdict cache, so that later
    ``judge.ask`` calls (while building facts and checking a response) are cache hits.

    Questions already cached are skipped. Returns key -> Verdict, or the exception a question
    raised (an exception is never cached, so the later ``ask`` will call again and raise).
    """
    judge = judge or _judge.config.judge
    if judge is None:
        raise ValueError("no judge given and none installed")
    todo = {}
    for q in questions:
        k = q.key()
        if k not in _judge.config.cache and k not in todo:
            todo[k] = q
    out: dict[str, Verdict | Exception] = {}

    def one(item):
        k, q = item
        try:
            return k, q, _call_juror(judge, q, lookup_for(q) if lookup_for else None)
        except Exception as e:  # noqa: BLE001 - reported to the caller, never cached
            return k, q, e

    with ThreadPoolExecutor(max(1, min(workers, MAX_CONCURRENT))) as ex:
        for k, q, v in ex.map(one, todo.items()):
            out[k] = v
            if isinstance(v, Verdict):
                looks = [{"doc": x.get("doc"), "where": x.get("where"),
                          "returned": x.get("returned", x.get("text") if x.get("found") else None)}
                         for x in (getattr(v, "lookups", None) or ())]
                # look-ups are kept in the CORE form, so the pinpoint rule (judge.elsewhere) still applies
                rc = getattr(v, "recheck", None)  # lane OBJ: kept as ask() keeps it (not judged included)
                _judge.config.cache[k] = {"question": asdict(q), "ok": v.ok, "reason": v.reason, "by": v.by,
                                          **({"value": v.value} if getattr(v, "value", "") else {}),
                                          **({"lookups": looks} if looks else {}),
                                          **({"recheck": rc} if rc else {}),
                                          **({"not_judged": rc.get("not_judged") or v.reason}
                                             if rc and rc.get("judged") is False else {})}
    if any(isinstance(v, Verdict) for v in out.values()) and _judge.config.cache_path:
        _judge.config.cache_path.write_text(json.dumps(_judge.config.cache, indent=2), encoding="utf-8")
    return out


class Recorder:
    """A stand-in judge that passes everything and records each question it is asked.

    Build facts and check a response with it installed to learn exactly which questions the
    package would put to a real judge; then ``prefetch`` them in parallel.
    """

    def __init__(self):
        self.questions: list[Question] = []

    def __call__(self, q: Question) -> Verdict:
        self.questions.append(q)
        return Verdict(True, "recorded, not judged", by="recorder")


# ------------------------------------------------------------------ the reader
READER_SYSTEM = """You read a draft patent office action response into items as instructed, keeping its mistakes.
Return only the JSON list. Copy "source" and "quote" character for character from the draft; every sentence
(headings and citation sentences included) goes in exactly one item's source.
Write "where" in the record's form: "5:3-8" for column 5, lines 3-8; "[0034]" for paragraph [0034]."""


def parse_items(text: str, fields: tuple = ("kind", "source"), allow_empty: bool = False) -> list[dict]:
    v = extract_json(text)
    if isinstance(v, dict):
        v = v.get("items", v.get("citations"))
    if not isinstance(v, list) or (not v and not allow_empty):
        raise ValueError("the answer is not a " + ("" if allow_empty else "non-empty ") + "JSON list of items")
    for i, it in enumerate(v):
        if not isinstance(it, dict) or not all(isinstance(it.get(f), str) for f in fields):
            raise ValueError(f"item {i} is not an object with string fields {list(fields)}")
    return v


def claude_reader(model: str | None = None, *, runner: Runner | None = None, timeout: float = 600,
                  effort: str | None = None, system: str = READER_SYSTEM, fields: tuple = ("kind", "source"),
                  allow_empty: bool = False, role: str = "reader") -> Callable[[str], list]:
    """A reader for ``exegize``: prompt in, list of items out. ``reader.last`` keeps the last call's details.

    ``fields`` are the string fields every item must have; ``allow_empty`` accepts ``[]``.
    """
    m = model or DEFAULT_MODELS["reader"]

    def parse(text):
        return parse_items(text, fields, allow_empty)

    def reader(prompt: str) -> list:
        items, ans, attempts = _ask_parsed(prompt, parse, model=m, system=system, role=role,
                                           runner=runner, timeout=timeout, effort=effort)
        reader.last = {"model": ans.model, "prompt_version": READER_PROMPT, "attempts": attempts,
                       "secs": ans.secs, "raw": ans.text}
        return items

    reader.name = f"{m} {READER_PROMPT}"
    reader.last = None
    return reader


CITATION_SYSTEM = """You list the citations in a passage of a patent office action response, as instructed.
Copy citations and quotations character for character from the text; never correct them. Return only the JSON list."""


def claude_citation_reader(model: str | None = None, **kw) -> Callable[[str], list]:
    """A reader for ``check_citations(text, matter, reader=...)``: one paragraph in, its citations out."""
    return claude_reader(model or DEFAULT_MODELS["judge"], system=CITATION_SYSTEM,
                         fields=("cite",), allow_empty=True, role="citations", **kw)


# ------------------------------------------------------------------ the writer
WRITER_SYSTEM = """Rewrite one paragraph of a US patent office action response for the examiner.
You may change only connectives, the order of unlocked words, the wording of what a prior-art reference or the
Office Action says outside quotation marks, and emphasis. Copy every LOCKED span exactly, marks included, in the
order given; keep every “quotation” and ⟦citation⟧. Add no fact, no argument, no claim about what a claim covers;
drop nothing. Answer with JSON only: {"paragraph": "the rewritten paragraph"}"""


def parse_paragraph(text: str) -> str:
    v = extract_json(text)
    if not isinstance(v, dict) or not isinstance(v.get("paragraph"), str) or not v["paragraph"].strip():
        raise ValueError('the answer is not {"paragraph": "..."} with text')
    return v["paragraph"].strip()


def claude_writer(model: str | None = None, *, runner: Runner | None = None, timeout: float = 300,
                  effort: str | None = None, system: str = WRITER_SYSTEM) -> Callable[[str], str]:
    """A writer for ``prose``: paragraph in, rewrite out. ``writer.log`` keeps (input, output) pairs."""
    m = model or DEFAULT_MODELS["writer"]

    def writer(paragraph: str, style: str | None = None, locked: list | None = None) -> str:
        prompt = f"PARAGRAPH:\n{paragraph}"
        if locked:
            prompt += "\n\nLOCKED (copy each exactly, in this order):\n" + "\n".join(
                f"{i + 1}. {x}" for i, x in enumerate(locked))
        if style:  # a short guide, or a sample text whose voice to match (lane INFER)
            prompt += (("\n\nSTYLE SAMPLE (match its voice only; take nothing from its content):\n" if len(style) > 300
                        else "\n\nSTYLE GUIDE:\n") + style)
        out, ans, attempts = _ask_parsed(prompt, parse_paragraph, model=m, system=system,
                                         role="writer", runner=runner, timeout=timeout, effort=effort)
        writer.log.append({"in": paragraph, "out": out, "model": ans.model, "attempts": attempts,
                           "style": style, "locked": list(locked or [])})
        return out

    writer.name = f"{m} {WRITER_PROMPT}"
    writer.log = []
    return writer


# ------------------------------------------------------------------ round trip
def _where_key(where: str) -> str:
    """Fold pinpoint spellings: "col. 5, ll. 3–8" and "5:3-8" -> "5:3-8"; "¶ [0034]" -> "[0034]"."""
    w = normalize(where or "")
    m = re.search(r"(\d+)\s*(?:,\s*(?:ll?\.|lines?)\s*|:)\s*(\d+)\s*-\s*(\d+)", w)
    if m:
        return f"{m[1]}:{m[2]}-{m[3]}"
    m = re.search(r"\[?(\d{3,5})\]?", w)
    if m and ("[" in w or "¶" in w or "para" in w):
        return f"[{m[1]}]"
    return w


def _fact_sig(f, text: str | None = None) -> tuple:
    """A fact's identity. With ``text``, a quotation the text does not show is left out (prose
    renders a fact's statement and citation, not always its quotation, so a reader cannot recover it)."""
    from .facts import Absent, Asserted, Inference, Recites, Teaches
    if isinstance(f, Inference):  # lane INFER: the author's sentence is locked, so it must come back word for word
        return ("Inference", normalize(f.conclusion).strip(" ."))
    if isinstance(f, Recites):
        return ("Recites", f.element.id)
    if isinstance(f, Teaches):
        q = normalize(f.cite.quote or "")
        if text is not None and q not in normalize(text):
            q = ""
        return ("Teaches", f.ref.id, _where_key(f.cite.where), q)
    if isinstance(f, Absent):
        return ("Absent", f.ref.id)
    if isinstance(f, Asserted):
        return ("Asserted",)
    return (type(f).__name__,)


def _fact_words(f) -> str:
    from .facts import Absent
    return f.what if isinstance(f, Absent) else getattr(f, "text", "")


def _attack_sig(rej, arg, text: str | None = None) -> dict:
    """An argument's identity: its scheme (a named class and Argue under the same scheme are the same argument), what
    it answers, and its facts (lane INFER: by scheme, not class)."""
    el = getattr(arg, "element", None)
    item = getattr(arg, "item_id", None) if getattr(arg, "target", "") == "item" else None
    out = {"rejection": rej.id, "scheme": arg.scheme or type(arg).__name__,
           "element": el.id if el is not None else None, "item": item,
           "facts": sorted(_fact_sig(f, text) for f in arg.facts())}
    a = getattr(arg, "amendment", None)
    if a is not None:
        out["amendment"] = _amend_sig(a)[:4] + ((_where_key(a.support.where) if a.support else None),)
    return out


def _amend_sig(a) -> tuple:
    return (a.claim, a.incorporate, normalize(a.add or ""), normalize(a.delete or ""),
            tuple(normalize(x) for x in (a.replace or ())))


@dataclass
class RoundTrip:
    text: str  # the prose the writer produced
    exegesis: object  # what the reader made of it
    differences: list[str]  # structural: rejections, schemes, elements, facts, pincites, quotations
    wording: list[str]  # the same fact read back in different words (for a person to look at)
    refused: int  # paragraphs the citation guard refused
    rendering: object = None  # prose.Rendering: paragraphs, locked spans, render-altered-locked findings (lane INFER)
    price: dict = field(default_factory=dict)  # the integrity price of the rendering: new paraphrases, each judged

    @property
    def same(self) -> bool:
        return not self.differences

    @property
    def findings(self) -> list[str]:
        """Everything against the rendering: locked spans altered, and what the round trip added, dropped or changed."""
        return (list(getattr(self.rendering, "findings", []) or []) + [f"round-trip: {d}" for d in self.differences]
                + [f"render-paraphrase-unsupported: {x['fact']}: {x['reason']}" for x in self.price.get("judged", [])
                   if x["ok"] is False])

    def as_dict(self) -> dict:
        return {"same": self.same, "findings": self.findings, "differences": self.differences, "wording": self.wording,
                "refused_paragraphs": self.refused, "integrity_price": self.price,
                "rendering": self.rendering.as_dict() if self.rendering is not None else None,
                "code": self.exegesis.code, "items": self.exegesis.items,
                "reader_issues": [f"{i.severity} {i.code}: {i.message}" for i in self.exegesis.issues],
                "text": self.text}


def compare_responses(original, recovered, text: str | None = None) -> tuple[list[str], list[str]]:
    """Differences between two responses: (structural, wording).

    ``text`` is the prose the second was read from; quotations it does not show are not compared.
    """
    diffs, wording = [], []
    compare_responses.pairs = []  # (original fact, fact read back) whose words differ (lane INFER: priced)
    a = [(_attack_sig(r, x, text), x) for r, x in original.attacks]
    b = [(_attack_sig(r, x, text), x) for r, x in recovered.attacks]
    unmatched_b = list(range(len(b)))
    for sig, arg in a:
        hit = next((i for i in unmatched_b if b[i][0] == sig), None)
        if hit is None:
            near = [b[i][0] for i in unmatched_b if b[i][0]["rejection"] == sig["rejection"]]
            diffs.append(f"attack lost or changed: {sig}" + (f"; read back as {near}" if near else "; nothing read back"))
            continue
        unmatched_b.remove(hit)
        fa = sorted(arg.facts(), key=_fact_sig)
        fb = sorted(b[hit][1].facts(), key=_fact_sig)
        for x, y in zip(fa, fb):
            if normalize(_fact_words(x)) != normalize(_fact_words(y)):
                wording.append(f"{sig['rejection']} {sig['scheme']}: {_fact_words(x)!r} read back as "
                               f"{_fact_words(y)!r}")
                compare_responses.pairs.append((sig["rejection"], x, y))
    for i in unmatched_b:
        diffs.append(f"attack added in the reading: {b[i][0]}")
    am_a = sorted((_amend_sig(x) for x in original.amendments), key=repr)
    am_b = sorted((_amend_sig(x) for x in recovered.amendments), key=repr)
    if am_a != am_b:
        diffs.append(f"amendments differ: {am_a} vs {am_b}")
    return diffs, wording


def round_trip(response, writer: Callable[..., str], reader: Callable[[str], list], *,
               level: str = "draft", force: bool = False, style: str | None = None,
               price: bool = True) -> RoundTrip:
    """Write the response out with ``writer``, read it back with ``reader``, and compare.

    The check the citation guard in ``prose`` cannot make: whether a rewrite still says the
    same thing. Same rejections answered, same argument kinds and schemes, same claim elements,
    same facts with the same pincites and quotations. Differences in a fact's wording are listed
    separately, because the reader may legitimately paraphrase.
    """
    from .exegize import exegize
    from .prose import render

    rendering = render(response, writer, style=style, level=level, force=force)
    response.last_rendering = rendering
    text = rendering.text
    refused = rendering.rejected
    ex = exegize(text, response.matter, reader, name=f"{response.name}-roundtrip",
                 reader_name=getattr(reader, "name", ""))
    diffs, wording = compare_responses(response, ex.response, text)
    paid = render_price(compare_responses.pairs) if price else {}
    # errors the reading has that the original does not (a forced original may have its own)
    def where(i):
        return (i.code, getattr(i, "rejection", None))

    before = {where(i) for i in response.check(level).issues if i.severity == "error"}
    for i in ex.response.check(level).issues:
        if i.severity == "error" and where(i) not in before:
            diffs.append(f"the reading has an error the original does not: {i.code}: {i.message}")
    return RoundTrip(text, ex, diffs, wording, refused, rendering, paid)


def render_price(pairs) -> dict:
    """The integrity price of a rendering (lane INFER): every fact the rendering states in new words (read back by the
    round trip) is a new paraphrase; each is put to ``supports`` against the passage at its pinpoint (advocate
    standard, as for any paraphrase of another document) and counts its residual q. A paraphrase of our own document
    is not judged: it is the integrity error own-document-paraphrase (rendering findings carry it)."""
    from . import judge as _judge
    from .facts import Teaches
    from .response import PRIOR_BAD, residual
    judged, factor = [], 1.0
    for rid, x, y in pairs:
        if not isinstance(x, Teaches) or not x.cite.labelled:
            continue
        words = _fact_words(y)
        row = {"rejection": rid, "fact": f"{x.ref.short} {x.cite.where}", "program": x.text, "rendered": words,
               "ok": None, "reason": "", "q": None}
        if x.own_document:
            row.update(ok=False, reason="own-document-paraphrase: the rendering restated our own document")
        else:
            v = _judge.ask(_judge.Question("supports", words, x.cite.labelled,
                                           label=f"rendering paraphrase {x.ref.short} {x.cite.where}"))
            if v is not None:
                r = _judge.rates("supports")
                q = residual(PRIOR_BAD["hand-program"], r["false_accept"], r["false_reject"])
                row.update(ok=v.ok, reason=v.reason, q=round(q, 6) if v.ok else None, key=_judge.config.last_key)
                if v.ok:
                    factor *= 1 - q
        judged.append(row)
    return {"new_paraphrases": len(judged), "judged": judged,
            "refused": sum(1 for x in judged if x["ok"] is False),
            "integrity_factor": round(factor, 6),
            "note": "multiply the response's integrity figure by integrity_factor for the rendered text; a refused "
                    "paraphrase is a finding against the rendering (render-paraphrase-unsupported)"}


# ------------------------------------------------------------------ Lexpile v0.2 (the validator on this machine)
_ID = re.compile(r"[^A-Za-z0-9_.-]+")
_V02_SENTENCE = {"id", "type", "text", "section", "support", "challenges", "provenance"}
_V02_LINK = {"source", "locator", "quote", "verification"}
_V02_STATUS = {"unchecked", "verified", "failed", "hunch", "confirmed", "rejected"}


def to_lexpile_02(doc: dict) -> tuple[dict, list[str]]:
    """DEPRECATED (8 Dec 2026): Lexpile v0.3 is now available and validates patents' documents
    directly; nothing in the package uses this. Kept only to reproduce the v0.2 run in REPORT.md.

    Down-convert a patents (Lexpile v0.3) document to the v0.2 format, and list everything dropped
    or changed. For validation only: the
    converted document says less than the original (no issues, no judgment log, no side premises,
    absences become facts).
    """
    import copy
    d = copy.deepcopy(doc)
    dropped: list[str] = []
    d["lexpile"] = "0.2"
    pid = d.get("pack", "").split("@")[0]
    d["pack"] = f"{pid}@0.2"
    new_id = _ID.sub("-", d["id"]).strip("-")
    if new_id != d["id"]:
        dropped.append(f"id {d['id']!r} -> {new_id!r} (characters outside [A-Za-z0-9_.-])")
        d["id"] = new_id
    for k in [k for k in d if k not in ("lexpile", "id", "title", "pack", "metadata", "sections", "sources",
                                         "sentences", "inferences")]:
        dropped.append(f"top-level {k!r} ({len(d[k]) if isinstance(d[k], list) else 1} entries)")
        del d[k]
    for inf in d.get("inferences", []):
        if "side_premises" in inf:  # v0.2 has one premise list; a side premise is still a premise
            side = inf.pop("side_premises")
            inf["premises"] = list(dict.fromkeys(inf["premises"] + side))
            dropped.append(f"inference {inf['id']}: side_premises {side} merged into premises")
    for s in d["sentences"]:
        for k in [k for k in s if k not in _V02_SENTENCE]:
            dropped.append(f"sentence {s['id']}: {k}={s.pop(k)!r}")
        if s["type"] == "absence":
            s["type"] = "fact"
            dropped.append(f"sentence {s['id']}: type absence -> fact")
        for link in s.get("support", []):
            if link.pop("whole_source", None):
                link["locator"] = {"scheme": "pinpoint", "text": "whole document"}
                dropped.append(f"sentence {s['id']}: whole_source link -> pinpoint locator 'whole document'")
            for k in [k for k in link if k not in _V02_LINK]:
                dropped.append(f"sentence {s['id']}: link {k}={link.pop(k)!r}")
            v = link.get("verification")
            if v:
                for k in [k for k in v if k not in ("status", "by", "at", "note")]:
                    v.pop(k)
                if v.get("status") not in _V02_STATUS:
                    dropped.append(f"sentence {s['id']}: status {v['status']!r} -> 'verified'")
                    v["status"] = "verified"
    return d, dropped


def calls_summary() -> dict:
    """Counts of CLI children started in this process, by role and model."""
    out: dict = {"total": len(CALLS), "errors": sum(1 for c in CALLS if "error" in c), "by": {}}
    for c in CALLS:
        k = f"{c['role'].split(':')[0]} {c.get('reported', c['model'])}"
        out["by"][k] = out["by"].get(k, 0) + 1
    out["secs"] = round(sum(c["secs"] for c in CALLS), 1)
    out["lookups"] = len(LOOKUPS)
    out["lookups_not_found"] = sum(1 for x in LOOKUPS if not x["found"])
    return out
