"""Exploration (mechanics): print a public matter's material for writers, utf-8.
    PYTHONPATH=snap/src python -B scripts/view.py <matter> claims|spec|action|ref:<id> [from] [to]
claims: every claim with its element letters; spec / action / ref: passages with their labels (optional label range).
"""
import sys
from pathlib import Path
from patents import Matter
ROOT = Path(__file__).resolve().parents[1]
m = Matter.from_json(ROOT / "snap" / "examples" / sys.argv[1] / "matter.json")
what = sys.argv[2]
out = []
if what == "claims":
    for n, c in (m.claims.items() if isinstance(m.claims, dict) else enumerate(m.claims)):
        if c is None:
            continue
        out.append(f"## claim {getattr(c, 'number', n)}" + (f" (depends on {c.depends_on})" if getattr(c, "depends_on", None) else ""))
        for e in c.elements:
            out.append(f"  {e!r}")
else:
    doc = m.spec if what == "spec" else (m.references["action"] if what == "action" else m.references[what.split(":", 1)[1]])
    keys = list(doc.passages)
    a = keys.index(sys.argv[3]) if len(sys.argv) > 3 else 0
    b = keys.index(sys.argv[4]) + 1 if len(sys.argv) > 4 else len(keys)
    out = [f"[{k}] {doc.passages[k]}" for k in keys[a:b]]
sys.stdout.buffer.write("\n".join(out).encode("utf-8"))
