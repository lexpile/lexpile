"""Lane OUTPUT: checks over the PRINTED text, the bracket regression, pinpoint forms, what counts as an answer."""
import re

from lexpile.patentprosecution.officeaction.model import Reference, quote_in
from lexpile.patentprosecution.officeaction.prose import _quoted, paragraph_flags, unquoted
from lexpile.patentprosecution.officeaction.rules import RULES


def test_every_rule_sentence_prints_intact():
    """MPEP 2181 printed as the term ‘’ or ‘’: the replacement "‘\\1’" was not a raw string."""
    for k, r in RULES.items():
        if r.form != "quote":
            continue
        p = _quoted(r.text)
        assert "\x01" not in p, k
        assert unquoted(p) == r.text.rstrip("."), k
        for words in re.findall(r'"([^"]*)"', r.text):
            assert f"‘{words}’" in p, (k, words)


def test_mpep_2181_keeps_means_and_step():
    p = _quoted(RULES["mpf-presumption"].text)
    assert "the term ‘means’ or ‘step’" in p


def test_verbatim_bracket_label_matches_first():
    # ET1 mech_faults2 bracket_probe_new.json: verbatim quotes holding a bracketed label were refused
    page = "classification codes. Also, see [P0090] The molecular data can be combined"
    assert quote_in("codes. Also, see [P0090] The molecular data can be", page) == ""
    assert quote_in("generative model (See [P0018-P0019] the molecular data may include,",
                    "a generative model (See [P0018-P0019] the molecular data may include, for example") is not None
    assert quote_in("probabilities (p ε [0,1]) were transformed into a",
                    "The probabilities (p ε [0,1]) were transformed into a score") == ""
    # a real bracketed alteration still reads as the original letter
    assert quote_in("[t]he lid is lifted", "The lid is lifted off") is not None


def _para_ref():
    return Reference("v", "Vlad US 1", "Vlad", text="[0001] one alpha. [0002] two beta.",
                     passages={"[0001]": "one alpha.", "[0002]": "two beta."})


def test_pinpoint_form_unresolvable():
    ref = _para_ref()
    assert "keyed by paragraph" in (ref.unresolvable_form("col. 3, ll. 1-5") or "")
    assert ref.unresolvable_form("[0002]") is None
    assert "past" in (ref.unresolvable_form("[0099]") or "")
    assert ref.unresolvable_form("Fig. 3") is None
    c = ref.cite("two beta", "col. 3, ll. 1-5")
    assert c.status == "found" and c.code == "pinpoint-form-unresolvable"


def test_flags_on_printed_paragraphs():
    ids = ["101-2", "R1", "1.f"]
    assert any(c == "empty-slot" for c, _ in paragraph_flags("are patentable over  for at least the same reasons.", ids))
    assert any(c == "internal-label" for c, _ in paragraph_flags("Applicant traverses the §101 issue 101-2.", ids))
    assert any(c == "bad-page-range" for c, _ in paragraph_flags("It is. ⟦Office Action, 13-11⟧", ids))
    assert not paragraph_flags("Claims 2–18 depend from claim 1. ⟦Smith, 4:10-25; Office Action at 11-12⟧", ids)
    # quoted words are the source's, not the free layer: an id inside a quotation is not a label
    assert not paragraph_flags("Smith states: “see R1 here” ⟦Smith ¶ [0001]⟧", ids)


def test_straight_quoted_words_are_not_an_empty_slot():
    """A claim typo quoted by the action ("wherein , and when") is quoted text, not a slot printed empty."""
    import importlib
    prose = importlib.import_module("lexpile.patentprosecution.officeaction.prose")
    assert prose._mask('which read "wherein , and when". The') == 'which read "Q". The'
    assert not any(rx.search(prose._mask('which read "wherein , and when". The')) for rx, _ in prose._EMPTY)


def test_a_date_is_not_a_backwards_page_range():
    """Lane LOADFIX item 4: the absence argument over the action cited "Office Action mailed 2026-05-12"."""
    ids = ["R1"]
    for cite in ("Office Action mailed 2026-05-12", "Office Action mailed 05-12-2026", "Office Action of 5/12/2026",
                 "Office Action mailed 2026-12-01, at 3-4"):
        assert not paragraph_flags(f"It is absent. ⟦{cite}⟧", ids), cite
    # a real backwards range beside a date is still caught
    assert any(c == "bad-page-range" for c, _ in paragraph_flags("It is. ⟦Office Action mailed 2026-05-12, at 13-11⟧", ids))


def test_an_amended_element_can_be_argued():
    """Lane LOADFIX item 5: an element changed by an insertion or replacement prints the amended words; the printed-
    text check compared them to the original claim and the bare amendment words only (printed-quotation-altered)."""
    from pathlib import Path

    from lexpile.patentprosecution.officeaction import Absent, Matter, MissingElement
    m = Matter.from_json(Path(__file__).resolve().parents[1] / "examples" / "hinge" / "matter.json")
    absent = Absent(m.references["smith"], "any hinge or other pivotal coupling between the lid and the base",
                    terms=("hinge", "pivot", "rotat", "swing"))
    for kw in ({"insert": ("about a pivot axis parallel to a rear edge of the base",
                           "pivotally coupling the lid to the base")},
               {"replace": ("pivotally coupling", "pivotally and releasably coupling")}):
        r = m.respond(name="amend")
        a = r.amend(1, **kw)
        assert a.new_elements and a.new_elements[0].text != m.claims[1].element("hinge").text
        r.attack(m.rejection("rej-102"), MissingElement(a.new_elements[0], absent))
        codes = [i.code for i in r.check().issues]
        assert "printed-quotation-altered" not in codes, kw
        assert "unclaimed-feature" not in codes, kw
    # the original element, once amended away, is still not a limitation of the claim
    r = m.respond(name="amend-old")
    r.amend(1, replace=("pivotally coupling", "pivotally and releasably coupling"))
    r.attack(m.rejection("rej-102"), MissingElement(m.claims[1].element("hinge"), absent))
    assert "unclaimed-feature" in [i.code for i in r.check().issues]
