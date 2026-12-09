"""Exploration only: write each prior-art reference's passages (not used anywhere in the pilot's ITEMS.json) to
work/cand_<ref>.txt, and the pilot-used pinpoints to work/pilot_used.json. Mechanics only."""
import json
from pathlib import Path
from patents import Matter
ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "snap" / "examples"
pilot = json.loads((ROOT.parent / "pilot_miss" / "ITEMS.json").read_text(encoding="utf-8"))["items"]
used = {}
for x in pilot:
    s = used.setdefault(x["ref"], set())
    if x.get("where"):
        s.add(x["where"])
    for k in (x.get("check") or {}).get("disclosing_passages", []) or []:
        s.add(k)
(ROOT / "work").mkdir(exist_ok=True)
(ROOT / "work" / "pilot_used.json").write_text(json.dumps({k: sorted(v) for k, v in used.items()}, indent=1))
for m_id, ids in (("real_19082775", ["strempke", "friedebach"]), ("real_19658292", ["vladimirova", "denton", "shinde"]),
                  ("real_18411942", ["wang"])):
    m = Matter.from_json(SNAP / m_id / "matter.json")
    for rid in ids:
        r = m.references[rid]
        out = [f"### {k} ({len(v)})\n{v}\n" for k, v in r.passages.items() if k not in used.get(rid, set())]
        (ROOT / "work" / f"cand_{rid}.txt").write_text("\n".join(out), encoding="utf-8")
        print(rid, len(r.passages), "unused", len(out), "used", len(used.get(rid, ())))
