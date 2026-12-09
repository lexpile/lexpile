"""Lane MECH (8 Dec 2026): the code-exact citation checks made exact, from the planted-fault study
(the mech_faults measurement study). One block per fix; the report's own miss
examples are the 19082775 (Strempke) cases. No model is called."""
import copy
from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import Matter, Reference, Teaches, lenient, use_judge
from lexpile.patentprosecution.officeaction.errors import ElisionDropsNegation, QuoteNotFound, WrongPinpoint
from lexpile.patentprosecution.officeaction.facts import PatentablyDistinct
from lexpile.patentprosecution.officeaction.model import (ELISION_NEGATIONS, FOLDINGS, contains_tokens, find_span, normalize, quote_in, tokens)
from lexpile.patentprosecution.officeaction.response import ALLOWANCE_RATE, Response

EX = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture(autouse=True)
def _reset():
    use_judge(None)
    yield
    use_judge(None)


@pytest.fixture(scope="module")
def strempke():
    return Matter.from_json(EX / "real_19082775" / "matter.json").references["strempke"]


def cite(ref, quote, where):
    with lenient():
        return ref.cite(quote, where)


P147 = "support member 180 includes an elongated body or main body 183 , that has a generally cylindrical shape"
R = Reference("r", "R", text="The first arm is steel. The lever 5 is pivoted at a pin.", passages={
    "p. 14, l. 10": "The housing ( 452 ) is closed.", "p. 14, l. 11": "The lever 5 is", "p. 14, l. 12": "pivoted at a pin.",
    "[0040]": "The first arm is steel.", "[0041]": "The arm is not unsafe and holds main body 183, about 1.5 mm.",
    "[0042]": "The base may be wood, and it is optionally painted.", "[0090]": "A filter removes noise."})


# ------------------------------------------------------------------ 1. token boundaries
def test_tokens_are_whole_words_and_numerals():
    assert tokens("main body 183, about 1.5 mm; 10–20 meas-\nuring P0093-P0095") == [
        "main", "body", "183", ",", "about", "1.5", "mm", ";", "10-20", "measuring", "p0093-p0095"]
    assert contains_tokens("body 183", "main body 183.") and not contains_tokens("body 18", "main body 183.")


@pytest.mark.parametrize("quote", [
    "support member 180 extends through an opening 186 of corresponding size in the rear section 7",  # 70 -> 7
    "support 180 is positioned in rear section 70 on one side of measuring bar 2",  # 20 -> 2
    "pport member 180 includes an elongated body or main body 183",  # starts mid-word
    "cludes an elongated body or main",  # "in" dropped from "includes"
    "support member 180 includes an elongated body or main body 18",  # 183 -> 18
])
def test_report_substring_misses_are_refused(strempke, quote):
    c = cite(strempke, quote, "[0147]")
    assert c.status == "failed" and c.code == "quote-not-found"
    with pytest.raises(QuoteNotFound):
        strempke.cite(quote, "[0147]")


def test_negative_prefix_and_numeral_cut_are_refused():
    assert cite(R, "safe and holds", "[0041]").status == "failed"  # "safe" from "unsafe"
    assert cite(R, "main body 18", "[0041]").status == "failed"
    assert cite(R, "about 1", "[0041]").status == "failed"  # a decimal cut short
    assert cite(R, "main body 183", "[0041]").exact
    assert quote_in("arm is", "The arm is steel") == "" and quote_in("rm is", "The arm is steel") is None


def test_element_part_is_a_slice_on_word_boundaries():
    from lexpile.patentprosecution.officeaction.model import Element
    e = Element(1, "a", "a lever pivoted at a pin")
    assert e.part("lever pivoted").text == "lever pivoted"
    with pytest.raises(ValueError):
        e.part("ever pivoted")


# ------------------------------------------------------------------ 2. adjacent wrong pinpoint vs a true span
def test_report_adjacent_pinpoint_is_wrong_pinpoint(strempke):
    c = cite(strempke, P147, "[0148]")  # the quotation is all in [0147]
    assert c.status == "failed" and c.code == "wrong-pinpoint" and "[0147]" in c.note
    with pytest.raises(WrongPinpoint):
        strempke.cite(P147, "[0148]")
    assert cite(strempke, P147, "[0147]").exact


def test_quote_only_in_the_neighbour_is_wrong_pinpoint_but_a_true_span_is_an_allowance():
    c = cite(R, "pivoted at a pin", "p. 14, l. 11")
    assert c.status == "failed" and c.code == "wrong-pinpoint" and "p. 14, l. 12" in c.note
    s = cite(R, "The lever 5 is pivoted at a pin", "p. 14, l. 11")
    assert s.status == "verified" and s.allowances == ["spans p. 14, l. 11 to p. 14, l. 12"] and not s.exact
    assert Response._cite_class(s, "") == "adjacent-passage span"
    s2 = cite(R, "The lever 5 is pivoted at a pin", "p. 14, l. 12")  # cited at the second line: spans back
    assert s2.status == "verified" and not s2.exact


# ------------------------------------------------------------------ 3. elision
def test_report_elision_dropping_not_is_an_error():
    ref = Reference("v", "V", passages={"[0083]": "the medication administration system to administer (or not to "
                                                  "administer) the medication based on the prediction"})
    q = "medication administration system to administer (or ... to administer) the medication based on"
    c = cite(ref, q, "[0083]")
    assert c.status == "failed" and c.code == "elision-drops-negation" and c.dropped == ["not"] and "'not'" in c.note
    with pytest.raises(ElisionDropsNegation):
        ref.cite(q, "[0083]")


def test_elision_is_never_exact_and_checks_the_gap_against_one_list():
    # operator ruling, 8 Dec 2026: "dropping may or in some embodiments is not a defect"; only a negation is
    ok = cite(R, "The base ... wood", "[0042]")  # gap "may be": a modal, allowed
    assert ok.status == "verified" and not ok.exact and ok.code == "" and ok.dropped == []
    assert Response._cite_class(ok, "") == "elided quotation"
    good = cite(R, "The arm is ... and holds main body 183", "[0041]")  # gap "not unsafe"
    assert good.status == "failed" and good.code == "elision-drops-negation" and good.dropped == ["not"]
    fine = cite(R, "The base may be wood ... painted", "[0042]")  # gap ", and it is optionally": allowed
    assert fine.status == "verified" and not fine.exact and fine.dropped == []
    plain = cite(R, "The first ... steel", "[0040]")  # gap "arm is": nothing dropped
    assert plain.status == "verified" and not plain.exact and Response._cite_class(plain, "") == "elided quotation"
    assert cite(R, "The first arm ...", "[0040]").status == "verified" and not cite(R, "The first arm ...", "[0040]").exact
    assert cite(R, "steel ... The first", "[0040]").status == "failed"  # out of order
    assert cite(R, "The lever 5 is ... pin", "p. 14, l. 11").status == "failed"  # never across into a neighbour
    assert {"not", "no", "never", "without", "neither", "nor", "cannot", "n't", "fails"} <= set(ELISION_NEGATIONS)
    assert not {"may", "can", "could", "might", "optionally", "preferably", "generally", "about"} & set(ELISION_NEGATIONS)
    assert ALLOWANCE_RATE["elided quotation"] > 0


def test_report_reversed_elision_is_not_rescued_by_the_neighbour(strempke):
    q = "extends through an opening 186 ... shown, as one example, support member 180"  # parts reversed in [0147]
    assert cite(strempke, q, "[0147]").status == "failed"


def test_contraction_in_the_gap_is_a_negation():
    ref = Reference("x", "X", passages={"[0001]": "The valve doesn't open under load at all."})
    assert cite(ref, "The valve ... open under load", "[0001]").dropped == ["n't"]


# ------------------------------------------------------------------ 4. pinpoint forms resolved to the passage
@pytest.mark.parametrize("where", ["P0147", "para. 147", "¶ 147", "paragraph [0147]", "[0147], [0057]"])
def test_report_examiner_forms_resolve_right_place(strempke, where):
    c = cite(strempke, P147, where)
    assert c.status == "verified" and c.exact and c.keys == ["[0147]"]


@pytest.mark.parametrize("where", ["P0126", "para. 126", "¶ 126", "[0126], [0057]"])
def test_report_examiner_forms_resolve_wrong_place(strempke, where):
    c = cite(strempke, P147, where)
    assert c.status == "failed" and c.code == "wrong-pinpoint"


def test_page_and_line_forms_resolve_and_what_cannot_resolve_is_never_exact():
    for where in ("page 14, line 11", "page 14, lines 11-12", "p. 14", "p. 14, ll. 11-12"):
        assert cite(R, "The lever 5 is", where).exact, where
    assert cite(R, "The lever 5 is", "p. 15").status in ("found", "failed")
    f = cite(R, "The first arm is steel", "col. 3, ll. 1-5")  # no rule reads it
    assert f.status == "found" and not f.exact and Response._cite_class(f, "") == "window match, pinpoint not resolved"
    assert cite(R, "The first arm is steel", "Abs.").status == "found"
    fig = Reference("f", "F", text="FIG. 3 is a side view. The pin 6 is steel.",
                    passages={"[0010]": "FIG. 3 is a side view.", "[0011]": "The pin 6 is steel."})
    assert cite(fig, "The pin 6 is steel", "FIG. 3").status == "found"  # a figure is not a passage
    assert cite(fig, "The pin 6 is steel", "FIG. 3, [0011]").exact


# ------------------------------------------------------------------ 5. foldings both sides; OCR confusables
@pytest.mark.parametrize("quote,fold", [
    ("The ﬁrst arm", "ligature"), ("The first arm is ste\u00adel", "soft hyphen or zero-width character"),
    ("The first arm is st-\neel", "hyphen at a line break"), ("The\u00a0first arm", "non-breaking or special space"),
])
def test_foldings_are_normalization_only(quote, fold):
    c = cite(R, quote, "[0040]")
    assert c.status == "verified" and c.exact and fold in c.normalized and "normalization only" in c.note


def test_foldings_apply_to_the_source_too():
    ref = Reference("s", "S", passages={"[0001]": "The ﬁlter is self‑locking and sta\u00adble."})
    c = cite(ref, "The filter is self-locking and stable", "[0001]")
    assert c.exact and {"ligature", "dash or hyphen look-alike", "soft hyphen or zero-width character"} <= set(c.normalized)
    assert normalize("“a”\u00a0b – c") == normalize('"a" b - c') and set(FOLDINGS) >= {"ligature", "typographic quotation mark"}


def test_report_ocr_confusable_label_is_its_own_class():
    action = Reference("action", "Action", kind="office_action", passages={
        "p. 14": "Taught as file format conversion and reduction in P0071, POO9O. Also, see Fig. 4C."})
    c = cite(action, "file format conversion and reduction in P0071, P0090", "p. 14")
    assert c.status == "verified" and not c.exact and any(a.startswith("ocr-confusable") for a in c.allowances)
    assert Response._cite_class(c, "") == "ocr-confusable" and ALLOWANCE_RATE["ocr-confusable"] > 0
    assert cite(action, "flle format conversion", "p. 14").status == "failed"  # never in the words of a quotation
    w = cite(R, "A filter removes noise", "POO9O")  # an OCR-read pinpoint label
    assert w.status == "verified" and not w.exact and Response._cite_class(w, "") == "ocr-confusable"


# ------------------------------------------------------------------ 6. accounting and the response check
def _matter():
    d = {"application": "00/000,009 (fictional)", "spec": {"text": "A handle."},
         "claims": [{"number": 1, "text": "A tool comprising a lever.", "elements": {"a": "a lever"}}],
         "references": [{"id": "r", "citation": "R US 1", "short": "R", "text": "x",
                         "passages": dict(R.passages)}],
         "rejections": [{"id": "R1", "ground": "102", "claims": [1], "references": ["r"],
                         "mappings": [{"element": "1.a", "reference": "r", "where": "[0040]"}]}]}
    return Matter.from_dict(copy.deepcopy(d))


@pytest.mark.parametrize("quote,where,code", [
    ("pivoted at a pin", "p. 14, l. 11", "wrong-pinpoint"),
    ("The arm is ... and holds main body 183", "[0041]", "elision-drops-negation"),
    ("main body 18", "[0041]", "quote-not-found"),
])
def test_response_check_names_the_code(quote, where, code):
    m = _matter()
    t = Teaches(cite(m.references["r"], quote, where))
    r = m.respond(name="probe")
    r.attack(m.rejection("R1"), PatentablyDistinct(None, t))
    for level in ("draft", "file"):
        assert code in {i.code for i in r.check(level).errors}


def test_only_a_boundary_true_verbatim_match_at_a_resolved_pinpoint_is_exact():
    m = _matter()
    ref = m.references["r"]
    rows = {"exact": cite(ref, "The first arm is steel", "P0040"),
            "adjacent-passage span": cite(ref, "The lever 5 is pivoted at a pin", "p. 14, l. 11"),
            "elided quotation": cite(ref, "The first ... steel", "[0040]"),
            "bracketed alteration": cite(ref, "[t]he first arm", "[0040]"),
            "ocr-confusable": cite(ref, "A filter removes noise", "POO9O"),
            "window match, pinpoint not resolved": cite(ref, "x", "col. 3, ll. 1-5")}
    for want, c in rows.items():
        assert Response._cite_class(c, "") == want, (want, c.allowances, c.status)
        assert c.exact == (want == "exact")
    r = m.respond(name="probe")
    r.attack(m.rejection("R1"), PatentablyDistinct(None, *[Teaches(c) for c in rows.values()]))
    exact, classes = r._match_classes()
    assert exact == 1 and sorted(classes) == sorted(k for k in rows if k != "exact")


def test_find_span_is_boundary_true():
    text = "The rear section 70 holds bar 20. The bar 2 is short."
    a, b = find_span(text, "bar 2")
    assert text[a:b] == "bar 2" and a == text.index("The bar 2") + 4
