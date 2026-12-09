"""Mechanical checks of one writer's module (scripts/src_<name>.py) for the second supports set, before merging.
Code checks mechanics only (pinpoints exist, old text occurs once, t7 names another prior-art reference, ids unique,
no statement repeats the pilot or the first set, fault-type triples and hard flags as assigned); whether an item is
fair or wrong is read, not checked here. Passages already used by the pilot or the first set are allowed but counted
(they become passage_reused items).

    PYTHONPATH=snap/src python -B scripts/check_src.py src_strempke
Module contents: SUPPORTS = [(id, matter, ref, where, hard, good, [(type, spec), (type, spec), (type, spec)])].
"""
import importlib
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from patents import Matter  # noqa: E402
from used import USED, STATEMENTS  # noqa: E402
from plan_layout import LAYOUT, triples_for  # noqa: E402

name = sys.argv[1]
mod = importlib.import_module(name)
SNAP = ROOT / "snap" / "examples"
matters = {m: Matter.from_json(SNAP / m / "matter.json") for m in ("real_19082775", "real_19658292")}
problems, reused = [], []


def need(cond, msg):
    if not cond:
        problems.append(msg)


expect = triples_for(name)
sup = list(mod.SUPPORTS)
need(len(sup) == len(expect), f"{len(sup)} sound items, expected {len(expect)}")
types, sources, stmts = Counter(), Counter(), set()
for n, (gid, mid, rid, where, hard, good, faults) in enumerate(sup):
    m = matters[mid]
    ref = m.references[rid]
    if n < len(expect):
        eid, ehard, etypes = expect[n]
        need(gid == eid, f"item {n}: id {gid}, expected {eid}")
        need(hard is ehard, f"{gid}: hard {hard}, expected {ehard}")
        need(tuple(t for t, _ in faults) == etypes, f"{gid}: types {[t for t, _ in faults]}, expected {list(etypes)}")
    need(ref.kind == "prior_art", f"{gid}: not prior art")
    need(bool(ref.passage(where)), f"{gid}: passage {where} missing")
    sources[(rid, where)] += 1
    if where in USED.get(rid, set()):
        reused.append(f"{gid} source {where}")
    need(not good.endswith("."), f"{gid}: trailing period")
    need(ref.short in good, f"{gid}: statement does not name {ref.short}")
    others = {r.short for r in m.references.values() if r.kind == "prior_art" and r.id != rid}
    need(good not in STATEMENTS, f"{gid}: repeats a pilot or first-set statement")
    need(good not in stmts, f"{gid}: duplicate statement")
    stmts.add(good)
    for ftype, spec in faults:
        types[ftype] += 1
        if ftype == "t6":
            alt = spec.get("where")
            need(alt and alt != where and ref.passage(alt), f"{gid} t6: shown passage {alt} missing or same")
            if alt in USED.get(rid, set()):
                reused.append(f"{gid} t6 shown {alt}")
            continue
        need(good.count(spec.get("old", "\x00")) == 1, f"{gid} {ftype}: old text not found exactly once: {spec.get('old')!r}")
        stmt = good.replace(spec["old"], spec["new"])
        need(stmt != good, f"{gid} {ftype}: no change")
        need(stmt not in STATEMENTS, f"{gid} {ftype}: repeats a pilot or first-set statement")
        need(stmt not in stmts, f"{gid} {ftype}: duplicate statement")
        stmts.add(stmt)
        if ftype == "t7":
            need(any(o in spec["new"] for o in others), f"{gid} t7: new text names no other prior-art reference")
            need(ref.short not in stmt, f"{gid} t7: statement still names {ref.short}")
for k, c in sources.items():
    need(c == 1, f"passage {k} is the source of {c} sound items")
print("sound items", len(sup), "hard", sum(1 for g in sup if g[4]), "fault types", dict(sorted(types.items())))
print("reused passages (used by the pilot or the first set):", len(reused), reused)
print("PROBLEMS" if problems else "clean", len(problems))
for p in problems:
    print(" -", p)
sys.exit(1 if problems else 0)
