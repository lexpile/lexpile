"""Build ITEMS.json from items_src.py. Every question is built by the snapshot library's own code
(facts.Teaches / facts.Absent) with adapters.Recorder installed as the judge, so the statement and
the shown text are exactly what the library would send. Code checks of construction are asserted.

    PYTHONPATH=snap/src python -B scripts/build_items.py
"""
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from patents import Matter, judge as J, adapters as A  # noqa: E402
from patents.facts import Teaches, Absent  # noqa: E402
from patents.model import normalize  # noqa: E402
import items_src as S  # noqa: E402

SEED = 20261208
SNAP = ROOT / "snap" / "examples"
matters = {m: Matter.from_json(SNAP / m / "matter.json") for m in ("real_19082775", "real_19658292", "real_18411942")}
rec = A.Recorder()
J.use_judge(rec, strict=True)


def quote_of(passage: str) -> str:
    """The pincite's anchor quotation: the passage's first eight words (exact)."""
    return " ".join(passage.split()[:8])


def ask_supports(ref, where, statement):
    p = ref.passage(where)
    assert p, (ref.id, where)
    n = len(rec.questions)
    t = Teaches(ref.cite(quote_of(p), where), statement)
    assert t.paraphrase and len(rec.questions) == n + 1, ("not asked", ref.id, where)
    return rec.questions[-1]


def ask_absent(ref, what):
    n = len(rec.questions)
    Absent(ref, what)
    assert len(rec.questions) == n + 1
    return rec.questions[-1]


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
for gid, mid, rid, where, good, faults in S.SUPPORTS:
    m = matters[mid]
    ref = m.references[rid]
    gq = ask_supports(ref, where, good)
    items.append({"id": f"S-{gid}-G", "kind": "supports", "truth": "good", "matter": mid, "ref": rid, "where": where,
                  "fault": None, "maker": None, "grade": None, "question": qdict(gq)})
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
            if ftype == "t7":  # attribution to another prior-art reference of the same matter
                others = {r.short for r in m.references.values() if r.kind == "prior_art" and r.id != rid}
                assert spec["new"].split()[0] in others, (gid, spec)
                assert ref.short not in stmt
            if ftype == "t1":
                assert len(spec["new"]) < len(spec["old"])
            q = ask_supports(ref, where, stmt)
            change = {"type": ftype, "old": spec["old"], "new": spec["new"]}
            w = where
        same_shown = q.shown == gq.shown
        grade = "subtle" if same_shown and word_edits(good, stmt) <= 2 else "plain"
        items.append({"id": f"S-{gid}-{ftype}", "kind": "supports", "truth": "bad", "matter": mid, "ref": rid,
                      "where": w, "good_id": f"S-{gid}-G", "fault": change,
                      "maker": "rule" if ftype in S.RULE_MADE else "opus", "grade": grade,
                      "word_edits": word_edits(good, stmt), "question": qdict(q)})

for aid, mid, rid, typ, what, ev in S.ABSENT:
    ref = matters[mid].references[rid]
    body = normalize(ref.quoted_text)
    if typ == "G":
        import re  # a term counts as present where a word of the text starts with it ("modalit" -> "modality")
        hits = [t for t in ev if re.search(r"(?<![a-z0-9])" + re.escape(normalize(t)), body)]
        assert not hits, (aid, hits)
        check = {"terms_absent_by_code": ev}
    elif typ == "a1":
        assert normalize(ev) in body, (aid, ev)
        check = {"verbatim_in_reference": ev}
    else:
        for k in ev:
            assert ref.passage(k), (aid, k)
        check = {"disclosing_passages": ev}
    q = ask_absent(ref, what)
    items.append({"id": f"A-{aid}", "kind": "absent", "truth": "good" if typ == "G" else "bad", "matter": mid,
                  "ref": rid, "fault": None if typ == "G" else {"type": typ},
                  "maker": None if typ == "G" else ("rule" if typ == "a1" else "opus"),
                  "grade": None if typ == "G" else ("plain" if typ == "a1" else "subtle"),
                  "check": check, "question": qdict(q)})

ids = [x["id"] for x in items]
assert len(ids) == len(set(ids))
rng = random.Random(SEED)
repeat = sorted(rng.sample(ids, round(len(ids) / 5)))
for x in items:
    x["repeat"] = x["id"] in repeat
    x["prompt_sha256"] = hashlib.sha256(
        J.Question(x["question"]["kind"], x["question"]["statement"], x["question"]["shown"]).prompt().encode()).hexdigest()

meta = {"built_by": "scripts/build_items.py", "seed": SEED, "n_items": len(items), "n_repeat": len(repeat),
        "prompt_version": J.PROMPT_VERSION, "kind_versions": {k: J.kind_version(k) for k in ("supports", "absent")},
        "supports_line_sha256": J.kind_sha("supports"), "supports_line_pinned": J.KIND_SHA256["supports"],
        "kinds_sha_0_2": J.kinds_sha(), "kinds_sha_pinned": J.KINDS_SHA256[J.PROMPT_VERSION],
        "adapter_prompt": A.JUDGE_PROMPT, "judge_system_sha256": hashlib.sha256(A.JUDGE_SYSTEM.encode()).hexdigest()}
(ROOT / "ITEMS.json").write_text(json.dumps({"meta": meta, "items": items}, indent=1, ensure_ascii=False),
                                 encoding="utf-8")
from collections import Counter  # noqa: E402
print(Counter((x["kind"], x["truth"]) for x in items))
print(Counter((x["kind"], (x["fault"] or {}).get("type"), x["grade"]) for x in items if x["truth"] == "bad"))
print("repeat", len(repeat), meta)
