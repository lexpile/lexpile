"""Write the draft items in a readable form for the checker pass (work/review_supports.md, work/review_absent.md) and
each absent reference's full text with passage labels (work/ref_<id>.txt). Mechanics only."""
import json
from pathlib import Path
from patents import Matter
ROOT = Path(__file__).resolve().parents[1]
items = json.loads((ROOT / "ITEMS.json").read_text(encoding="utf-8"))["items"]
W = ROOT / "work"
mats = {m: Matter.from_json(ROOT / "snap" / "examples" / m / "matter.json") for m in ("real_19082775", "real_19658292")}
L = []
for x in items:
    if x["kind"] != "supports":
        continue
    q = x["question"]
    tag = ("SOUND " + ("hard" if x["hard"] else "ordinary")) if x["truth"] == "good" else f"BAD {x['fault']['type']}"
    plant = "" if x["truth"] == "good" else f"\nPLANTED: {json.dumps(x['fault'], ensure_ascii=False)}"
    L.append(f"## {x['id']} [{tag}]{plant}\nSTATEMENT: {q['statement']}\nTEXT SHOWN: {q['shown']}\n")
(W / "review_supports.md").write_text("\n".join(L), encoding="utf-8")
L = []
for x in items:
    if x["kind"] != "absent":
        continue
    tag = "SOUND (not disclosed)" if x["truth"] == "good" else f"BAD {x['fault']['type']} (disclosed)"
    L.append(f"## {x['id']} [{tag}] ref={x['ref']}\nSTATEMENT: {x['question']['statement']}\nCHECK: "
             f"{json.dumps(x['check'], ensure_ascii=False)}\n")
(W / "review_absent.md").write_text("\n".join(L), encoding="utf-8")
for m, rid in (("real_19658292", "vladimirova"), ("real_19658292", "denton"), ("real_19082775", "strempke")):
    r = mats[m].references[rid]
    (W / f"ref_{rid}.txt").write_text("\n\n".join(f"[{k}] {v}" for k, v in r.passages.items()), encoding="utf-8")
print("ok")
