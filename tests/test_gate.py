"""Lane GATE (9 December 2026): an absence's search terms match at the start of a word, not inside one.

The old substring test found "duct" inside "product" and "conduct", and every such hit became a judged window. The
end of a term stays open: drafted programs search stems ("calibrat") and rely on plurals ("ducts") being found.
(The estimate-advisory ruling of the same night is tested in test_conf.py, which runs with the shipped defaults.)
"""
from __future__ import annotations

import pytest

from lexpile.patentprosecution.officeaction import Absent, Reference, use_judge
from lexpile.patentprosecution.officeaction.facts import term_in, term_pattern


@pytest.fixture(autouse=True)
def clean():
    use_judge(None)
    yield
    use_judge(None)


def ref(text, passages=None):
    return Reference("x", "Doe US 1", "Doe", text=text, passages=passages or {})


def test_duct_does_not_match_inside_product_or_conduct():
    a = Absent(ref("The product is packed. Staff conduct checks. Heat is conducted away."), "a duct", terms=("duct",))
    assert a.term_hits == [] and a.hit_windows == [] and a.status == "verified"


def test_duct_still_matches_the_word_and_its_plural_and_inflections():
    for text in ("Air flows through a duct.", "Two ducts carry air.", "The ducted fan.", "A Duct, sealed."):
        a = Absent(ref(text), "a duct", terms=("duct",))
        assert a.term_hits == ["duct"] and len(a.hit_windows) == 1, text


def test_a_stem_still_finds_the_words_it_begins():
    a = Absent(ref("Each sensor is calibrated at start-up; calibration repeats hourly."), "calibration",
               terms=("calibrat",))
    assert a.term_hits == ["calibrat"]
    assert not term_in("calibrat", "recalibrated")  # inside a word: no


def test_windows_come_only_from_passages_that_hold_the_word():
    passages = {"[0010]": "The product ships in a box.", "[0011]": "A duct leads to the vent."}
    a = Absent(ref(" ".join(passages.values()), passages), "a duct", terms=("duct",))
    assert [w for _, w in a.hit_windows] == ["[Doe, [0011]] A duct leads to the vent."]


def test_multiword_terms_and_terms_that_start_with_a_mark():
    assert term_in("energy storage", "an energy\n storage unit") and not term_in("energy storage", "synergy storage")
    assert term_in("(22)", "the hinge(22) pivots")  # no word boundary asked before a mark
    assert term_pattern("   ") is None
