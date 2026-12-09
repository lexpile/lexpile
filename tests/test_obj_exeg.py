"""Lane OBJ, part C (8 December 2026): exegize fixes from lane EXEG's findings. A statement citing several places is
grounded and judged against all of them together; the causes of the malformed attacks the reader built (an
inference resting on one stated later, an unsourced assertion as a premise, an item named on a rejection that lists
none, a lead-in cut off before its quotation, reader fragments). No model is called: judges are stubs."""
from __future__ import annotations

from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import Matter, Verdict, use_judge, use_record
from lexpile.patentprosecution.officeaction import judge as J
from lexpile.patentprosecution.officeaction.exegize import EXEGIZE_PROMPT, exegize, places, prompt

ROOT = Path(__file__).parent.parent
MATTER = ROOT / "examples" / "hinge" / "matter.json"
LIFT = "the lid 14 is lifted off the base 10 for cleaning"
REMOVED = "whose lid can be removed entirely"


@pytest.fixture(autouse=True)
def clean():
    use_judge(None)
    use_record(None)
    yield
    use_judge(None)
    use_record(None)
    J.config.__dict__.pop("assumed_keys", None)


@pytest.fixture
def m():
    return Matter.from_json(MATTER)


def stub(words=LIFT, supports=True):
    seen = []

    def j(q):
        seen.append(q)
        if q.kind == "anchor":
            return Verdict(True, "anchor", "stub", value=words)
        if q.kind == "supports":
            return Verdict(supports, "stub reason", "stub")
        return Verdict(True, "ok", "stub")
    j.seen = seen
    return j


TWO = "Smith's lid comes off for cleaning and can be removed entirely (Smith, 5:3-8; see also Smith, 1:5-9)."
ITEM2 = {"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8", "quote": None,
         "text": "Smith's lid comes off for cleaning and can be removed entirely", "source": TWO}


def test_places_reads_every_place_a_statement_cites(m):
    pl = places(ITEM2, m.references["smith"], m)
    assert [w for _, w, _ in pl] == ["5:3-8", "1:5-9"]
    assert pl[0][2].startswith("[Smith, 5:3-8]") and pl[1][2].startswith("[Smith, 1:5-9]")
    one = dict(ITEM2, source="Smith's lid comes off (Smith, 5:3-8).")
    assert len(places(one, m.references["smith"], m)) == 1  # the same place twice is one place
    comp = dict(ITEM2, where="5:3-8, 1:5-9", source="Smith's lid comes off.")
    assert len(places(comp, m.references["smith"], m)) == 2  # a compound pinpoint: one place per run


def test_a_two_place_statement_is_grounded_and_judged_against_both_places_labelled(m):
    j = stub()
    use_judge(j)
    ex = exegize(TWO, m, lambda p: [ITEM2])
    a = next(q for q in j.seen if q.kind == "anchor")
    s = next(q for q in j.seen if q.kind == "supports")
    for q in (a, s):
        assert "PLACES CITED TOGETHER (2)" in q.shown
        assert "[Smith, 5:3-8]" in q.shown and "[Smith, 1:5-9]" in q.shown and REMOVED in q.shown
    g = ex.grades[0]
    assert g["places"] == ["Smith 5:3-8", "Smith 1:5-9"] and g["grade"] == "fair restatement"
    assert g["rates"] and "assumed" in g["rates"]
    assert J.config.assumed_keys.get(g["supports_key"])  # judgments taken at assumed rates (the hook)
    est = ex.estimate()
    assert est["multi_place_assumed"] == 1 and "multi-place" in est["status"]
    assert "judged against 2 places cited together" in ex.code


def test_an_anchor_at_the_second_place_is_at_a_cited_place_not_wrong_place(m):
    use_judge(stub(words=REMOVED))
    ex = exegize(TWO, m, lambda p: [ITEM2])
    g = ex.grades[0]
    assert g["grade"] == "fair restatement" and "1:5-9" in g["anchor_note"]
    assert "wrong-pinpoint" not in {i.code for i in ex.issues}


def test_a_single_pinpoint_supports_question_is_asked_exactly_as_before(m):
    """The measured configuration's question is unchanged: shown = the pincite's own labelled passage, and the
    judgment is not moved to assumed rates."""
    from lexpile.patentprosecution.officeaction import Pincite
    j = stub()
    use_judge(j)
    draft = "Smith teaches that its lid comes off for cleaning (Smith, 5:3-8)."
    item = dict(ITEM2, text="Smith's lid comes off for cleaning", source=draft)
    ex = exegize(draft, m, lambda p: [item])
    s = next(q for q in j.seen if q.kind == "supports")
    assert s.shown == Pincite(m.references["smith"], "5:3-8", LIFT).labelled
    a = next(q for q in j.seen if q.kind == "anchor")
    assert a.shown.startswith("[Smith, 5:3-8] To clean") and "PLACES" not in a.shown
    assert ex.grades[0]["places"] == [] and ex.grades[0]["rates"] is None
    assert not (getattr(J.config, "assumed_keys", {}) or {}).get(ex.grades[0]["supports_key"])


def test_a_lead_in_cut_off_before_its_quotation_is_the_quotation(m):
    j = stub()
    use_judge(j)
    draft = f"It reads: “{LIFT}” (Smith, 5:3-8)."
    item = {"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8", "quote": LIFT, "text": "It reads",
            "source": draft}
    ex = exegize(draft, m, lambda p: [item])
    g = ex.grades[0]
    assert g["grade"] == "exact quotation" and g["lead_in"] == "It reads"
    assert not [q for q in j.seen if q.kind == "supports"]  # the statement is the quotation: no judge asked


def test_a_longer_lead_in_is_completed_by_its_quotation(m):
    j = stub()
    use_judge(j)
    draft = f"For cleaning Smith says only “{LIFT}” (Smith, 5:3-8)."
    item = {"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8", "quote": LIFT,
            "text": "For cleaning Smith says only", "source": draft}
    exegize(draft, m, lambda p: [item])
    s = next(q for q in j.seen if q.kind == "supports")
    assert s.statement == f"For cleaning Smith says only “{LIFT}”"


def test_a_reader_fragment_is_a_bad_item_and_not_graded(m):
    use_judge(stub())
    draft = "Smith shows it (Smith, 5:3-8)."
    item = {"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8", "quote": None, "text": "Smith shows",
            "source": draft}
    ex = exegize(draft, m, lambda p: [item])
    assert ex.grades == [] and any(i.code == "bad-item" and "fragment" in i.message for i in ex.issues)


DRAFT3 = "Smith's lid comes off for cleaning (Smith, 5:3-8). So the lid is not hinged. Therefore Smith lacks a hinge."


def test_an_inference_resting_on_a_later_inference_is_built(m):
    items = [{"kind": "inference", "id": "I1", "conclusion": "Therefore Smith lacks a hinge.", "premises": ["I2"],
              "backing": None, "source": "Therefore Smith lacks a hinge."},
             {"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8", "quote": LIFT, "text": None,
              "source": "Smith's lid comes off for cleaning (Smith, 5:3-8)."},
             {"kind": "inference", "id": "I2", "conclusion": "So the lid is not hinged.", "premises": ["f1"],
              "backing": None, "source": "So the lid is not hinged."}]
    ex = exegize(DRAFT3, m, lambda p: items, ground=False)
    assert not [i for i in ex.issues if i.code == "bad-item"]
    assert "I1 = Inference('Therefore Smith lacks a hinge.', I2)" in ex.code


def test_an_unsourced_assertion_is_left_out_of_an_inference_not_fatal(m):
    draft = "Lids that come off are not hinged. Smith's lid comes off (Smith, 5:3-8). So Smith lacks a hinge."
    items = [{"kind": "asserted", "id": "a1", "text": "Lids that come off are not hinged",
              "source": "Lids that come off are not hinged."},
             {"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8", "quote": LIFT, "text": None,
              "source": "Smith's lid comes off (Smith, 5:3-8)."},
             {"kind": "inference", "id": "I1", "conclusion": "So Smith lacks a hinge.", "premises": ["a1", "f1"],
              "backing": None, "source": "So Smith lacks a hinge."},
             {"kind": "attack", "rejection": "rej-102", "argument": "Argue", "scheme": "no-anticipation-missing-element",
              "element": "1.c", "facts": ["I1"], "source": "So Smith lacks a hinge."}]
    ex = exegize(draft, m, lambda p: items, ground=False)
    assert not [i for i in ex.issues if i.code == "bad-item"]
    assert any(i.code == "fact-left-out" and "no source" in i.message for i in ex.issues)
    assert ex.response.attacks  # the attack resting on the inference is built


def test_an_item_named_on_a_rejection_that_lists_none_is_ignored_when_an_element_is_given(m):
    draft = "Smith lacks a hinge."
    items = [{"kind": "absent", "id": "ab1", "ref": "smith", "what": "a hinge", "terms": ["hinge"], "source": draft},
             {"kind": "attack", "rejection": "rej-102", "argument": "Argue", "scheme": "no-anticipation-missing-element",
              "element": "1.c", "item": "T1", "facts": ["ab1"], "source": draft}]
    ex = exegize(draft, m, lambda p: items, ground=False)
    assert not [i for i in ex.issues if i.code == "bad-item"] and ex.response.attacks


def test_the_reading_prompt_says_what_each_field_takes(m):
    p = prompt("draft", m)
    assert EXEGIZE_PROMPT == "patents-exegize/0.3"
    assert "never an asserted item" in p and "omit it when the rejection lists none" in p
    assert "rest on at least one absent fact" in p and "never a lead-in cut off" in p
    assert "every pinpoint the sentence cites" in p
