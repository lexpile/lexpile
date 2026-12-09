"""Write the built items into review groups work/review_<group>.md for the checkers (each group read by a checker that
wrote none of its items). With a list of ids as arguments, writes only those (work/review_redo.md). Mechanics only.

    python -B scripts/review_dump.py            # all groups
    python -B scripts/review_dump.py S-sz1-t2 ...  # re-check of replaced items
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = ROOT / "work"
items = json.loads((ROOT / "ITEMS.json").read_text(encoding="utf-8"))["items"]
GROUPS = {"st_a": ("strempke", 1, 12), "st_b": ("strempke", 13, 24), "fr": ("friedebach", 1, 6),
          "vl": ("vladimirova", 1, 18), "de_a": ("denton", 1, 15), "de_b": ("denton", 16, 30), "sh": ("shinde", 1, 22)}


def num(x):
    gid = (x["good_id"] if x["truth"] == "bad" else x["id"]).split("-")[1]
    return int("".join(ch for ch in gid if ch.isdigit()))


def block(x):
    q = x["question"]
    tag = ("SOUND " + ("hard" if x["hard"] else "ordinary")) if x["truth"] == "good" else f"BAD {x['fault']['type']}"
    plant = "" if x["truth"] == "good" else f"\nPLANTED: {json.dumps(x['fault'], ensure_ascii=False)}"
    return f"## {x['id']} [{tag}]{plant}\nSTATEMENT: {q['statement']}\nTEXT SHOWN: {q['shown']}\n"


if len(sys.argv) > 1:
    want = set(sys.argv[1:])
    L = [block(x) for x in items if x["id"] in want]
    (W / "review_redo.md").write_text("\n".join(L), encoding="utf-8")
    print("redo", len(L))
    sys.exit(0)
counts = {}
for g, (ref, lo, hi) in GROUPS.items():
    L = [block(x) for x in items if x["ref"] == ref and lo <= num(x) <= hi]
    (W / f"review_{g}.md").write_text("\n".join(L), encoding="utf-8")
    counts[g] = len(L)
print(counts, sum(counts.values()))
