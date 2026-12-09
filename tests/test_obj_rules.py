"""Lane OBJ, part B (8 December 2026): objection rules pinned with roles; item fields cited / target / quoted; the
rule-mismatch checks; quotation-only rules computed by code; no traversal of a duplicate-claim objection on the
merits; the record correction (pack 0.3.5, objection-defect-not-in-record) and objection-defect-on-record.

Pack 0.3.5 is the default since 8 December 2026 (the Governor applied lanes/OBJ/openlaw-0.3.5.diff); the explicit
rules.use_pack(PACK_035) calls stay so the tests keep their meaning if the default moves on. The test of the older pack
loads the shipped 0.3.4 copy. The one that runs the operator's validator on a record correction skips unless LEXPILE_ROOT
holds pack 0.3.5."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import (Argue, ExaminerSays, Matter, ObjectionCured, ObjectionNotInRecord,
                     ObjectionTraversed, Recites, Teaches, Verdict, use_judge)
from lexpile.patentprosecution.officeaction import rules
from lexpile.patentprosecution.officeaction.load import reading
from lexpile.patentprosecution.officeaction.model import OBJECTION_TARGETS

ROOT = Path(__file__).resolve().parents[1]
PACK_035 = rules.DATA / "us-patent-prosecution-0.3.5.json"  # the default pack since 8 Dec 2026
PACK_034 = rules.DATA / "us-patent-prosecution-0.3.4.json"  # shipped only for tests of the older pack
LEXPILE_ROOT = Path(__file__).resolve().parents[1]
NEW25 = ("claim-support", "multiple-dependent-alternative", "multiple-dependent-basis", "dependent-form",
         "claims-differ", "duplicate-after-allowance", "claim-numbering-preserved", "added-claims-numbered",
         "claim-capital-period", "claim-periods", "british-spelling", "title-specific", "title-descriptive",
         "abstract-concise", "abstract-length-check", "abstract-phraseology", "marks-capitalized",
         "incorporation-hyperlink", "new-matter-any-part", "new-matter-identified", "views-described",
         "views-referred", "reference-characters-consistent", "reference-characters-described",
         "reference-characters-drawn")


@pytest.fixture(autouse=True)
def clean():
    use_judge(lambda q, lookup=None: Verdict(True, "ok", "stub"), name="stub")
    yield
    use_judge(None)
    rules.use_pack(None)


def _validator_version() -> str | None:
    p = LEXPILE_ROOT / "src" / "lexpile" / "packs" / "us-patent-prosecution.json"
    return json.loads(p.read_text(encoding="utf-8")).get("version") if p.exists() else None


SPEC = ("A lever 5 is pivoted at a pin 6. The housing 118 holds the lever.\n\n"
        "The lever has a handle 7.")
ACTION = ("The drawings are objected to under 37 CFR 1.84(p)(5) because they include reference character 118, "
          "which is not mentioned in the description. "
          "Claim 2 is objected to under 37 CFR 1.75(c) as being in improper dependent form for failing to further "
          "limit the subject matter of a previous claim. "
          "Claims 1 and 3 are rejected under 35 U.S.C. 102. "
          "The title of the invention is not descriptive. "
          "The specification is objected to because it contains the word “colour”. "
          "Claim 3 is objected to; lines 1 and 2 read “a frame , and”.")


def matter(items, claims=None, **kw):
    d = {"application": "00/000,003 (fictional)", "title": kw.pop("title", "Pivoting lever tool"),
         "spec": {"text": SPEC, "passages": {"[0010]": "A lever 5 is pivoted at a pin 6. The housing 118 holds the "
                                                       "lever.", "[0011]": "The lever has a handle 7."}},
         "claims": claims or [
             {"number": 1, "text": "A lever tool comprising: a frame; and a lever on the frame.",
              "elements": {"a": "a frame", "b": "a lever on the frame"}},
             {"number": 2, "depends_on": 1, "text": "The lever tool of claim 1, wherein the lever is pivoted at a pin.",
              "elements": {"a": "the lever is pivoted at a pin"}},
             {"number": 3, "text": "A tool comprising: a frame , and a lever.", "elements": {"a": "a frame , and"}}],
         "references": [{"id": "action", "citation": "Office Action", "short": "Action", "kind": "office_action",
                         "text": ACTION}],
         "rejections": [{"id": "X1", "ground": "objection", "claims": sorted({c for i in items for c in i["claims"]}),
                         "items": items}]}
    d.update(kw)
    return Matter.from_dict(copy.deepcopy(d))


REFCHAR = {"id": "o-1", "claims": [], "target": "drawings", "cited": ["37 CFR 1.84(p)(5)"],
           "text": "Reference character 118 is not mentioned in the description.",
           "examiner_words": "The drawings are objected to under 37 CFR 1.84(p)(5) because they include reference "
                             "character 118, which is not mentioned in the description."}


def answer(m, arg, level="draft"):
    r = m.respond(lambda r: r.answer(m.rejection("X1"), arg))
    return r, r.check(level)


def fact(m):
    return Teaches(m.spec.cite("The housing 118 holds the lever", "[0010]"), "Paragraph [0010] mentions 118")


# ------------------------------------------------------------------ the table
def test_the_25_are_pinned_and_the_18_are_listed_not_pinned():
    for k in NEW25:
        assert k in rules.RULES and rules.verified(k), k
        assert (rules.AUTHORITY / f"{k}.txt").exists(), k
    assert len(rules.OBJECTION_ON_DEMAND) == 18
    assert not set(rules.OBJECTION_ON_DEMAND) & set(rules.RULES)
    for k, v in rules.OBJECTION_RULES.items():
        assert k in rules.RULES and v["role"] in rules.OBJECTION_ROLES and v["targets"], k
        assert set(v["targets"]) <= set(OBJECTION_TARGETS), k
    for k, keys in rules.SCHEME_RULE.items():  # no objection limit or burden rule is a default of an objection scheme
        if not k.startswith("objection"):
            continue
        assert not [x for x in keys if rules.OBJECTION_RULES.get(x, {}).get("role") in ("limit", "burden")], k


def test_citations_match_by_section_subsection_and_counterpart():
    assert rules.parse_citations("under 37 CFR 1.84(p)(5) and MPEP § 608.01(m)") == [
        ("cfr", "1.84(p)(5)"), ("mpep", "608.01(m)")]
    assert rules.rule_answers_cited("dependent-form", ["37 CFR 1.75"])  # section holds its subsection
    assert rules.rule_answers_cited("dependent-form", ["37 C.F.R. § 1.75(c)"])
    assert rules.rule_answers_cited("dependent-form", ["MPEP 608.01(n)"])  # the counterpart
    assert not rules.rule_answers_cited("dependent-form", ["37 CFR 1.75(b)"])
    assert rules.rule_answers_cited("reference-characters-described", ["37 CFR 1.84"])
    assert not rules.rule_answers_cited("drawings-show", ["37 CFR 1.84(p)(5)"])
    assert rules.rule_answers_cited("drawings-show", ["MPEP 608.02(d)"])


def test_claims_differ_is_never_a_traversal_and_names_the_two_answers():
    m = matter([{"id": "o-1", "claims": [2], "text": "Claim 2 duplicates claim 1."}])
    with pytest.raises(ValueError) as e:
        ObjectionTraversed("o-1", fact(m), rules="claims-differ")
    assert "cure" in str(e.value) and "duplicate-after-allowance" in str(e.value)
    assert "claims-differ" not in rules.SCHEME_RULE_OPTIONS["objection-traversed"]


# ------------------------------------------------------------------ rule mismatch
def test_rule_not_cited_warns_at_draft_and_blocks_at_file_unless_a_basis_note_quotes_the_action():
    m = matter([REFCHAR])
    _, d = answer(m, ObjectionTraversed("o-1", fact(m), rules="drawings-show"))
    assert [i for i in d.warnings if i.code == "objection-rule-not-cited"]
    _, f = answer(m, ObjectionTraversed("o-1", fact(m), rules="drawings-show"), "file")
    assert "objection-rule-not-cited" in [i.code for i in f.errors]
    note = "they include reference character 118, which is not mentioned in the description"
    _, f2 = answer(m, ObjectionTraversed("o-1", fact(m), rules="drawings-show", basis_note=note), "file")
    assert "objection-rule-not-cited" not in [i.code for i in f2.errors]
    _, f3 = answer(m, ObjectionTraversed("o-1", fact(m), rules="drawings-show", basis_note="words not there"), "file")
    assert "objection-rule-not-cited" in [i.code for i in f3.errors]
    r, ok = answer(m, ObjectionTraversed("o-1", fact(m), rules="reference-characters-described"), "file")
    assert not [i for i in ok.errors + ok.warnings if i.code.startswith("objection-")]
    assert "objection-no-rule" not in ok.codes()


def test_limit_and_burden_rules_are_allowed_whatever_is_cited_with_the_role_on_the_certificate():
    it = dict(REFCHAR, target="specification", id="o-1")
    m = matter([it])
    r, rep = answer(m, ObjectionTraversed("o-1", fact(m), rules="british-spelling"), "file")
    assert "objection-rule-not-cited" not in rep.codes() and "objection-rule-role" in rep.codes()
    cert = r.certificate("draft")
    assert cert["objection_bases"][0]["role"] == "limit" and cert["objection_bases"][0]["chosen_by"] == "role: limit"


def test_nothing_cited_the_authors_choice_is_listed_and_must_fit_the_target():
    m = matter([{"id": "o-1", "claims": [], "target": "specification", "text": "The views are not described."}])
    r, rep = answer(m, ObjectionTraversed("o-1", fact(m), rules="views-described"), "file")
    assert "objection-basis-author" in rep.codes() and not [i for i in rep.errors if i.code.startswith("objection")]
    assert r.certificate("draft")["objection_bases"][0]["chosen_by"] == "the author (the action cites no rule)"
    m2 = matter([{"id": "o-1", "claims": [], "target": "abstract", "text": "The abstract is too long."}])
    _, rep2 = answer(m2, ObjectionTraversed("o-1", fact(m2), rules="reference-characters-drawn"))
    assert "objection-rule-wrong-target" in [i.code for i in rep2.errors]


def test_no_rule_is_its_own_error_naming_the_pinned_rules_and_the_cure():
    m = matter([REFCHAR])
    _, rep = answer(m, ObjectionTraversed("o-1", fact(m)))
    e = [i for i in rep.errors if i.code == "objection-no-rule"]
    assert e and "reference-characters-described" in e[0].message and "ObjectionCured" in e[0].message
    assert "views-described" not in e[0].message  # only the rules about the item's target (drawings)


def test_cited_and_quoted_must_be_in_the_examiners_words():
    it = dict(REFCHAR, cited=["37 CFR 1.75(c)"], quoted=[{"words": "housing 999", "place": "claim 1"}])
    m = matter([it])
    _, rep = answer(m, ObjectionTraversed("o-1", fact(m), rules="reference-characters-described"))
    assert {"objection-cited-not-in-action", "objection-quoted-not-in-action"} <= set(i.code for i in rep.errors)


def test_a_cited_section_with_no_pinned_sentence_is_an_info_line():
    it = dict(REFCHAR, cited=["37 CFR 1.84(p)(5)", "37 CFR 1.121(f)"],
              examiner_words=REFCHAR["examiner_words"] + " See also 37 CFR 1.121(f).")
    m = matter([it])
    _, rep = answer(m, ObjectionTraversed("o-1", fact(m), rules="reference-characters-described"))
    assert [i for i in rep.advice + rep.warnings + rep.errors if i.code == "objection-basis-unpinned"] or \
        "objection-basis-unpinned" in rep.codes()


# ------------------------------------------------------------------ quotation-only rules, computed by code
def test_dependent_form_computes_the_words_the_dependent_claim_adds():
    it = {"id": "o-1", "claims": [2], "target": "claims", "cited": ["37 CFR 1.75(c)"], "text": "Claim 2 does not limit.",
          "examiner_words": "Claim 2 is objected to under 37 CFR 1.75(c) as being in improper dependent form"}
    m = matter([it])
    q = (Recites(m.claims[2].element("a")), Recites(m.claims[1].element("b")))
    _, rep = answer(m, ObjectionTraversed("o-1", *q, rules="dependent-form"))
    adds = [i for i in rep.issues if i.code == "objection-dependent-adds"]
    assert adds and "pivoted" in adds[0].message and "pin" in adds[0].message
    _, one = answer(m, ObjectionTraversed("o-1", q[0], rules="dependent-form"))
    assert "objection-dependent-form-quotations" in [i.code for i in one.errors]
    same = matter([it], claims=[
        {"number": 1, "text": "A tool comprising a lever.", "elements": {"a": "a lever"}},
        {"number": 2, "depends_on": 1, "text": "The tool of claim 1 comprising a lever.", "elements": {"a": "a lever"}}])
    q2 = (Recites(same.claims[2].element("a")), Recites(same.claims[1].element("a")))
    _, none = answer(same, ObjectionTraversed("o-1", *q2, rules="dependent-form"))
    assert "objection-dependent-adds-nothing" in [i.code for i in none.errors]


def test_title_descriptive_computes_the_shared_words():
    it = {"id": "o-1", "claims": [], "target": "title", "text": "The title is not descriptive."}
    m = matter([it])
    _, rep = answer(m, ObjectionTraversed("o-1", Recites(m.claims[1].element("a")), rules="title-descriptive"))
    sh = [i for i in rep.issues if i.code == "objection-title-shares"]
    assert sh and "lever" in sh[0].message
    m2 = matter([it], title="Widget assembly")
    _, rep2 = answer(m2, ObjectionTraversed("o-1", Recites(m2.claims[1].element("a")), rules="title-descriptive"))
    assert "objection-title-shares-nothing" in [i.code for i in rep2.errors]


def test_duplicate_after_allowance_needs_the_quoted_disposition_and_no_allowed_claim():
    it = {"id": "o-1", "claims": [1, 3], "target": "claims", "text": "Claim 3 duplicates claim 1."}
    m = matter([it])
    disp = ExaminerSays("Claims 1 and 3 are rejected under 35 U.S.C. 102", m.references["action"].cite(
        "Claims 1 and 3 are rejected under 35 U.S.C. 102", "p. 1"))
    _, ok = answer(m, ObjectionTraversed("o-1", disp, rules="duplicate-after-allowance"))
    assert not [i for i in ok.errors if i.code.startswith("objection-duplicate")]
    _, bare = answer(m, ObjectionTraversed("o-1", fact(m), rules="duplicate-after-allowance"))
    assert "objection-duplicate-no-disposition" in [i.code for i in bare.errors]
    claims = [{"number": 1, "text": "A tool.", "status": "allowed", "elements": {"a": "A tool"}},
              {"number": 3, "text": "A tool.", "elements": {"a": "A tool"}}]
    m2 = matter([it], claims=claims)
    _, al = answer(m2, ObjectionTraversed("o-1", disp, rules="duplicate-after-allowance"))
    assert "objection-duplicate-claim-allowed" in [i.code for i in al.errors]


# ------------------------------------------------------------------ the reader's fields, held to the action
def test_hold_drops_citations_quotes_and_targets_not_in_the_action():
    rd = {"rejections": [{"id": "X1", "ground": "objection", "claims": [3], "quote": "Claim 3 is objected to",
                          "items": [{"id": "X1", "claims": [3], "text": "typo", "quote": "Claim 3 is objected to",
                                     "cited": ["37 CFR 1.84(p)(5)", "37 CFR 1.75(c)x9", "the rules"],
                                     "target": "claimz",
                                     "quoted": [{"words": "a frame , and", "place": "claim 3, lines 1 and 2"},
                                                {"words": "not in the action", "place": "claim 3"}]}]}]}
    kept, dropped = reading.hold(rd, ACTION, {3: "A tool comprising: a frame , and a lever."}, {}, {"X1"})
    it = kept["rejections"][0]["items"][0]
    assert it["cited"] == ["37 CFR 1.84(p)(5)"] and it["target"] == ""
    assert it["quoted"] == [{"words": "a frame , and", "place": "claim 3, lines 1 and 2"}]
    assert len([d for d in dropped if "item X1" in d]) == 4


def test_the_loader_reads_the_item_fields():
    m = matter([dict(REFCHAR, quoted=["118"])])
    it = m.rejection("X1").items[0]
    assert it.cited == ["37 CFR 1.84(p)(5)"] and it.target == "drawings"
    assert it.quoted == [{"words": "118", "place": ""}] and it.examiner_words.startswith("The drawings")


def test_traversing_an_allowable_dependent_points_to_acknowledge_allowable():
    claims = [{"number": 1, "text": "A tool comprising a lever.", "elements": {"a": "a lever"}},
              {"number": 2, "depends_on": 1, "status": "objected-allowable", "text": "The tool of claim 1, red.",
               "elements": {"a": "red"}}]
    m = matter([{"id": "o-1", "claims": [2], "target": "claims", "text": "Claim 2 is objected to as dependent."}],
               claims=claims)
    _, rep = answer(m, ObjectionTraversed("o-1", Recites(m.claims[2].element("a")), rules="claim-capital-period"))
    assert "objection-acknowledge-allowable" in [i.code for i in rep.errors]


# ------------------------------------------------------------------ the record correction (pack 0.3.5)
def test_the_035_pack_and_its_tag_file_ship_together():
    raw = PACK_035.read_bytes()
    pk = json.loads(raw)
    assert pk["version"] == "0.3.5" and "objection-defect-not-in-record" in pk["schemes"]
    tags = rules.cq_tags_for("0.3.5")
    assert tags["pack"]["sha256"] == hashlib.sha256(raw).hexdigest()
    assert [t["tag"] for t in tags["tags"]["objection-defect-not-in-record"]] == ["structural", "advice"]
    assert pk["schemes"]["objection-traversed"]["premises"][-1]["kinds"] == ["statute", "regulation", "mpep"] or any(
        p.get("kinds") == ["statute", "regulation", "mpep"] for p in pk["schemes"]["objection-traversed"]["premises"])


def test_under_034_the_record_correction_is_refused_by_name():
    rules.use_pack(PACK_034)
    assert rules.PACK["version"] == "0.3.4" and "objection-defect-not-in-record" not in rules.SCHEMES
    with pytest.raises(ValueError) as e:
        ObjectionNotInRecord("o-1")
    assert "0.3.5" in str(e.value) and "ObjectionCured" in str(e.value)


def _case_18411942(quoted=True):
    d = json.loads((ROOT / "examples" / "real_18411942" / "matter.json").read_text(encoding="utf-8"))
    for r in d["rejections"]:
        for it in r.get("items", []):
            if it["id"] == "obj-1" and quoted:
                it["target"] = "claims"
                it["quoted"] = [{"words": "wherein , and when", "place": "claim 10, lines 2 and 3"}]
    return Matter.from_dict(d, ROOT / "examples" / "real_18411942")


def test_18411942_obj1_compiles_only_as_a_cure():
    rules.use_pack(PACK_035)
    m = _case_18411942()
    c10 = m.claims[10]
    el = c10.elements[0]
    corr = ObjectionNotInRecord("obj-1", Recites(el))
    r = m.respond(lambda r: r.answer(m.rejection("X1"), corr))
    rep = r.check("draft")
    e = [i for i in rep.errors if i.code == "objection-defect-on-record"]
    assert e and "wherein , and when" in e[0].message and "claim 10" in e[0].message
    # the traversal by no rule, and the traversal by an examiner's sentence, are refused too
    r2 = m.respond(lambda r: r.answer(m.rejection("X1"), ObjectionTraversed("obj-1", Recites(el))))
    assert "objection-no-rule" in r2.check("draft").codes()
    # the cure is the answer that stands (the real program's amendment)
    sys.path.insert(0, str(ROOT / "examples"))
    import importlib
    mod = importlib.import_module("real_18411942_response")
    codes = [i.code for i in mod.r.check("draft").errors]
    assert not [c for c in codes if c.startswith("objection-")]


def test_a_record_correction_where_the_record_no_longer_holds_the_words_stands():
    rules.use_pack(PACK_035)
    it = {"id": "o-1", "claims": [3], "target": "claims", "text": "typo in claim 3",
          "examiner_words": "Claim 3 is objected to; lines 1 and 2 read “a frame ; and”.",
          "quoted": [{"words": "a frame ; and", "place": "claim 3, lines 1 and 2"}]}
    m = matter([it])
    r = m.respond(lambda r: r.answer(m.rejection("X1"), ObjectionNotInRecord("o-1", Recites(m.claims[3].element("a")))))
    rep = r.check("draft")
    assert not [i for i in rep.errors if i.code.startswith("objection-")], str(rep)
    assert "does not contain those words" in r.argument_text(m.rejection("X1"), r.attacks[0][1])
    doc = r.compile(force=True)
    inf = next(i for i in doc["inferences"] if i.get("scheme") == "objection-defect-not-in-record")
    by = {x["id"]: x for x in doc["sentences"]}
    assert "rule" not in [by[p]["type"] for p in inf["premises"]]
    assert by[inf["conclusion"]]["type"] == "conclusion"


@pytest.mark.skipif(_validator_version() != "0.3.5",
                    reason="needs LEXPILE_ROOT to hold pack 0.3.5 (lanes/OBJ/openlaw-0.3.5.diff; it holds pack "
                           f"{_validator_version()})")
def test_a_record_correction_validates_under_the_operators_035_validator():
    rules.use_pack(PACK_035)
    it = {"id": "o-1", "claims": [3], "target": "claims", "text": "typo in claim 3",
          "examiner_words": "Claim 3 is objected to; lines 1 and 2 read “a frame ; and”.",
          "quoted": [{"words": "a frame ; and", "place": "claim 3, lines 1 and 2"}]}
    m = matter([it])
    r = m.respond(lambda r: r.answer(m.rejection("X1"), ObjectionNotInRecord("o-1", Recites(m.claims[3].element("a")))))
    doc = r.compile()
    if str(LEXPILE_ROOT / "src") not in sys.path:
        sys.path.insert(0, str(LEXPILE_ROOT / "src"))
    from lexpile.validate import validate
    errs = [i.to_dict() for i in validate(doc, "draft").issues if i.severity == "error"]
    assert not errs, errs
