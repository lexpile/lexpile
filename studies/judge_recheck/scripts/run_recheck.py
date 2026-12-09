"""Re-read the frozen items of judge_expand (760) and judge_expand2 (400) with the label-first recheck switch ON
(adapters.claude_judge(recheck=True), adapt-judge/0.5+recheck.1, snapshot of commit 59e5288), Sonnet 5.5, one read.
Opus 5.5 is called only by the library's own escalation path (a label/ok mismatch). Every raw answer is kept.
Copied from judge_expand2/scripts/run_judge.py; changes (mechanical): items read from the two frozen ITEMS.json files
(sha256 verified), split into three parts so that three processes run at once (first.supports, first.absent,
second.supports: 3 x 4 = at most 12 children); the judge is claude_judge(..., recheck=True); the raw record also keeps
the model each child was started with (Sonnet or Opus) and the role.

    PYTHONPATH=snap/src python -B scripts/run_recheck.py --part first.supports
    parts: first.supports, first.absent, second.supports

A call that raises is never cached; failed questions get one more pass at the end. Stops (exit 3) if more than 5% of
calls so far have failed, checked after every chunk of 12 questions once at least 24 calls are made.
"""
import argparse
import hashlib
import json
import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from patents import judge as J, adapters as A  # noqa: E402

SETS = {"first": (ROOT.parent / "judge_expand" / "ITEMS.json",
                  "0f350ba003b3be79caa9b630fa6970aacfdef901ea3624470370dd44448fa4a1"),
        "second": (ROOT.parent / "judge_expand2" / "ITEMS.json",
                   "f1d021fc2192f8f100cb8feec44ccd6398647269406dec99a18a7827fc0acbcf")}
PARTS = ("first.supports", "first.absent", "second.supports")
MODEL = "claude-sonnet-5-5"  # Sonnet alone; Opus only through the adapter's escalation

ap = argparse.ArgumentParser()
ap.add_argument("--part", required=True, choices=PARTS)
ap.add_argument("--workers", type=int, default=4)
args = ap.parse_args()
set_name, kind = args.part.split(".")
path, want = SETS[set_name]
items_sha = hashlib.sha256(path.read_bytes()).hexdigest()
assert items_sha == want, (path, items_sha)
items = [x for x in json.loads(path.read_text(encoding="utf-8"))["items"] if x["kind"] == kind]
tag = f"recheck.{args.part}"
for d in ("verdicts", "raw", "calls"):
    (ROOT / d).mkdir(exist_ok=True)
raw_path, calls_path = ROOT / "raw" / f"{tag}.jsonl", ROOT / "calls" / f"{tag}.jsonl"

qs = {x["id"]: J.Question(x["question"]["kind"], x["question"]["statement"], x["question"]["shown"],
                          label=x["question"]["label"]) for x in items}
by_prompt = {hashlib.sha256(A.judge_prompt(q, label_first=True).encode()).hexdigest(): i for i, q in qs.items()}
lock = threading.Lock()
RETRY_MARK = "\n\nYOUR PREVIOUS ANSWER COULD NOT BE USED:"


def recording_runner(argv, stdin, timeout):
    t0 = time.time()
    res = A.cli_runner(argv, stdin, timeout)
    base = stdin.split(RETRY_MARK)[0]
    env = None
    try:
        env = json.loads(res.stdout)
    except ValueError:
        pass
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "secs": round(time.time() - t0, 1),
           "item": by_prompt.get(hashlib.sha256(base.encode()).hexdigest()), "retry_prompt": RETRY_MARK in stdin,
           "model": argv[argv.index("--model") + 1],
           "argv_flags": [a for a in argv[1:] if a != argv[argv.index("--system-prompt") + 1]],
           "system_sha256": hashlib.sha256(argv[argv.index("--system-prompt") + 1].encode()).hexdigest(),
           "stdin_sha256": hashlib.sha256(stdin.encode()).hexdigest(),
           "retry_why": stdin.split(RETRY_MARK, 1)[1].split("\n")[0].strip() if RETRY_MARK in stdin else "",
           "rc": res.returncode, "timed_out": res.timed_out,
           "apiKeySource": (env or {}).get("apiKeySource") if isinstance(env, dict) else None,
           "stdout": res.stdout, "stderr": res.stderr[-2000:]}
    with lock, raw_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return res


# subscription evidence: what the child environment would carry (names only, never values)
child = A.child_env()
leaks = sorted(k for k in child if any(s in k.upper() for s in ("API_KEY", "AUTH_TOKEN", "BEDROCK", "VERTEX", "FOUNDRY",
                                                                  "BASE_URL")))
parent_named = sorted(k for k in os.environ if "ANTHROPIC" in k.upper() or k.upper().endswith("_API_KEY"))
judge = A.claude_judge(MODEL, runner=recording_runner, recheck=True)
assert judge.prompt_version == A.RECHECK_PROMPT and judge.escalate_to == "claude-opus-5-5"
cache = ROOT / "verdicts" / f"{tag}.json"
J.use_judge(judge, cache=cache, strict=False)
keys = {i: q.key() for i, q in qs.items()}
errors = {}
todo = [i for i in qs if keys[i] not in J.config.cache]
print(f"{tag}: {len(qs)} items ({items_sha[:12]}), {len(todo)} to ask; judge {J.judge_identity(judge)}; "
      f"child env key-like names: {leaks}", flush=True)


def calls_so_far():
    return len(A.CALLS), sum(1 for c in A.CALLS if "error" in c)


stopped = False
for pass_no in (1, 2):
    todo = [i for i in qs if keys[i] not in J.config.cache]
    for s in range(0, len(todo), 12):
        chunk = todo[s:s + 12]
        out = A.prefetch([qs[i] for i in chunk], judge, workers=args.workers)
        for i in chunk:
            v = out.get(keys[i])
            if isinstance(v, Exception):
                errors.setdefault(i, []).append(f"pass {pass_no}: {type(v).__name__}: {str(v)[:300]}")
        n, bad = calls_so_far()
        print(f"  pass {pass_no} {s + len(chunk)}/{len(todo)} calls {n} failed {bad}", flush=True)
        if n >= 24 and bad > 0.05 * n:
            stopped = True
            break
    if stopped:
        break

with calls_path.open("w", encoding="utf-8") as f:
    for c in A.CALLS:
        f.write(json.dumps(c) + "\n")
n, bad = calls_so_far()
C = J.config.cache
summary = {"tag": tag, "items_file": str(path), "items_sha256": items_sha, "items": len(qs),
           "answered": sum(keys[i] in C for i in qs), "calls": n, "failed_calls": bad,
           "retried_verdicts": sum("(retried)" in C[keys[i]]["by"] for i in qs if keys[i] in C),
           "escalated": sum(bool((C[keys[i]].get("recheck") or {}).get("escalated")) for i in qs if keys[i] in C),
           "not_judged": sum(bool(C[keys[i]].get("not_judged")) for i in qs if keys[i] in C),
           "unanswered": {i: errors.get(i) for i in qs if keys[i] not in C}, "errors": errors,
           "stopped_at_5pct": stopped, "child_env_key_like_names": leaks, "parent_env_anthropic_names": parent_named,
           "keys": keys, "judge_identity": J.judge_identity(judge)}
(ROOT / "calls" / f"{tag}.summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in summary.items() if k not in ("keys", "errors")}, indent=1))
sys.exit(3 if stopped else 0)
