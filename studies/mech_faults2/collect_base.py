"""Collect base items: real (reference, pinpoint, quote) triples, and their status on the copy (no model call).

Writes base.json. Reads only snap\\ (copy of C:\\dev\\patents).
"""
from __future__ import annotations

import json
import random
import re
import runpy
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
SNAP = OUT / "snap"
sys.path.insert(0, str(SNAP / "src"))
sys.path.insert(0, str(OUT))
import guard  # noqa: E402,F401  mech_faults2 adaptation: refuse subprocess/network

from patents import judge as J  # noqa: E402
from patents import model as M  # noqa: E402
from patents.model import Matter, Pincite  # noqa: E402

assert J.config.judge is None
CASES = ["19082775", "19658292", "18411942"]
SEED = 20261208


def keyset(case, ref_id, where, quote):
    return (case, ref_id, where.strip(), M.normalize(quote))


# ---------------------------------------------------------------- 1. programs
recorded: list = []
_orig = Pincite.__post_init__


def _rec(self):
    try:
        _orig(self)
    finally:
        if self.quote is not None:
            recorded.append({"ref_id": self.ref.id, "ref_kind": self.ref.kind, "where": self.where,
                             "quote": self.quote, "status_in_program": self.status})


Pincite.__post_init__ = _rec
program_rows = {}
program_errors = {}
for case in CASES:
    recorded.clear()
    J.config.strict = False
    try:
        runpy.run_path(str(SNAP / "examples" / f"real_{case}_response.py"), run_name="not_main")
        program_errors[case] = None
    except Exception as e:  # noqa: BLE001
        program_errors[case] = f"{type(e).__name__}: {e}"
    program_rows[case] = list(recorded)
    assert J.config.judge is None
Pincite.__post_init__ = _orig
J.config.strict = True

# ---------------------------------------------------------------- 2. ADAPT saved readings
adapt_rows = {}
for case in CASES:
    rows = []
    for fn in (f"{case}.json", f"{case}.recheck.json"):
        p = SNAP / "lanes" / "ADAPT" / "citations" / fn
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        for r in d.get("rows", []):
            if r.get("quote") and r.get("where") and r.get("reference"):
                rows.append({"file": fn, "reference": r["reference"], "where": r["where"], "quote": r["quote"],
                             "result_saved": r.get("result")})
    adapt_rows[case] = rows


def resolve_ref(m, name):
    key = (name or "").strip().lower()
    for r in list(m.references.values()) + [m.spec]:
        if r is not None and key in (r.id.lower(), r.short.lower(), r.citation.lower()):
            return r
    return None


base = []
seen = set()
summary = {}
for case in CASES:
    m = Matter.from_json(SNAP / "examples" / f"real_{case}" / "matter.json")
    refs = {r.id: r for r in list(m.references.values()) + ([m.spec] if m.spec else [])}
    s = {"programs": {"raw": len(program_rows[case]), "error": program_errors[case]},
         "adapt": {"raw": len(adapt_rows[case])}}
    for src, rows in (("programs", program_rows[case]), ("adapt", adapt_rows[case])):
        cands = []
        for r in rows:
            ref = refs.get(r["ref_id"]) if src == "programs" else resolve_ref(m, r["reference"])
            if ref is None:
                s[src]["unresolved_reference"] = s[src].get("unresolved_reference", 0) + 1
                continue
            k = keyset(case, ref.id, r["where"], r["quote"])
            if k in seen:
                s[src]["duplicate"] = s[src].get("duplicate", 0) + 1
                continue
            seen.add(k)
            with J.lenient():
                pc = Pincite(ref, r["where"], r["quote"])
            cands.append({"case": case, "source": src, "ref_id": ref.id, "ref_kind": ref.kind, "where": r["where"],
                          "quote": r["quote"], "status": pc.status, "allowances": pc.allowances, "note": pc.note,
                          "saved": r.get("result_saved") or r.get("status_in_program")})
        st = {}
        for c in cands:
            st[c["status"]] = st.get(c["status"], 0) + 1
        s[src]["unique_candidates"] = len(cands)
        s[src]["status_today"] = st
        base += cands
    summary[case] = s

json.dump({"seed": SEED, "summary": summary, "items": base}, open(OUT / "base.json", "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)
print(json.dumps(summary, indent=1))
