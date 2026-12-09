"""Count distinct cases, references and passages used by ITEMS.json, and passage reuse against the pilot and the first
set (mechanics only). Writes work/sources.json."""
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from used import USED  # noqa: E402

items = json.loads((ROOT / "ITEMS.json").read_text(encoding="utf-8"))["items"]
src, shown = defaultdict(set), defaultdict(set)
for x in items:
    (src if x["truth"] == "good" else shown)[x["ref"]].add(x["where"])
allp = {r: src[r] | shown[r] for r in set(src) | set(shown)}
reused = {r: sorted(p for p in s if p in USED.get(r, set())) for r, s in allp.items()}
out = {"cases": sorted({x["matter"] for x in items}), "references": sorted(allp),
       "sound_source_passages": {r: len(s) for r, s in src.items()},
       "distinct_passages_shown": {r: len(s) for r, s in allp.items()},
       "distinct_passages_total": sum(len(s) for s in allp.values()),
       "passages_used_before": reused, "passages_used_before_total": sum(len(v) for v in reused.values()),
       "items_passage_reused": sum(x["passage_reused"] for x in items),
       "sound_items_passage_reused": sum(x["passage_reused"] for x in items if x["truth"] == "good")}
(ROOT / "work" / "sources.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
