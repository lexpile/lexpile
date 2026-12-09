r"""What the pilot (pilot_miss\ITEMS.json) and the first set (judge_expand\ITEMS.json) already used, read-only.
Mechanics only. USED[ref] = pinpoints used as a supports source, a shown passage (t6 included) or an absent disclosing
passage; STATEMENTS = every statement of either set."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETS = {"pilot": ROOT.parent / "pilot_miss" / "ITEMS.json", "first": ROOT.parent / "judge_expand" / "ITEMS.json"}
MAT = {"strempke": "real_19082775", "friedebach": "real_19082775", "vladimirova": "real_19658292",
       "denton": "real_19658292", "shinde": "real_19658292", "wang": "real_18411942"}
USED, STATEMENTS = {}, set()
for name, p in SETS.items():
    for x in json.loads(p.read_text(encoding="utf-8"))["items"]:
        s = USED.setdefault(x["ref"], set())
        if x.get("where"):
            s.add(x["where"])
        if (x.get("fault") or {}).get("shown_where"):
            s.add(x["fault"]["shown_where"])
        for k in (x.get("check") or {}).get("disclosing_passages", []) or []:
            s.add(k)
        STATEMENTS.add(x["question"]["statement"])


def used(ref, where):
    return where in USED.get(ref, set())
