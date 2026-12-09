"""Mechanical checks of one writer's item module (scripts/src_<name>.py) before it is merged. Code checks mechanics
only (pinpoints exist, not used in the pilot, old text occurs once, t7 names another reference, absent terms /
verbatim phrases, ids unique, type counts); whether an item is fair or wrong is read, not checked here.

    PYTHONPATH=snap/src python -B scripts/check_src.py src_strempke
Module contents: EXTRA = {good_id: (type, spec)} (one added fault for an existing good of items_src.py),
SUPPORTS = [(id, matter, ref, where, hard, good, [(type, spec), ...])], ABSENT = [(id, matter, ref, type, what, ev)].
"""
import importlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from patents import Matter  # noqa: E402
from patents.model import normalize  # noqa: E402

mod = importlib.import_module(sys.argv[1])
import items_src as BASE  # noqa: E402

SNAP = ROOT / "snap" / "examples"
matters = {m: Matter.from_json(SNAP / m / "matter.json") for m in ("real_19082775", "real_19658292", "real_18411942")}
pilot = json.loads((ROOT.parent / "pilot_miss" / "ITEMS.json").read_text(encoding="utf-8"))["items"]
used = set()
for x in pilot:
    if x.get("where"):
        used.add((x["ref"], x["where"]))
    for k in (x.get("check") or {}).get("disclosing_passages", []) or []:
        used.add((x["ref"], k))
pilot_text = {x["question"]["statement"] for x in pilot}
pilot_ids = {x["id"] for x in pilot}
base_goods = {g[0]: g for g in BASE.SUPPORTS}
problems = []


def need(cond, msg):
    if not cond:
        problems.append(msg)


def fault_ok(gid, mid, rid, where, good, ftype, spec):
    m = matters[mid]
    ref = m.references[rid]
    need(ftype in ("t2", "t3", "t4", "t5", "t6", "t7"), f"{gid}: bad type {ftype}")
    if ftype == "t6":
        alt = spec.get("where")
        need(alt and alt != where and ref.passage(alt), f"{gid} t6: shown passage {alt} missing or same")
        need((rid, alt) not in used, f"{gid} t6: {alt} used in the pilot")
        return
    need(good.count(spec.get("old", "\x00")) == 1, f"{gid} {ftype}: old text not found exactly once: {spec.get('old')!r}")
    stmt = good.replace(spec["old"], spec["new"])
    need(stmt != good, f"{gid} {ftype}: no change")
    if ftype == "t7":
        others = {r.short for r in m.references.values() if r.kind == "prior_art" and r.id != rid}
        need(any(o in spec["new"] for o in others), f"{gid} t7: new text names no other prior-art reference")
        need(ref.short not in stmt, f"{gid} t7: statement still names {ref.short}")


types = Counter()
for gid, (ftype, spec) in getattr(mod, "EXTRA", {}).items():
    need(gid in base_goods, f"EXTRA {gid}: not an existing good")
    if gid in base_goods:
        _, mid, rid, where, hard, good, faults = base_goods[gid]
        need(ftype not in {t for t, _ in faults}, f"EXTRA {gid}: type {ftype} already planted on it")
        fault_ok(gid, mid, rid, where, good, ftype, spec)
        types[ftype] += 1
ids = set(base_goods)
for gid, mid, rid, where, hard, good, faults in getattr(mod, "SUPPORTS", []):
    need(gid not in ids, f"{gid}: duplicate id")
    ids.add(gid)
    ref = matters[mid].references[rid]
    need(ref.kind == "prior_art", f"{gid}: not prior art")
    need(bool(ref.passage(where)), f"{gid}: passage {where} missing")
    need((rid, where) not in used, f"{gid}: {where} used in the pilot")
    need(not good.endswith("."), f"{gid}: trailing period")
    need(ref.short in good, f"{gid}: statement does not name {ref.short}")
    need(good not in pilot_text, f"{gid}: repeats a pilot statement")
    need(isinstance(hard, bool), f"{gid}: hard flag")
    need(len({t for t, _ in faults}) == len(faults), f"{gid}: repeated fault type")
    for ftype, spec in faults:
        fault_ok(gid, mid, rid, where, good, ftype, spec)
        types[ftype] += 1
aids = {a[0] for a in BASE.ABSENT}
for aid, mid, rid, typ, what, ev in getattr(mod, "ABSENT", []):
    need(aid not in aids and f"A-{aid}" not in pilot_ids, f"{aid}: duplicate id")
    aids.add(aid)
    ref = matters[mid].references[rid]
    body = normalize(ref.quoted_text)
    need(typ in ("G", "a1", "a2", "a3"), f"{aid}: type {typ}")
    if typ == "G":
        hits = [t for t in ev if re.search(r"(?<![a-z0-9])" + re.escape(normalize(t)), body)]
        need(ev and not hits, f"{aid}: terms found in the text: {hits}")
    elif typ == "a1":
        need(normalize(ev) in body, f"{aid}: verbatim phrase not in the text: {ev!r}")
        need(any(normalize(ev) in normalize(v) for k, v in ref.passages.items() if (rid, k) not in used),
             f"{aid}: verbatim phrase occurs only in passages the pilot used: {ev!r}")
    else:
        for k in ev:
            need(bool(ref.passage(k)), f"{aid}: passage {k} missing")
            need((rid, k) not in used, f"{aid}: {k} used in the pilot")
    types[typ] += 1
sup = getattr(mod, "SUPPORTS", [])
print("supports goods", len(sup), "hard", sum(1 for g in sup if g[4]), "fault types", dict(sorted(types.items())))
print("PROBLEMS" if problems else "clean", len(problems))
for p in problems:
    print(" -", p)
sys.exit(1 if problems else 0)
