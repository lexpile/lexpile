"""Tests for the faults lane REAL found running real cases (8 Dec 2026). One test per fix."""
import copy

import pytest

from lexpile.patentprosecution.officeaction import (Absent, Argue, Matter, Teaches, Verdict, judge, use_judge)
from lexpile.patentprosecution.officeaction import adapters as ad
from lexpile.patentprosecution.officeaction.exegize import _quotes
from lexpile.patentprosecution.officeaction.model import covers, cited_parts, find_span, normalize

TEXT = ("[0010] A frame 2 carries a lever 5.\n\n[0011] The lever 5 is pivoted at a pin 6 and swings freely.\n\n"
        "[0012] FIG. 3 is a side view of the frame 2.\n\n[0013] The pin 6 is steel.")
PASS = {"[0010]": "A frame 2 carries a lever 5.", "[0011]": "The lever 5 is pivoted at a pin 6 and swings freely.",
        "[0012]": "FIG. 3 is a side view of the frame 2.", "[0013]": "The pin 6 is steel."}


def matter(where="P0011", feature="lever 5", ground="102", refs=("smith",)):
    d = {
        "application": "00/000,002 (fictional)",
        "spec": {"text": "A handle 9 is fixed.", "passages": {"p. 1, l. 1": "A handle 9 is fixed to the frame-",
                                                              "p. 1, l. 2": "work by a bolt."}},
        "claims": [{"number": 1, "text": "A tool comprising: a frame; and a handle fixed to the frame.",
                    "elements": {"a": "a frame", "b": "a handle fixed to the frame"}}],
        "references": [{"id": "smith", "citation": "Smith US 1", "short": "Smith", "text": TEXT, "passages": PASS},
                       {"id": "jones", "citation": "Jones US 2", "short": "Jones", "text": "A cover 4.",
                        "passages": {"[0001]": "A cover 4."}}],
        "rejections": [{"id": "R1", "ground": ground, "claims": [1], "references": list(refs),
                        "mappings": [{"element": "1.b", "reference": "smith", "where": where, "feature": feature,
                                      "examiner_words": f"a handle ({feature})"}]}],
    }
    if ground == "103":
        d["rejections"][0]["rationale"] = {"text": "to add a cover"}
    return Matter.from_dict(copy.deepcopy(d))


@pytest.fixture(autouse=True)
def _reset():
    use_judge(None)
    yield
    use_judge(None)


class Rec:
    def __init__(self):
        self.qs = []

    def __call__(self, q):
        self.qs.append(q)
        return Verdict(True, "ok", "stub")


# ---- examiner pinpoints in the record's form (ET1 #1)
def test_examiner_pinpoint_forms_resolve_to_record_keys():
    m = matter()
    s = m.references["smith"]
    assert s.resolve("P0011") == (["[0011]"], [])
    assert s.resolve("[P0010-P0011]")[0] == ["[0010]", "[0011]"]
    assert s.resolve("Fig. 3, para. 13")[0] == ["Fig. 3", "[0013]"]
    assert s.resolve("Figure 3, 5-6")[1] == ["5-6"]  # flagged, not guessed
    assert m.rejection("R1").mappings[0].features[0].keys == ["[0011]"]
    assert "pivoted" in s.passage(["[0011]"]) and "side view" in s.passage("Fig. 3")
    assert cited_parts("P0060-P0060-P0064") == [("para", 60, 64)]
    assert covers("Fig. 5, P0072-P0074", "[0073]") and not covers("P0072-P0074", "[0075]")
    assert "Fig. 3" in s.figure_names


def test_same_passage_shows_the_examiners_passage_and_feature():
    m = matter(where="P0010")
    rec = Rec()
    use_judge(rec, strict=False)
    f = Teaches(m.references["smith"].cite("swings freely", "[0011]"), "Smith's lever 5 swings freely")
    r = m.respond()
    r.attack(m.rejection("R1"), Argue("no-anticipation-mischaracterized", m.claims[1].element("b"), f))
    r.check("draft")
    sp = [q for q in rec.qs if q.kind == "same-passage"]
    assert sp and "A frame 2 carries a lever 5." in sp[0].shown and "THE EXAMINER'S FEATURE: lever 5" in sp[0].shown


def test_compound_citation_that_covers_the_fact_asks_nothing():
    m = matter(where="Fig. 3, P0010-P0012")
    rec = Rec()
    use_judge(rec, strict=False)
    f = Teaches(m.references["smith"].cite("swings freely", "[0011]"), "Smith's lever 5 swings freely")
    r = m.respond()
    r.attack(m.rejection("R1"), Argue("no-anticipation-mischaracterized", m.claims[1].element("b"), f))
    r.check("draft")
    assert not [q for q in rec.qs if q.kind == "same-passage"]


# ---- Argue under an element scheme gets the class's checks
def test_argue_under_element_schemes_gets_the_structural_checks():
    m = matter(ground="103", refs=("smith", "jones"))
    use_judge(None, strict=False)
    ab = Absent(m.references["smith"], "a handle", terms=("handle",))
    r = m.respond()
    r.attack(m.rejection("R1"), Argue("no-obviousness-missing-limitation", m.claims[1].element("b"), ab))
    assert "attacks-references-individually" in r.check("draft").codes()
    m2 = matter()
    r2 = m2.respond()
    r2.attack(m2.rejection("R1"), Argue("no-anticipation-mischaracterized", m2.claims[1].element("b"),
                                       Teaches(m2.references["jones"].cite("A cover 4.", "[0001]"), "Jones has a cover")))
    assert "wrong-reference" in r2.check("draft").codes()


# ---- narrow questions are shown the examiner's mapping (inputs, not prompt length)
def test_relevant_claimed_sufficient_are_shown_the_mapping():
    m = matter()
    rec = Rec()
    use_judge(rec, strict=False)
    f = Teaches(m.references["smith"].cite("swings freely", "[0011]"), "Smith's lever 5 swings freely")
    r = m.respond()
    r.attack(m.rejection("R1"), Argue("no-anticipation-mischaracterized", m.claims[1].element("b"), f))
    r.check("draft")
    for kind in ("relevant", "claimed", "sufficient"):
        q = next(q for q in rec.qs if q.kind == kind)
        assert "THE EXAMINER'S MAPPING" in q.shown and "lever 5" in q.shown, kind
    assert "THE ARGUMENT:" in next(q for q in rec.qs if q.kind == "relevant").shown


# ---- survey: a numeral with no pinpoint is shown the passages that name it
def test_survey_shows_passages_naming_the_numeral():
    m = matter(where="", feature="5")
    rec = Rec()
    use_judge(rec, strict=False)
    res = m.survey()
    q = next(q for q in rec.qs if q.kind == "mapping")
    assert "[Smith, [0010]]" in q.shown and res[0].holds is True
    assert m.references["smith"].mentions("6") == [("[0011]", PASS["[0011]"]), ("[0013]", PASS["[0013]"])]


# ---- a hyphen at a line break does not defeat a true quotation
def test_hyphen_at_line_break_is_folded():
    m = matter()
    assert normalize("frame-\nwork") == normalize("frame-work")
    assert find_span("A frame-\nwork bolt", "frame-work bolt") == (2, 18)
    assert m.spec.cite("fixed to the frame-work by a bolt", "p. 1, ll. 1-2").status == "verified"


# ---- an absence hit is shown the passage that holds it, labelled
def test_absence_hit_window_is_the_passage():
    m = matter()
    ab = Absent(m.references["smith"], "a steel part", terms=("steel",))
    assert ab.hit_windows == [("steel", "[Smith, [0013]] The pin 6 is steel.")]


# ---- cache key carries the judge's model and prompt version (ET1 #3)
def test_cache_key_carries_judge_identity():
    q = judge.Question("supports", "S", "T")

    def stub(x):
        return Verdict(True, "", "stub")
    use_judge(stub)
    k0 = q.key()
    j = ad.claude_judge(runner=lambda *a, **k: None)
    use_judge(j)
    k1 = q.key()
    assert k1 != k0
    use_judge(j, name=f"x {j.model} {j.prompt_version}")
    k2 = q.key()
    use_judge(stub, name=f"x {j.model} {j.prompt_version}")
    assert q.key() == k2  # a name that already holds the identity keeps its keys
    assert judge.judge_identity(ad.panel_judge([j, j])) == f"{j.model} + {j.model} {j.prompt_version}"


# ---- exegize: quote marks pair by kind (ET1 #7)
def test_quote_marks_pair_by_kind():
    got = [q for _, _, q in _quotes('He said “the "inner" lever” and "the pin".')]
    assert got == ['the "inner" lever', "the pin"]


# ---- a drawing-only citation is not put to a judge that cannot see it (ET1 #2)
def test_figure_only_citation_is_not_judged_as_a_passage():
    m = matter(where="Fig. 3")
    rec = Rec()
    use_judge(rec, strict=False)
    f = Teaches(m.references["smith"].cite("swings freely", "[0011]"), "Smith's lever 5 swings freely")
    r = m.respond()
    r.attack(m.rejection("R1"), Argue("no-anticipation-mischaracterized", m.claims[1].element("b"), f))
    rep = r.check("draft")
    assert not [q for q in rec.qs if q.kind in ("same-passage", "figure")]
    # lane FRICTION2: a text fact on a drawing-only mapping is put to the text relevance question; the figure is not
    # read, and the report says so in one line
    assert [q for q in rec.qs if q.kind == "relevant"]
    assert "figure-not-read" in rep.codes() and "figure-unchecked" not in r.check("file").codes()


# ---- the sufficient judgment is shown the amendment an argument rests on; a claim pinpoint names its patent
def test_amendment_is_shown_and_claim_pinpoint_names_the_patent():
    from lexpile.patentprosecution.officeaction import ObjectionCured
    d = {"application": "00/000,003 (fictional)", "spec": {"text": "A lever.", "passages": {}},
         "claims": [{"number": 1, "text": "A tool, wherein , and a lever.", "elements": {"a": "wherein , and a lever"}}],
         "references": [{"id": "p", "citation": "Pat US 9,999,999 B2", "short": "Pat", "text": "1. A tool.",
                         "passages": {"claim 1": "A tool with a lever."}}],
         "rejections": [{"id": "X1", "ground": "objection", "claims": [1],
                         "items": [{"id": "o-1", "text": "Claim 1 reads \"wherein , and\".", "claims": [1]}]}]}
    m = Matter.from_dict(d)
    rec = Rec()
    use_judge(rec, strict=False)
    r = m.respond()
    r.attack(m.rejection("X1"), ObjectionCured("o-1", r.amend(1, delete=", and")))
    r.check("draft")
    q = next(q for q in rec.qs if q.kind == "sufficient")
    assert "Claim 1 is amended: the words “, and” are deleted" in q.shown
    # 0.3 (lane APPLY): the statement is the pack scheme's conclusion, labelled with what it answers
    assert q.statement.startswith("An objection to the claims") and "item o-1" in q.statement
    assert "traverses" not in q.statement
    t = Teaches(m.references["p"].cite("A tool with a lever.", "claim 1"), "Pat's claim 1 recites a lever")
    assert t.cite.labelled.startswith("[Pat, Pat US 9,999,999 B2, claim 1]")


def test_whole_ground_relevance_shows_what_the_examiner_says():
    from lexpile.patentprosecution.officeaction import PatentablyDistinct, Recites
    d = {"application": "00/000,004 (fictional)", "spec": {"text": "A lever.", "passages": {}},
         "claims": [{"number": 1, "text": "A tool with a lever.", "elements": {"a": "a lever"}}],
         "references": [{"id": "p", "citation": "Pat US 9,999,999 B2", "short": "Pat", "text": "1. A tool.",
                         "passages": {"claim 1": "A tool."}}],
         "rejections": [{"id": "R1", "ground": "odp", "claims": [1], "references": ["p"],
                         "rationale": {"text": "the claims are not patentably distinct from claim 1 of Pat"}}]}
    m = Matter.from_dict(d)
    rec = Rec()
    use_judge(rec, strict=False)
    r = m.respond()
    t = Teaches(m.references["p"].cite("A tool.", "claim 1"), "Pat's claim 1 recites a tool")
    r.attack(m.rejection("R1"), PatentablyDistinct(None, Recites(m.claims[1].element("a")), t))
    r.check("draft")
    q = next(q for q in rec.qs if q.kind == "relevant")
    assert "not patentably distinct from claim 1 of Pat" in q.shown
    assert "(Pat is Pat US 9,999,999 B2)" in q.shown
    qs = next(q for q in rec.qs if q.kind == "sufficient")
    assert "The Office Action states: the claims are not patentably distinct" in qs.shown
