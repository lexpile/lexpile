"""Build ITEMS.json for the guard set from the writer modules src_<name>.py. Every question is built by the library's
own Response._guard through scripts/guardq.py (sentence as the TEXT, empty STATEMENT, GUARD_RUBRIC, the owner list
of the premises), as the library would ask it in a response. Construction checks are asserted (layout, one change
per fault, 75 faults per point, 150 sound items half hard, kind version and pinned hashes). Dropped items (checker
disputes) are left out by the writers, who replace them; nothing is dropped here.

    PYTHONPATH=snap/src python -B scripts/build_items.py
"""
import hashlib
import importlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from patents import Matter, judge as J, adapters as A  # noqa: E402
from patents.response import GUARD_RUBRIC, GUARD_RUBRIC_SHA256, guard_rubric_sha  # noqa: E402
from guardq import guard_question  # noqa: E402
from layout import LAYOUT, bases_for  # noqa: E402

KV = J.kind_version("guard")
assert KV == "patents-judge/0.2+guard.4", KV
assert J.kind_sha("guard") == J.KIND_SHA256["guard"], "guard kind line differs from its pinned hash"
assert guard_rubric_sha() == GUARD_RUBRIC_SHA256[KV], "guard rubric differs from its pinned hash"
matters = {}


def qdict(q):
    return {"kind": q.kind, "statement": q.statement, "shown": q.shown, "rubric": list(q.rubric), "label": q.label}


items = []
for modname, (mid, prefix, n, _, _) in LAYOUT.items():
    mod = importlib.import_module(modname)
    m = matters.setdefault(mid, Matter.from_json(ROOT / "snap" / "examples" / mid / "matter.json"))
    for base, (eid, ehard, epair) in zip(mod.BASES, bases_for(modname), strict=True):
        bid, hard, form, sentence, prem, source, faults = base
        assert (bid, hard, tuple(f[0] for f in faults)) == (eid, ehard, epair), bid
        q = guard_question(m, sentence, prem, "guard")
        assert q is not None, bid
        own_spec = any(p[0] == "spec" for p in prem)
        flip_points = [f[0] for f in faults if "premises" in f[2]]
        items.append({"id": f"G-{bid}", "truth": "good", "matter": mid, "writer": modname, "base_id": bid, "hard": hard,
                      "form": form, "source": source, "premises": prem, "point": None, "grade": None, "planted": None,
                      "owner_flip": False, "owner_flip_partner": f"B-{bid}-P4" if flip_points else None,
                      "own_spec_premise": own_spec, "question": qdict(q)})
        for point, grade, spec, note in faults:
            if "premises" in spec:
                bq = guard_question(m, sentence, spec["premises"], "guard")
                planted = {"premises": spec["premises"]}
                bprem = spec["premises"]
            else:
                assert sentence.count(spec["old"]) == 1, (bid, point)
                bad = sentence.replace(spec["old"], spec["new"])
                assert bad != sentence
                bq = guard_question(m, bad, prem, "guard")
                planted = {"old": spec["old"], "new": spec["new"]}
                bprem = prem
            assert bq is not None, (bid, point)
            items.append({"id": f"B-{bid}-P{point}", "truth": "bad", "matter": mid, "writer": modname, "base_id": bid,
                          "base": "hard" if hard else "ordinary", "form": form, "source": source, "premises": bprem,
                          "point": point, "grade": grade, "planted": planted, "note": note,
                          "owner_flip": "premises" in spec, "owner_flip_partner": f"G-{bid}" if "premises" in spec else None,
                          "own_spec_premise": any(p[0] == "spec" for p in bprem), "question": qdict(bq)})

ids = [x["id"] for x in items]
assert len(ids) == len(set(ids))
shown = [x["question"]["shown"] for x in items]
assert len(shown) == len(set(shown)), "two items put the same question"
good = [x for x in items if x["truth"] == "good"]
bad = [x for x in items if x["truth"] == "bad"]
assert len(good) == 150 and len(bad) == 300 and sum(x["hard"] for x in good) == 75
assert Counter(x["point"] for x in bad) == {1: 75, 2: 75, 3: 75, 4: 75}
for x in items:
    q = J.Question(x["question"]["kind"], x["question"]["statement"], x["question"]["shown"], tuple(x["question"]["rubric"]),
                   x["question"]["label"])
    x["prompt_sha256"] = hashlib.sha256(A.judge_prompt(q).encode()).hexdigest()
meta = {"built_by": "scripts/build_items.py", "n_items": len(items),
        "library_commit": "59e5288b7eb29e8d1446912299c9f57571f61783", "kind": "guard", "kind_version": KV,
        "kind_line": J.KINDS["guard"], "kind_line_sha256": J.kind_sha("guard"), "kind_line_pinned": J.KIND_SHA256["guard"],
        "rubric": list(GUARD_RUBRIC), "rubric_sha256": guard_rubric_sha(), "rubric_pinned": GUARD_RUBRIC_SHA256[KV],
        "adapter_prompt": A.JUDGE_PROMPT, "judge_system_sha256": hashlib.sha256(A.JUDGE_SYSTEM.encode()).hexdigest()}
(ROOT / "ITEMS.json").write_text(json.dumps({"meta": meta, "items": items}, indent=1, ensure_ascii=False), encoding="utf-8")
print(Counter((x["truth"], x.get("hard")) for x in good), len(bad))
print("points x grade", sorted(Counter((x["point"], x["grade"]) for x in bad).items()))
print("points x base", sorted(Counter((x["point"], x["base"]) for x in bad).items()))
print("owner flips", sum(x["owner_flip"] for x in bad), "own-spec hard sound", sum(x["own_spec_premise"] and x["hard"] for x in good),
      "forms", Counter(x["form"] for x in items), "real", Counter(x["source"] for x in good if x["source"] != "written"))
print({k: v for k, v in meta.items() if k not in ("rubric", "adapter_prompt")})
