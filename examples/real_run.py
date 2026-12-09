"""Run a real case's response program and write what it produced.

    python examples/real_run.py <case> [--live] [--panel | --single] [--no-writer] [--survey]

    <case>   19082775, 19658292 or 18411942 (the response program is examples/real_<case>_response.py)
    --live   put every question to real models through the Claude Code CLI on the subscription
             (patents/adapters.py). Without it no model is called: the structural checks and the
             quotation checks run, and the report lists each question that was not judged.
    --panel  the judge is a panel of Sonnet and Opus, both must pass (default for 19082775)
    --single the judge is Sonnet alone (default for the other cases)
    --no-writer   template prose only (with --live the writer model rewrites each paragraph)
    --survey      also run m.survey() (Sonnet) and write survey.json

Writes to examples/real_<case>/out/ (a dry run writes *.dry.* files and calls nothing):
    report.txt              check at draft and at file level, the confidence lines, the facts, the judgments
    certificate.json        the file-level certificate
    lexpile.json            the compiled Lexpile v0.3 document (compiled with force=True, and said so on the console, if it does not compile)
    lexpile.validate.json   the operator's Lexpile v0.3 validator on it (draft, review, file)
    prose.txt               template prose; prose.written.txt from the writer model (--live)
    verdicts.<prompt>.json  the verdict cache: a rerun asks only questions it has not seen
    calls.json              every model call made (--live)

Questions are collected first with a recording judge that answers from the cache and passes
whatever it has not seen, then asked in parallel (at most 4 model processes at once), in rounds
until a build asks nothing new. Then the response is built and checked for real from the cache.
Running a response means running a program: run only programs you trust.
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from lexpile.patentprosecution.officeaction import Verdict, lenient, prose, use_judge  # noqa: E402
from lexpile.patentprosecution.officeaction import adapters as ad  # noqa: E402
from lexpile.patentprosecution.officeaction import judge as _judge  # noqa: E402

LEXPILE_SRC = Path(__file__).resolve().parents[1] / "src"
SONNET, OPUS = "claude-sonnet-5-5", "claude-opus-5-5"
PANEL_DEFAULT = {"19082775"}


def judge_setup(case: str, panel: bool, figures: bool = True):
    """The text judge, wrapped (lane FIGURE) so that a question carrying drawing sheets goes to the figure judge:
    a panel of two reads (Sonnet and Opus) shown the sheets as images. --no-figures leaves the text judge alone."""
    if panel:
        # lane EXEG: supports and absent go to ONE Sonnet read, the configuration the empirics seat measured; the
        # other kinds stay with the panel (their cached verdicts keep their keys)
        j = ad.with_measured(ad.panel_judge([ad.claude_judge(SONNET), ad.claude_judge(OPUS)], rule="all"))
        j, name, w = j, f"panel(all): {SONNET} + {OPUS} {ad.JUDGE_PROMPT}", 2
    else:
        j, name, w = ad.claude_judge(SONNET), f"{SONNET} {ad.JUDGE_PROMPT}", 4
    return (ad.with_figures(j, ad.claude_figure_judge()) if figures else j), name, w


def build(modname: str):
    """Import (or re-import) the response program; failures are recorded on the facts, not raised."""
    with lenient():
        if modname in sys.modules:
            return importlib.reload(sys.modules[modname])
        return importlib.import_module(modname)


def collect(modname: str, name: str, cache_path: Path, extra=None, like=None) -> list:
    """One recording pass: answer from the cache, record (and pass) every question not in it. ``like``: the live
    judge, whose image ability and figure identity the recorder copies, so it meets the same questions and keys."""
    seen: list = []

    def recorder(q, lookup=None):  # takes a look-up, so questions carry the record index as the live ones will
        seen.append(q)
        return Verdict(True, "recorded, not judged", by="recorder",
                       value="shown" if q.kind == "figure" else "")
    if getattr(like, "sees_images", False):
        recorder.sees_images = True
        recorder.figure_identity = getattr(like, "figure_identity", "")
    # lane EXEG: the recorder carries the live judge's identity and routes, so it meets the same questions (a kind
    # asked as measured gets no look-up index) under the same keys
    for a in ("model", "prompt_version", "judges", "models", "rule", "routes", "effort", "system_sha256"):
        if hasattr(like, a):
            setattr(recorder, a, getattr(like, a))

    use_judge(recorder, name=name, strict=False)
    if cache_path.exists():
        _judge.config.cache = json.loads(cache_path.read_text(encoding="utf-8"))
    mod = build(modname)
    for resp in [mod.r] + list(getattr(mod, "ALSO", {}).values()):
        resp.check("draft")
        resp.check("file")
    if extra:
        extra(mod)
    uniq = {}
    for q in seen:
        uniq.setdefault(q.key(), q)
    return list(uniq.values())


def lookup_for(q):
    """The record look-up for one question (lane APPLY, pass 2): only the documents in its index, at most the
    record's bound; served text is logged on the verdict."""
    rec = _judge.config.record
    if rec is None or not q.lookups:
        return None
    ids = {x[0] for x in q.lookups}

    def lookup(doc, where=""):
        return rec.lookup(doc, where) if doc in ids else None
    lookup.bound = _judge.config.bound
    lookup.index = q.lookups
    return lookup


def ask_all(modname, judge, name, cache_path, workers, extra=None, rounds=5):
    for n in range(1, rounds + 1):
        todo = collect(modname, name, cache_path, extra, like=judge)
        if any(q.images for q in todo):
            # figure judgments first (lane FIGURE): an argument's question quotes what they found, so it is asked
            # in a later round, with the real figure verdicts, not the recorder's placeholder
            todo = [q for q in todo if q.images]
        print(f"  round {n}: {len(todo)} new question(s)"
              + (": " + ", ".join(f"{k} {v}" for k, v in Counter(q.kind for q in todo).most_common()) if todo else ""))
        if not todo:
            return
        use_judge(judge, cache=cache_path, name=name)
        got = ad.prefetch(todo, judge, workers=workers, lookup_for=lookup_for)
        bad = {k: repr(v)[:200] for k, v in got.items() if isinstance(v, Exception)}
        if bad:
            print(f"  {len(bad)} question(s) failed: {list(bad.values())[:3]}")


def judgments_by_kind(log) -> dict:
    out: dict = {}
    for j in {j["key"]: j for j in log}.values():
        d = out.setdefault(j["kind"], {"accepted": 0, "refused": 0, "split": 0})
        d["accepted" if j["ok"] else "refused"] += 1
        d["split"] += "SPLIT" in (j.get("reason") or "")
    return out


def conf_lines(rep) -> list[str]:
    c = getattr(rep, "confidence", None) or {}
    out = []
    w = c.get("response") or {}
    if w:  # two figures, never multiplied together (lane CONF)
        out.append(f"  errors by figure: {json.dumps(c.get('errors') or {})}; exact code checks: "
                   f"{json.dumps(c.get('exact_checks') or {})}")
        for fig in ("integrity", "persuasion"):
            out.append(f"  whole response, {fig}: {json.dumps(w.get(fig) or {})}")
    for rid, e in (c.get("rejections") or {}).items():
        for fig in ("integrity", "persuasion"):
            out.append(f"  {rid} {fig}: {json.dumps(e.get(fig) or {})}")
    for x in (c.get("refusals") or [])[:30]:
        out.append(f"  refusal [{x.get('figure')}] {x['code']} [{x['kind']}] false-reject {x['false_reject']} "
                   f"({x['basis']}): {x['message'][:160]}")
    return out


def survey(case: str, out: Path, dump):
    """m.survey() with Sonnet: does each cited passage disclose the limitation as the examiner mapped it?"""
    from lexpile.patentprosecution.officeaction import Matter
    sj = ad.with_figures(ad.claude_judge(SONNET), ad.claude_figure_judge())  # figure mappings: shown the sheets
    sname, scache = f"{SONNET} {ad.JUDGE_PROMPT}", out / "survey.verdicts.json"
    m = Matter.from_json(HERE / f"real_{case}" / "matter.json")
    seen = []

    def rec(q):
        seen.append(q)
        return Verdict(True, "recorded", by="recorder", value="shown" if q.kind == "figure" else "")
    rec.sees_images, rec.figure_identity = True, sj.figure_identity
    use_judge(rec, name=sname, strict=False)
    if scache.exists():
        _judge.config.cache = json.loads(scache.read_text(encoding="utf-8"))
    m.survey()
    use_judge(sj, cache=scache, name=sname, strict=False)
    print(f"== survey: {len(seen)} question(s) to ask")
    ad.prefetch(seen, sj, workers=4)
    res = m.survey()
    rows = [{"rejection": s.rejection.id, "kind": s.kind, "holds": s.holds, "reason": s.reason,
             "element": s.mapping.element.id if s.mapping else None,
             "feature": getattr(s.mapping, "feature", None)} for s in res]
    dump("survey.json", {"counts": dict(Counter(str(x["holds"]) for x in rows)),
                         "disputed": [x for x in rows if x["holds"] is False], "all": rows})
    print(f"  survey: {Counter(str(s.holds) for s in res)}")
    return res


NL = chr(10)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    flags = {a for a in argv if a.startswith("--")}
    if not args:
        print(__doc__)
        return 2
    case = args[0]
    live = "--live" in flags
    panel = ("--panel" in flags) or (case in PANEL_DEFAULT and "--single" not in flags)
    modname = f"real_{case}_response"
    out = HERE / f"real_{case}" / "out"
    out.mkdir(parents=True, exist_ok=True)
    sfx = "" if live else ".dry"

    def dump(fname, obj):
        p = out / fname
        p.write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  wrote {p.relative_to(HERE.parent)}")

    t0, calls0 = time.time(), len(ad.CALLS)
    if "--survey-only" in flags:
        survey(case, out, dump)
        dump("survey.calls.json", {"this_run": len(ad.CALLS) - calls0, "calls": ad.CALLS})
        return 0
    if live:
        from lexpile.patentprosecution.officeaction import Matter, use_record
        # the judge may look things up in the file history where its kind allows (judge.LOOKUPS)
        use_record(Matter.from_json(HERE / f"real_{case}" / "matter.json").record, bound=int(os.environ.get(
            "PATENTS_LOOKUP_BOUND", "2")))
        judge, name, workers = judge_setup(case, panel, figures="--no-figures" not in flags)
        cache = out / f"verdicts.{ad.JUDGE_PROMPT.replace('/', '-')}.json"
        print(f"== {case}: collecting and asking questions ({name})")
        ask_all(modname, judge, name, cache, workers)
        use_judge(judge, cache=cache, name=name, strict=False)
    else:
        print(f"== {case}: dry run, no judge installed, no model called")
        use_judge(None, strict=False)
    mod = build(modname)
    r = mod.r
    draft, file_ = r.check("draft"), r.check("file")
    rule_free = [i for i in file_.errors if i.code != "rule-unchecked"]
    lines = [str(draft), "", "CONFIDENCE (draft)"] + conf_lines(draft) + ["", str(file_), "",
             f"FILE LEVEL WITH rule-unchecked SET ASIDE: {len(rule_free)} error(s) remain"
             + "".join(f"\n  {i.severity} [{i.figure}] {i.code}: {i.message[:200]}" for i in rule_free),
             "", "CONFIDENCE (file)"] + conf_lines(file_)
    lines += ["", "FACTS"]
    for k, v in vars(mod).items():
        if type(v).__name__ in ("Teaches", "Absent", "Depicts"):
            lines.append(f"  {k}: {v.status:9} {getattr(v, 'text', '')}\n      {v.reason[:400]}")
    log = list({j['key']: j for j in _judge.config.log}.values())
    lines += ["", "JUDGMENTS BY KIND " + json.dumps(judgments_by_kind(log))]
    for j in log:
        lines.append(f"  {'PASS' if j['ok'] else 'FAIL'} [{j['kind']}] {j['label']}: {j['statement'][:160]}\n"
                     f"       {j['reason'][:600]}")
    if not live:
        nj = Counter(i.kind for i in draft.issues if i.code == "not-judged")
        lines += ["", f"NOT JUDGED (no model in a dry run): {sum(nj.values())} question(s) in the checks: "
                  + ", ".join(f"{k} {v}" for k, v in nj.most_common())
                  + "; every fact's 'supports'/'absent' question was not asked either"]
    dump(f"report{sfx}.txt", "\n".join(lines) + "\n")
    print(str(draft).splitlines()[0])
    print(str(file_).splitlines()[0])
    print(f"  file level with rule-unchecked set aside: {len(rule_free)} error(s)")
    dump(f"certificate{sfx}.json", r.certificate("file", program=str(Path(mod.__file__))))
    forced = not draft.ok
    doc = r.compile(force=forced)
    dump(f"lexpile{sfx}.json", doc)
    if forced:  # said beside the document, not inside it (the Lexpile schema allows no extra keys)
        print("  NOTE: the response does not compile at draft; the Lexpile document was compiled with force=True")
    if (LEXPILE_SRC / "lexpile" / "validate.py").exists():
        sys.path.insert(0, str(LEXPILE_SRC))
        from lexpile.validate import validate
        res = {lvl: validate(doc, lvl).to_dict() for lvl in ("draft", "review", "file")}
        for lvl, d in res.items():
            print(f"  Lexpile validator {lvl}: {d['counts']}")
        dump(f"lexpile.validate{sfx}.json", res)
    dump(f"prose{sfx}.txt", prose(r, force=forced))
    if live and "--no-writer" not in flags:
        w = ad.claude_writer()
        dump("prose.written.txt", prose(r, w, force=forced))
        from lexpile.patentprosecution.officeaction.prose import _protected
        refused = [x for x in w.log if not all(p in x["out"] for p in _protected(x["in"]))]
        dump("writer.log.json", {"paragraphs": len(w.log), "refused_by_guard": len(refused), "log": w.log})
    for tag, other in getattr(mod, "ALSO", {}).items():  # another response to the same action (e.g. the reply filed)
        od, of = other.check("draft"), other.check("file")
        ofree = [i for i in of.errors if i.code != "rule-unchecked"]
        dump(f"{tag}.report{sfx}.txt", NL.join([str(od), "", "CONFIDENCE (draft)"] + conf_lines(od) + ["", str(of), "",
             f"FILE LEVEL WITH rule-unchecked SET ASIDE: {len(ofree)} error(s) remain"]) + NL)
        print(f"  [{tag}] " + str(od).splitlines()[0] + " | " + str(of).splitlines()[0])
        odoc = other.compile(force=not od.ok)
        dump(f"{tag}.lexpile{sfx}.json", odoc)
        if (LEXPILE_SRC / "lexpile" / "validate.py").exists():
            ores = {lvl: validate(odoc, lvl).to_dict() for lvl in ("draft", "review", "file")}
            print(f"  [{tag}] Lexpile validator: " + ", ".join(f"{k} {v['counts']}" for k, v in ores.items()))
            dump(f"{tag}.lexpile.validate{sfx}.json", ores)
    if live and "--survey" in flags:
        survey(case, out, dump)
    if live:
        dump("calls.json", {"this_run": len(ad.CALLS) - calls0, "summary": ad.calls_summary(), "calls": ad.CALLS})
    print(f"  {len(ad.CALLS) - calls0} model call(s), {time.time() - t0:.0f} s")
    return 0 if draft.ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
