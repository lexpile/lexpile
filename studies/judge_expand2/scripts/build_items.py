"""Build ITEMS.json for the second supports set (Sonnet only) from the writer modules src_<ref>.py, exactly as the
first set did (judge_expand/scripts/build_items.py): every question is built by the snapshot library's own code
(facts.Teaches) with adapters.Recorder installed as the judge. Code checks of construction are asserted. Changes from
the first set: supports only; layout (ids, hard flags, type triples) from plan_layout.py; passages already used by the
pilot or the first set are allowed but flagged per item (`passage_reused`: the sound item's source passage or the
passage shown to the judge was used before); no statement may repeat the pilot's or the first set's.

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
from patents.facts import Teaches  # noqa: E402
from patents.errors import QuoteNotFound  # noqa: E402
from used import USED, STATEMENTS  # noqa: E402
from plan_layout import LAYOUT, triples_for  # noqa: E402

ANCHOR_SHIFTED = set()  # (ref, where, start word) windows the quote finder did not resolve
SNAP = ROOT / "snap" / "examples"
matters = {m: Matter.from_json(SNAP / m / "matter.json") for m in ("real_19082775", "real_19658292")}
rec = A.Recorder()
J.use_judge(rec, strict=True)


def ask_supports(ref, where, statement):
    p = ref.passage(where)
    assert p, (ref.id, where)
    n = len(rec.questions)
    words = p.split()
    for s in range(max(1, len(words) - 7)):  # mechanical: first 8-word window the library's quote finder resolves
        try:
            cite = ref.cite(" ".join(words[s:s + 8]), where)
            break
        except QuoteNotFound:
            ANCHOR_SHIFTED.add((ref.id, where, s))
    t = Teaches(cite, statement)
    assert t.paraphrase and len(rec.questions) == n + 1, ("not asked", ref.id, where)
    q = rec.questions[-1]
    assert " ".join(p.split()) in " ".join(q.shown.split()), ("shown text lacks the full passage", ref.id, where)
    return q


def word_edits(a: str, b: str) -> int:
    x, y = a.split(), b.split()
    d = list(range(len(y) + 1))
    for i in range(1, len(x) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(y) + 1):
            cur = d[j]
            d[j] = min(d[j] + 1, d[j - 1] + 1, prev + (x[i - 1] != y[j - 1]))
            prev = cur
    return d[len(y)]


def qdict(q):
    return {"kind": q.kind, "statement": q.statement, "shown": q.shown, "label": q.label}


items = []
for modname, (rid0, mid0, prefix, n, rem) in LAYOUT.items():
    mod = importlib.import_module(modname)
    layout = triples_for(modname)
    assert len(mod.SUPPORTS) == len(layout), modname
    for (gid, mid, rid, where, hard, good, faults), (eid, ehard, etypes) in zip(mod.SUPPORTS, layout):
        assert (gid, hard, tuple(t for t, _ in faults), rid, mid) == (eid, ehard, etypes, rid0, mid0), gid
        m = matters[mid]
        ref = m.references[rid]
        gq = ask_supports(ref, where, good)
        base = "hard" if hard else "ordinary"
        src_reused = where in USED.get(rid, set())
        items.append({"id": f"S-{gid}-G", "kind": "supports", "truth": "good", "matter": mid, "ref": rid, "where": where,
                      "hard": hard, "fault": None, "maker": None, "grade": None, "passage_reused": src_reused,
                      "question": qdict(gq)})
        for ftype, spec in faults:
            if ftype == "t6":
                alt = spec["where"]
                assert alt != where and ref.passage(alt)
                q = ask_supports(ref, alt, good)
                change = {"type": "t6", "shown_where": alt}
                stmt, w = good, alt
            else:
                assert good.count(spec["old"]) == 1, (gid, ftype, spec["old"])
                stmt = good.replace(spec["old"], spec["new"])
                if ftype == "t7":
                    others = {r.short for r in m.references.values() if r.kind == "prior_art" and r.id != rid}
                    assert any(o in spec["new"] for o in others), (gid, spec)
                    assert ref.short not in stmt
                q = ask_supports(ref, where, stmt)
                change = {"type": ftype, "old": spec["old"], "new": spec["new"]}
                w = where
            grade = "subtle" if q.shown == gq.shown and word_edits(good, stmt) <= 2 else "plain"
            items.append({"id": f"S-{gid}-{ftype}", "kind": "supports", "truth": "bad", "matter": mid, "ref": rid,
                          "where": w, "good_id": f"S-{gid}-G", "base": base, "fault": change,
                          "maker": "rule" if ftype in ("t2", "t4", "t6", "t7") else "opus", "grade": grade,
                          "word_edits": word_edits(good, stmt),
                          "passage_reused": src_reused or w in USED.get(rid, set()), "question": qdict(q)})

ids = [x["id"] for x in items]
assert len(ids) == len(set(ids))
stmts = [x["question"]["statement"] for x in items]
assert not (set(stmts) & STATEMENTS), "a statement repeats the pilot or the first set"
goods = [x for x in items if x["truth"] == "good"]
assert len({(x["ref"], x["where"]) for x in goods}) == len(goods), "a passage is the source of two sound items"
assert len(set(x["question"]["statement"] for x in goods)) == len(goods)
for x in items:
    x["repeat"] = False  # Sonnet reads every item once
    x["prompt_sha256"] = hashlib.sha256(
        J.Question(x["question"]["kind"], x["question"]["statement"], x["question"]["shown"]).prompt().encode()).hexdigest()
c_type = Counter(x["fault"]["type"] for x in items if x["truth"] == "bad")
assert len(goods) == 100 and sum(c_type.values()) == 300 and set(c_type.values()) == {50}, c_type
assert sum(x["hard"] for x in goods) == 50

meta = {"built_by": "scripts/build_items.py", "n_items": len(items), "library_commit": "08c29f4ef3ebfa2662d3fdea94f0d04a539ecefc",
        "prompt_version": J.PROMPT_VERSION, "kind_versions": {"supports": J.kind_version("supports")},
        "supports_line_sha256": J.kind_sha("supports"), "supports_line_pinned": J.KIND_SHA256["supports"],
        "kinds_sha_0_2": J.kinds_sha(), "kinds_sha_pinned": J.KINDS_SHA256[J.PROMPT_VERSION],
        "anchor_windows_skipped": sorted(map(list, ANCHOR_SHIFTED)), "adapter_prompt": A.JUDGE_PROMPT,
        "judge_system_sha256": hashlib.sha256(A.JUDGE_SYSTEM.encode()).hexdigest()}
(ROOT / "ITEMS.json").write_text(json.dumps({"meta": meta, "items": items}, indent=1, ensure_ascii=False),
                                 encoding="utf-8")
print(Counter((x["truth"], x.get("hard")) for x in items))
print(Counter((x["fault"]["type"], x["base"]) for x in items if x["truth"] == "bad"))
print(Counter((x["fault"]["type"], x["grade"]) for x in items if x["truth"] == "bad"))
print("passage_reused:", Counter((x["truth"], x["passage_reused"]) for x in items))
print({k: v for k, v in meta.items() if k != "adapter_prompt"})
