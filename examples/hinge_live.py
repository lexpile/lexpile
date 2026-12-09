"""The hinge example with real models: judge, writer, reader and the round trip.

    python examples/hinge_live.py            (from the repository root, with src on PYTHONPATH)

Calls Claude through the Claude Code CLI on the subscription (see patents/adapters.py). About
30-40 model calls on a first run; verdicts are cached in hinge/live/, so a re-run asks the judge
again only for questions it has not seen. Writer and reader calls are never cached.

Writes to examples/hinge/live/:
  argue.check.txt          check at draft and file level, with the judge's verdicts
  argue.lexpile.json       the compiled document, with the judgment log
  argue.certificate.json   the file-level certificate
  argue.template.txt       template prose
  argue.written.txt        prose from the model writer, and writer.log.json (each paragraph in and out)
  draft.reading.json       the model reader's items for hinge/draft.txt, its code, issues, and the
                           differences from the hand-written reading
  roundtrip.json           prose -> reader -> code, compared with the original response
  lexpile.validate.json    the operator's Lexpile v0.3 validator on the compiled document (if present)
  calls.json               every CLI call made
"""
from __future__ import annotations

import importlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from lexpile.patentprosecution.officeaction import Matter, exegize, lenient, prose, use_judge  # noqa: E402
from lexpile.patentprosecution.officeaction import adapters as ad  # noqa: E402
from lexpile.patentprosecution.officeaction import judge as _judge  # noqa: E402

OUT = HERE / "hinge" / "live"
LEXPILE_SRC = Path(__file__).resolve().parents[1] / "src"
JUDGES = ("claude-sonnet-5-5", "claude-opus-5-5")  # a panel of two; both must pass


def dump(name, obj):
    (OUT / name).write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=2, ensure_ascii=False),
                            encoding="utf-8")
    print(f"  wrote live/{name}")


def step(title):
    print(f"\n== {title}  [{time.strftime('%H:%M:%S')}, {len(ad.CALLS)} calls so far]")


def main(skip=()):
    OUT.mkdir(parents=True, exist_ok=True)
    panel = ad.panel_judge([ad.claude_judge(m) for m in JUDGES], rule="all")
    cache = OUT / f"verdicts.{ad.JUDGE_PROMPT.replace('/', '-')}.json"

    # 1. which questions will the response ask? Build it once with a recorder, then ask them in parallel.
    step("judge: collecting the questions hinge_response asks")
    rec = ad.Recorder()
    use_judge(rec)
    import hinge_response
    importlib.reload(hinge_response)
    hinge_response.r.check("file")
    print(f"  {len(rec.questions)} questions: " + ", ".join(sorted({q.kind for q in rec.questions})))

    use_judge(panel, cache=cache, name=f"panel(all): {' + '.join(JUDGES)} {ad.JUDGE_PROMPT}")
    got = ad.prefetch(rec.questions, panel, workers=2)  # 2 questions x 2 jurors = 4 children at once
    failed = {k: repr(v) for k, v in got.items() if isinstance(v, Exception)}
    if failed:
        print(f"  {len(failed)} question(s) could not be judged: {failed}")

    # 2. build and check for real; verdicts come from the cache. Lenient, so a refusal is shown, not raised.
    step("judge: building and checking the response")
    with lenient():
        h = importlib.reload(hinge_response)
    r = h.r
    draft_report, file_report = r.check("draft"), r.check("file")
    facts = [h.no_hinge, h.lifts_off, h.retained]
    lines = [str(draft_report), "", str(file_report), "", "FACTS"]
    lines += [f"  {f.status:9} {getattr(f, 'text', '')}\n            {f.reason}" for f in facts]
    lines += ["", "JUDGMENTS"]
    for j in {j["key"]: j for j in _judge.config.log}.values():
        lines.append(f"  {'PASS' if j['ok'] else 'FAIL'} [{j['kind']}] {j['statement']}\n       {j['reason']}")
    dump("argue.check.txt", "\n".join(lines) + "\n")
    print(draft_report)
    forced = not draft_report.ok
    if forced:  # still write everything out, marked, so the writer and reader stages can be seen working
        print("  the response does not compile; the document, prose, writer and round trip below are FORCED "
              "(compiled_with_errors: true)")
    doc = r.compile(force=forced)
    dump("argue.lexpile.json", doc)
    dump("argue.certificate.json", r.certificate("file", program=str(Path(h.__file__))))
    if doc is not None:
        dump("argue.template.txt", prose(r, force=forced))

    # 3. the writer
    if "writer" not in skip and doc is not None:
        step("writer: prose(r, writer=claude_writer())")
        w = ad.claude_writer()
        text = prose(r, w, force=forced)
        dump("argue.written.txt", text)
        from lexpile.patentprosecution.officeaction.prose import _protected
        refused = [x for x in w.log if not all(p in x["out"] for p in _protected(x["in"]))]
        dump("writer.log.json", {"paragraphs": len(w.log), "refused_by_guard": len(refused), "log": w.log})
        print(f"  {len(w.log)} paragraphs, {len(refused)} refused by the citation/quotation guard")

    # 4. the reader, on the draft with two planted faults
    if "reader" not in skip:
        step("reader: exegize(hinge/draft.txt, claude_reader())")
        m = Matter.from_json(HERE / "hinge" / "matter.json")
        draft = (HERE / "hinge" / "draft.txt").read_text(encoding="utf-8")
        hand = json.loads((HERE / "hinge" / "draft.items.json").read_text(encoding="utf-8"))
        reader = ad.claude_reader()
        ex = exegize(draft, m, reader, reader_name=reader.name)
        ex_hand = exegize(draft, m, lambda p: json.loads(json.dumps(hand)), reader_name="hand")
        diffs, wording = ad.compare_responses(ex_hand.response, ex.response)
        rep = ex.check()
        out = {"reader": reader.name, "attempts": reader.last["attempts"], "items": ex.items, "code": ex.code,
               "check": str(rep), "issues": [f"{i.severity} {i.code}: {i.message}" for i in rep.issues],
               "hold_to_draft_issues": [f"{i.code}: {i.message}" for i in ex.issues
                                        if i.code in ("source-not-in-draft", "draft-sentence-unread",
                                                      "quote-not-carried", "bad-item")],
               "planted_fault_1_quote_not_found_error": any(i.code == "quote-not-found" and i.severity == "error"
                                                            for i in rep.issues),
               "planted_fault_2_torsion_spring": [f"{i.severity} {i.code}" for i in rep.issues
                                                  if "torsion" in i.message],
               "differences_from_hand_reading": diffs, "wording_differences": wording,
               "hand_code": ex_hand.code, "raw": reader.last["raw"]}
        dump("draft.reading.json", out)
        print(rep)

    # 5. the round trip
    if "roundtrip" not in skip and doc is not None:
        step("round trip: prose(writer) -> exegize(reader) -> compare")
        rt = ad.round_trip(r, ad.claude_writer(), ad.claude_reader(), force=forced)
        dump("roundtrip.json", {"forced": forced, **rt.as_dict()})
        print(f"  same: {rt.same}; {len(rt.differences)} differences, {len(rt.wording)} wording notes, "
              f"{rt.refused} paragraphs refused")
        for d in rt.differences:
            print(f"    {d}")

    # 6. the Lexpile validator, v0.3 (LEXPILE_ROOT overrides the path), on the document as compiled
    if doc is not None and (LEXPILE_SRC / "lexpile" / "validate.py").exists():
        step("Lexpile v0.3 validator")
        sys.path.insert(0, str(LEXPILE_SRC))
        from lexpile.validate import validate
        res = {lvl: validate(doc, lvl).to_dict() for lvl in ("draft", "review", "file")}
        for lvl, d in res.items():
            print(f"  {lvl}: {d['counts']}")
        dump("lexpile.validate.json", res)

    dump("calls.json", {"summary": ad.calls_summary(), "calls": ad.CALLS})
    print(f"\n{ad.calls_summary()}")


if __name__ == "__main__":
    main(skip=set(sys.argv[1:]))
