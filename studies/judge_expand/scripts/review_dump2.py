"""Second checker pass (after the scale-up): write the items not covered by the first pass (work/check_supports.json,
work/check_absent.json) into review groups work/review2_<group>.md. Mechanics only."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
W = ROOT / "work"
items = json.loads((ROOT / "ITEMS.json").read_text(encoding="utf-8"))["items"]
done = {c["id"] for f in ("check_supports.json", "check_absent.json")
        for c in json.loads((W / f).read_text(encoding="utf-8")) if c["verdict"] == "ok"}
todo = [x for x in items if x["id"] not in done]
GROUPS = {"sup_sfw": ("supports", ("strempke", "friedebach", "wang")), "sup_vd": ("supports", ("vladimirova", "denton")),
          "sup_sh": ("supports", ("shinde",)), "abs_vf": ("absent", ("vladimirova", "friedebach")),
          "abs_de": ("absent", ("denton",)), "abs_st": ("absent", ("strempke",)), "abs_sh": ("absent", ("shinde",))}
counts = {}
for g, (kind, refs) in GROUPS.items():
    L = []
    for x in todo:
        if x["kind"] != kind or x["ref"] not in refs:
            continue
        q = x["question"]
        if kind == "supports":
            tag = ("SOUND " + ("hard" if x["hard"] else "ordinary")) if x["truth"] == "good" else f"BAD {x['fault']['type']}"
            plant = "" if x["truth"] == "good" else f"\nPLANTED: {json.dumps(x['fault'], ensure_ascii=False)}"
            L.append(f"## {x['id']} [{tag}]{plant}\nSTATEMENT: {q['statement']}\nTEXT SHOWN: {q['shown']}\n")
        else:
            tag = "SOUND (not disclosed)" if x["truth"] == "good" else f"BAD {x['fault']['type']} (disclosed)"
            L.append(f"## {x['id']} [{tag}] ref={x['ref']}\nSTATEMENT: {q['statement']}\nCHECK: "
                     f"{json.dumps(x['check'], ensure_ascii=False)}\n")
    (W / f"review2_{g}.md").write_text("\n".join(L), encoding="utf-8")
    counts[g] = len(L)
print(len(todo), counts)
