"""Count distinct cases, references and passages used by ITEMS.json (mechanics only). Writes work/sources.json."""
import json
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
items = json.loads((ROOT / "ITEMS.json").read_text(encoding="utf-8"))["items"]
src, shown, disc = defaultdict(set), defaultdict(set), defaultdict(set)
for x in items:
    if x["kind"] == "supports":
        (src if x["truth"] == "good" else shown)[x["ref"]].add(x["where"])
    elif "disclosing_passages" in x["check"]:
        disc[x["ref"]].update(x["check"]["disclosing_passages"])
allp = defaultdict(set)
for d in (src, shown, disc):
    for r, s in d.items():
        allp[r] |= s
out = {"cases": sorted({x["matter"] for x in items}), "references": sorted({x["ref"] for x in items}),
       "absent_references": sorted({x["ref"] for x in items if x["kind"] == "absent"}),
       "supports_sound_source_passages": {r: len(s) for r, s in src.items()},
       "supports_passages_shown_any_item": {r: len(src[r] | shown[r]) for r in src},
       "absent_disclosing_passages": {r: len(s) for r, s in disc.items()},
       "distinct_passages_all_uses": {r: len(s) for r, s in allp.items()},
       "distinct_passages_total": sum(len(s) for s in allp.values())}
(ROOT / "work" / "sources.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
