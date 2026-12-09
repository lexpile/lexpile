"""Exploration only: list references of the three real matters as loaded by the snapshot library."""
import sys
from pathlib import Path
from patents import Matter
SNAP = Path(__file__).resolve().parents[1] / "snap" / "examples"
for m_id in ("real_19082775", "real_19658292", "real_18411942"):
    m = Matter.from_json(SNAP / m_id / "matter.json")
    print("==", m_id)
    refs = list(m.references.values()) + ([m.spec] if getattr(m, "spec", None) is not None and m.spec not in m.references.values() else [])
    for r in refs:
        ps = list(r.passages.items())
        lens = [len(v) for _, v in ps]
        print(f"  id={r.id!r} short={r.short!r} kind={r.kind} text={len(r.text or '')} passages={len(ps)} "
              f"medlen={sorted(lens)[len(lens)//2] if lens else 0} keys={[k for k,_ in ps[:4]]}")
