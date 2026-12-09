"""Build ITEMS.json from items_src.py, exactly as the pilot did (pilot_miss/scripts/build_items.py): every question is
built by the snapshot library's own code (facts.Teaches / facts.Absent) with adapters.Recorder installed as the
judge. Code checks of construction are asserted. Changes from the pilot: no t1; a `hard` flag on sound supports
items (and `base` on bad items: the sound item they were made from); t7 accepts any wording that names another
prior-art reference of the matter; no pinpoint used anywhere in the pilot's ITEMS.json may be used here; checker
drops (work/drops.json, written after the check pass) are applied by leaving those ids out of items_src.

    PYTHONPATH=snap/src python -B scripts/build_items.py
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from patents import Matter, judge as J, adapters as A  # noqa: E402
from patents.facts import Teaches, Absent  # noqa: E402
from patents.model import normalize  # noqa: E402
from patents.errors import QuoteNotFound  # noqa: E402
ANCHOR_SHIFTED = set()  # (ref, where, start word) windows the quote finder did not resolve
import importlib  # noqa: E402
import items_src as S  # noqa: E402

# the writers' modules (scale-up of 8 Dec, operator: "Make the run big enough to get to 1% ..."): one added fault for
# each existing good (EXTRA), new goods with three faults each (SUPPORTS), new absent items (ABSENT)
WRITERS = ("src_strempke", "src_friedebach_wang", "src_vladimirova", "src_denton", "src_shinde")
SUPPORTS_ALL, ABSENT_ALL = [], list(S.ABSENT)
_extra = {}
for _w in WRITERS:
    _m = importlib.import_module(_w)
    for _g, _f in _m.EXTRA.items():
        assert _g not in _extra, _g
        _extra[_g] = _f
    SUPPORTS_ALL += list(_m.SUPPORTS)
    ABSENT_ALL += list(_m.ABSENT)
SUPPORTS_ALL = [(g, mi, r, w, h, good, list(fs) + ([_extra.pop(g)] if g in _extra else []))
                for g, mi, r, w, h, good, fs in S.SUPPORTS] + SUPPORTS_ALL
assert not _extra, _extra

SNAP = ROOT / "snap" / "examples"
matters = {m: Matter.from_json(SNAP / m / "matter.json") for m in ("real_19082775", "real_19658292", "real_18411942")}
rec = A.Recorder()
J.use_judge(rec, strict=True)

pilot = json.loads((ROOT.parent / "pilot_miss" / "ITEMS.json").read_text(encoding="utf-8"))["items"]
pilot_used = set()
for x in pilot:
    if x.get("where"):
        pilot_used.add((x["ref"], x["where"]))
    for k in (x.get("check") or {}).get("disclosing_passages", []) or []:
        pilot_used.add((x["ref"], k))
pilot_statements = {x["question"]["statement"] for x in pilot}


def quote_of(passage: str) -> str:
    return " ".join(passage.split()[:8])


def ask_supports(ref, where, statement):
    assert (ref.id, where) not in pilot_used, ("pinpoint used in the pilot", ref.id, where)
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
for gid, mid, rid, where, hard, good, faults in SUPPORTS_ALL:
    m = matters[mid]
    ref = m.references[rid]
    gq = ask_supports(ref, where, good)
    base = "hard" if hard else "ordinary"
    items.append({"id": f"S-{gid}-G", "kind": "supports", "truth": "good", "matter": mid, "ref": rid, "where": where,
                  "hard": hard, "fault": None, "maker": None, "grade": None, "question": qdict(gq)})
    for ftype, spec in faults:
        assert ftype in ("t2", "t3", "t4", "t5", "t6", "t7"), ftype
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
                      "maker": "rule" if ftype in S.RULE_MADE else "opus", "grade": grade,
                      "word_edits": word_edits(good, stmt), "question": qdict(q)})

for aid, mid, rid, typ, what, ev in ABSENT_ALL:  # Shinde and Friedebach allowed (new features, no pilot passage)
    ref = matters[mid].references[rid]
    body = normalize(ref.quoted_text)
    if typ == "G":  # a term counts as present where a word of the text starts with it (as in the pilot)
        hits = [t for t in ev if re.search(r"(?<![a-z0-9])" + re.escape(normalize(t)), body)]
        assert not hits, (aid, hits)
        check = {"terms_absent_by_code": ev}
    elif typ == "a1":
        assert normalize(ev) in body, (aid, ev)
        check = {"verbatim_in_reference": ev}
    else:
        for k in ev:
            assert ref.passage(k), (aid, k)
            assert (rid, k) not in pilot_used, (aid, k)
        check = {"disclosing_passages": ev}
    q = ask_absent(ref, what)
    items.append({"id": f"A-{aid}", "kind": "absent", "truth": "good" if typ == "G" else "bad", "matter": mid,
                  "ref": rid, "fault": None if typ == "G" else {"type": typ},
                  "maker": None if typ == "G" else ("rule" if typ == "a1" else "opus"),
                  "grade": None if typ == "G" else ("plain" if typ == "a1" else "subtle"),
                  "check": check, "question": qdict(q)})

ids = [x["id"] for x in items]
assert len(ids) == len(set(ids))
assert not ({x["question"]["statement"] for x in items} & pilot_statements), "a statement repeats the pilot"
for x in items:
    x["repeat"] = True  # Haiku reads every item twice (main, repeat); Sonnet once
    x["prompt_sha256"] = hashlib.sha256(
        J.Question(x["question"]["kind"], x["question"]["statement"], x["question"]["shown"]).prompt().encode()).hexdigest()

meta = {"built_by": "scripts/build_items.py", "n_items": len(items), "library_commit": "08c29f4ef3ebfa2662d3fdea94f0d04a539ecefc",
        "prompt_version": J.PROMPT_VERSION, "kind_versions": {k: J.kind_version(k) for k in ("supports", "absent")},
        "supports_line_sha256": J.kind_sha("supports"), "supports_line_pinned": J.KIND_SHA256["supports"],
        "kinds_sha_0_2": J.kinds_sha(), "kinds_sha_pinned": J.KINDS_SHA256[J.PROMPT_VERSION],
        "anchor_windows_skipped": sorted(map(list, ANCHOR_SHIFTED)), "adapter_prompt": A.JUDGE_PROMPT, "judge_system_sha256": hashlib.sha256(A.JUDGE_SYSTEM.encode()).hexdigest()}
(ROOT / "ITEMS.json").write_text(json.dumps({"meta": meta, "items": items}, indent=1, ensure_ascii=False),
                                 encoding="utf-8")
print(Counter((x["kind"], x["truth"]) for x in items))
print(Counter((x["kind"], (x["fault"] or {}).get("type")) for x in items if x["truth"] == "bad"))
print(Counter((x["kind"], x.get("hard")) for x in items if x["truth"] == "good"))
print(Counter((x["fault"]["type"], x["grade"]) for x in items if x["kind"] == "supports" and x["truth"] == "bad"))
print(meta)
