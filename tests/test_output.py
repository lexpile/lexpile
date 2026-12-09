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
