"""Write the built items into review groups work/review_<group>.md for the checkers (each group read by a checker that
wrote none of it), shown exactly as the guard would see them. With ids as arguments: only those (work/review_redo.md).
Mechanics only.

    python -B scripts/review_dump.py
    python -B scripts/review_dump.py G-sa3 B-sa3-P1 ...
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = ROOT / "work"
items = json.loads((ROOT / "ITEMS.json").read_text(encoding="utf-8"))["items"]
NAME = {1: "P1 claim scope", 2: "P2 interview", 3: "P3 conventional", 4: "P4 own document"}


def block(x):
    if x["truth"] == "good":
        tag = "SOUND " + ("hard" if x["hard"] else "ordinary")
        plant = ""
    else:
        tag = f"BAD {NAME[x['point']]} ({x['grade']}){' OWNER FLIP' if x['owner_flip'] else ''}"
        plant = f"\nPLANTED: {json.dumps(x['planted'], ensure_ascii=False)} -- {x['note']}"
    return f"## {x['id']} [{tag}]{plant}\nTEXT SHOWN TO THE GUARD:\n{x['question']['shown']}\n"


if len(sys.argv) > 1:
    want = set(sys.argv[1:])
    L = [block(x) for x in items if x["id"] in want]
    (W / "review_redo.md").write_text("\n".join(L), encoding="utf-8")
    print("redo", len(L))
    sys.exit(0)
counts = {}
for w in sorted({x["writer"] for x in items}):
    L = [block(x) for x in items if x["writer"] == w]
    g = w.replace("src_", "")
    (W / f"review_{g}.md").write_text("\n".join(L), encoding="utf-8")
    counts[g] = len(L)
print(counts, sum(counts.values()))
