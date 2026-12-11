"""Read the composite pipeline's own draft for 19/082,775 into code, one rejection's argument at a time.

    python examples/real_19082775_exegize.py [--live]

The draft (response.md, READ-ONLY) is cut at its "### Rejection ..." headings; each section goes to the
live reader (claude_reader, Opus) once. Reader answers are cached in out/exegesis.reader.json, so a rerun
costs nothing. No judge is installed: what compiles here is the structural (code) check only.
Writes out/exegesis.txt (per section: compile result, every warning/error, the code) and
out/exegesis.compare.txt (rejections, schemes, elements and pincites against the hand program).
"""
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

from lexpile.patentprosecution.officeaction import Matter, use_judge  # noqa: E402
from lexpile.patentprosecution.officeaction import adapters as ad  # noqa: E402
from lexpile.patentprosecution.officeaction.exegize import exegize  # noqa: E402

DRAFT = Path(os.environ.get("LEXPILE_PIPELINE_RUNS", "pipeline-runs")) / "19082775-20261130-132417" / "03-b" / "matter" / "OUT" / "response.md"
OUT = HERE / "real_19082775" / "out"


def sections(text: str) -> list[tuple[str, str]]:
    parts = re.split(r"(?m)^(### Rejection[^\n]*)\n", text)
    out = []
    for i in range(1, len(parts), 2):
        body = parts[i + 1]
        body = re.split(r"(?m)^## ", body)[0]  # stop at "## Conclusion"
        out.append((parts[i].lstrip("# ").strip(), parts[i] + "\n" + body))
    return out


def summary(resp):
    rows = []
    for rej, a in resp.attacks:
        el = getattr(a, "element", None)
        pins = sorted({f.cite.where for f in a.all_facts() if getattr(f, "cite", None) is not None})
        rows.append((rej.id, getattr(a, "scheme", ""), el.id if el else getattr(a, "target", ""), tuple(pins)))
    return rows


def main(live: bool):
    use_judge(None, strict=False)
    m = Matter.from_json(HERE / "real_19082775" / "matter.json")
    cache_p = OUT / "exegesis.reader.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    live_reader = ad.claude_reader() if live else None
    calls = 0

    def reader_for(title):
        def reader(prompt):
            nonlocal calls
            if title in cache:
                return cache[title]
            if live_reader is None:
                raise SystemExit(f"no cached reading for {title!r}; run with --live")
            items = live_reader(prompt)
            calls += 1
            cache[title] = items
            cache_p.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
            return items
        return reader

    text = DRAFT.read_text(encoding="utf-8")
    lines, ex_rows = [], []
    for title, body in sections(text):
        ex = exegize(body, m, reader_for(title), name=title[:40], reader_name=ad.DEFAULT_MODELS["reader"])
        rep = ex.check("draft")
        kinds = Counter(i["kind"] for i in ex.items)
        lines += [f"=== {title}", f"reader items: {dict(kinds)}",
                  f"exegesis issues: {len(ex.issues)}  ({dict(Counter(i.code for i in ex.issues))})"]
        lines += [f"  {i.severity} {i.code}: {i.message}" for i in ex.issues]
        lines.append(f"code check [draft]: {'compiles' if rep.ok else 'DOES NOT COMPILE'} "
                     f"({len(rep.errors) if hasattr(rep, 'errors') else sum(i.severity == 'error' for i in rep.issues)} errors)")
        lines += [f"  {i.severity} {i.code}: {i.message}" for i in rep.issues if i.severity != "info"]
        lines += ["--- code", ex.code, ""]
        ex_rows += summary(ex.response)
    (OUT / "exegesis.txt").write_text("\n".join(lines), encoding="utf-8")

    import real_19082775_response as hand
    hand_rows = summary(hand.r)
    cmp = ["EXEGESIS (pipeline draft read into code)  vs  HAND PROGRAM", "",
           f"rejections: exegesis {sorted({r[0] for r in ex_rows})}  hand {sorted({r[0] for r in hand_rows})}",
           f"schemes: exegesis {dict(Counter(r[1] for r in ex_rows))}", f"         hand     {dict(Counter(r[1] for r in hand_rows))}",
           "", "elements argued (rejection, element):"]
    ex_el = {(r[0], r[2]) for r in ex_rows}
    hd_el = {(r[0], r[2]) for r in hand_rows}
    cmp += [f"  both: {sorted(ex_el & hd_el)}", f"  exegesis only: {sorted(ex_el - hd_el)}",
            f"  hand only: {sorted(hd_el - ex_el)}", "", "pincites:"]
    ex_p = {p for r in ex_rows for p in r[3]}
    hd_p = {p for r in hand_rows for p in r[3]}
    cmp += [f"  both: {sorted(ex_p & hd_p)}", f"  exegesis only: {sorted(ex_p - hd_p)}", f"  hand only: {sorted(hd_p - ex_p)}"]
    (OUT / "exegesis.compare.txt").write_text("\n".join(cmp), encoding="utf-8")
    print("\n".join(l for l in lines if not l.startswith("  ") and l and not l.startswith("---")) [:4000])
    print("\n".join(cmp))
    print(f"reader calls this run: {calls}")


REJ_OF = {"102(a)(1) over Strempke (US": "R1", "Strempke in view of Friedebach": "R2", "claim 19 under": "R3"}
GROUND_KINDS = {"anchor", "supports", "absent", "absence-hit", "guard"}  # integrity only: persuasion kinds skipped


def main_ground(live: bool, cap: int, only: tuple = ()):
    """Lane EXEG: each section read against its own rejection (the reader is offered only the schemes valid for it),
    every unquoted statement grounded (kind anchor, Sonnet), facts judged by supports/absent (single Sonnet read, the
    measured configuration). Questions are collected with a recording judge and asked in parallel (4 at a time), in
    rounds, with a hard cap on model calls. Writes out/exegesis.ground.txt and out/exegesis.ground.json."""
    from lexpile.patentprosecution.officeaction import Verdict, use_record
    from lexpile.patentprosecution.officeaction import judge as J
    sys.path.insert(0, str(HERE))
    import real_run as rr
    m = Matter.from_json(HERE / "real_19082775" / "matter.json")
    secs = []
    for title, body in sections(DRAFT.read_text(encoding="utf-8")):
        rid = next(v for k, v in REJ_OF.items() if k in title)
        if not only or rid in only:
            secs.append((rid, title, body))
    cache_p = OUT / "exegesis.reader.v2.json"  # the section prompt differs from the old one: its own cache
    rcache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    live_reader = ad.claude_reader() if live else None
    calls0 = len(ad.CALLS)

    def used():
        return len(ad.CALLS) - calls0

    def reader_for(rid):
        def reader(prompt):
            if rid in rcache:
                return rcache[rid]
            if live_reader is None:
                raise SystemExit(f"no cached reading for {rid}; run with --live")
            if used() + 1 > cap:
                raise SystemExit(f"call cap {cap} reached before reading {rid}")
            rcache[rid] = live_reader(prompt)
            cache_p.write_text(json.dumps(rcache, indent=1, ensure_ascii=False), encoding="utf-8")
            return rcache[rid]
        return reader

    def run():
        exs = []
        for rid, title, body in secs:  # one section at a time, so the reader cache is keyed by rejection
            exs.append(exegize("", m, reader_for(rid), sections=[(rid, body)], name=rid,
                               reader_name=ad.DEFAULT_MODELS["reader"]))
            exs[-1].estimate()  # check() asks absence-hit and guard: the recording pass must meet them too (on 8
            # December 2026 it did not, so they were asked one by one in the final pass, look-ups included)
        return exs

    judge = ad.claude_judge(rr.SONNET)
    name = f"{rr.SONNET} {ad.JUDGE_PROMPT}"
    vcache = OUT / "exegesis.ground.verdicts.json"
    rec_ = m.record
    for n in range(1, 8):
        seen = []

        def recorder(q, lookup=None):
            seen.append(q)
            return Verdict(q.kind != "anchor", "recorded, not judged", by="recorder", value="none")
        for a in ("model", "prompt_version", "effort", "system_sha256"):
            setattr(recorder, a, getattr(judge, a, None))
        use_judge(recorder, name=name, strict=False, only=GROUND_KINDS)
        use_record(rec_, bound=2)
        if vcache.exists():
            J.config.cache = json.loads(vcache.read_text(encoding="utf-8"))
        run()
        todo = list({q.key(): q for q in seen}.values())
        print(f"  round {n}: {len(todo)} new question(s) {dict(Counter(q.kind for q in todo))}; calls so far {used()}")
        if not todo:
            break
        if not live:
            break
        if used() + len(todo) > cap:
            raise SystemExit(f"call cap: {used()} used, {len(todo)} more would pass {cap}")
        use_judge(judge, cache=vcache, name=name, only=GROUND_KINDS)
        use_record(rec_, bound=2)
        ad.prefetch(todo, judge, workers=4, lookup_for=rr.lookup_for)
    use_judge(judge if live else None, cache=vcache if live else None, name=name, strict=False, only=GROUND_KINDS)
    use_record(rec_, bound=2)
    exs = run()
    lines, rows = [], []
    for (rid, title, _), ex in zip(secs, exs):
        rep = ex.check("draft")
        lines += [f"=== {rid}: {title}", str(rep).splitlines()[0],
                  f"scheme errors: {sum(i.code == 'scheme-does-not-fit-ground' for i in rep.issues)}; "
                  f"exegesis issues {dict(Counter(i.code for i in ex.issues))}", "", ex.report(), "--- code", ex.code, ""]
        rows.append({"rejection": rid, "estimate": ex.estimate(), "grades": ex.grades, "unplaced": ex.unplaced,
                     "scheme_errors": sum(i.code == "scheme-does-not-fit-ground" for i in rep.issues),
                     "errors": [[i.code, i.message] for i in rep.errors]})
    (OUT / "exegesis.ground.txt").write_text("\n".join(lines), encoding="utf-8")
    (OUT / "exegesis.ground.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    for r in rows:
        e = r["estimate"]
        print(r["rejection"], "found", e["statements_found"], dict(Counter(g["grade"] for g in r["grades"])),
              "flags", sum(bool(g["flags"]) for g in r["grades"]), "scheme errors", r["scheme_errors"],
              "unplaced", len(r["unplaced"]), "integrity", e["as_drafted"], "->", e["with_offered_quotations"],
              "errors", e["integrity_errors_as_drafted"], "->", e["integrity_errors_with_offered_quotations"])
    print(f"model calls this run: {used()} ({ad.calls_summary()['by']})")


if __name__ == "__main__":
    if "--ground" in sys.argv:
        cap = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--cap=")), 266)
        only = tuple(a.split("=")[1] for a in sys.argv if a.startswith("--only="))
        main_ground("--live" in sys.argv, cap, only)
    else:
        main("--live" in sys.argv)
