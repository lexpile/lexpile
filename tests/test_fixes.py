"""Lane FIXES (8 December 2026): claim construction only by verbatim definition; cures compiled as conclusions
where the loaded pack takes an amendment as a conclusion's premise (pack 0.3.4 on; the default shipped pack is 0.3.5)."""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

import pytest

import lexpile.patentprosecution.officeaction

from lexpile.patentprosecution.officeaction import (ClaimConstruction, CureByAmendment, Definition, Matter, QuoteNotFound, Recites, Teaches, Verdict,
                     lenient, use_judge)
from lexpile.patentprosecution.officeaction import compile as _compile
from lexpile.patentprosecution.officeaction import judge
from lexpile.patentprosecution.officeaction import rules


@pytest.fixture(autouse=True)
def clean():
    use_judge(None)
    _compile.CURE_AS_CONCLUSION = None
    yield
    use_judge(None)
    _compile.CURE_AS_CONCLUSION = None


SPEC = ("As used herein, the term \"lever\" refers to a rigid bar that turns about a fixed pin.\n\n"
        "For example, the lever may include a handle 7.\n\n"
        "A lever 5 is pivoted at a pin 6.")


def matter(**changes):
    d = {
        "application": "00/000,002 (fictional)",
        "spec": {"text": SPEC, "passages": {
            "[0005]": "As used herein, the term \"lever\" refers to a rigid bar that turns about a fixed pin.",
            "[0006]": "For example, the lever may include a handle 7.",
            "[0010]": "A lever 5 is pivoted at a pin 6."}},
        "claims": [
            {"number": 1, "text": "A tool comprising: a frame; and a lever on the frame.",
             "elements": {"a": "a frame", "b": "a lever on the frame"}},
            {"number": 2, "depends_on": 1, "text": "The tool of claim 1, wherein the lever is pivoted.",
             "elements": {"a": "the lever is pivoted"}},
        ],
        "references": [],
        "rejections": [],
        "interpretations": [{"kind": "112f", "claims": [1], "limitation": "a lever on the frame", "oa_page": "3",
                             "examiner_words": "\"a lever on the frame\" invokes 35 U.S.C. 112(f)."}],
    }
    d.update(changes)
    return Matter.from_dict(copy.deepcopy(d))


def defines_judge(q, lookup=None):
    """A stub: a definition passes only when the quoted words carry 'refers to' (stands in for a model)."""
    if q.kind == "defines":
        return Verdict("refers to" in q.shown.split("\n", 1)[0], "stub reading", "stub")
    if q.kind == "guard":
        return Verdict(False, "characterizes claim scope", "stub")
    return Verdict(True, "ok", "stub")


def construction(m, d, *more):
    lever = m.claims[1].element("b")
    return m.respond(lambda r: r.answer("interp-1", ClaimConstruction("interp-1", Recites(lever), d, *more)))


# ------------------------------------------------------------------ task 1: verbatim definitions only
def test_verbatim_definition_passes_and_prints_the_template():
    use_judge(defines_judge, name="stub")
    m = matter()
    d = Definition("lever", m.spec.cite("As used herein, the term \"lever\" refers to a rigid bar that turns about a "
                                        "fixed pin", "[0005]"), verb="refers to")
    assert d.status == "hunch" and d.judgment
    rep = construction(m, d).check()
    assert not [i for i in rep.errors], str(rep)
    q = next(j for j in judge.config.log if j["kind"] == "defines")
    assert q["statement"] == "“lever”" and q["shown"].startswith("QUOTED: “As used herein")  # the term and the passage
    doc = construction(m, d).compile()
    cc = next(s for s in doc["sentences"] if s["type"] == "claim_construction")
    assert cc["text"] == ("The specification states that “lever” refers to “As used herein, the term \"lever\" refers "
                          "to a rigid bar that turns about a fixed pin”")
    fact = next(s for s in doc["sentences"] if s["type"] == "fact")
    assert fact["support"][0]["quote"].startswith("As used herein") and fact["support"][0]["locator"]
    assert not [j for j in judge.config.log if j["kind"] == "guard"]  # a template sentence is never guarded


def test_an_example_is_refused_as_not_a_definition():
    use_judge(defines_judge, name="stub")
    m = matter()
    with lenient():
        d = Definition("lever", m.spec.cite("For example, the lever may include a handle 7", "[0006]"))
    assert d.status == "rejected"
    rep = construction(m, d).check()
    assert "not-a-definition" in {i.code for i in rep.errors}
    hit = next(i for i in rep.errors if i.code == "not-a-definition")
    assert hit.kind == "defines" and hit.rests_on == [d.judgment]


def test_a_paraphrase_of_a_definition_is_refused_by_code():
    m = matter()
    with pytest.raises(QuoteNotFound):
        Definition("lever", m.spec.cite("the term \"lever\" means a stiff bar turning on a pin", "[0005]"))
    with lenient():
        d = Definition("lever", m.spec.cite("the term \"lever\" means a stiff bar turning on a pin", "[0005]"))
    assert d.status == "failed" and d.judgment is None  # never put to a judge
    assert "quote-not-found" in {i.code for i in construction(m, d).check().errors}


def test_a_free_sentence_about_meaning_is_refused():
    use_judge(defines_judge, name="stub")
    m = matter()
    d = Definition("lever", m.spec.cite("As used herein, the term \"lever\" refers to a rigid bar that turns about a "
                                        "fixed pin", "[0005]"), verb="refers to")
    with pytest.raises(TypeError):  # lane INFER: no free text= on any argument
        ClaimConstruction("interp-1", Recites(m.claims[1].element("b")), d, text="The lever is a rigid bar")
    # the author's own sentence about meaning, as an Inference premise: the guard still refuses it
    rep = construction(m, d, lexpile.patentprosecution.officeaction.Inference("The lever of claim 1 is a rigid bar, so it is not a means-plus-function "
                                               "term", d)).check()
    assert "forbidden-statement" in {i.code for i in rep.errors}
    # without a Definition there is nothing it may print
    lever = m.claims[1].element("b")
    t = Teaches(m.spec.cite("A lever 5 is pivoted at a pin 6", "[0010]"), "The specification describes a pivoted lever 5")
    rep2 = m.respond(lambda r: r.answer("interp-1", ClaimConstruction("interp-1", Recites(lever), t))).check()
    assert "missing-definition" in {i.code for i in rep2.errors}
    # any other author sentence stating what a claim term means stays a forbidden-statement (the guard)
    m.respond(lambda r: r.address("interp-1", "The lever in claim 1 means any rigid bar."))
    rep3 = m.respond(lambda r: r.address("interp-1", "The lever in claim 1 means any rigid bar.")).check()
    assert "forbidden-statement" in {i.code for i in rep3.errors}


def test_definition_code_checks():
    m = matter()
    with pytest.raises(ValueError):
        Definition("lever", m.spec.cite("A lever 5 is pivoted at a pin 6", "[0010]"), verb="covers")
    d = Definition("handle", m.spec.cite("A lever 5 is pivoted at a pin 6", "[0010]"))
    assert d.fault and d.judgment is None  # the quoted words lack the term: not asked
    assert "definition-term-not-quoted" in {i.code for i in construction(m, d).check().errors}
    use_judge(defines_judge, name="stub")
    d2 = Definition("bar", m.spec.cite("As used herein, the term \"lever\" refers to a rigid bar that turns about a "
                                       "fixed pin", "[0005]"), verb="refers to")
    assert "definition-term-not-in-claim" in {i.code for i in construction(m, d2).check().errors}


def test_added_kind_keeps_the_other_kinds_keys_and_is_pinned():
    assert judge.KINDS_SHA256[judge.PROMPT_VERSION] == judge.kinds_sha()
    for k, v in judge.KIND_VERSION.items():
        assert judge.KIND_SHA256[k] == judge.kind_sha(k), k
        assert v != judge.PROMPT_VERSION and v.startswith(judge.PROMPT_VERSION)
    assert judge.kind_version("sufficient") == judge.PROMPT_VERSION  # supports was reworded (lane CONF)
    assert judge.LOOKUPS["defines"] == ()  # shown the term and the passage, nothing else


# ------------------------------------------------------------------ task 2: cures as conclusions
OBJ = [{"id": "X1", "ground": "objection", "claims": [1],
        "items": [{"id": "obj-1", "text": "Claim 1 is objected to: \"a lever on the frame\" should read \"a lever "
                                          "mounted on the frame\".", "claims": [1]}]}]


def cure_response(m):
    def s(r):
        a = r.amend(1, replace=("a lever on the frame", "a lever pivoted on the frame"),
                    support=m.spec.cite("A lever 5 is pivoted at a pin 6", "[0010]"))
        r.answer(m.rejection("X1"), CureByAmendment("obj-1", a))
    return m.respond(s)


def _cure_sentence(doc):
    inf = next(i for i in doc["inferences"] if i.get("scheme") == "objection-cured-by-amendment")
    return next(s for s in doc["sentences"] if s["id"] == inf["conclusion"]), inf


def test_cure_compiles_as_argument_with_the_pack_as_it_stands():
    use_judge(lambda q: Verdict(True, "ok", "stub"), name="stub")
    m = matter(rejections=OBJ, interpretations=[])
    _compile.CURE_AS_CONCLUSION = False
    s, inf = _cure_sentence(cure_response(m).compile())
    assert s["type"] == "argument" and s["text"] == "Claim 1 is amended to address the position stated above"  # lane OUTPUT: no ids in print


def test_cure_compiles_as_conclusion_when_the_pack_takes_an_amendment():
    use_judge(lambda q: Verdict(True, "ok", "stub"), name="stub")
    m = matter(rejections=OBJ, interpretations=[])
    _compile.CURE_AS_CONCLUSION = True
    doc = cure_response(m).compile()
    s, inf = _cure_sentence(doc)
    by = {x["id"]: x for x in doc["sentences"]}
    assert s["type"] == "conclusion" and s["text"] == "The position stated above is answered by the amendment of claim 1"  # lane OUTPUT
    assert sorted(by[p]["type"] for p in inf["premises"]) == ["amendment", "examiner_position"]  # no rule invented


PACK_034 = rules.DATA / "us-patent-prosecution-0.3.4.json"  # shipped only for tests of an older pack


def _older_pack(tmp_path):
    """The shipped 0.3.4 pack with conclusion taking no amendment and no held-in-abeyance scheme (as 0.3.3 was)."""
    pack = json.loads(PACK_034.read_text(encoding="utf-8"))
    pack["version"] = "0.3.3-like"
    pack["types"]["conclusion"]["requires"][0]["premises"]["types"].remove("amendment")
    del pack["schemes"]["held-in-abeyance"]
    pack["grounds"]["objection"]["schemes"].remove("held-in-abeyance")
    p = tmp_path / "older.json"
    p.write_text(json.dumps(pack), encoding="utf-8")
    return pack, p


def test_cure_switch_reads_the_loaded_pack(tmp_path):
    assert rules.PACK["version"] == "0.3.5"
    assert _compile.pack_takes_amendment_conclusion(rules.PACK) is True and _compile.cure_as_conclusion() is True
    pack, p = _older_pack(tmp_path)
    assert _compile.pack_takes_amendment_conclusion(pack) is False
    try:
        rules.use_pack(p)
        assert _compile.cure_as_conclusion() is False
    finally:
        rules.use_pack(None)
    assert _compile.cure_as_conclusion() is True


LEXPILE_ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not (LEXPILE_ROOT / "src" / "lexpile" / "validate.py").exists(), reason="Lexpile v0.3 absent")
def test_validator_on_a_cure_with_the_validator_in_use():
    """Pack 0.3.4 on: the cure compiles as a conclusion and the operator's validator reports nothing at draft; forced
    back to `argument` it has the old missing-premise (no rule exists for a cure)."""
    pytest.importorskip("jsonschema")
    if str(LEXPILE_ROOT / "src") not in sys.path:
        sys.path.insert(0, str(LEXPILE_ROOT / "src"))
    from lexpile.validate import validate
    use_judge(lambda q: Verdict(True, "ok", "stub"), name="stub")
    m = matter(rejections=OBJ, interpretations=[])
    doc = cure_response(m).compile()
    errs = [i.to_dict() for i in validate(doc, "draft").issues if i.severity == "error"]
    assert _compile.cure_as_conclusion() and errs == [], errs
    _compile.CURE_AS_CONCLUSION = False
    doc = cure_response(m).compile()
    errs = [i.to_dict() for i in validate(doc, "draft").issues if i.severity == "error"]
    assert [e["code"] for e in errs] == ["missing-premise"]


# ------------------------------------------------------------------ held in abeyance (operator ruling, 8 Dec 2026)
FORM = [{"id": "X1", "ground": "objection", "claims": [2],
         "items": [{"id": "o-1", "text": "Claim 2 is objected to for form.", "claims": [2]}]}]


def test_abeyance_is_a_pack_scheme_in_the_shipped_pack():
    assert rules.PACK["version"] == "0.3.5" and "held-in-abeyance" not in rules.NOT_IN_PACK
    s = rules.SCHEMES["held-in-abeyance"]
    assert s["pack"] == "0.3.5" and s["grounds"] == ("objection",)
    assert not [c for c in s["cq"] if c.get("untagged")]  # the 0.3.5 tag file covers every question
    assert {c["tag"] for c in s["cq"]} == {"test", "structural", "advice"}


def test_abeyance_refused_on_any_rejection():
    use_judge(lambda q: Verdict(True, "ok", "stub"), name="stub")
    m = matter(rejections=[{"id": "D1", "ground": "odp", "claims": [1, 2]},
                           {"id": "B1", "ground": "112b", "claims": [1],
                            "items": [{"id": "b-1", "text": "Claim 1 is unclear.", "claims": [1]}]}],
               interpretations=[])
    from lexpile.patentprosecution.officeaction import HoldInAbeyance
    rep = m.respond(lambda r: (r.answer(m.rejection("D1"), HoldInAbeyance()),
                               r.answer(m.rejection("B1"), HoldInAbeyance("b-1")))).check()
    hits = [i for i in rep.errors if i.code == "abeyance-not-allowed"]
    assert len(hits) == 2 and "MPEP 804, subsection I.B.1" in hits[0].message + hits[1].message
    assert "scheme-does-not-fit-ground" not in rep.codes()


@pytest.mark.skipif(not (LEXPILE_ROOT / "src" / "lexpile" / "validate.py").exists(), reason="Lexpile v0.3 absent")
def test_abeyance_compiles_to_the_pack_scheme_and_validates():
    pytest.importorskip("jsonschema")
    use_judge(lambda q: Verdict(True, "ok", "stub"), name="stub")
    from lexpile.patentprosecution.officeaction import HoldInAbeyance
    m = matter(rejections=FORM, interpretations=[])
    r = m.respond(lambda r: r.answer(m.rejection("X1"), HoldInAbeyance("o-1")))
    rep = r.check()
    assert rep.ok and "abeyance-requested" in rep.codes(), str(rep)
    doc = r.compile()
    inf = next(i for i in doc["inferences"] if i.get("scheme") == "held-in-abeyance")
    by = {x["id"]: x for x in doc["sentences"]}
    assert sorted(by[p]["type"] for p in inf["premises"]) == ["examiner_position", "rule"]
    assert by[inf["conclusion"]]["text"].startswith("Under 37 CFR 1.111(b), the position stated above may be held")  # lane OUTPUT
    assert doc["metadata"]["pack_file"]["version"] == rules.PACK_VERSION == "0.3.5"
    if str(LEXPILE_ROOT / "src") not in sys.path:
        sys.path.insert(0, str(LEXPILE_ROOT / "src"))
    from lexpile.validate import validate
    errs = [i.to_dict() for i in validate(doc, "draft").issues if i.severity == "error"]
    assert errs == [], errs


def test_abeyance_with_an_older_pack_is_an_unknown_scheme(tmp_path):
    use_judge(lambda q: Verdict(True, "ok", "stub"), name="stub")
    from lexpile.patentprosecution.officeaction import HoldInAbeyance
    _, p = _older_pack(tmp_path)
    try:
        rules.use_pack(p)
        assert "held-in-abeyance" not in rules.SCHEMES
        m = matter(rejections=FORM, interpretations=[])
        rep = m.respond(lambda r: r.answer(m.rejection("X1"), HoldInAbeyance("o-1"))).check()
        assert "unknown-scheme" in rep.codes()
    finally:
        rules.use_pack(None)
    assert "held-in-abeyance" in rules.SCHEMES


def test_certificate_pack_follows_use_pack(tmp_path):
    """Lane DRAFTFIX: the certificate's "pack" names the pack loaded now, not the one bound when response.py was
    imported."""
    use_judge(lambda q: Verdict(True, "ok", "stub"), name="stub")
    from lexpile.patentprosecution.officeaction import HoldInAbeyance
    pack, p = _older_pack(tmp_path)
    m = matter(rejections=FORM, interpretations=[])
    try:
        rules.use_pack(p)
        cert = m.respond(lambda r: r.answer(m.rejection("X1"), HoldInAbeyance("o-1"))).certificate("draft")
        assert cert["pack"]["version"] == "0.3.3-like" == rules.PACK["version"]
    finally:
        rules.use_pack(None)
    cert = m.respond(lambda r: r.answer(m.rejection("X1"), HoldInAbeyance("o-1"))).certificate("draft")
    assert cert["pack"]["version"] == "0.3.5" and cert["pack"]["sha256"] == rules.PACK["sha256"]

# ------------------------------------------------------------------ objection-traversed (pack 0.3.4, lane PACK)
DRAW = [{"id": "X1", "ground": "objection", "claims": [2],
         "items": [{"id": "d-1", "text": "The drawings must show the pin of claim 2 (37 CFR 1.83(a)).", "claims": [2]}]}]


def test_objection_traversed_needs_its_rule_and_names_drawings_show_only():
    use_judge(lambda q: Verdict(True, "ok", "stub"), name="stub")
    from lexpile.patentprosecution.officeaction import ObjectionTraversed
    m = matter(rejections=DRAW, interpretations=[])
    shown = Teaches(m.spec.cite("A lever 5 is pivoted at a pin 6", "[0010]"), "The pin 6 is described and shown")
    bare = m.respond(lambda r: r.answer(m.rejection("X1"), ObjectionTraversed("d-1", shown))).check()
    # lane OBJ: the missing rule is its own check, naming the pinned rules and the cure
    hit = [i for i in bare.errors if i.code == "objection-no-rule"]
    assert hit and "drawings-show" in hit[0].message and "cure" in hit[0].message
    assert "scheme-missing-premise" not in bare.codes()
    ruled = m.respond(lambda r: r.answer(m.rejection("X1"), ObjectionTraversed("d-1", shown, rules="drawings-show")))
    assert "scheme-missing-premise" not in ruled.check().codes()
    doc = ruled.compile(force=True)
    inf = next(i for i in doc["inferences"] if i.get("scheme") == "objection-traversed")
    by = {x["id"]: x for x in doc["sentences"]}
    assert "rule" in [by[p]["type"] for p in inf["premises"]]
