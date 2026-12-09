"""python -m lexpile.patentprosecution.officeaction.load <run dir> <out dir> [--reading FILE]

Writes <out dir>/matter.json (plus refs/, spec.txt, action.txt), loads it back
with Matter.from_json, runs the audit and prints a summary.
"""
import argparse
import sys
from collections import Counter

from ..model import Matter
from .build import load_run


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m lexpile.patentprosecution.officeaction.load")
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--reading", help="a saved action reading (default: <out>/action.reading.json if present)")
    a = ap.parse_args(argv)
    b = load_run(a.run, a.out, reading=a.reading)
    m = Matter.from_json(f"{a.out}/matter.json")
    issues = m.audit()
    s = b.stats
    print(f"{m.application}: {s['claims']} claims, {s['elements']} elements, {s['rejections']} rejections, "
          f"{s['mappings']} mappings")
    print("passages:", ", ".join(f"{k} {v}" for k, v in s["passages"].items()))
    print("audit:", dict(Counter(f"{i.severity}:{i.code}" for i in issues)) or "clean")
    for i in issues:
        if i.severity != "info":
            print(f"  {i.severity} {i.code}: {i.message}")
    print(f"reading entries dropped by code: {len(b.dropped)}; left out or changed: {len(b.left_out)}")
    for x in b.dropped + b.left_out:
        print("  -", x)
    return 1 if any(i.severity == "error" for i in issues) else 0


if __name__ == "__main__":
    sys.exit(main())
