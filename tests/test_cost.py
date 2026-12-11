"""Lane COST: amendment cost and allowable claims taken in full, computed by code and reported only (9 Dec 2026)."""
from __future__ import annotations

import copy
import importlib
import json
import sys
from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import CureByAmendment, Matter, lenient, use_judge
from lexpile.patentprosecution.officeaction import cost as C

ROOT = Path(__file__).resolve().parent.parent
HINGE = ROOT / "examples" / "hinge" / "matter.json"


@pytest.fixture(autouse=True)
def no_judge():
    use_judge(None)
    yield
    use_judge(None)


def hinge(claims=None, rejections=None, statuses=None) -> Matter:
    """The hinge matter (claim 1; 2 and 3 depend from 1; 4 from 3), with optional changes."""
    d = json.loads(HINGE.read_text(encoding="utf-8"))
    for r in d["references"] + [d["spec"]]:
        r["text_file"] = str(HINGE.parent / r["text_file"])
    by = {c["number"]: c for c in d["claims"]}
    for n, ch in (claims or {}).items():
        by[n].update(ch)
    for n, st in (statuses or {}).items():
        by[n]["status"] = st
    if rejections is not None:
        d["rejections"] = rejections
    return Matter.from_dict(copy.deepcopy(d))


def support(m):
    return m.spec.cite("defines a pivot axis A", "[0041]")


def test_words_added_from_the_description():
    m = hinge()
    r = m.respond(lambda r: r.amend(1, add="a pivot axis A", support=support(m)))
    c = r.amendment_cost()
    one = c["claims"][1]
    assert one["amended"] and one["words_examined"] == len(C.words(m.claims[1].text))
    assert (one["words_added"], one["words_deleted"]) == (4, 0)
    assert one["words_amended"] == one["words_examined"] + 4
    assert one["elements"]["added"] == ["1.+1"]
    p = one["added_text"][0]
    assert p["source"] == C.DESCRIPTION and p["support"].endswith("[0041]")
    assert one["source"] == C.DESCRIPTION
    assert c["rejections"]["rej-102"]["independent_claims"] == [1]
    assert c["rejections"]["rej-102"]["words_added"] == 4
    assert c["response"]["independent_claims_amended"] == [1] and c["response"]["words_added"] == 4


def test_added_words_with_no_support_are_undetermined():
    m = hinge()
    r = m.respond(lambda r: r.amend(1, add="a pivot axis A"))
    p = r.amendment_cost()["claims"][1]["added_text"][0]
    assert p["source"] == C.UNDETERMINED and "no support pinpoint" in p["reason"]


def test_dependent_claim_pulled_up_in_full():
    m = hinge()
    for how in (dict(add="the lid is transparent"), dict(incorporate=2)):
        r = m.respond(lambda r: r.amend(1, **how))
        one = r.amendment_cost()["claims"][1]
        p = one["added_text"][0]
        assert p["source"] == C.DEP_FULL and p["from_claim"] == 2, how
        ia = p["in_action"]
        assert ia["indicated"] == "rejected" and ia["rejections"] == ["rej-102"]
        assert ia["same_references_as_base"] is True and ia["references"] == ["smith"]
        assert one["words_added"] == 4
    assert r.amendment_cost()["response"]["claims_cancelled"] == [2]  # incorporation cancels claim 2


def test_dependent_claim_pulled_up_in_part():
    m = hinge(claims={3: {"elements": {"a": "the hinge defines a pivot axis",
                                       "b": "parallel to a rear edge of the base"}}})
    r = m.respond(lambda r: r.amend(1, add="the hinge defines a pivot axis"))
    c = r.amendment_cost()
    p = c["claims"][1]["added_text"][0]
    assert p["source"] == C.DEP_PART and p["from_claim"] == 3
    assert p["elements_taken"] == ["3.a"] and p["elements_missing"] == ["3.b"]
    ia = p["in_action"]
    assert ia["references"] == ["jones"] and ia["base_references"] == ["smith"]
    assert ia["same_references_as_base"] is False
    text = "\n".join(C.amendment_lines(c))
    assert "claim 3 in part, missing 3.b (rejected in rej-103; references differ from claim 1)" in text


def test_allowable_dependent_with_intervening_claim_taken_in_full():
    rejs = [{"id": "rej-102", "ground": "102", "claims": [1, 2], "references": ["smith"]},
            {"id": "rej-103", "ground": "103", "claims": [3], "references": ["jones"]}]
    m = hinge(rejections=rejs, statuses={4: "objected-allowable"})
    both = m.respond(lambda r: (r.amend(1, incorporate=3), r.amend(1, incorporate=4)))
    al = both.amendment_cost()["allowable"]
    assert al["indicated_allowable"] == [4]
    x = al["claims"][1]
    assert x["result"] == C.FULL and x["allowable_claim"] == 4 and x["intervening"] == [3] and x["into"] == 1
    assert al["every_rejected_independent_took_allowable_in_full"] is True
    # the same words written in by hand count too
    words = m.respond(lambda r: r.amend(1, add="the hinge defines a pivot axis parallel to a rear edge of the base; "
                                               "a spring biasing the lid toward an open position"))
    assert words.amendment_cost()["allowable"]["claims"][1]["result"] == C.FULL
    # without the intervening claim: in part, naming what is missing
    part = m.respond(lambda r: r.amend(1, incorporate=4)).amendment_cost()["allowable"]
    assert part["claims"][1]["result"] == C.PART
    assert [e["element"] for e in part["claims"][1]["missing"]] == ["3.a"]
    assert part["every_rejected_independent_took_allowable_in_full"] is False
    # the dependent taken in: the action indicated it allowable
    p = both.amendment_cost()["claims"][1]["added_text"][1]
    assert p["from_claim"] == 4 and p["in_action"]["indicated"] == "allowable"
    assert "claim 4 in full (indicated allowable (objected-allowable))" in "\n".join(
        C.amendment_lines(both.amendment_cost()))
    # untouched: not taken
    none = m.respond(lambda r: None).amendment_cost()["allowable"]
    assert none["claims"][1]["result"] == C.NOT_TAKEN


def test_nothing_amended():
    m = hinge()
    r = m.respond(lambda r: None)
    c = r.amendment_cost()
    one = c["claims"][1]
    assert not one["amended"] and one["source"] == C.NONE and (one["words_added"], one["words_deleted"]) == (0, 0)
    assert one["words_amended"] == one["words_examined"]
    t = c["response"]
    assert t["independent_claims_amended"] == [] and t["claims_cancelled"] == [] and t["claims_added"] == []
    assert t["dependent_claims_repointed"] == []
    assert c["allowable"]["claims"][1]["result"] == C.NO_ALLOWABLE_ACTION
    assert c["allowable"]["every_rejected_independent_took_allowable_in_full"] is False
    text = "\n".join(C.amendment_lines(c))
    assert text.splitlines()[0].startswith("  AMENDMENT (computed by code, not judged; not a forecast)")
    assert "do not predict the examiner" in text and "not yet published" in text
    assert "independent claims not amended: claim 1" in text


def test_new_independent_claim():
    rejs = [{"id": "rej-102", "ground": "102", "claims": [1, 2], "references": ["smith"]},
            {"id": "rej-103", "ground": "103", "claims": [3], "references": ["jones"]}]
    m = hinge(rejections=rejs, statuses={4: "objected-allowable"})
    text = ("A container comprising: a base; a lid; a hinge pivotally coupling the lid to the base, wherein the hinge "
            "defines a pivot axis parallel to a rear edge of the base; and a spring biasing the lid toward an open "
            "position.")
    els = {"a": "a base", "b": "a lid", "c": "a hinge pivotally coupling the lid to the base",
           "d": "the hinge defines a pivot axis parallel to a rear edge of the base",
           "e": "a spring biasing the lid toward an open position"}
    r = m.respond(lambda r: r.add_claim(5, text, None, els, support=support(m)))
    c = r.amendment_cost()
    five = c["claims"][5]
    assert five["new"] and five["words_examined"] == 0 and five["words_added"] == len(C.words(text))
    assert five["elements"]["added"] == ["5.a", "5.b", "5.c", "5.d", "5.e"]
    assert five["contains_every_element_of_examined_claims"] == [1, 3, 4]
    assert c["response"]["new_independent_claims"] == [5] and c["response"]["claims_added"] == [5]
    x = c["allowable"]["claims"][1]
    assert x["result"] == C.FULL and x["into"] == 5  # a rewrite in independent form counts


def test_formal_only_and_repointed():
    rejs = [{"id": "rej-102", "ground": "102", "claims": [1, 2], "references": ["smith"]},
            {"id": "B", "ground": "112b", "claims": [1],
             "items": [{"id": "b-1", "text": "Claim 1: \"pivotally coupling\" is unclear.", "claims": [1]}]}]
    m = hinge(rejections=rejs)

    def s(r):
        a = r.amend(1, replace=("pivotally coupling", "pivotally connecting"))
        r.answer(m.rejection("B"), CureByAmendment("b-1", a))
        r.depend(4, 1)
    r = m.respond(s)
    c = r.amendment_cost()
    one = c["claims"][1]
    assert one["source"] == C.FORMAL and one["added_text"][0]["answers"] == ["B"]
    assert (one["words_added"], one["words_deleted"]) == (1, 1)
    assert one["elements"]["changed"] == [{"from": "1.c", "to": "1.c'"}]
    assert c["response"]["dependent_claims_repointed"] == [{"claim": 4, "from": 3, "to": 1}]


def test_reported_in_report_certificate_and_compiled_metadata_and_gates_nothing(monkeypatch):
    m = hinge()
    r = m.respond(lambda r: r.amend(1, add="a pivot axis A", support=support(m)))
    rep = r.check()
    assert rep.confidence["amendment"]["claims"][1]["words_added"] == 4
    assert C.TITLE in str(rep)
    # the same issues, in the same order, with the computation switched off: it raises and gates nothing
    from lexpile.patentprosecution.officeaction import response as R
    monkeypatch.setattr(R.Response, "amendment_cost", lambda self: {})
    off = r.check()
    assert [(i.code, i.severity, i.message) for i in off.issues] == [(i.code, i.severity, i.message)
                                                                     for i in rep.issues]
    assert off.ok == rep.ok and C.TITLE not in str(off)
    monkeypatch.undo()
    cert = r.certificate("draft")
    assert cert["amendment"]["response"]["words_added"] == 4
    doc = r.compile(force=True)
    assert doc["metadata"]["confidence"]["amendment"]["claims"][1]["words_added"] == 4


def _drafted(case: str):
    sys.path.insert(0, str(ROOT / "examples"))
    with lenient():
        mod = importlib.import_module(f"drafted_{case}_response")
    return mod.r


def test_real_18746849_claims_7_14_20_into_1_8_15():
    r = _drafted("18746849")
    c = r.amendment_cost()
    for base, dep in ((1, 7), (8, 14), (15, 20)):
        x = c["claims"][base]
        assert x["amended"] and x["source"] == C.DEP_FULL
        p = x["added_text"][0]
        assert p["from_claim"] == dep and p["elements_missing"] == []
        ia = p["in_action"]
        assert ia["indicated"] == "rejected" and ia["rejections"] == ["R1", "R2"]
        assert ia["same_references_as_base"] is True
    assert c["response"]["claims_cancelled"] == [7, 14, 20]
    assert c["allowable"]["indicated_allowable"] == []
    assert all(x["result"] == C.NO_ALLOWABLE_ACTION for x in c["allowable"]["claims"].values())
    text = "\n".join(C.amendment_lines(c))
    assert "claim 7 in full (rejected in R1, R2; same references as claim 1)" in text
    assert "no allowable claim indicated in the action (rejected independent claims 1, 8, 15)" in text


def test_real_18792139_claims_3_and_4_into_1():
    r = _drafted("18792139")
    c = r.amendment_cost()
    one = c["claims"][1]
    assert [p["from_claim"] for p in one["added_text"]] == [3, 4]
    assert all(p["source"] == C.DEP_FULL and p["in_action"]["indicated"] == "rejected"
               and p["in_action"]["rejections"] == ["R2"] and p["in_action"]["same_references_as_base"]
               for p in one["added_text"])
    assert one["elements"]["added"] == ["3.a", "3.b", "4.a"]
    t = c["response"]
    assert t["claims_cancelled"] == [3, 4]
    assert [x["claim"] for x in t["dependent_claims_repointed"]] == [5, 6, 8]
    assert c["allowable"]["claims"][1]["result"] == C.NO_ALLOWABLE_ACTION
