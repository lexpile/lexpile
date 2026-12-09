"""Read someone else's draft response into code, and see whether it compiles.

The draft is in hinge/draft.txt. It has two planted faults: a quotation that is
not in Smith, and an argument about a feature that is not claimed.

Reading prose takes a model. So that this example runs offline, the "reader"
here returns hinge/draft.items.json, which was WRITTEN BY HAND to show what a
reader would return. No model produced it.

    python examples/hinge_draft.py
"""
from pathlib import Path

from lexpile.patentprosecution.officeaction import Matter, check_citations, exegize

HERE = Path(__file__).parent / "hinge"
m = Matter.from_json(HERE / "matter.json")
draft = (HERE / "draft.txt").read_text(encoding="utf-8")


def reader(prompt: str) -> str:
    return (HERE / "draft.items.json").read_text(encoding="utf-8")


if __name__ == "__main__":
    print("CITATIONS (no model needed)")
    for row in check_citations(draft, m):
        print(f"  {row['reference']} {row['where']}: {row['result']}" + (f" ({row['note']})" if row.get("note") else ""))
    ex = exegize(draft, m, reader, reader_name="hand-written stand-in")
    print("\nCODE THE DRAFT AMOUNTS TO\n")
    print(ex.code)
    print(ex.check())
