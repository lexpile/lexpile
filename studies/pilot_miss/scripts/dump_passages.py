"""Exploration: dump candidate passages (150-650 chars) of the prior-art references, flagging qualifiers and numerals."""
import re, json
from pathlib import Path
from patents import Matter
SNAP = Path(__file__).resolve().parents[1] / "snap" / "examples"
QUAL = re.compile(r"\b(may|can|could|optionally|preferably|in some embodiments|for example|typically|about|approximately)\b", re.I)
out = []
for m_id, ids in (("real_19082775", ["strempke", "friedebach"]), ("real_19658292", ["vladimirova", "denton", "shinde"]),
                  ("real_18411942", ["wang"])):
    m = Matter.from_json(SNAP / m_id / "matter.json")
    for rid in ids:
        r = m.references[rid]
        for k, v in r.passages.items():
            if 150 <= len(v) <= 650 and QUAL.search(v):
                out.append(f"### {m_id} {rid} {k} ({len(v)})\n{v}\n")
Path("work").mkdir(exist_ok=True)
Path("work/candidates.txt").write_text("\n".join(out), encoding="utf-8")
print(len(out))
