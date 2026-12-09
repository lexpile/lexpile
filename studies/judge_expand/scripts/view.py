"""Exploration: print unused passages of one reference (utf-8) within a length window. Mechanics only."""
import json, sys
from pathlib import Path
from patents import Matter
ROOT = Path(__file__).resolve().parents[1]
MAT = {"strempke": "real_19082775", "friedebach": "real_19082775", "vladimirova": "real_19658292",
       "denton": "real_19658292", "shinde": "real_19658292", "wang": "real_18411942"}
rid, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
start = sys.argv[4] if len(sys.argv) > 4 else None
used = set(json.loads((ROOT / "work" / "pilot_used.json").read_text())[rid])
r = Matter.from_json(ROOT / "snap" / "examples" / MAT[rid] / "matter.json").references[rid]
on = start is None
out = []
for k, v in r.passages.items():
    on = on or k == start
    if on and k not in used and lo <= len(v) <= hi and not v.startswith("FIG."):
        out.append(f"### {k} {v}\n")
sys.stdout.buffer.write("\n".join(out).encode("utf-8"))
