"""Exploration: write Friedebach and Shinde passages to work/ for reading."""
from pathlib import Path
from patents import Matter
SNAP = Path(__file__).resolve().parents[1] / "snap" / "examples"
for mid, rid in (("real_19082775", "friedebach"), ("real_19658292", "shinde")):
    r = Matter.from_json(SNAP / mid / "matter.json").references[rid]
    Path(f"work/{rid}.txt").write_text("\n".join(f"### {k}\n{v}" for k, v in r.passages.items()), encoding="utf-8")
    print(rid, len(r.text), sum(len(v) for v in r.passages.values()))
