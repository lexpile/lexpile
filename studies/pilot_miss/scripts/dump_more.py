"""Exploration: Strempke/Friedebach technical passages with relations or numbers; Wang in full."""
import re
from pathlib import Path
from patents import Matter
SNAP = Path(__file__).resolve().parents[1] / "snap" / "examples"
REL = re.compile(r"\b(above|below|before|after|perpendicular|parallel|greater|less|forward|rearward|inches|degrees|between|toward|away)\b", re.I)
m = Matter.from_json(SNAP / "real_19082775" / "matter.json")
out = []
for rid in ("strempke", "friedebach"):
    for k, v in m.references[rid].passages.items():
        if 180 <= len(v) <= 520 and REL.search(v) and not k.startswith("claim"):
            out.append(f"### {rid} {k} ({len(v)})\n{v}\n")
Path("work/candidates2.txt").write_text("\n".join(out), encoding="utf-8")
w = Matter.from_json(SNAP / "real_18411942" / "matter.json").references["wang"]
Path("work/wang.txt").write_text("\n".join(f"### {k}\n{v}\n" for k, v in w.passages.items()), encoding="utf-8")
print(len(out))
