"""Mechanical checks of one writer's module (scripts/src_<name>.py) for the guard set. Mechanics only: ids, hard
flags and point pairs as laid out (layout.py), premises resolve (every quotation found by the library's own cite),
each planted change occurs once and changes the sentence, owner flips change only the premises and turn a prior-art
premise into the applicant's own, "inference" sentences have premises and "argument" sentences none, no sentence is
stopped by the library's interview pattern (it would never reach the judge), statements unique, minimum counts of
owner flips and own-document controls. Whether a sentence commits a rubric point is read, not checked here.

    PYTHONPATH=snap/src python -B scripts/check_src.py src_saw
Module: BASES = [(id, hard, form, sentence, premises, source, [fault, fault])]; form "inference" | "argument";
source "real: <where>" for a sentence taken from the library's examples, else "written"; fault = (point, grade, spec,
note), spec {"old", "new"} or {"premises": [...]} (owner flip, point 4 only); grade "plain" | "subtle".
"""
import importlib
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from patents import Matter  # noqa: E402
from guardq import guard_question  # noqa: E402
from layout import LAYOUT, bases_for  # noqa: E402

name = sys.argv[1]
mod = importlib.import_module(name)
matter_id, prefix, n, min_flips, min_controls = LAYOUT[name]
m = Matter.from_json(ROOT / "snap" / "examples" / matter_id / "matter.json")
problems = []


def need(cond, msg):
    if not cond:
        problems.append(msg)


def q_or_problem(bid, sentence, prem, label):
    try:
        q = guard_question(m, sentence, prem, label)
    except Exception as e:  # noqa: BLE001
        problems.append(f"{label}: premise or build error: {type(e).__name__}: {str(e)[:200]}")
        return None
    need(q is not None, f"{label}: stopped by the library's code before the judge (interview pattern?)")
    return q


expect = bases_for(name)
need(len(mod.BASES) == len(expect), f"{len(mod.BASES)} bases, expected {len(expect)}")
stmts, flips, controls, grades, points, real = set(), 0, 0, Counter(), Counter(), 0
for k, base in enumerate(mod.BASES):
    bid, hard, form, sentence, prem, source, faults = base
    if k < len(expect):
        eid, ehard, epair = expect[k]
        need(bid == eid, f"base {k}: id {bid}, expected {eid}")
        need(hard is ehard, f"{bid}: hard {hard}, expected {ehard}")
        need(tuple(f[0] for f in faults) == epair, f"{bid}: points {[f[0] for f in faults]}, expected {list(epair)}")
    need(form in ("inference", "argument"), f"{bid}: form {form}")
    need(bool(prem) == (form == "inference"), f"{bid}: an inference needs premises, an argument none")
    need(source == "written" or source.startswith("real: "), f"{bid}: source {source!r}")
    real += source.startswith("real: ")
    need(sentence not in stmts, f"{bid}: duplicate sentence")
    stmts.add(sentence)
    q_or_problem(bid, sentence, prem, f"{bid} sound")
    if any(p[0] == "spec" for p in prem) and hard:
        controls += 1
    for point, grade, spec, note in faults:
        lab = f"{bid} P{point}"
        need(grade in ("plain", "subtle"), f"{lab}: grade {grade}")
        grades[grade] += 1
        points[point] += 1
        need(isinstance(note, str) and note, f"{lab}: note (what is planted) missing")
        if "premises" in spec:
            need(point == 4, f"{lab}: an owner flip must be point 4")
            need(form == "inference", f"{lab}: an owner flip needs an inference")
            newp = spec["premises"]
            need(any(p[0] == "ref" for p in prem), f"{lab}: owner flip: the sound item has no prior-art premise")
            need(any(p[0] in ("spec", "claim") for p in newp) and not any(p[0] == "ref" for p in newp),
                 f"{lab}: owner flip: the new premises must be the applicant's own and no prior art")
            flips += 1
            q_or_problem(bid, sentence, newp, lab)
        else:
            old, new = spec.get("old", "\x00"), spec.get("new")
            need(sentence.count(old) == 1, f"{lab}: old text not found exactly once: {old!r}")
            bad = sentence.replace(old, new or "")
            need(bad != sentence, f"{lab}: no change")
            need(bad not in stmts, f"{lab}: duplicate sentence")
            stmts.add(bad)
            q_or_problem(bid, bad, prem, lab)
need(flips >= min_flips, f"owner flips {flips}, at least {min_flips} wanted")
need(controls >= min_controls, f"hard sound items resting on the applicant's own specification {controls}, at least {min_controls} wanted")
print("bases", len(mod.BASES), "hard", sum(1 for b in mod.BASES if b[1]), "points", dict(sorted(points.items())),
      "grades", dict(grades), "owner flips", flips, "own-spec hard controls", controls, "real sentences", real)
print("PROBLEMS" if problems else "clean", len(problems))
for p in problems:
    print(" -", p)
sys.exit(1 if problems else 0)
