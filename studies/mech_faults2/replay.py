"""REPLAY: the first run's base items and planted items, unchanged, through the same entry points on the new library.

Reads ..\\mech_faults\\faults_results.json (read only) and snap\\ here. Writes replay_results.json. No model call.
Also a code-only probe (not part of the old/new comparison): an elision that drops a modal ("may", "can", "could",
"might"), built like f5 on the same base items. See PLAN.md.
"""
from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT))
import faults as F  # noqa: E402  (same snapshot, same entry points, guard installed)

OLD = OUT.parent / "mech_faults" / "faults_results.json"
MODALS = ("may", "can", "could", "might")


def modal_probe(rng, ref, where, q):
    ks = F.resolve_block(ref, where)
    text = F.block_text(ref, ks)
    pt = F.toks(text)
    pos = [i for i, t in enumerate(pt) if t.lower() in MODALS and 3 <= i <= len(pt) - 4]
    if not pos:
        return None
    i = rng.choice(pos)
    a = F.strip_end(" ".join(pt[max(0, i - 6):i]))
    b = F.strip_end(" ".join(pt[i + 1:i + 7]))
    return {"fault": "f5m", "ref_id": ref.id, "where": where, "quote": f"{a} ... {b}",
            "detail": f"elision drops {pt[i]!r}", "expect": "probe"}


def main():
    old = json.loads(OLD.read_text(encoding="utf-8"))
    rng = random.Random(F.SEED)
    res = {"seed": F.SEED, "source": str(OLD), "bases": [], "planted": [], "modal_probe": []}
    t0 = time.time()
    for case in F.CASES:
        m = F.Matter.from_json(F.SNAP / "examples" / f"real_{case}" / "matter.json")
        refs = {r.id: r for r in list(m.references.values()) + ([m.spec] if m.spec else [])}
        bases = [b for b in old["bases"] if b["case"] == case]
        for b in bases:
            ref = refs[b["ref_id"]]
            brow = {k: b[k] for k in ("id", "case", "source", "ref_id", "ref_kind", "where", "quote")}
            F.J.config.strict = False
            with F.J.lenient():
                pc = F.Pincite(ref, b["where"], b["quote"])
            brow["status_now"], brow["allowances_now"], brow["note_now"] = pc.status, pc.allowances, pc.note
            brow["code_now"] = getattr(pc, "code", "")
            brow["E1"] = F.e1_run(ref, b["where"], b["quote"])
            brow["E3"] = F.e3_run(m, ref, b["where"], b["quote"]) if F.e3_eligible(b["where"]) else None
            e4 = F.e4_run(case, m, ref, b["where"], b["quote"], None)
            brow["E4"] = e4
            control = {lv: e4[lv].get("codes", []) for lv in e4}
            brow["common"] = (pc.status == "verified"
                              and not [a for a in pc.allowances if not a.startswith("a trailing")])
            res["bases"].append(brow)
            for p in (x for x in old["planted"] if x["base"] == b["id"]):
                row = {k: p[k] for k in ("base", "case", "source", "fault", "ref_id", "where", "quote", "detail",
                                         "expect", "base_where", "base_quote")}
                nref = refs[p["ref_id"]]
                row["E1"] = F.e1_run(nref, p["where"], p["quote"])
                row["E2"], row["E2p"] = F.e2_run(nref, p["where"], p["quote"])
                row["E3"] = F.e3_run(m, nref, p["where"], p["quote"]) if F.e3_eligible(b["where"]) else None
                row["E4"] = F.e4_run(case, m, nref, p["where"], p["quote"], control)
                with F.J.lenient():
                    pc2 = F.Pincite(nref, p["where"], p["quote"])
                row["status_now"], row["code_now"] = pc2.status, getattr(pc2, "code", "")
                row["allowances_now"] = pc2.allowances
                assert F.J.config.judge is None
                res["planted"].append(row)
            mp = modal_probe(rng, ref, b["where"], b["quote"]) if F.resolve_block(ref, b["where"]) else None
            if mp:
                mp.update({"base": b["id"], "case": case})
                mp["E1"] = F.e1_run(ref, mp["where"], mp["quote"])
                mp["E4"] = F.e4_run(case, m, ref, mp["where"], mp["quote"], control)
                with F.J.lenient():
                    pc3 = F.Pincite(ref, mp["where"], mp["quote"])
                mp["status_now"], mp["code_now"], mp["allowances_now"] = pc3.status, pc3.code, pc3.allowances
                mp["exact_now"] = pc3.exact
                res["modal_probe"].append(mp)
        print(case, len(bases), "bases", sum(1 for p in res["planted"] if p["case"] == case), "planted",
              f"{time.time() - t0:.0f}s", flush=True)
    res["seconds"] = round(time.time() - t0, 1)
    (OUT / "replay_results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print("done", res["seconds"], "s;", len(res["planted"]), "planted;", len(res["modal_probe"]), "modal probes")


if __name__ == "__main__":
    main()
