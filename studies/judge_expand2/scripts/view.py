"""Exploration: print the passages of one reference that neither the pilot nor the first set used (utf-8), within a
length window (characters). Add "all" as a 4th argument to print used passages too, marked [USED]. Mechanics only.

    PYTHONPATH=snap/src python -B scripts/view.py strempke 200 5000 [all]
"""
import sys
from pathlib import Path
from patents import Matter
sys.path.insert(0, str(Path(__file__).resolve().parent))
from used import USED, MAT  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
rid, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
show_all = len(sys.argv) > 4 and sys.argv[4] == "all"
r = Matter.from_json(ROOT / "snap" / "examples" / MAT[rid] / "matter.json").references[rid]
out = []
for k, v in r.passages.items():
    u = k in USED.get(rid, set())
    if (show_all or not u) and lo <= len(v) <= hi:
        out.append(f"### {k}{' [USED]' if u else ''} {v}\n")
sys.stdout.buffer.write("\n".join(out).encode("utf-8"))
