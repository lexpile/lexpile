from datetime import date
from pathlib import Path

import pytest

import lexpile.patentprosecution.officeaction
from lexpile.patentprosecution.officeaction import (Absent, Asserted, ByAmendment, DefeatsReference, DoesNotCompile, Evidence,
                     ExaminerSays, Matter, Mischaracterized, MissingElement, MissingLimitation,
                     NoRationale, NotSupported, QuoteNotFound, Teaches, TeachesAway, Verdict, lenient,
                     use_judge)
from lexpile.patentprosecution.officeaction import estimators, judge, rules
from lexpile.patentprosecution.officeaction.model import locator

MATTER = Path(__file__).parent.parent / "examples" / "hinge" / "matter.json"


SHIPPED_VERIFIED = dict(rules.VERIFIED)


@pytest.fixture(autouse=True)
def clean():
    use_judge(None)
    estimators.clear()
    rules.VERIFIED.clear()
    yield
    use_judge(None)
    estimators.clear()
    rules.VERIFIED.clear()
    rules.VERIFIED.update(SHIPPED_VERIFIED)


@pytest.fixture
def m():
    return Matter.from_json(MATTER)


@pytest.fixture
def k(m):
    """Handy names for the example matter."""
    class K:
        smith, jones = m.references["smith"], m.references["jones"]
        r102, r103 = m.rejection("rej-102"), m.rejection("rej-103")
        hinge = m.claims[1].element("hinge")
        axis = m.claims[3].element("pivot axis")
        spring = m.claims[4].element("spring")
    K.no_hinge = Absent(K.smith, "any hinge or other pivotal coupling between the lid and the base",
                        terms=("hinge", "pivot"))
    K.lifts = Teaches(K.smith.cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"),
                      "Smith's lid is lifted off the base for cleaning")
    K.support = m.spec.cite("defines a pivot axis A", "[0041]")
    return K


def good(k, r):
    r.attack(k.r102, MissingElement(k.hinge, k.no_hinge))
    r.attack(k.r103, DefeatsReference(k.lifts))


# ------------------------------------------------------------ locators
def test_locators():
    assert locator("4:10-25") == {"scheme": "col-line", "col": 4, "lines": "10–25"}
    assert locator("[0034]") == {"scheme": "paragraph", "para": "[0034]"}
    assert locator("p. 3") == {"scheme": "page", "page": "3"}
    assert locator("§2143.01") == {"scheme": "section", "section": "2143.01"}
    assert locator("Fig. 2") == {"scheme": "pinpoint", "text": "Fig. 2"}


# ------------------------------------------------------------ pincites
def test_pincite_found_at_pinpoint(k):
    c = k.smith.cite("The latch 22 is a sliding catch", "4:10-25")
    assert c.status == "verified"
    assert c.link()["quote"] == "The latch 22 is a sliding catch"


def test_pincite_ignores_typography(k):
    assert k.smith.cite("the  lid 14 is lifted off\nthe base 10", "5:3-8").status == "verified"


def test_pincite_missing_quote_raises(k):
    with pytest.raises(QuoteNotFound, match="do not appear"):
        k.smith.cite("the lid pivots on a hinge", "4:10-25")


def test_pincite_right_words_wrong_place_raises(k):
    with pytest.raises(QuoteNotFound, match="not at 2:5-10"):
        k.smith.cite("The latch 22 is a sliding catch", "2:5-10")


def test_pincite_lenient_records_failure(k):
    with lenient():
        c = k.smith.cite("the lid pivots on a hinge", "4:10-25")
    assert c.status == "failed"


def test_pincite_without_text_is_unchecked():
    ref = lexpile.patentprosecution.officeaction.Reference("x", "X")
    assert ref.cite("anything", "1:1-2").status == "unchecked"


def test_functional_form(k):
    assert lexpile.patentprosecution.officeaction.pincite(k.smith, "sliding catch", "4:10-25").status == "verified"


# --------------------------------------------------------------- judge
def test_judge_rejects_fact_as_compile_error(k):
    use_judge(lambda q: Verdict(False, "the passage says nothing about cleaning", "stub"))
    with pytest.raises(NotSupported, match="nothing about cleaning"):
        Teaches(k.smith.cite("sliding catch", "4:10-25"), "Smith's lid is removed for cleaning")


def test_judge_pass_is_only_a_hunch(k):
    use_judge(lambda q: Verdict(True, "yes", "stub"))
    assert Teaches(k.smith.cite("sliding catch", "4:10-25"), "Smith's latch slides").status == "hunch"


def test_judge_sees_the_passage_not_just_the_quote(k):
    seen = []
    use_judge(lambda q: (seen.append(q), Verdict(True))[1])
    Teaches(k.smith.cite("sliding catch", "4:10-25"), "Smith's latch slides")
    assert "engages a slot in the lid 14" in seen[0].shown and seen[0].kind == "supports"


def test_a_fact_is_judged_once_and_reused(m, k):
    calls = []
    use_judge(lambda q: (calls.append(q.kind), Verdict(True))[1])
    f = Teaches(k.smith.cite("sliding catch", "4:10-25"), "Smith's latch slides")
    Teaches(k.smith.cite("sliding catch", "4:10-25"), "Smith's latch slides")  # same question: cached
    for _ in range(3):
        m.respond(lambda r: r.attack(k.r103, DefeatsReference(f))).check()
    assert calls.count("supports") == 1
    assert calls.count("sufficient") == 1


def test_judge_cache_file(tmp_path, k):
    path = tmp_path / "judgments.json"
    use_judge(lambda q: Verdict(True, "ok", "stub"), cache=path)
    Teaches(k.smith.cite("sliding catch", "4:10-25"), "Smith's latch slides")
    assert path.exists()
    use_judge(lambda q: pytest.fail("should have come from the cache"), cache=path)
    Teaches(k.smith.cite("sliding catch", "4:10-25"), "Smith's latch slides")


def test_judge_finds_argument_insufficient(m, k):
    def stub(q):
        if q.kind == "sufficient" and "defeats" in q.label:
            assert any("technical" in r for r in q.rubric)  # the scheme's critical questions are passed
            return Verdict(False, "removing a lid is a matter of convenience, not operation", "stub")
        return Verdict(True)
    use_judge(stub)
    lifts = Teaches(k.smith.cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"), "Smith's lid lifts off")
    rep = m.respond(lambda r: (r.attack(k.r102, MissingElement(k.hinge, k.no_hinge)),
                               r.attack(k.r103, DefeatsReference(lifts)))).check()
    assert "insufficient-argument" in rep.codes()
    rode = [s for s in rep.standing if s.rejection == "rej-103"]  # lane INFER: claims 3-4 of rej-103 ride on the hinge argument made in rej-102 (rej-103 builds on it)
    assert rode and all(s.overcome and "(through claim 1)" in s.by for s in rode)


def test_error_inside_a_strategy_is_recorded(m, k):
    def bad(r):
        r.attack(k.r102, Mischaracterized(k.hinge, Teaches(k.smith.cite("the latch is a hinge", "4:10-25"), "x")))
    resp = m.respond(bad)
    rep = resp.check()
    assert "does-not-compile" in rep.codes() and not rep.ok
    with pytest.raises(DoesNotCompile):
        resp.compile()


# -------------------------------------------------------------- checks
def test_good_response_compiles(m, k):
    rep = m.respond(lambda r: good(k, r)).check()
    assert rep.ok and all(s.overcome for s in rep.standing)
    assert {(s.rejection, s.claim) for s in rep.standing} == {
        ("rej-102", 1), ("rej-102", 2), ("rej-103", 3), ("rej-103", 4)}


def test_dependents_ride_on_the_parent(m, k):
    rep = m.respond(lambda r: good(k, r)).check()
    two = next(s for s in rep.standing if s.claim == 2)
    assert "through claim 1" in two.by


def test_unanswered_rejection(m, k):
    rep = m.respond(lambda r: r.attack(k.r103, DefeatsReference(k.lifts))).check()
    assert {"rejection-unanswered", "claim-still-rejected"} <= rep.codes()
    rep = m.respond(lambda r: None).check()
    msg = next(i.message for i in rep.issues if i.code == "rejection-unanswered" and i.rejection == "rej-103")
    assert "it leans on rej-102" in msg and "cites nothing new for that element" in msg  # what answer is expected


def test_argument_of_the_wrong_kind_for_the_ground(m, k):
    rep = m.respond(lambda r: (r.attack(k.r102, TeachesAway(k.lifts)),
                               r.attack(k.r103, MissingElement(k.hinge, k.no_hinge)))).check()
    assert [i.code for i in rep.errors].count("scheme-does-not-fit-ground") == 2


def test_combination_cannot_be_answered_one_reference_at_a_time(m, k):
    one = m.respond(lambda r: r.attack(k.r103, MissingLimitation(k.hinge, [k.no_hinge]))).check()
    assert "attacks-references-individually" in one.codes()
    with lenient():
        both = [k.no_hinge, Absent(k.jones, "any hinge", terms=("hinge",))]
    rep = m.respond(lambda r: r.attack(k.r103, MissingLimitation(k.hinge, both))).check()
    assert "attacks-references-individually" not in rep.codes()
    assert all(s.overcome for s in rep.standing if s.rejection == "rej-103")


def test_arguing_a_feature_that_is_not_claimed(m, k):
    # the spring is in claim 4 only; claims 1-2 are the ones under the 102 rejection
    rep = m.respond(lambda r: r.attack(k.r102, MissingElement(k.spring, Absent(k.smith, "a spring")))).check()
    assert "unclaimed-feature" in rep.codes()


def test_fact_about_the_wrong_reference(m, k):
    jones_fact = Teaches(k.jones.cite("A spring 30 urges the cover 12", "[0025]"), "Jones has a spring")
    rep = m.respond(lambda r: r.attack(k.r102, Mischaracterized(k.hinge, jones_fact))).check()
    assert "wrong-reference" in rep.codes()


def test_disputing_a_different_passage_is_flagged(m, k):
    rep = m.respond(lambda r: r.attack(k.r102, Mischaracterized(k.hinge, k.lifts))).check()
    assert "different-passage" in {i.code for i in rep.warnings}


def test_reference_outside_the_record(m, k):
    stray = lexpile.patentprosecution.officeaction.Reference("brown", "Brown", text="Brown has no hinge.")
    rep = m.respond(lambda r: r.attack(k.r102, MissingElement(k.hinge, Absent(stray, "a hinge")))).check()
    assert {"reference-not-of-record", "wrong-reference"} <= rep.codes()


def test_absence_claim_against_text_that_contains_the_term(m, k):
    rep = m.respond(lambda r: r.attack(k.r103, MissingLimitation(k.axis, [
        Absent(k.smith, "a pivot axis", terms=("pivot axis",)),
        Absent(k.jones, "a pivot axis", terms=("pivot axis",))]))).check()
    hits = [i for i in rep.warnings if i.code == "absence-term-found"]
    assert len(hits) == 1 and "Jones" in hits[0].message


def test_absence_contradicted_by_the_responses_own_quote(m, k):
    quote = Teaches(k.jones.cite("defines a pivot axis about which the cover 12 rotates", "[0021]"),
                    "Jones's rod defines a pivot axis")
    rep = m.respond(lambda r: (
        r.attack(k.r103, TeachesAway(quote)),
        r.attack(k.r103, MissingLimitation(k.axis, [Absent(k.smith, "a pivot axis", terms=("pivot axis",)),
                                                   Absent(k.jones, "a pivot axis", terms=("pivot axis",))])))).check()
    assert "absence-contradicted" in rep.codes()


def test_unsourced_assertion_is_flagged(m, k):
    rep = m.respond(lambda r: r.attack(k.r103, DefeatsReference(
        k.lifts, Asserted("A lid on a fixed rod cannot be lifted off")))).check()
    assert "unsupported-assertion" in {i.code for i in rep.warnings}
    assert "unsupported-assertion" in {i.code for i in m.respond(lambda r: r.attack(k.r103, DefeatsReference(
        k.lifts, Asserted("A lid on a fixed rod cannot be lifted off")))).check("file").errors}


# ---------------------------------------------------------- amendments
def test_pulling_up_a_rejected_claim_does_not_answer_its_rejection(m, k):
    def s(r):
        a = r.amend(1, incorporate=3, support=k.support)
        r.attack(k.r102, ByAmendment(a, absent=[Absent(k.smith, "a pivot axis", terms=("pivot axis",))]))
        r.attack(k.r103, ByAmendment(a, acknowledged=ExaminerSays("Smith does not disclose a pivot axis", "4")))
    resp = m.respond(s)
    rep = resp.check()
    assert resp.cancelled == {3} and resp.parent(4) == 1
    assert resp.live_claims(k.r103) == [1, 4]  # claim 1 now carries claim 3's rejection
    assert all(s.overcome for s in rep.standing if s.rejection == "rej-102")
    still = [i for i in rep.errors if i.code == "claim-still-rejected"]
    assert len(still) == 1 and "already applied" in still[0].message


def test_pull_up_plus_argument_compiles(m, k):
    def s(r):
        a = r.amend(1, incorporate=3, support=k.support)
        r.attack(k.r102, ByAmendment(a, absent=[Absent(k.smith, "a pivot axis", terms=("pivot axis",))]))
        r.attack(k.r103, DefeatsReference(k.lifts))
    assert m.respond(s).check().ok


def test_new_wording_needs_support_and_an_argument(m, k):
    def s(r):
        r.amend(1, add="wherein the hinge is a living hinge")
        r.attack(k.r103, DefeatsReference(k.lifts))
    rep = m.respond(s).check()
    assert "amendment-unsupported" in rep.codes()
    msg = next(i.message for i in rep.errors if i.code == "claim-still-rejected")
    assert "nothing shows how the amendment avoids" in msg


def test_new_wording_distinguished(m, k):
    def s(r):
        a = r.amend(1, add="wherein the hinge defines a pivot axis A", support=k.support)
        r.attack(k.r102, ByAmendment(a, absent=[Absent(k.smith, "a pivot axis", terms=("pivot axis",))]))
        r.attack(k.r103, DefeatsReference(k.lifts))
    assert m.respond(s).check().ok


def test_amendment_support_must_exist_in_the_application(m):
    with pytest.raises(QuoteNotFound):
        m.spec.cite("the hinge is a living hinge", "[0041]")


def test_bad_incorporation(m, k):
    rep = m.respond(lambda r: r.amend(3, incorporate=1, support=k.support)).check()
    assert "bad-incorporation" in rep.codes()


def test_cancelling_a_parent_strands_its_dependents(m, k):
    rep = m.respond(lambda r: r.cancel(3)).check()
    assert "depends-on-cancelled" in rep.codes()


def test_amending_after_final_warns(m, k):
    m.final = True
    def s(r):
        a = r.amend(1, add="wherein the hinge defines a pivot axis A", support=k.support)
        r.attack(k.r102, ByAmendment(a, absent=[Absent(k.smith, "a pivot axis")]))
    assert "after-final-amendment" in m.respond(s).check().codes()


# ----------------------------------------------- checks on the action
def test_audit_of_the_example_is_clean(m):
    assert m.audit() == []


def test_audit_finds_gaps_in_the_action(m, k):
    k.r102.mappings = [mp for mp in k.r102.mappings if mp.element is not k.hinge]
    k.r103.rationale = None
    m.effective_filing_date = date(2020, 1, 1)
    codes = [i.code for i in m.audit()]
    assert "unmapped-element" in codes and "no-rationale-recorded" in codes and "reference-date" in codes


def test_audit_catches_an_element_that_is_not_claim_wording(m):
    m.claims[1].elements[0].text = "a sturdy base"
    assert "element-not-in-claim" in [i.code for i in m.audit()]


# ---------------------------------------------- compiled document
# What the us-patent-prosecution pack (0.3.4, unchanged for these in 0.3.5) requires of each scheme and type
# emitted here, copied from the pack for this test.
SCHEME_SLOTS = {
    "no-anticipation-missing-element": (["rule", "claim_language"], ["absence"]),
    "no-anticipation-mischaracterized": (["rule", "claim_language", "examiner_position", "fact"], []),
    "no-obviousness-missing-limitation": (["rule", "claim_language"], ["absence|examiner_position"]),
    "no-rationale-to-combine": (["rule", "examiner_position"], []),
    "combination-defeats-reference": (["rule", "examiner_position", "fact"], []),
    "teaching-away": (["rule", "fact"], []),
    "distinguished-by-amendment": (["rule", "amendment"], ["absence|examiner_position"]),
    "allowable-by-dependency": (["conclusion", "claim_language"], []),
}
SUPPORT_KINDS = {
    "examiner_position": {"office_action"}, "rule": {"statute", "regulation", "mpep", "case"},
    "claim_language": {"claims"}, "amendment": {"application"},
    "fact": {"prior_art", "application", "office_action", "declaration"},
    "absence": {"prior_art", "application", "office_action", "declaration"},
}
PREMISE_TYPES = {
    "conclusion": {"argument", "procedural", "conclusion", "amendment"}, "request": {"conclusion"},  # 0.3.4: amendment
}  # 0.3.5 also lets a conclusion rest on examiner_position + fact/claim_language (record correction); not used here


def conforms(doc):
    sent = {s["id"]: s for s in doc["sentences"]}
    kinds = {s["id"]: s["kind"] for s in doc["sources"]}
    sections = {s["id"] for s in doc["sections"]}
    by_conclusion = {}
    for inf in doc["inferences"]:
        by_conclusion.setdefault(inf["conclusion"], []).append(inf)
        for ref in [inf["conclusion"], *inf["premises"], *inf.get("side_premises", [])]:
            assert ref in sent
        if "scheme" in inf:
            need, side = SCHEME_SLOTS[inf["scheme"]]
            have = [sent[p]["type"] for p in inf["premises"]]
            have_side = [sent[p]["type"] for p in inf.get("side_premises", [])]
            for t in need:
                assert t in have, (inf["scheme"], t, have)
            for t in side:
                assert set(t.split("|")) & set(have_side), (inf["scheme"], t, have_side)
    for s in doc["sentences"]:
        assert s["section"] in sections
        t = s["type"]
        if t in SUPPORT_KINDS and s.get("declaration") != "needs_support":
            assert s["support"], s
            for link in s["support"]:
                assert kinds[link["source"]] in SUPPORT_KINDS[t], s
                if t == "absence":
                    assert link["whole_source"] and link["search"]["method"]
                else:
                    assert link["locator"]["scheme"]
                if t == "claim_language":
                    assert link["quote"]
        if t in ("argument", "conclusion", "request"):
            assert "support" not in s and s["id"] in by_conclusion, s
        if t == "argument":
            ok = [i for i in by_conclusion[s["id"]] if "rule" in [sent[p]["type"] for p in i["premises"]]
                  and len(i["premises"]) >= 2]
            assert ok, s
        if t in PREMISE_TYPES:
            assert any(sent[p]["type"] in PREMISE_TYPES[t] for i in by_conclusion[s["id"]] for p in i["premises"])
        for c in s.get("challenges", []):
            assert sent[c]["type"] == "examiner_position"
    resolved = {i for s in doc["sentences"] for i in s.get("resolves", [])}
    return resolved


def test_compiled_document_meets_the_pack(m, k):
    doc = m.respond(lambda r: good(k, r), name="argue").compile()
    assert doc["lexpile"] == "0.3" and doc["pack"] == "us-patent-prosecution@0.3"
    assert conforms(doc) == {"rej-102", "rej-103"}
    assert len({s["id"] for s in doc["sentences"]}) == len(doc["sentences"])
    quoted = next(s for s in doc["sentences"] if s["type"] == "fact")
    assert quoted["support"][0]["verification"]["status"] == "verified"
    assert quoted["support"][0]["quote"] == "the lid 14 is lifted off the base 10 for cleaning"


def test_every_argument_kind_compiles_to_its_scheme(m, k):
    with lenient():
        no_axis = [Absent(k.smith, "a pivot axis", terms=("pivot axis",)), Absent(k.jones, "a parallel pivot axis")]
    latch = Teaches(k.smith.cite("The latch 22 is a sliding catch", "4:10-25"), "Smith's latch 22 is a sliding catch")
    def s(r):
        a = r.amend(1, add="wherein the hinge defines a pivot axis A", support=k.support)
        r.attack(k.r102, MissingElement(k.hinge, k.no_hinge))
        r.attack(k.r102, Mischaracterized(k.hinge, latch))
        r.attack(k.r102, ByAmendment(a, absent=[no_axis[0]]))
        r.attack(k.r103, MissingLimitation(k.axis, no_axis))
        r.attack(k.r103, TeachesAway(k.lifts))
        r.attack(k.r103, DefeatsReference(k.lifts, Asserted("A lid on a fixed rod cannot be lifted off")))
        r.attack(k.r103, NoRationale("it gives no reason to give up a removable lid"))
        r.attack(k.r103, ByAmendment(a, acknowledged=ExaminerSays("Smith does not disclose a pivot axis", "4")))
    doc = m.respond(s, name="everything").compile()
    assert conforms(doc) == {"rej-102", "rej-103"}
    assert {i["scheme"] for i in doc["inferences"] if "scheme" in i} == set(SCHEME_SLOTS)
    mapped = next(x for x in doc["sentences"] if x.get("attrs"))
    assert mapped["attrs"] == {"mapping": "mischaracterized"}
    gap = next(x for x in doc["sentences"] if x.get("declaration") == "needs_support")
    assert gap["type"] == "fact" and "support" not in gap
    assert doc["sections"][0]["id"] == "amendments"


def test_a_partly_answered_rejection_is_not_marked_resolved(m, k):
    doc = m.respond(lambda r: r.attack(k.r103, DefeatsReference(k.lifts))).compile(force=True)
    assert conforms(doc) == {"rej-103"}
    assert doc["metadata"]["compiled_with_errors"] is True


def test_judgments_are_written_to_the_document(m, k):
    use_judge(lambda q: Verdict(True, "reads on it", "stub-model"))
    f = Teaches(k.smith.cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"), "Smith's lid lifts off")
    doc = m.respond(lambda r: (r.attack(k.r102, MissingElement(k.hinge, Absent(k.smith, "a hinge"))),
                               r.attack(k.r103, DefeatsReference(f)))).compile()
    assert doc["judgments"] and doc["judgments"][0]["by"] == {"kind": "model", "name": "stub-model"}
    fact = next(s for s in doc["sentences"] if s["type"] == "fact")
    assert fact["support"][0]["verification"]["status"] == "hunch"


# ------------------------------------------------ filing level, certificate
def test_file_level_refuses_what_nothing_checked(m, k):
    rep = m.respond(lambda r: good(k, r)).check("file")
    assert {"no-judge", "action-parse-unconfirmed", "rule-unchecked"} <= rep.codes()


def test_file_level_passes_when_everything_was_checked(m, k):
    use_judge(lambda q: Verdict(True, "ok", "stub"))
    m.parse_confirmed_by = "B. Reviewer"
    rules.mark_verified("anticipation", "checked against MPEP 2131 (test)")
    rules.mark_verified("intended-purpose", "checked against MPEP 2143.01 (test)")
    no_hinge = Absent(k.smith, "any hinge", terms=("hinge",))
    lifts = Teaches(k.smith.cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"), "Smith's lid lifts off")
    resp = m.respond(lambda r: (r.attack(k.r102, MissingElement(k.hinge, no_hinge)),
                                r.attack(k.r103, DefeatsReference(lifts))))
    assert resp.check("file").ok
    cert = resp.certificate(program=__file__)
    assert cert["compiles"] and cert["judge_installed"] and len(cert["program"]["sha256"]) == 64
    assert all(c["result"] == "pass" for c in cert["structural_checks"])
    assert {f["status"] for f in cert["facts"]} == {"hunch"}
    assert cert["record_sha256"] == m.fingerprint()


def test_file_level_refuses_a_quote_with_no_text_loaded(m, k):
    k.smith.text, k.smith.passages = None, {}
    f = Teaches(k.smith.cite("anything at all", "5:3-8"), "Smith's lid lifts off")
    rep = m.respond(lambda r: r.attack(k.r103, DefeatsReference(f))).check("file")
    assert "unchecked-quote" in rep.codes()


def test_certificate_says_what_failed(m, k):
    cert = m.respond(lambda r: r.attack(k.r103, MissingLimitation(k.axis, [k.no_hinge]))).certificate()
    failed = {c["check"] for c in cert["structural_checks"] if c["result"] == "fail"}
    assert {"attacks-references-individually", "rejection-unanswered", "claim-still-rejected"} <= failed
    assert cert["compiles"] is False and cert["judge_installed"] is False


def test_fingerprint_changes_with_the_record(m):
    before = m.fingerprint()
    m.references["smith"].text += " The lid may be hinged."
    assert m.fingerprint() != before


# ---------------------------------------------------------- estimators
def test_wilson_interval():
    p, lo, hi = lexpile.patentprosecution.officeaction.wilson(30, 100)
    assert p == 0.30 and round(lo, 3) == 0.219 and round(hi, 3) == 0.396
    with pytest.raises(ValueError):
        lexpile.patentprosecution.officeaction.wilson(1, 0)


def test_base_rate_estimators_and_the_unvalidated_mark(m, k):
    by_type = lexpile.patentprosecution.officeaction.base_rate({"MissingElement": (40, 100), "DefeatsReference": (10, 50)},
                                key=lambda resp, rej, arg: type(arg).__name__)
    by_ground = lexpile.patentprosecution.officeaction.base_rate({"102": (55, 100), "103": (30, 100)}, key=lambda resp, rej, arg: rej.ground)
    lexpile.patentprosecution.officeaction.register_estimator("by argument type", "acceptance", by_type)
    lexpile.patentprosecution.officeaction.register_estimator("by ground", "acceptance", by_ground,
                               evidence=Evidence("made-up counts for a test", n=200))
    resp = m.respond(lambda r: good(k, r))
    out = estimators.acceptance(resp)
    assert [round(e.value, 2) for _, _, e in out["by argument type"]] == [0.40, 0.20]
    assert not out["by argument type"][0][2].validated and out["by ground"][0][2].validated
    assert "(unvalidated)" in str(out["by argument type"][0][2])
    row = lexpile.patentprosecution.officeaction.compare([resp])[0]
    assert row["by argument type"].startswith("0.20") and row["by ground"].startswith("0.30")


def test_value_estimator_gets_the_amended_claim(m, k):
    seen = {}
    lexpile.patentprosecution.officeaction.register_estimator("toy value", "value",
                               lambda matter, claim, words: (seen.update(words=words), 1.0)[1], uses_model=True)
    resp = m.respond()
    resp.amend(1, incorporate=3, support=k.support)
    est = estimators.value(resp, 1)["toy value"]
    assert any("pivot axis" in w for w in seen["words"]) and not est.validated


# ------------------------------------------------------------- output
def test_listing_and_table(m, k):
    resp = m.respond(lambda r: good(k, r), name="argue")
    assert "attack map(1.c) by MissingElement" in resp.listing()
    assert "argue" in lexpile.patentprosecution.officeaction.table([resp]) and "4/4" in lexpile.patentprosecution.officeaction.table([resp])


def test_examples_run():
    import hinge_explore
    import hinge_response

    assert hinge_response.r.check().ok
    names = {r["strategy"]: r["compiles"] for r in lexpile.patentprosecution.officeaction.compare([m_.respond(s) for m_, s in
             ((hinge_explore.m, s) for s in hinge_explore.strategies)])}
    assert names == {"argue": "yes", "amend_only": "NO", "amend_and_argue": "yes",
                     "one_reference": "NO", "bare_assertion": "yes"}


# ------------------------------------------------ the judge's own record
def test_every_rule_ships_with_a_verification_note():
    # 0.3 (lane APPLY, 8 Dec 2026): every rule sentence was checked by a model against its pinned authority; the
    # operator accepted a model check for now (ruling 1). Each record is tied to the text it checked.
    assert set(SHIPPED_VERIFIED) == set(rules.RULES)
    for k, rec in SHIPPED_VERIFIED.items():
        assert rec["checked_by"] == "model" and rec["how"] and rec["text_sha256"] == rules.text_sha(rules.RULES[k].text)
    assert "may be no suggestion" in rules.RULES["intended-purpose"][0]


def test_upper_bound_matches_the_rule_of_three():
    assert round(judge.upper_bound(0, 598), 4) == 0.0050      # about 600 clean cases show 99.5%
    assert judge.upper_bound(0, 100) > 0.029
    assert judge.upper_bound(3, 1000) > 0.005                  # three misses in a thousand does not
    assert judge.upper_bound(5, 5) == 1.0


def test_labels_build_a_track_record(tmp_path, k):
    use_judge(lambda q: Verdict(True, "ok", "stub"), cache=tmp_path / "j.json")
    for n in range(4):
        Teaches(k.smith.cite("sliding catch", "4:10-25"), f"Smith's latch slides (variant {n})")
    todo = judge.sample_for_review(10, kind="supports", seed=1)
    assert len(todo) == 4
    for item in todo[:3]:
        judge.label(item["key"], True, by="B. Reviewer")
    judge.label(todo[3]["key"], False, by="B. Reviewer", note="overstates the passage")
    rec = judge.measured("supports")
    assert (rec.accepted, rec.false_accepts, rec.rate) == (4, 1, 0.25)
    assert judge.sample_for_review(10) == []
    use_judge(lambda q: Verdict(True), cache=tmp_path / "j.json")   # labels survive a restart
    assert judge.measured("supports").false_accepts == 1


def test_file_level_can_require_a_proven_judge(m, k):
    def build():
        m.parse_confirmed_by = "B. Reviewer"
        rules.VERIFIED.update(SHIPPED_VERIFIED)
        no_hinge = Absent(k.smith, "any hinge", terms=("hinge",))
        lifts = Teaches(k.smith.cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"), "Smith's lid lifts off")
        return m.respond(lambda r: (r.attack(k.r102, MissingElement(k.hinge, no_hinge)),
                                    r.attack(k.r103, DefeatsReference(lifts))))
    ok = lambda q: Verdict(True, "ok", "stub")

    use_judge(ok)                                   # unmeasured, and nothing required: allowed
    resp = build()
    assert resp.check("file").ok
    assert resp.certificate()["judge"]["track_record"]["supports"] == "unmeasured"

    use_judge(ok, require=0.005)                    # required, but unmeasured
    assert "judge-unproven" in build().check("file").codes()

    thin = {kind: lexpile.patentprosecution.officeaction.TrackRecord(100, 0, "pilot") for kind in ("supports", "absent", "sufficient")}
    use_judge(ok, require=0.005, records=thin)      # 100 clean cases is not enough
    msg = next(i.message for i in build().check("file").errors if i.code == "judge-unproven")
    assert "as high as" in msg

    # every kind the response used needs a record now that each check asks its own narrow question
    solid = {kind: lexpile.patentprosecution.officeaction.TrackRecord(700, 0, "study") for kind in judge.KINDS}
    use_judge(ok, require=0.005, records=solid, name="stub-model/prompt-1")
    resp = build()
    assert resp.check("file").ok
    cert = resp.certificate()
    assert cert["judge"]["name"] == "stub-model/prompt-1"
    assert cert["judge"]["track_record"]["supports"]["upper_95"] < 0.005


def test_real_action_example_runs():
    import real_18958372 as real

    assert real.m.final and [i for i in real.m.audit() if i.severity == "error"] == []
    # the pull-up now comes from the record's allowable claims, not from a hand-written strategy
    assert real.m.allowable() == [3, 14, 20]
    assert [p.name for p in real.pull_ups] == ["pull_up_3_into_1_14_into_13"]
    pull_up = real.pull_ups[0].check()
    reargue = real.m.respond(real.reargue).check()
    assert pull_up.ok and "after-final-amendment" in pull_up.codes()
    # claim 13 is rejected "on the same grounds as claim 1", but its wording is not on the page, so the
    # reach of an argument on claim 1 cannot be shown, and the check says so
    assert [s.claim for s in reargue.standing if not s.overcome] == [13]
    assert "by-reference-unmatched" in reargue.codes()
    # Martin's lack of the valve is the examiner's own concession, so one Absent (Krug) is enough
    assert "attacks-references-individually" not in reargue.codes()
    mp = real.rej.mappings_for(real.m.claims[1].element("a crankcase"))[0]
    assert len(mp.features) == 2 and mp.has_figure


# ------------------------------------------------------- parse and prose
def test_parse_splits_a_claim_into_its_own_words(m):
    els = lexpile.patentprosecution.officeaction.parse(m.claims[1].text, 1)
    assert [e.text for e in els] == ["a base", "a lid", "a hinge pivotally coupling the lid to the base"]
    assert [e.id for e in els] == ["1.a", "1.b", "1.c"]
    assert lexpile.patentprosecution.officeaction.coverage(m.claims[1].text, els) == ["A container comprising"]


def test_parse_reproduces_the_hand_written_elements(m):
    for n, claim in m.claims.items():
        assert [e.text for e in lexpile.patentprosecution.officeaction.parse(claim.text, n)] == [e.text for e in claim.elements]


def test_parse_dependent_with_two_additions():
    text = "The device of claim 2, wherein the arm is steel, and wherein the base is hollow."
    assert [e.text for e in lexpile.patentprosecution.officeaction.parse(text, 3)] == ["the arm is steel", "the base is hollow"]
    assert lexpile.patentprosecution.officeaction.parse_claims("1. A device comprising: an arm; and a base.\n2. The device of claim 1, "
                                "further comprising a spring.")[2].depends_on == 1


def test_parse_claim_set():
    claims = lexpile.patentprosecution.officeaction.parse_claims("""
        1. A container comprising: a base; a lid; and a hinge pivotally coupling the lid to the base.
        2. The container of claim 1, wherein the lid is transparent.
    """)
    assert sorted(claims) == [1, 2] and claims[2].depends_on == 1 and claims[1].depends_on is None
    assert claims[2].elements[0].text == "the lid is transparent"


def test_parse_refuses_a_splitter_that_invents_words(m):
    good = lexpile.patentprosecution.officeaction.parse(m.claims[1].text, 1, splitter=lambda t: ["a hinge pivotally coupling the lid to the base"])
    assert len(good) == 1 and "a base; a lid; and" in lexpile.patentprosecution.officeaction.coverage(m.claims[1].text, good)[0]
    with pytest.raises(lexpile.patentprosecution.officeaction.NotClaimWording):
        lexpile.patentprosecution.officeaction.parse(m.claims[1].text, 1, splitter=lambda t: ["a hinge rotatably joining the lid to the base"])


def test_prose_generates_citations_from_the_links(m, k):
    retained = Teaches(k.jones.cite("the cover 12 cannot be separated from the tray 8", "[0034]"),
                       "In Jones, the cover cannot be separated from the tray")
    resp = m.respond(lambda r: (r.attack(k.r102, MissingElement(k.hinge, k.no_hinge)),
                                r.attack(k.r103, DefeatsReference(k.lifts, retained))))
    text = lexpile.patentprosecution.officeaction.prose(resp)
    assert "Smith's lid is lifted off the base for cleaning. Smith, col. 5, ll. 3\u20138." in text
    assert "Jones, U.S. Pub. No. XXXX/XXXXXXX (fictional) \u00b6 [0034]." in text
    assert "814 F.2d 628, 631 (Fed. Cir. 1987); MPEP \u00a7 2131." in text
    assert "See generally Smith, U.S. Pat. No. X,XXX,XXX (fictional)." in text      # full on first use
    assert "REJECTION OF CLAIMS 3\u20134 UNDER 35 U.S.C. \u00a7 103" in text and "\u27e6" not in text
    assert text.index("REJECTION OF CLAIMS 1") < text.index("REJECTION OF CLAIMS 3") < text.index("CONCLUSION")


def test_prose_refuses_a_response_that_does_not_compile(m, k):
    with pytest.raises(DoesNotCompile):
        lexpile.patentprosecution.officeaction.prose(m.respond(lambda r: r.attack(k.r103, DefeatsReference(k.lifts))))


def test_prose_writer_is_held_to_citations_and_quotations(m, k):
    resp = m.respond(lambda r: good(k, r))
    polite = lexpile.patentprosecution.officeaction.prose(resp, writer=lambda p: "Applicant respectfully submits the following. " + p)
    assert polite.count("Applicant respectfully submits the following.") >= 4 and "refused" not in polite
    sloppy = lexpile.patentprosecution.officeaction.prose(resp, writer=lambda p: p.replace("col. 5", "col. 6").replace("hinge pivotally", "hinge"))
    assert "col. 6" not in sloppy and "Smith, col. 5, ll. 3\u20138." in sloppy
    assert "were refused" in sloppy


# ------------------------------------------------------------ exegize
DRAFT = ("Applicant traverses. Smith does not disclose any hinge. "
         "Smith's lid lifts off: \u201cthe lid 14 is lifted off the base 10 for cleaning\u201d. Smith, col. 5, ll. 3\u20138. "
         "Claim 1 is therefore not anticipated. The combination would defeat Smith's purpose.")
ITEMS = [
    {"kind": "boilerplate", "source": "Applicant traverses."},
    {"kind": "absent", "id": "a1", "ref": "Smith", "what": "any hinge", "terms": ["hinge"],
     "source": "Smith does not disclose any hinge."},
    {"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8",
     "quote": "the lid 14 is lifted off the base 10 for cleaning", "text": "Smith's lid lifts off",
     "source": "Smith's lid lifts off: \u201cthe lid 14 is lifted off the base 10 for cleaning\u201d. Smith, col. 5, ll. 3\u20138."},
    {"kind": "attack", "rejection": "rej-102", "argument": "MissingElement", "element": "1.c", "facts": ["a1"],
     "source": "Claim 1 is therefore not anticipated."},
    {"kind": "attack", "rejection": "rej-103", "argument": "DefeatsReference", "facts": ["f1"],
     "source": "The combination would defeat Smith's purpose."},
]


def items(**changes):
    import copy
    out = copy.deepcopy(ITEMS)
    for i, patch in changes.items():
        out[int(i[1:])].update(patch)
    return out


def test_exegize_a_sound_draft_compiles(m):
    ex = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda prompt: ITEMS)
    assert ex.issues == [] and ex.unread == []
    rep = ex.check()
    assert rep.ok and all(s.overcome for s in rep.standing)
    assert "r.attack(rej_102, MissingElement(e1, a1))" in ex.code
    assert "smith.cite('the lid 14 is lifted off the base 10 for cleaning', '5:3-8')" in ex.code


def test_exegized_code_runs_and_gives_the_same_result(m):
    ex = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda prompt: ITEMS)
    scope = {name: getattr(lexpile.patentprosecution.officeaction, name) for name in lexpile.patentprosecution.officeaction.__all__} | {"m": m}
    exec(ex.code, scope)
    again = scope["r"].check()
    assert again.ok and [(s.rejection, s.claim, s.overcome) for s in again.standing] == \
        [(s.rejection, s.claim, s.overcome) for s in ex.check().standing]


def test_exegize_reader_may_return_json_text_and_gets_the_record(m):
    import json as _json
    seen = {}
    ex = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda prompt: (seen.update(p=prompt), _json.dumps(ITEMS))[1])
    assert ex.check().ok
    assert "rej-103" in seen["p"] and "1.c: a hinge pivotally coupling" in seen["p"] and DRAFT in seen["p"]


def test_exegize_a_sentence_nobody_read_is_an_error(m):
    ex = lexpile.patentprosecution.officeaction.exegize(DRAFT + " The examiner also misread Figure 2.", m, lambda p: ITEMS)
    assert ex.unread == ["The examiner also misread Figure 2."]
    rep = ex.check()
    assert rep.ok and "draft-sentence-unread" in {i.code for i in rep.warnings}   # the code still compiles
    strict = lexpile.patentprosecution.officeaction.exegize(DRAFT + " The examiner also misread Figure 2.", m, lambda p: ITEMS, faithful=True)
    assert not strict.check().ok


def test_exegize_refuses_a_reading_of_words_the_draft_lacks(m):
    ex = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda p: items(i1={"source": "Smith has no hinge of any kind."}))
    assert {"source-not-in-draft", "draft-sentence-unread"} <= ex.check().codes()


def test_exegize_certifies_the_code_and_lists_what_the_draft_had_beyond_it(m):
    import hashlib
    extra = " Commercial success also shows nonobviousness."
    more = ITEMS + [{"kind": "unmapped", "why": "secondary considerations", "source": extra.strip()}]
    ex = lexpile.patentprosecution.officeaction.exegize(DRAFT + extra, m, lambda p: more)
    cert = ex.certificate("draft")
    assert cert["compiles"] is True and "NOT the draft" in cert["certifies"]
    assert cert["code_sha256"] == hashlib.sha256(ex.code.encode()).hexdigest()
    assert cert["draft"]["unmapped"] == [extra.strip()]
    assert any("Commercial success" in x for x in cert["draft"]["left_out_of_the_code"])
    assert "Commercial success" not in ex.prose()          # the certified text comes from the code
    assert "See generally Smith" in ex.prose()
    assert not lexpile.patentprosecution.officeaction.exegize(DRAFT + extra, m, lambda p: more, faithful=True).check().ok


def test_exegize_a_dropped_quotation_is_an_error(m):
    ex = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda p: items(i2={"quote": ""}))
    assert "quote-not-carried" in ex.check().codes()


def test_exegize_keeps_the_drafts_mistakes(m):
    bad_quote = DRAFT.replace("lifted off the base 10 for cleaning", "hinged to the base")
    its = items(i2={"quote": "the lid 14 is hinged to the base",
                    "source": "Smith's lid lifts off: \u201cthe lid 14 is hinged to the base\u201d. Smith, col. 5, ll. 3\u20138."})
    rep = lexpile.patentprosecution.officeaction.exegize(bad_quote, m, lambda p: its).check()
    assert "quote-not-found" in rep.codes() and "absence-contradicted" in rep.codes()
    unclaimed = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda p: items(i3={"element": "a torsion spring"}))
    assert "unclaimed-feature" in unclaimed.check().codes() and "not claim wording" in unclaimed.code
    stranger = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda p: items(i1={"ref": "Brown"}))
    assert "reference-not-of-record" in stranger.check().codes()


def test_exegize_judge_can_reject_a_reading(m):
    def stub(q):
        if q.kind == "restates" and "defeat" in q.shown:
            return Verdict(False, "the draft argues purpose, the item argues principle of operation", "stub")
        return Verdict(True)
    use_judge(stub)
    ex = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda p: ITEMS)
    assert [(i.code, i.severity) for i in ex.issues] == [("misread", "warning")] and ex.check().ok


def test_exegize_certificate_ties_to_the_draft(m):
    import hashlib
    ex = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda p: ITEMS, reader_name="stub-reader/1")
    d = ex.certificate("draft")["draft"]
    assert d["sha256"] == hashlib.sha256(DRAFT.encode()).hexdigest() and d["read_by"] == "stub-reader/1"
    assert d["sentences"] == 5 and d["read_into_items"] == 4 and d["boilerplate"] == ["Applicant traverses."]
    assert "r.attack(rej_103, DefeatsReference(f1))" in d["code"]


def test_exegize_round_trips_our_own_prose(m, k):
    """prose(r) read back should compile; here the reading is supplied by hand."""
    resp = m.respond(lambda r: r.attack(k.r102, MissingElement(k.hinge, k.no_hinge)))
    text = lexpile.patentprosecution.officeaction.prose(resp, force=True)
    from lexpile.patentprosecution.officeaction.exegize import sentences
    body = [s for s in sentences(text)]
    its = [{"kind": "boilerplate", "source": s} for s in body
           if "does not disclose" not in s and "does not describe every element" not in s]
    its += [{"kind": "absent", "id": "a1", "ref": "Smith", "terms": ["hinge", "pivot"],
             "what": "any hinge or other pivotal coupling between the lid and the base",
             "source": next(s for s in body if s.startswith("Smith does not disclose"))},
            {"kind": "attack", "rejection": "rej-102", "argument": "MissingElement", "element": "1.c",
             "facts": ["a1"], "source": next(s for s in body if "does not describe every element" in s)}]
    ex = lexpile.patentprosecution.officeaction.exegize(text, m, lambda p: its)
    assert ex.unread == [] and [i.code for i in ex.issues] == []
    assert [s.overcome for s in ex.check().standing] == [s.overcome for s in resp.check().standing]


def test_check_citations_without_a_model(m):
    rows = lexpile.patentprosecution.officeaction.check_citations(DRAFT + " Jones\u2019s rod \u201cdefines a pivot axis\u201d. Jones \u00b6 [0025]. "
                                           "See Smith, col. 2, ll. 5\u201310.", m)
    got = {(r["reference"], r["where"]): r["result"] for r in rows}
    assert got == {("Smith", "5:3-8"): "verified", ("Jones", "[0025]"): "failed",
                   ("Smith", "2:5-10"): "no quotation to check"}
    assert "not at [0025]" in next(r["note"] for r in rows if r["where"] == "[0025]")


def test_draft_example_runs():
    import hinge_draft as d
    ex = lexpile.patentprosecution.officeaction.exegize(d.draft, d.m, d.reader)
    rep = ex.check()
    # lane INFER: rej-103 now rides on the hinge argument of rej-102 (it builds on it), so no claim stays rejected
    assert {"unmapped-statement", "quote-not-found", "absence-contradicted"} <= rep.codes()
    assert {i.code for i in rep.errors} == {"quote-not-found"}
    assert ex.unread == []


# =====================================================================
# 0.2: record format for real actions, narrow judge questions, estimate
# =====================================================================
import copy as _copy
import json as _json

REAL = Path(__file__).parent.parent / "examples"


def yes(q):
    return Verdict(True, "ok", "stub")


def judge_saying(**no):
    """A stub judge: ok for every kind except those named, which get ok=False with the given reason."""
    seen = []

    def j(q):
        seen.append(q)
        return Verdict(q.kind not in no, no.get(q.kind, "ok"), "stub")
    j.seen = seen
    return j


def hinge_dict():
    d = _json.loads(MATTER.read_text(encoding="utf-8"))
    for r in d["references"] + [d["spec"]]:
        r["text_file"] = str(MATTER.parent / r["text_file"])
    return d


def small(**changes):
    """A small matter, for the non-art grounds and claim-structure tests."""
    d = {
        "application": "00/000,001 (fictional)",
        "spec": {"text": "A lever 5 is pivoted at a pin 6.\n\nThe frame 2 carries the lever 5.",
                 "passages": {"[0010]": "A lever 5 is pivoted at a pin 6."}},
        "claims": [
            {"number": 1, "text": "A tool comprising: a frame; and the lever on the frame.",
             "elements": {"a": "a frame", "b": "the lever on the frame"}},
            {"number": 2, "depends_on": 1, "text": "The tool of claim 1, wherein the lever is pivoted.",
             "elements": {"a": "the lever is pivoted"}},
            {"number": 3, "depends_on": 2, "text": "The tool of claim 2, wherein the pin is steel.",
             "elements": {"a": "the pin is steel"}},
        ],
        "references": [],
        "rejections": [
            {"id": "R1", "ground": "112b", "claims": [1, 2, 3],
             "items": [{"id": "b-1", "text": "Claim 1 recites \"the lever\" without antecedent basis.",
                        "claims": [1, 2, 3]}]},
        ],
    }
    d.update(changes)
    return Matter.from_dict(_copy.deepcopy(d))


# ------------------------------------------------------- pincite status
def test_pincite_found_when_no_passage_is_loaded(k):
    c = k.smith.cite("washed separately", "5:9-12")      # words in the text, no passage at 5:9-12
    assert c.status == "found" and "pinpoint was not checked" in c.note
    assert k.smith.cite("washed separately", "5:3-8").status == "verified"


def test_found_is_a_warning_at_draft_and_an_error_at_file(m, k):
    f = Teaches(k.smith.cite("washed separately", "5:9-12"), "Smith's lid is washed separately")
    resp = m.respond(lambda r: (r.attack(k.r102, MissingElement(k.hinge, k.no_hinge)),
                                r.attack(k.r103, DefeatsReference(f))))
    assert "pinpoint-unchecked" in {i.code for i in resp.check().warnings}
    assert "pinpoint-unchecked" in {i.code for i in resp.check("file").errors}
    assert "pinpoint-unchecked" not in m.respond(lambda r: good(k, r)).check("file").codes()


def test_quote_from_a_translation_is_checked_against_it():
    ref = lexpile.patentprosecution.officeaction.Reference("de1", "DE 1 to Muller", "Muller", text="Das Ventil 13 ist ein Rueckschlagventil.",
                            language="de", translation=lexpile.patentprosecution.officeaction.Translation(
                                "The valve 13 is a check valve.", "machine translation relied on by the examiner"))
    c = ref.cite("valve 13 is a check valve", "p. 4")
    assert c.status == "found" and "machine translation" in c.against
    with pytest.raises(QuoteNotFound, match="translation"):
        ref.cite("Ventil 13 ist", "p. 4")


def test_judge_is_shown_a_window_not_the_bare_quote():
    text = "First paragraph about something else.\n\nThe arm 3 swings. The arm 3 locks at 90 degrees.\n\nLast."
    ref = lexpile.patentprosecution.officeaction.Reference("a", "A", text=text)
    seen = []
    use_judge(lambda q: (seen.append(q), Verdict(True))[1])
    t = Teaches(ref.cite("locks at 90 degrees", "p. 2"), "A's arm locks at 90 degrees")
    assert seen[0].shown == ("[A, text around the quotation, cited as p. 2] "
                             "The arm 3 swings. The arm 3 locks at 90 degrees.") and t.judge_saw == "window"


def test_quotation_only_is_recorded_when_nothing_else_is_loaded():
    use_judge(yes)
    c = lexpile.patentprosecution.officeaction.Reference("b", "B").cite("the arm locks", "p. 1")
    assert c.shown == "the arm locks" and c.shown_scope == "quotation only"
    t = Teaches(c, "B's arm locks")
    assert t.judge_saw == "quotation only" and "(quotation only)" in judge.config.log[-1]["label"]


def test_passage_ranges_and_spaced_punctuation():
    ref = lexpile.patentprosecution.officeaction.Reference("r", "R", passages={"[0034]": "One housing 62 .", "[0035]": "Two.",
                                                "p. 5, l. 3": "x", "p. 5, l. 4": "y"})
    assert ref.passage("[0034]-[0035]") == "One housing 62 .\nTwo."
    assert ref.passage("p. 5, ll. 3-4") == "x\ny"
    assert ref.cite("housing 62. Two", "[0034]-[0035]").status == "verified"
    assert lexpile.patentprosecution.officeaction.model.same_place("col. 4, ll. 10-25", "4:10-25")


# ------------------------------------------------------- mappings
def test_old_mapping_is_a_one_item_feature_list(m, k):
    mp = k.r102.mapping(k.hinge)
    assert [(f.feature, f.where, f.kind) for f in mp.features] == [("latch 22", "4:10-25", "text")]


def test_unmapped_part_is_reported_and_can_be_argued():
    d = hinge_dict()
    d["rejections"][0]["mappings"][2]["unmapped_part"] = "pivotally coupling"
    m = Matter.from_dict(d)
    assert "partly-mapped" in {i.code for i in m.audit()}
    part = m.rejection("rej-102").mappings[2].unmapped
    assert part.text == "pivotally coupling" and part.root is m.claims[1].element("hinge")
    smith = m.references["smith"]
    with lenient():
        rep = m.respond(lambda r: (r.attack(m.rejection("rej-102"), MissingElement(part, Absent(smith, "a pivot"))),
                                   r.attack(m.rejection("rej-103"), NoRationale("no reason")))).check()
    assert all(s.overcome for s in rep.standing if s.rejection == "rej-102")
    d["rejections"][0]["mappings"][2]["unmapped_part"] = "a spring"
    assert "unmapped-part-not-in-element" in {i.code for i in Matter.from_dict(d).audit()}


def test_examiners_concession_covers_a_reference_in_a_combination(m, k):
    k.r103.mappings.append(lexpile.patentprosecution.officeaction.Mapping(k.axis, k.smith, acknowledged_missing=True))
    with lenient():
        jones_absent = Absent(k.jones, "a pivot axis parallel to a rear edge")
    one = m.respond(lambda r: r.attack(k.r103, MissingLimitation(k.axis, [jones_absent])))
    assert "attacks-references-individually" not in one.check().codes()
    k.r103.mappings.pop()
    assert "attacks-references-individually" in m.respond(lambda r: r.attack(
        k.r103, MissingLimitation(k.axis, [jones_absent]))).check().codes()


def test_figure_mapping_needs_a_figure_judgment_at_file_level(m, k, tmp_path):
    mp = k.r102.mapping(k.hinge)
    mp.features = [lexpile.patentprosecution.officeaction.Feature("latch 22", "4:10-25", "figure")]
    latch = Teaches(k.smith.cite("The latch 22 is a sliding catch", "4:10-25"), "Smith's latch 22 slides")
    text_only = m.respond(lambda r: r.attack(k.r102, Mischaracterized(k.hinge, latch)))
    # lane FRICTION2: a dispute resting on the reference's text does not depend on the figure: not flagged, and the
    # report says in one line that the figure itself was not read
    rep_t = text_only.check("file")
    assert "figure-unchecked" not in rep_t.codes() and "figure-not-read" in rep_t.codes()
    use_judge(yes)  # a judge that cannot be shown images: the figure question is not asked (REAL, ET1 #2)
    blind = lexpile.patentprosecution.officeaction.Depicts(k.smith, "4:10-25", "Smith's figure shows the latch 22 as a sliding catch")
    assert blind.status == "unchecked" and not any(j["kind"] == "figure" for j in judge.config.log)
    rb = m.respond(lambda r: r.attack(k.r102, Mischaracterized(k.hinge, blind)))
    assert any(i.code == "not-judged" and i.kind == "figure" for i in rb.check("draft").issues)
    assert "figure-unchecked" in rb.check("file").codes()

    def seeing(q):
        return yes(q)
    seeing.sees_images = True
    use_judge(seeing)
    # lane FIGURE: a judge that sees images is shown the figure's sheet from the record; with no sheet it is not asked
    nosheet = lexpile.patentprosecution.officeaction.Depicts(k.smith, "Fig. 3", "Smith's figure shows the latch 22")
    assert nosheet.status == "unchecked" and "no sheet image" in nosheet.reason
    import hashlib
    png = tmp_path / "SHEET_1.png"
    png.write_bytes(b"\x89PNG fake")
    k.smith.figures = {"Fig. 3": {"sheets": [{"sheet": 1, "file": "SHEET_1.png", "path": str(png),
                                              "sha256": hashlib.sha256(png.read_bytes()).hexdigest()}]}}
    fig = lexpile.patentprosecution.officeaction.Depicts(k.smith, "FIG. 3", "Smith's figure shows the latch 22 as a sliding catch")
    assert fig.status == "hunch" and fig.sheets == ("Smith sheet 1 (FIG. 3)",)
    with_fig = m.respond(lambda r: r.attack(k.r102, Mischaracterized(k.hinge, fig)))
    assert "figure-unchecked" not in with_fig.check("file").codes()
    assert any(j["kind"] == "figure" for j in judge.config.log)


# ------------------------------------------------------- by reference
def _by_ref(text13, elements13, corresponds=None):
    d = hinge_dict()
    d["claims"].append({"number": 13, "text": text13, "elements": elements13})
    d["rejections"][0]["claims"].append(13)
    d["rejections"][0]["by_reference"] = {"13": 1}
    if corresponds:
        d["rejections"][0]["corresponds"] = corresponds
    return Matter.from_dict(d)


def _answer_both(m):
    smith = m.references["smith"]
    return lambda r: (r.attack(m.rejection("rej-102"), MissingElement(m.claims[1].element("hinge"),
                                                                      Absent(smith, "a hinge"))),
                      r.attack(m.rejection("rej-103"), NoRationale("none")))


def test_by_reference_reaches_a_claim_with_the_same_wording():
    m = _by_ref("A box comprising: a base; a lid; and a hinge pivotally coupling the lid to the base.",
                {"a": "a base", "b": "a lid", "c": "a hinge pivotally coupling the lid to the base"})
    rep = m.respond(_answer_both(m)).check()
    s13 = next(s for s in rep.standing if s.claim == 13)
    assert s13.overcome and "same grounds as claim 1" in s13.by


def test_by_reference_unmatched_is_said_and_the_judge_can_match():
    m = _by_ref("A box comprising: a bottom; a cover; and a pivot joint between them.",
                {"a": "a bottom", "b": "a cover", "c": "a pivot joint between them"})
    rep = m.respond(_answer_both(m)).check()
    assert "by-reference-unmatched" in rep.codes() and not next(x for x in rep.standing if x.claim == 13).overcome
    j = judge_saying()
    use_judge(j)
    rep = m.respond(_answer_both(m)).check()
    assert next(x for x in rep.standing if x.claim == 13).overcome
    q = next(q for q in j.seen if q.kind == "corresponds")
    assert "1. a base" in q.shown and "3. a pivot joint between them" in q.shown


def test_by_reference_explicit_map_from_the_record():
    m = _by_ref("A box comprising: a bottom; a cover; and a pivot joint between them.",
                {"a": "a bottom", "b": "a cover", "c": "a pivot joint between them"}, {"13.c": "1.c"})
    rep = m.respond(_answer_both(m)).check()
    assert next(x for x in rep.standing if x.claim == 13).overcome


# ------------------------------------------------------- non-art grounds
def test_112b_item_must_be_answered_and_a_cure_answers_it():
    m = small()
    rej = m.rejection("R1")
    rep = m.respond(lambda r: None).check()
    assert "rejection-unanswered" in rep.codes() and "item b-1" in next(
        i.message for i in rep.errors if i.code == "rejection-unanswered")

    def cure(r):
        a = r.amend(1, delete="the lever on the frame", add="a lever on the frame",
                    support=m.spec.cite("A lever 5 is pivoted", "[0010]"))
        r.answer(rej, lexpile.patentprosecution.officeaction.CureByAmendment("b-1", a))
    rep = m.respond(cure).check()
    assert rep.ok and all(s.overcome for s in rep.standing), str(rep)
    resp = m.respond(cure)
    assert resp.elements(1)[-1].text == "a lever on the frame"
    assert "the lever on the frame" not in [e.text for e in resp.elements(1)]


def test_cure_on_the_wrong_claim_and_unknown_item():
    m = small()
    rej = m.rejection("R1")
    rej.items[0].claims = [2]

    def s(r):
        a = r.amend(3, add="a lid", support=m.spec.cite("lever 5", "[0010]"))
        r.answer(rej, lexpile.patentprosecution.officeaction.CureByAmendment("b-1", a))
        r.answer(rej, lexpile.patentprosecution.officeaction.CureByAmendment("b-9", a))
    codes = m.respond(s).check().codes()
    assert {"amendment-off-target", "unknown-item"} <= codes


def test_written_description_traversal_must_cite_the_application():
    m = small()
    rej = m.rejection("R1")
    rej.ground = "112a"
    use_judge(yes)
    bare = m.respond(lambda r: r.answer(rej, lexpile.patentprosecution.officeaction.Traverse("b-1", Asserted("it is described"))))
    assert "traverse-needs-spec" in bare.check().codes()
    good_ = m.respond(lambda r: r.answer(rej, lexpile.patentprosecution.officeaction.Traverse(
        "b-1", lexpile.patentprosecution.officeaction.Recites(m.claims[1].elements[0]),  # the pack's written-description-shown needs claim language
        Teaches(m.spec.cite("A lever 5 is pivoted", "[0010]")))))
    rep = good_.check()
    assert "traverse-needs-spec" not in rep.codes() and rep.ok, str(rep)


def test_double_patenting_terminal_disclaimer_and_abeyance():
    m = small(rejections=[{"id": "D1", "ground": "odp", "claims": [1, 2, 3]}])
    rej = m.rejection("D1")
    td = m.respond(lambda r: r.answer(rej, lexpile.patentprosecution.officeaction.TerminalDisclaimer(over="U.S. Pat. No. 1", ownership="common")))
    assert td.check().ok and all(s.overcome for s in td.check().standing)
    # lane FIXES (operator ruling, 8 Dec 2026): a double patenting rejection is never held in abeyance (MPEP 804 I.B.1)
    held = m.respond(lambda r: r.answer(rej, lexpile.patentprosecution.officeaction.HoldInAbeyance())).check()
    assert not held.ok and "abeyance-not-allowed" in {i.code for i in held.errors}
    assert "MPEP 804, subsection I.B.1" in str(held)
    assert "abeyance-not-allowed" not in td.check().codes()


def test_drawing_objection_with_no_claims_needs_an_answer():
    m = small(rejections=[{"id": "X1", "ground": "objection", "claims": [],
                           "items": [{"id": "d-1", "text": "Fig. 3 lacks reference numeral 6."}]}])
    rej = m.rejection("X1")
    assert "rejection-unanswered" in m.respond(lambda r: None).check().codes()
    fix = m.respond(lambda r: r.answer(rej, lexpile.patentprosecution.officeaction.CorrectedDrawings(
        "d-1", "Fig. 3 adds reference numeral 6", support=m.spec.cite("a pin 6", "[0010]"))))
    rep = fix.check()
    assert rep.ok, str(rep)
    doc = fix.compile()
    assert any(i.get("scheme") == "objection-cured-by-amendment" for i in doc["inferences"])  # the pack's scheme
    assert "rejection-unanswered" not in m.respond(
        lambda r: r.answer(rej, lexpile.patentprosecution.officeaction.HoldInAbeyance("d-1"))).check().codes()


def test_allowable_dependent_objection_falls_away_with_its_base():
    d = hinge_dict()
    d["claims"][1]["status"] = "objected-allowable"
    d["rejections"][0]["claims"] = [1]
    d["rejections"].append({"id": "X", "ground": "objection", "claims": [2],
                            "items": [{"id": "o-1", "text": "Claim 2 is objected to as dependent on a rejected base claim."}]})
    m2 = Matter.from_dict(d)
    rep = m2.respond(_answer_both(m2)).check()
    assert rep.ok, str(rep)
    assert next(s for s in rep.standing if s.rejection == "X").by == "its base claim is no longer rejected"
    assert m2.allowable() == [2]
    still = m2.respond(lambda r: r.attack(m2.rejection("rej-103"), NoRationale("none"))).check()
    assert not next(s for s in still.standing if s.rejection == "X").overcome


def test_new_schemes_are_marked_not_in_the_pack_and_their_rules_unverified():
    assert {"acknowledged-allowable", "falls-with"} == set(rules.NOT_IN_PACK)  # held-in-abeyance: in pack 0.3.4
    m = small(rejections=[{"id": "D1", "ground": "odp", "claims": [1, 2, 3]}])
    use_judge(yes)
    m.parse_confirmed_by = "x"
    rep = m.respond(lambda r: r.answer(m.rejection("D1"), lexpile.patentprosecution.officeaction.TerminalDisclaimer(ownership="common"))).check("file")
    assert "rule-unchecked" in rep.codes()  # VERIFIED is cleared by the fixture: nothing is checked


# ------------------------------------------------------- prior rounds
def _with_round(m, scheme="no-anticipation-missing-element", element="a hinge pivotally coupling the lid to the base"):
    m.prior_rounds = [lexpile.patentprosecution.officeaction.PriorRound(1, [lexpile.patentprosecution.officeaction.PriorArgument("A1", "102", scheme, element, "Smith has no hinge")],
                                         [lexpile.patentprosecution.officeaction.ExaminerReply("A1", "the latch 22 acts as a hinge", "3", 1)])]
    return m.prior_rounds[0].examiner_reply[0]


def test_an_argument_the_examiner_already_answered(m, k):
    _with_round(m)
    resp = m.respond(lambda r: good(k, r))
    assert "already-answered" in {i.code for i in resp.check().warnings}
    assert "already-answered" in {i.code for i in resp.check("file").errors}
    _with_round(m, scheme="teaching-away")
    assert "already-answered" not in m.respond(lambda r: good(k, r)).check().codes()


def test_a_rebuttal_with_a_new_fact_engages_the_reply(m, k):
    reply = _with_round(m)
    latch = Teaches(k.smith.cite("sliding catch that engages a slot", "4:10-25"), "Smith's latch 22 slides into a slot")
    j = judge_saying()
    use_judge(j)

    def s(r):
        r.attack(k.r102, MissingElement(k.hinge, Absent(k.smith, "a hinge"), rebuts=lexpile.patentprosecution.officeaction.Rebuts(reply, latch)))
        r.attack(k.r103, DefeatsReference(k.lifts))
    rep = m.respond(s).check()
    assert "already-answered" not in rep.codes(), str(rep)
    q = next(q for q in j.seen if q.kind == "engages")
    assert "the latch 22 acts as a hinge" in q.shown and "Smith has no hinge" in q.shown
    use_judge(judge_saying(engages="it restates the same point"))
    assert "already-answered" in m.respond(s).check().codes()
    other = lexpile.patentprosecution.officeaction.ExaminerReply("A9", "something else")
    bad = m.respond(lambda r: r.attack(k.r102, MissingElement(k.hinge, Absent(k.smith, "a hinge"),
                                                              rebuts=lexpile.patentprosecution.officeaction.Rebuts(other, latch))))
    assert "rebuttal-off-target" in bad.check().codes()


def test_prior_round_reply_to_an_unknown_argument_is_an_audit_error(m):
    m.prior_rounds = [lexpile.patentprosecution.officeaction.PriorRound(1, [], [lexpile.patentprosecution.officeaction.ExaminerReply("Z", "x")])]
    assert "reply-to-unknown-argument" in {i.code for i in m.audit()}
    assert "reply-to-unknown-argument" not in {i.code for i in Matter.from_json(MATTER).audit()}


# ------------------------------------------------------- reach of a rationale attack
def _three_way():
    """103 over A+B for claims 1-2; claim 3 over A+B+C builds on it, with its own reason."""
    return Matter.from_dict({
        "application": "x",
        "claims": [{"number": 1, "text": "A cup with a handle.", "elements": {"a": "A cup with a handle"}},
                   {"number": 2, "depends_on": 1, "text": "The cup of claim 1, wherein it is blue.",
                    "elements": {"a": "it is blue"}},
                   {"number": 3, "depends_on": 1, "text": "The cup of claim 1, wherein it has a lid.",
                    "elements": {"a": "it has a lid"}}],
        "references": [{"id": "a", "citation": "A"}, {"id": "b", "citation": "B"}, {"id": "c", "citation": "C"}],
        "rejections": [
            {"id": "base", "ground": "103", "claims": [1, 2], "references": ["a", "b"],
             "rationale": {"text": "it would have been obvious to add B's handle to A's cup"},
             "rationales": [{"text": "blue is a design choice", "claims": [2]}]},
            {"id": "plus", "ground": "103", "claims": [3], "references": ["c"], "builds_on": "base",
             "rationale": {"text": "it would have been obvious to add C's lid"}}]})


def test_defeating_the_base_rationale_reaches_the_claims_that_build_on_it():
    m = _three_way()
    rep = m.respond(lambda r: r.attack(m.rejection("base"), NoRationale("no reason to add a handle"))).check()
    assert rep.ok, str(rep)
    s3 = next(s for s in rep.standing if s.claim == 3)
    assert s3.overcome and "the rationale of base" in s3.by


def test_attacking_the_added_references_rationale_does_not_reach_the_base_claims():
    m = _three_way()
    rep = m.respond(lambda r: r.attack(m.rejection("plus"), NoRationale("no reason to add a lid"))).check()
    assert {s.claim: s.overcome for s in rep.standing} == {1: False, 2: False, 3: True}


def test_a_group_rationale_reaches_only_its_claims():
    m = _three_way()
    base = m.rejection("base")
    group = base.rationales[0]
    rep = m.respond(lambda r: (r.attack(base, NoRationale("blue is not a mere choice", rationale=group)),
                               r.attack(m.rejection("plus"), NoRationale("no lid reason")))).check()
    assert {s.claim: s.overcome for s in rep.standing if s.rejection == "base"} == {1: False, 2: True}
    stray = lexpile.patentprosecution.officeaction.Rationale("not in the action")
    assert "unknown-rationale" in m.respond(lambda r: r.attack(base, NoRationale("x", rationale=stray))).check().codes()


def test_relies_on_per_claim():
    m = _three_way()
    plus = m.rejection("plus")
    plus.builds_on = None
    plus.relies_on = {3: (m.rejection("base"), 1)}
    assert plus.leans_on == [m.rejection("base")]
    rep = m.respond(lambda r: r.attack(m.rejection("base"), NoRationale("no reason to add a handle"))).check()
    assert next(s for s in rep.standing if s.claim == 3).overcome
    plus.relies_on = {}
    rep = m.respond(lambda r: r.attack(m.rejection("base"), NoRationale("no reason to add a handle"))).check()
    assert not next(s for s in rep.standing if s.claim == 3).overcome


# ------------------------------------------------------- allowable claims
def test_allowable_claims_and_pull_up_options(m, k):
    m.claims[3].status = "objected-allowable"
    m.claims[4].status = "objected-allowable"
    m.rejections = [k.r102]
    assert m.allowable() == [3, 4]
    opts = m.pull_up_options()
    assert [o.name for o in opts] == ["pull_up_3_into_1", "pull_up_4_into_1"]
    assert all(o.check().ok for o in opts)
    assert [a.incorporate for a in opts[1].amendments] == [3, 4]   # the intervening claim comes too
    rows = lexpile.patentprosecution.officeaction.compare([m.respond(lambda r: None, name="nothing")], options=True)
    assert [r["strategy"] for r in rows] == ["nothing", "pull_up_3_into_1", "pull_up_4_into_1"]
    assert rows[0]["allowable"] == "3,4" and rows[1]["pulled up"] == "3"


# ------------------------------------------------------- amendment legality
def test_dependency_on_itself_or_a_later_claim(m, k):
    assert "bad-dependency-order" in m.respond(lambda r: r.depend(2, 2)).check().codes()
    assert "bad-dependency-order" in m.respond(lambda r: r.depend(2, 4)).check().codes()
    assert "bad-dependency-order" not in m.respond(lambda r: r.depend(4, 1)).check().codes()


def test_no_multiple_dependency(m, k):
    assert "multiple-dependency" in m.respond(lambda r: r.depend(4, [1, 3])).check().codes()
    added = m.respond(lambda r: r.amend(4, add="as in claim 2 or claim 3", support=k.support))
    assert "multiple-dependency" in added.check().codes()
    assert "multiple-dependency" not in m.respond(
        lambda r: r.amend(4, add="a pivot axis A", support=k.support)).check().codes()


def test_pull_up_must_carry_intervening_claims(m, k):
    assert "intervening-limitations-missing" in m.respond(lambda r: r.amend(1, incorporate=4)).check().codes()
    both = m.respond(lambda r: (r.amend(1, incorporate=3), r.amend(1, incorporate=4)))
    assert "intervening-limitations-missing" not in both.check().codes()


def test_new_claims_and_gaps(m, k):
    resp = m.respond(lambda r: r.add_claim(3, "The container of claim 1, wherein the lid is red.", 1))
    assert "new-claim-number" in resp.check().codes()
    ok = m.respond(lambda r: r.add_claim(5, "The container of claim 1, wherein the lid is red.", 1,
                                         {"a": "the lid is red"}, support=k.support))
    assert "new-claim-number" not in ok.check().codes()
    assert "depends-on-missing" in m.respond(lambda r: r.add_claim(6, "The container of claim 9.", 9,
                                                                   support=k.support)).check().codes()
    assert "depends-on-missing" not in ok.check().codes()


# ------------------------------------------------------- the narrow judge questions
def test_absence_term_hit_is_put_to_the_judge(m, k):
    def s(r):
        r.attack(k.r103, MissingLimitation(k.axis, [Absent(k.smith, "a pivot axis", terms=("pivot axis",)),
                                                    Absent(k.jones, "a pivot axis", terms=("pivot axis",))]))
    use_judge(judge_saying(**{"absence-hit": "the rod defines a pivot axis"}), strict=False)
    rep = m.respond(s).check()
    assert "absence-term-found" in {i.code for i in rep.errors}
    use_judge(yes)
    rep = m.respond(s).check()
    assert "absence-term-found" not in rep.codes() and "absence-term-found-cleared" in rep.codes()


def test_absence_contradicted_is_put_to_the_judge(m, k):
    quote = Teaches(k.jones.cite("defines a pivot axis about which the cover 12 rotates", "[0021]"),
                    "Jones's rod defines a pivot axis")
    s = lambda r: (r.attack(k.r103, TeachesAway(quote)),
                   r.attack(k.r103, MissingLimitation(k.axis, [Absent(k.smith, "a pivot axis", terms=("pivot axis",)),
                                                               Absent(k.jones, "a pivot axis", terms=("pivot",))])))
    use_judge(judge_saying(**{"absence-hit": "the quote discloses it"}), strict=False)
    assert "absence-contradicted" in {i.code for i in m.respond(s).check().errors}
    use_judge(yes, strict=False)
    assert "absence-contradicted-cleared" in m.respond(s).check().codes()


def test_unclaimed_feature_beyond_structure(m, k):
    use_judge(judge_saying(claimed="relies on the hinge being spring-loaded"))
    rep = m.respond(lambda r: good(k, r)).check()
    assert next(i for i in rep.errors if i.code == "unclaimed-feature").kind == "claimed"
    use_judge(yes)
    assert m.respond(lambda r: good(k, r)).check().ok


def test_irrelevant_fact(m, k):
    use_judge(judge_saying(relevant="about cleaning, not the hinge"))
    assert "irrelevant-fact" in m.respond(lambda r: good(k, r)).check().codes()
    use_judge(yes)
    assert "irrelevant-fact" not in m.respond(lambda r: good(k, r)).check().codes()


def test_different_passage_is_judged(m, k):
    s = lambda r: r.attack(k.r102, Mischaracterized(k.hinge, k.lifts))
    use_judge(judge_saying(**{"same-passage": "the fact reads a cleaning passage"}))
    assert "different-passage" in {i.code for i in m.respond(s).check().errors}
    use_judge(yes)
    assert "different-passage" not in m.respond(s).check().codes()


def test_defeats_reference_needs_a_purpose_with_a_pincite(m, k):
    unquoted = Teaches(k.smith.at("5:3-8"), "Smith's lid lifts off")
    assert "missing-fact" in m.respond(lambda r: r.attack(k.r103, DefeatsReference(unquoted))).check().codes()
    j = judge_saying()
    use_judge(j)
    assert "missing-fact" not in m.respond(lambda r: r.attack(k.r103, DefeatsReference(k.lifts))).check().codes()
    q = next(q for q in j.seen if q.kind == "sufficient")
    assert "intended purpose" in " ".join(q.rubric) and "Jones's rod and spring" in q.shown


def test_no_rationale_gap_is_judged_on_the_rationale_text_only(m, k):
    j = judge_saying(**{"rationale-gap": "the reason states a motivation"})
    use_judge(j)
    rep = m.respond(lambda r: r.attack(k.r103, NoRationale("it gives no reason"))).check()
    assert "no-gap-shown" in rep.codes()
    q = next(q for q in j.seen if q.kind == "rationale-gap")
    assert q.shown.startswith("THE EXAMINER'S REASON (Office Action p. 5, reason to combine): it would have") and q.shown.count("\n") == 1
    use_judge(yes)
    assert "no-gap-shown" not in m.respond(lambda r: r.attack(k.r103, NoRationale("it gives no reason"))).check().codes()


def test_amendment_support_and_difference_are_judged(m, k):
    def s(r):
        a = r.amend(1, add="wherein the hinge defines a pivot axis A", support=k.support)
        r.attack(k.r102, ByAmendment(a, absent=[Absent(k.smith, "a pivot axis")]))
        r.attack(k.r103, DefeatsReference(k.lifts))
    use_judge(judge_saying(described="the paragraph does not say A"))
    assert "amendment-unsupported" in m.respond(s).check().codes()
    use_judge(judge_saying(differs="the examiner already found a pivot"))
    assert "amendment-not-different" in m.respond(s).check().codes()
    use_judge(yes)
    assert m.respond(s).check().ok


def test_combination_is_judged_after_the_structural_check(m, k):
    with lenient():
        both = [k.no_hinge, Absent(k.jones, "any hinge", terms=("hinge",))]
    j = judge_saying(combination="argues each reference alone")
    use_judge(j, strict=False)
    rep = m.respond(lambda r: r.attack(k.r103, MissingLimitation(k.hinge, both))).check()
    i = next(i for i in rep.errors if i.code == "attacks-references-individually")
    assert i.kind == "combination"
    q = next(q for q in j.seen if q.kind == "combination")
    assert "REASON TO COMBINE" in q.shown and "latch 22" in q.shown


def test_text_override_and_guards(m, k):
    # lane INFER: there is no free text= on an argument; the author's sentence is an Inference premise
    with pytest.raises(TypeError):
        MissingElement(k.hinge, k.no_hinge, text="Smith has nothing like a hinge")
    s = lambda r: (r.attack(k.r102, MissingElement(k.hinge, k.no_hinge)),
                   r.attack(k.r103, DefeatsReference(k.lifts, lexpile.patentprosecution.officeaction.Inference("Smith's lid is meant to come off",
                                                                                k.lifts))))
    use_judge(judge_saying(follows="the premises do not show it"))
    assert "inference-does-not-follow" in m.respond(s).check().codes()
    use_judge(judge_saying(guard="it says what the claim covers"))
    assert "forbidden-statement" in m.respond(s).check().codes()
    use_judge(yes)
    assert m.respond(s).check().ok
    talk = lambda r: r.attack(k.r103, DefeatsReference(k.lifts, lexpile.patentprosecution.officeaction.Inference("An interview may help.", k.lifts)))
    assert "forbidden-statement" in m.respond(talk).check().codes()


def test_unjudged_questions_are_info_at_draft_and_errors_at_file(m, k):
    resp = m.respond(lambda r: good(k, r))
    d = [i for i in resp.check().issues if i.code == "not-judged"]
    assert d and all(i.severity == "info" for i in d)
    assert {"claimed", "relevant", "sufficient"} <= {i.kind for i in d}
    f = [i for i in resp.check("file").issues if i.code == "not-judged"]
    assert f and all(i.severity == "error" for i in f)
    use_judge(yes)
    assert "not-judged" not in m.respond(lambda r: good(k, r)).check().codes()


def test_every_kind_has_a_prompt_line():
    for kind in judge.KINDS:
        assert judge.Question(kind, "s", "t").prompt().startswith(judge.KINDS[kind])
    with pytest.raises(ValueError):
        judge.ask(judge.Question("nonsense", "s", "t"))


# ------------------------------------------------------- survey
def test_survey_proposes_an_attack_where_the_judge_disputes_a_mapping(m, k):
    assert all(f.holds is None for f in m.survey())          # no judge: nothing judged, nothing invented
    use_judge(lambda q: Verdict(not (q.kind == "mapping" and "pivotally" in q.statement), "a latch is not a hinge", "stub"))
    found = m.survey()
    bad = [f for f in found if f.holds is False]
    assert len(bad) == 1 and bad[0].mapping.element is k.hinge
    arg = bad[0].candidate()
    assert isinstance(arg, Mischaracterized) and arg.shows.cite.status == "verified"
    assert any(f.kind == "rationale-findings" for f in found)
    assert [f.candidate() for f in found if f.holds] == [None] * len([f for f in found if f.holds])
    q = next(j for j in judge.config.log if j["kind"] == "mapping" and "hinge" in j["statement"])
    assert "sliding catch" in q["shown"] and "LIMITATION" in q["shown"]


# ------------------------------------------------------- findings outside rejections
def test_findings_must_be_addressed_or_left(m, k):
    m.findings = [lexpile.patentprosecution.officeaction.Finding("F1", "112f-interpretation", "the means for latching invokes 112(f)", [1])]
    assert "finding-unaddressed" in m.respond(lambda r: good(k, r)).check("file").codes()
    left = m.respond(lambda r: (good(k, r), r.leave("F1", "no reply needed")))
    assert "finding-unaddressed" not in left.check("file").codes()
    assert "unknown-finding" in m.respond(lambda r: (good(k, r), r.leave("F9"))).check().codes()


# ------------------------------------------------------- compiling is an estimate
def test_estimate_arithmetic_with_assumed_rates(m, k):
    use_judge(yes, assume={kind: 0.1 for kind in judge.KINDS})
    rep = m.respond(lambda r: good(k, r)).check()
    # lane CONF: two figures, each over its own kinds, never multiplied together
    # persuasion is the product over its judgments; integrity is P(no bad item | all accepted) (ET1; test_conf.py)
    whole = rep.confidence["response"]["persuasion"]
    n = whole["judgments"]
    assert n > 0 and whole["assumed"] == n and whole["measured"] == 0
    assert whole["all_correct"] == round(0.9 ** n, 4)
    assert whole["floor"] == round(max(0.0, 1 - 0.1 * n), 4)
    assert all(judge.figure_of(kd) == "persuasion" for kd in whole["by_kind"])
    assert f"PERSUASION" in str(rep) and f"{n} judgments (0 measured, {n} on assumed rates)" in str(rep)
    assert "catch_all_if_all_bad" in rep.confidence["response"]["integrity"]
    assert "never multiplied together" in rep.confidence["note"]
    assert "examiner's next action" in rep.confidence["persuasion_note"]


def test_estimate_known_numbers():
    use_judge(yes, assume={"supports": 0.01, "absent": 0.05})
    ref = lexpile.patentprosecution.officeaction.Reference("a", "A", text="The arm locks. It is red.")
    t = Teaches(ref.cite("The arm locks", "p. 1"), "A's arm locks")
    ab = Absent(ref, "a spring")
    e = lexpile.patentprosecution.officeaction.response.estimate([t.judgment, ab.judgment])
    assert e["all_correct"] == round(0.99 * 0.95, 4) and e["floor"] == round(1 - 0.06, 4)
    assert e["by_kind"] == {"supports": 1, "absent": 1}


def test_measured_rate_overrides_assumed(m, k):
    rec = lexpile.patentprosecution.officeaction.TrackRecord(1000, 0, "study", rejected=100, false_rejects=3)
    use_judge(yes, records={"sufficient": rec})
    r = judge.rates("sufficient")
    assert r["basis"] == "measured" and r["false_accept"] == 0.0 and r["false_accept_upper"] < 0.004
    assert r["reject_basis"] == "measured" and r["false_reject"] == 0.03
    assert judge.rates("claimed")["basis"] == "assumed"
    assert judge.rates("claimed")["false_accept"] == judge.ASSUMED_FALSE_ACCEPT
    whole = m.respond(lambda r: good(k, r)).check().confidence["response"]
    p, i = whole["persuasion"], whole["integrity"]  # sufficient is a persuasion kind (lane CONF)
    assert p["measured"] == 2 and p["assumed"] == p["judgments"] - 2 and i["measured"] == 0


def test_standing_rests_on_exactly_the_judgments_it_used(m, k):
    use_judge(yes)
    no_hinge = Absent(k.smith, "any hinge")
    lifts = Teaches(k.smith.cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"), "Smith's lid lifts off")
    rep = m.respond(lambda r: (r.attack(k.r102, MissingElement(k.hinge, no_hinge)),
                               r.attack(k.r103, DefeatsReference(lifts)))).check()
    kinds = {j["key"]: j["kind"] for j in judge.config.log}
    s1 = next(s for s in rep.standing if s.claim == 1)
    assert sorted(kinds[x] for x in s1.rests_on) == ["absent", "claimed", "relevant", "sufficient"]
    s3 = next(s for s in rep.standing if s.claim == 3)
    assert sorted(kinds[x] for x in s3.rests_on) == ["relevant", "sufficient", "supports"]
    assert not set(s1.rests_on) & set(s3.rests_on)


def test_a_refusal_carries_its_false_reject_rate(m, k):
    use_judge(judge_saying(relevant="about cleaning"), assume_reject={"relevant": 0.2})
    rep = m.respond(lambda r: good(k, r)).check()
    ref = rep.confidence["refusals"]
    assert ref and ref[0]["kind"] == "relevant" and ref[0]["false_reject"] == 0.2
    assert "refusals by the judge" in str(rep)


def test_false_rejects_can_be_sampled_labelled_and_measured(tmp_path, k):
    use_judge(lambda q: Verdict(False, "no", "stub"), cache=tmp_path / "j.json", strict=False)
    Teaches(k.smith.cite("sliding catch", "4:10-25"), "Smith's latch slides")
    todo = judge.sample_for_review(5, kind="supports", verdict="rejected")
    assert len(todo) == 1
    judge.label(todo[0]["key"], True, by="B. Reviewer")
    rec = judge.measured("supports")
    assert (rec.rejected, rec.false_rejects, rec.reject_rate) == (1, 1, 1.0)


def test_certificate_lists_unmeasured_kinds_and_stages(m, k):
    use_judge(yes)
    m.stages = [lexpile.patentprosecution.officeaction.StageRecord("reading the office action", by="loader v1")]
    cert = m.respond(lambda r: good(k, r)).certificate("draft")
    assert "sufficient" in cert["judge"]["unmeasured_kinds"]
    assert cert["confidence"]["stages"][0]["in_estimate"] is False
    assert set(cert["confidence"]["response"]) == {"integrity", "persuasion"}
    assert cert["confidence"]["response"]["persuasion"]["judgments"] > 0
    assert all("rests_on" in s for s in cert["standing"])


# ------------------------------------------------------- real cases loaded by lane LOAD
@pytest.mark.parametrize("case,allowed", [
    ("real_19082775", {"partly-mapped", "unmapped-element", "conceded-supplied-by-rationale"}),
    ("real_19658292", {"partly-mapped", "unmapped-element", "mapped-by-reference"}),
    ("real_18411942", {"partly-mapped"}),
])
def test_real_cases_load_and_audit_without_spurious_issues(case, allowed):
    m = Matter.from_json(REAL / case / "matter.json")
    issues = m.audit()
    assert not [i for i in issues if i.severity == "error"]
    assert {i.code for i in issues} <= allowed
    # unmapped elements are reported only under grounds whose elements the examiner maps
    assert all(m.rejection(i.rejection).ground in ("102", "103", "odp") for i in issues if i.code == "unmapped-element")
    assert m.stages and m.stages[0].stage.startswith("reading the office action")


def test_real_interpretations_become_findings():
    m = Matter.from_json(REAL / "real_19658292" / "matter.json")
    assert m.findings and m.findings[0].kind == "112f" and 1 in m.findings[0].claims


def test_real_allowable_claim_in_18411942():
    m = Matter.from_json(REAL / "real_18411942" / "matter.json")
    assert m.allowable() == [20]


def test_a_small_real_response_on_19082775():
    m = Matter.from_json(REAL / "real_19082775" / "matter.json")
    strempke, r1 = m.references["strempke"], m.rejection("R1")
    button = m.claims[1].element("an operating button")
    # the captured text reads "tightening member 82 ." with a space; the quote matches all the same
    fact = Teaches(strempke.cite("tightening member 82. Tightening members 82 are formed", "[0110]"),
                   "Strempke's member 82 is a tightening member on flange 74")
    assert fact.cite.status == "verified"
    j = judge_saying()
    use_judge(j)
    resp = m.respond(lambda r: r.attack(r1, Mischaracterized(button, fact)))
    rep = resp.check()
    # lane INFER: R2 and R3 build on R1 and cite nothing new for the button, so claims 11-19 ride on the argument
    assert "rejection-unanswered" not in rep.codes()
    assert all(s.overcome and "(through claim 1)" in s.by for s in rep.standing if s.rejection in ("R2", "R3"))
    s1 = next(s for s in rep.standing if s.rejection == "R1" and s.claim == 1)
    assert s1.overcome and s1.rests_on
    assert not [i for i in rep.errors if i.rejection == "R1"]
    assert any(q.kind == "claimed" and "an operating button rotatably connected" in q.shown for q in j.seen)


# ------------------------------------------------------- quote matching allowances (from real drafts)
def _r():
    return lexpile.patentprosecution.officeaction.Reference("r", "R", passages={
        "p. 14, l. 10": "The housing ( 452 ) is closed.", "p. 14, l. 11": "The lever 5 is", "p. 14, l. 12": "pivoted at a pin.",
        "[0040]": "The arm is steel.", "[0042]": "The base is wood."})


def test_quote_allowance_trailing_punctuation_inside_the_quote():
    c = _r().cite("The arm is steel,", "[0040]")
    assert c.status == "verified" and "trailing comma" in c.note and c.allowances
    assert _r().cite("The arm is steel", "[0040]").allowances == []


def test_quote_allowance_bracketed_alteration():
    c = _r().cite("[t]he arm is steel", "[0040]")
    assert c.status == "verified" and "bracketed alteration" in c.note
    with lenient():
        assert _r().cite("[t]he arm is iron", "[0040]").status == "failed"


def test_quote_allowance_elision_in_one_passage_only():
    c = _r().cite("The arm [...] steel", "[0040]")
    assert c.status == "verified" and "elision" in c.note
    with lenient():   # parts out of order, or across non-adjacent passages: no match
        assert _r().cite("steel ... The arm", "[0040]").status == "failed"
        assert _r().cite("The arm ... wood", "[0040]").status == "failed"


def test_quote_allowance_space_inside_parentheses():
    assert _r().cite("The housing (452) is closed", "p. 14, l. 10").status == "verified"


def test_quote_spanning_adjacent_passages():
    c = _r().cite("The lever 5 is pivoted at a pin", "p. 14, l. 11")
    assert c.status == "verified" and "spans p. 14, l. 11 to p. 14, l. 12" in c.note
    assert c.labelled.startswith("[R, p. 14, l. 11 to p. 14, l. 12] The lever 5 is pivoted")
    with lenient():   # [0040] and [0042] are not neighbors
        assert _r().cite("The arm is steel. The base is wood", "[0040]").status == "failed"


def test_allowances_are_in_the_certificate(m, k):
    f = Teaches(k.smith.cite("[t]he latch 22 is a sliding catch", "4:10-25"), "Smith's latch slides")
    cert = m.respond(lambda r: r.attack(k.r103, DefeatsReference(k.lifts, f))).certificate("draft")
    row = next(x for x in cert["facts"] if x["where"] == "4:10-25")
    assert row["allowances"] == ["a bracketed alteration was read as the original letters"]


# ------------------------------------------------------- labels, ids, cache salt, prose guard
def test_shown_text_is_labelled_with_its_source(k):
    seen = []
    use_judge(lambda q: (seen.append(q), Verdict(True))[1])
    Teaches(k.smith.cite("sliding catch", "4:10-25"), "Smith's latch slides")
    Absent(k.smith, "a spring")
    assert seen[0].shown.startswith("[Smith, 4:10-25] A latch 22")
    assert seen[1].shown.startswith("[Smith, full text] ")


def test_document_id_is_a_clean_identifier(m, k):
    doc = m.respond(lambda r: good(k, r), name="argue (v2)").compile()
    import re as _re
    assert _re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", doc["id"]), doc["id"]


def test_dependency_conclusion_rests_on_the_arguments_and_claim_words_are_verified(m, k):
    doc = m.respond(lambda r: good(k, r)).compile()
    sent = {s["id"]: s for s in doc["sentences"]}
    dep = next(i for i in doc["inferences"] if i.get("scheme") == "allowable-by-dependency")
    assert any(sent[p]["type"] == "argument" for p in dep["premises"])
    claim_links = [s["support"][0] for s in doc["sentences"] if s["type"] == "claim_language"]
    assert claim_links and all(l["verification"]["status"] == "verified" for l in claim_links)


def test_cache_key_is_salted_with_the_judge_name(k):
    q = judge.Question("supports", "s", "t")
    use_judge(yes)
    plain = q.key()
    use_judge(yes, name="model-a")
    a = q.key()
    use_judge(yes, name="model-b")
    assert len({plain, a, q.key()}) == 3


def test_prose_writer_may_not_change_a_rule_sentence(m, k):
    resp = m.respond(lambda r: good(k, r))
    rule = rules.RULES["anticipation"][0]
    text = lexpile.patentprosecution.officeaction.prose(resp, writer=lambda p: p.replace("each and every element", "every element"))
    assert rule in text and "were refused" in text


def test_defeats_reference_purpose_must_be_a_quoted_pincite(m, k):
    unquoted = Teaches(k.smith.at("1:5-9"), "Smith's object is a removable lid")
    rep = m.respond(lambda r: r.attack(k.r103, DefeatsReference(k.lifts, purpose=unquoted))).check()
    assert "missing-fact" in rep.codes()
    import hinge_response
    assert hinge_response.r.check().ok
    assert hinge_response.r.purpose_fact(hinge_response.rej103,
                                         hinge_response.r.attacks[1][1]) is hinge_response.purpose


# =============================================== Lexpile v0.3 pack: schemes read from the pack
import hashlib as _hashlib
import os as _os
import sys as _sys

LEXPILE_ROOT = Path(__file__).resolve().parents[1]
_ol03 = pytest.mark.skipif(not (LEXPILE_ROOT / "src" / "lexpile" / "validate.py").exists(),
                           reason="Lexpile v0.3 absent (set LEXPILE_ROOT to its folder)")


def test_shipped_pack_copy_matches_its_recorded_version_and_hash():
    raw = rules.PACK_FILE.read_bytes()
    assert _hashlib.sha256(raw).hexdigest() == rules.PACK_SHA256
    assert _json.loads(raw)["version"] == rules.PACK_VERSION == rules.PACK["version"]


def test_scheme_table_and_pack_copy_agree():
    pack = _json.loads(rules.PACK_FILE.read_text(encoding="utf-8"))
    assert set(rules.SCHEMES) - set(rules.NOT_IN_PACK) == set(pack["schemes"])
    for name, s in pack["schemes"].items():
        mine = rules.SCHEMES[name]
        assert list(mine["critical_questions"]) == s.get("critical_questions", []), name
        assert [(list(x["types"]), x["min"], list(x["kinds"] or [])) for x in mine["premises"]] == \
            [(x["types"], x.get("min", 1), x.get("kinds", [])) for x in s.get("premises", [])], name
        assert [(list(x["types"]), x["min"]) for x in mine["side_premises"]] == \
            [(x["types"], x.get("min", 1)) for x in s.get("side_premises", [])], name
        listed = sorted(g for g, gd in pack["grounds"].items() if name in gd.get("schemes", []))
        assert sorted(mine["grounds"]) == listed, name
        assert all(k in rules.RULES and not rules.RULES[k].print_only for k in mine["rule"]), name
    assert set(rules.SCHEME_RULE) >= set(pack["schemes"])  # every pack scheme has a rule sentence chosen


@_ol03
def test_shipped_pack_copy_is_the_operators_pack():
    up = LEXPILE_ROOT / "src" / "lexpile" / "packs" / "us-patent-prosecution.json"
    # the default shipped copy (0.3.5 since 8 Dec 2026) is byte-equal to the operator's pack
    assert up.read_bytes() == rules.PACK_FILE.read_bytes(), "the pack changed upstream: refresh the copy and hash"


def test_use_pack_reads_another_pack_file(tmp_path):
    pack = _json.loads(rules.PACK_FILE.read_text(encoding="utf-8"))
    pack["version"] = "9.9.9"
    pack["schemes"]["teaching-away"]["critical_questions"] = ["Only one question?"]
    p = tmp_path / "pack.json"
    p.write_text(_json.dumps(pack), encoding="utf-8")
    try:
        rules.use_pack(p)
        assert rules.SCHEMES["teaching-away"]["critical_questions"] == ("Only one question?",)
        assert rules.SCHEMES["teaching-away"]["pack"] == "9.9.9"
    finally:
        rules.use_pack()
    assert rules.SCHEMES["teaching-away"]["pack"] == rules.PACK_VERSION


def test_ground_names_map_to_pack_situations():
    assert rules.pack_grounds("odp") == (["double-patenting", "any"], False)
    assert rules.pack_grounds("112a") == (["112a-written-description", "112a-enablement", "any"], True)
    assert rules.pack_grounds("112a", "enablement") == (["112a-enablement", "any"], False)
    assert rules.pack_grounds("103", "103-official-notice")[0] == ["103", "103-official-notice", "any"]
    assert rules.pack_grounds("double-patenting")[0] == ["double-patenting", "any"]   # pack names accepted
    m = small(rejections=[{"id": "D", "ground": "double-patenting", "claims": [1]},
                          {"id": "E", "ground": "112a-enablement", "claims": [1]}])
    assert m.rejection("D").ground == "odp"
    assert (m.rejection("E").ground, m.rejection("E").basis) == ("112a", "112a-enablement")


def test_argue_rejects_a_scheme_the_pack_does_not_declare():
    with pytest.raises(ValueError):
        lexpile.patentprosecution.officeaction.Argue("no-such-scheme", None)


def _wd(m):
    return small(rejections=[{"id": "W", "ground": "112a", "claims": [1],
                              "items": [{"id": "w-1", "text": "The lever is not described.", "claims": [1]}]}])


def test_argue_slot_check_fires_when_a_required_premise_is_missing():
    m = _wd(None)
    use_judge(yes)
    lever = m.claims[1].element("b")
    # written-description-shown needs claim language AND a fact citing the application
    rep = m.respond(lambda r: r.answer(m.rejection("W"), lexpile.patentprosecution.officeaction.Argue(
        "written-description-shown", "w-1", lexpile.patentprosecution.officeaction.Recites(lever)))).check()
    assert "scheme-missing-premise" in rep.codes()
    assert any("application" in i.message for i in rep.errors if i.code == "scheme-missing-premise")


def test_argue_slot_check_silent_when_premises_fill_the_slots():
    m = _wd(None)
    use_judge(yes)
    lever = m.claims[1].element("b")
    rep = m.respond(lambda r: r.answer(m.rejection("W"), lexpile.patentprosecution.officeaction.WrittenDescriptionShown(
        "w-1", lexpile.patentprosecution.officeaction.Recites(lever),
        Teaches(m.spec.cite("A lever 5 is pivoted", "[0010]"))))).check()
    assert "scheme-missing-premise" not in rep.codes() and rep.ok, str(rep)
    assert "basis-not-recorded" in rep.codes()          # info: either 112(a) family is accepted


def test_basis_recorded_selects_one_112a_family():
    m = small(rejections=[{"id": "W", "ground": "112a", "claims": [1],
                           "items": [{"id": "w-1", "text": "Not enabled.", "claims": [1], "basis": "enablement"}]}])
    use_judge(yes)
    lever = m.claims[1].element("b")
    facts = (lexpile.patentprosecution.officeaction.Recites(lever), Teaches(m.spec.cite("A lever 5 is pivoted", "[0010]")))
    wrong = m.respond(lambda r: r.answer(m.rejection("W"), lexpile.patentprosecution.officeaction.WrittenDescriptionShown("w-1", *facts))).check()
    assert "scheme-does-not-fit-ground" in wrong.codes() and "basis-not-recorded" not in wrong.codes()
    right = m.respond(lambda r: r.answer(m.rejection("W"), lexpile.patentprosecution.officeaction.EnablementShown("w-1", *facts))).check()
    assert right.ok, str(right)
    # the item-class Traverse picks the scheme by the recorded basis
    tr = m.respond(lambda r: r.answer(m.rejection("W"), lexpile.patentprosecution.officeaction.Traverse("w-1", *facts)))
    assert tr.attacks[0][1].scheme == "enablement-shown" and tr.check().ok


def test_named_101_class_on_a_101_item_and_the_pack_scheme_in_the_output():
    m = small(rejections=[{"id": "E", "ground": "101", "claims": [1],
                           "items": [{"id": "e-1", "text": "Claim 1 recites a mental process.", "claims": [1]}]}])
    use_judge(yes)
    frame = m.claims[1].element("a")
    r = m.respond(lambda r: r.answer(m.rejection("E"), lexpile.patentprosecution.officeaction.EligiblePracticalApplication(
        "e-1", lexpile.patentprosecution.officeaction.Recites(frame), Teaches(m.spec.cite("The frame 2 carries the lever 5", "[0010]")
                                               if False else m.spec.cite("A lever 5 is pivoted", "[0010]")))))
    rep = r.check()
    assert rep.ok, str(rep)
    doc = r.compile()
    assert any(i.get("scheme") == "eligible-practical-application" for i in doc["inferences"])
    assert doc["issues"][0]["ground"] == "101"


def test_cure_by_amendment_has_no_pack_scheme_for_101():
    m = small(rejections=[{"id": "E", "ground": "101", "claims": [1]}])
    use_judge(yes)

    def s(r):
        a = r.amend(1, add="a pin of steel", support=m.spec.cite("pivoted at a pin 6", "[0010]"))
        r.answer(m.rejection("E"), lexpile.patentprosecution.officeaction.CureByAmendment(None, a))
    rep = m.respond(s).check()
    assert "no-pack-scheme" in rep.codes() and "EligiblePracticalApplication" in str(rep)
    ok = small().respond(lambda r: r.answer(small().rejection("R1"), lexpile.patentprosecution.officeaction.HoldInAbeyance("b-1")))
    assert "no-pack-scheme" not in ok.check().codes()


def test_scheme_must_fit_the_ground_firing_and_silent():
    m = small()
    use_judge(yes)
    lever = m.claims[1].element("b")
    facts = (lexpile.patentprosecution.officeaction.Recites(lever), Teaches(m.spec.cite("A lever 5 is pivoted", "[0010]")))
    bad = m.respond(lambda r: r.answer(m.rejection("R1"), lexpile.patentprosecution.officeaction.EnablementShown("b-1", *facts))).check()
    assert "scheme-does-not-fit-ground" in bad.codes()
    good = m.respond(lambda r: r.answer(m.rejection("R1"), lexpile.patentprosecution.officeaction.DefiniteAsWritten("b-1", *facts))).check()
    assert "scheme-does-not-fit-ground" not in good.codes() and good.ok, str(good)


def test_answer_a_112f_finding_with_a_pack_scheme():
    m = small(findings=[{"id": "F1", "kind": "112f", "text": "the lever is read under 112(f)",  # lane OUTPUT: a quotation in print must match a source
                         "claims": [1]}])
    use_judge(yes)
    lever = m.claims[1].element("b")
    facts = (lexpile.patentprosecution.officeaction.Recites(lever), Teaches(m.spec.cite("A lever 5 is pivoted at a pin 6", "[0010]")))
    r = m.respond(lambda r: (r.answer(m.rejection("R1"), lexpile.patentprosecution.officeaction.IndefinitenessCured(
        "b-1", r.amend(1, add="a pin", support=m.spec.cite("a pin 6", "[0010]")))),
        r.answer("F1", lexpile.patentprosecution.officeaction.MeansPlusFunctionSupported(None, *facts))))
    rep = r.check("draft")
    assert rep.ok, str(rep)
    assert "F1" in r.addressed and r.addressed["F1"][0] == "argue"
    doc = r.compile()
    assert any(i.get("scheme") == "means-plus-function-supported" for i in doc["inferences"])
    # a scheme that does not answer a finding
    bad = m.respond(lambda r: r.answer("F1", lexpile.patentprosecution.officeaction.TerminalDisclaimerFiled(None, lexpile.patentprosecution.officeaction.Filed("A TD is filed"))))
    assert "scheme-does-not-fit-ground" in bad.check().codes()
    assert "unknown-finding" in m.respond(lambda r: r.answer("F9", lexpile.patentprosecution.officeaction.ClaimConstruction(None, *facts))).check().codes()


def test_finality_premature_needs_a_final_action():
    m = small()
    use_judge(yes)
    hist = lexpile.patentprosecution.officeaction.Reference("hist", "Prosecution history", "History", kind="prosecution_history",
                             text="The amendment of 1 May added no claim.")
    oa = lexpile.patentprosecution.officeaction.Reference("oa1", "Office Action", "OA", kind="office_action",
                           text="New ground of rejection under 35 U.S.C. 103 over Doe.")
    m.references.update({"hist": hist, "oa1": oa})
    fp = lexpile.patentprosecution.officeaction.FinalityPremature("final", Teaches(hist.cite("added no claim", "p. 1"), "The amendment of 1 May added no claim"),
                                   Teaches(oa.cite("New ground of rejection", "p. 2"), "The Office Action states a new ground of rejection"))
    m.final = False
    assert "not-final" in m.respond(lambda r: r.answer("final", fp)).check().codes()
    m.final = True
    r = m.respond(lambda r: (r.answer(m.rejection("R1"), lexpile.patentprosecution.officeaction.HoldInAbeyance("b-1")), r.answer("final", fp)))
    rep = r.check()
    assert "not-final" not in rep.codes() and not any(i.rejection == "finality" for i in rep.errors), str(rep)
    doc = r.compile(force=True)
    assert any(s["type"] == "request" and "finality" in s["text"] for s in doc["sentences"])


def test_hold_in_abeyance_compiles_to_the_pack_scheme():
    # pack 0.3.4 (lane PACK): held-in-abeyance is a pack scheme, an argument on the rule and the examiner's position
    m = small(rejections=[{"id": "X1", "ground": "objection", "claims": [2],
                           "items": [{"id": "o-1", "text": "Claim 2 is objected to for form.", "claims": [2]}]}])
    r = m.respond(lambda r: r.answer(m.rejection("X1"), lexpile.patentprosecution.officeaction.HoldInAbeyance("o-1")))
    assert r.check().ok
    assert "abeyance-requested" in r.check().codes()  # rare by ruling: an info line names what 1.111(b) allows
    doc = r.compile()
    inf = next(i for i in doc["inferences"] if i.get("scheme") == "held-in-abeyance")
    by = {s["id"]: s for s in doc["sentences"]}
    assert by[inf["conclusion"]]["type"] == "argument" and not by[inf["conclusion"]].get("declaration")
    assert sorted(by[p]["type"] for p in inf["premises"]) == ["examiner_position", "rule"]


def test_absence_link_is_verified_when_the_search_is_clean(k):
    clean = Absent(k.smith, "a hinge", terms=("hinge",))
    assert clean.status == "verified"
    hit = Absent(k.smith, "a latch", terms=("latch",))
    assert hit.status == "unchecked"
    no_terms = Absent(k.smith, "a hinge")
    assert no_terms.status == "unchecked"


def test_compiled_issue_names_the_pack_ground():
    m = small(rejections=[{"id": "D1", "ground": "odp", "claims": [1, 2, 3]}])
    r = m.respond(lambda r: r.answer(m.rejection("D1"), lexpile.patentprosecution.officeaction.TerminalDisclaimer(over="U.S. Pat. No. 1", ownership="common")))
    doc = r.compile()
    assert doc["issues"][0]["ground"] == "double-patenting"
    assert any(i.get("scheme") == "terminal-disclaimer-filed" for i in doc["inferences"])
    w = small(rejections=[{"id": "W", "ground": "112a", "claims": [1]}])
    held = w.respond(lambda r: r.answer(w.rejection("W"), lexpile.patentprosecution.officeaction.HoldInAbeyance())).compile(force=True)
    assert "ground" not in held["issues"][0] and "basis is not recorded" in held["issues"][0]["note"]


def _validate03():
    pytest.importorskip("jsonschema")
    if str(LEXPILE_ROOT / "src") not in _sys.path:
        _sys.path.insert(0, str(LEXPILE_ROOT / "src"))
    from lexpile.validate import validate
    return validate


@_ol03
def test_lexpile03_validator_with_a_stub_judge_on_each_example():
    """With a judge installed (so a judgment log is written) every compiled example passes v0.3 at draft."""
    import importlib
    validate = _validate03()
    use_judge(yes, name="stub")
    import hinge_explore
    hinge_explore = importlib.reload(hinge_explore)  # its facts are built, and judged, at import
    seen = 0
    for s in hinge_explore.strategies:
        r = hinge_explore.m.respond(s)
        if not r.check().ok:
            continue
        doc = r.compile()
        assert doc.get("judgments"), s.__name__
        assert not doc["metadata"].get("judgments_not_placed"), s.__name__
        assert [i.to_dict() for i in validate(doc, "draft").issues if i.severity != "info"] == [], s.__name__
        seen += 1
    assert seen == 3
    use_judge(None)
    importlib.reload(hinge_explore)


@_ol03
def test_lexpile03_validator_on_non_art_answers_and_argue():
    validate = _validate03()
    use_judge(yes, name="stub")
    m = small(rejections=[
        {"id": "E", "ground": "101", "claims": [1], "items": [{"id": "e-1", "text": "A mental process.", "claims": [1]}]},
        {"id": "D1", "ground": "odp", "claims": [1, 2, 3]},
        {"id": "X1", "ground": "objection", "claims": [], "items": [{"id": "d-1", "text": "Fig. 3 lacks numeral 6."}]},
        {"id": "R1", "ground": "112b", "claims": [1, 2, 3],
         "items": [{"id": "b-1", "text": "\"the lever\" lacks antecedent basis.", "claims": [1, 2, 3]}]}])
    frame, lever = m.claims[1].element("a"), m.claims[1].element("b")
    spec = Teaches(m.spec.cite("A lever 5 is pivoted", "[0010]"))

    def s(r):
        r.answer(m.rejection("E"), lexpile.patentprosecution.officeaction.EligiblePracticalApplication("e-1", lexpile.patentprosecution.officeaction.Recites(frame), spec))
        r.answer(m.rejection("D1"), lexpile.patentprosecution.officeaction.TerminalDisclaimer(over="U.S. Pat. No. 1", ownership="common"))
        r.answer(m.rejection("X1"), lexpile.patentprosecution.officeaction.CorrectedDrawings("d-1", "Fig. 3 adds numeral 6",
                                                              support=m.spec.cite("a pin 6", "[0010]")))
        r.answer(m.rejection("R1"), lexpile.patentprosecution.officeaction.DefiniteAsWritten("b-1", lexpile.patentprosecution.officeaction.Recites(lever), spec))
    r = m.respond(s)
    rep = r.check()
    assert rep.ok, str(rep)
    doc = r.compile()
    assert [i.to_dict() for i in validate(doc, "draft").issues if i.severity == "error"] == []
    use_judge(None)


# ======================================== the file history: narrow by default, the record on request
def test_record_holds_the_spec_and_references_and_history_documents():
    d = hinge_dict()
    d["record"] = [{"id": "resp1", "kind": "response", "date": "2026-03-01", "title": "Response of 1 March 2026",
                    "text": "Applicant argued that Smith has no hinge.", "passages": {"p. 2": "Smith has no hinge."}}]
    m = Matter.from_dict(d)
    rec = m.record
    assert rec.get("smith") is m.references["smith"] and rec.get("app") is m.spec   # members, not copies
    assert [x.id for x in rec.list("response")] == ["resp1"]
    assert rec.passage("resp1", "p. 2") == "Smith has no hinge."
    assert ("resp1", "p. 2", "Smith has no hinge.") in rec.find("Smith has no hinge")
    idx = rec.index(("response",))
    assert idx == [{"id": "resp1", "kind": "response", "date": "2026-03-01", "title": "Response of 1 March 2026",
                    "pinpoints": ["p. 2"]}]
    assert "text" not in idx[0]


def _looker(where, bound_probe=False):
    calls = []

    def j(q, lookup=None):
        if q.kind == "supports" and lookup is not None:
            for _ in range(5 if bound_probe else 1):
                calls.append(lookup("smith", where))
        return Verdict(True, "ok", "stub")
    return j, calls


def test_judge_with_two_arguments_gets_bounded_lookups_and_they_are_logged(m):
    j, calls = _looker("5:3-8", bound_probe=True)
    use_judge(j, name="looker")
    judge.use_record(m.record, bound=3)
    try:
        t = Teaches(m.references["smith"].cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"),
                    "Smith's lid is lifted off the base for cleaning")
    finally:
        judge.use_record(None)
    assert len(calls) == 5 and calls[3].startswith("LOOK-UP REFUSED")      # the bound is enforced
    entry = next(x for x in judge.config.log if x["kind"] == "supports")
    assert len(entry["lookups"]) == 5 and sum(bool(x.get("refused")) for x in entry["lookups"]) == 2
    assert t.status == "hunch"                                             # same passage: a plain pass
    r = m.respond(lambda r: r.attack(m.rejection("rej-103"), DefeatsReference(t)))
    cert = r.certificate("draft")
    assert any(x.get("lookups") for x in cert["judgments"])


def test_one_argument_judge_gets_no_lookups(m):
    use_judge(yes)
    judge.use_record(m.record)
    try:
        Teaches(m.references["smith"].cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"), "x lifts")
    finally:
        judge.use_record(None)
    assert not any(x.get("lookups") for x in judge.config.log)
    assert all(not judge.config.cache[x["key"]]["question"]["lookups"] for x in judge.config.log)


def test_pass_found_only_in_another_passage_is_a_wrong_pinpoint(m):
    j, _ = _looker("1:5-9")
    use_judge(j, name="looker")
    judge.use_record(m.record)
    try:
        with lenient():
            t = Teaches(m.references["smith"].cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"),
                        "Smith's lid is lifted off the base for cleaning")
    finally:
        judge.use_record(None)
    assert t.status == "elsewhere" and t.elsewhere == "1:5-9"
    r = m.respond(lambda r: r.attack(m.rejection("rej-103"), DefeatsReference(t)))
    assert "wrong-pinpoint" in {i.code for i in r.check("draft").warnings}
    assert "wrong-pinpoint" in {i.code for i in r.check("file").errors}


def test_exegize_refuses_an_argument_paired_with_the_wrong_kind_of_fact(m):
    # REAL: the reader gave MissingElement a Teaches fact and the build crashed in argument_text
    ex = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda prompt: items(i3={"facts": ["f1"]}))
    assert any(i.code == "bad-item" and "MissingElement takes Absent" in i.message for i in ex.issues)
    mixed = lexpile.patentprosecution.officeaction.exegize(DRAFT, m, lambda prompt: items(i3={"facts": ["f1", "a1"]}))
    assert any(i.code == "fact-left-out" and "f1" in i.message for i in mixed.issues)
    assert "MissingElement(e1, a1)" in mixed.code


def test_exegize_quote_with_inner_punctuation_or_ellipsis_is_carried(m):
    # REAL: "connector." and "a ... b" quotes of claim words were reported as not carried
    words = m.claims[1].elements[0].text.split()
    q1 = " ".join(words[:3]) + "."
    q2 = words[0] + " ... " + " ".join(words[-2:])
    draft = DRAFT + f" Claim 1 recites “{q1}” and “{q2}”."
    ex = lexpile.patentprosecution.officeaction.exegize(draft, m, lambda prompt: ITEMS)
    assert not [i for i in ex.issues if i.code == "quote-not-carried"]
    bad = lexpile.patentprosecution.officeaction.exegize(DRAFT + " It says “zzz qqq www”.", m, lambda prompt: ITEMS)
    assert [i for i in bad.issues if i.code == "quote-not-carried"]
