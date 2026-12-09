"""Lane PRINTFIX: the printed paper must not state what the program and the record do not support.

Synthetic fixtures built on a copy of examples/hinge (and the event-loader fixture); no model.
"""
import json
import shutil
from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import Absent, Argue, Matter, MissingElement, NoRationale, Teaches
import importlib
from lexpile.patentprosecution.officeaction.compile import _Doc, compile_response
from lexpile.patentprosecution.officeaction.facts import Inference

_prose = importlib.import_module("lexpile.patentprosecution.officeaction.prose")
HINGE = Path(__file__).resolve().parents[1] / "examples" / "hinge"
ACTION = ("Claims 1 and 2 are rejected under 35 U.S.C. 102(a)(1) as anticipated by Smith. Smith discloses a hinge "
          "pivotally coupling the lid to the base (latch 22, 4:10-25). The term pivot axis in claims 1 and 3 is unclear "
          "because the rear edge has no stated position. Jones discloses: the hinge defines a pivot axis parallel to a "
          "rear edge of the base (rod 40, [0021]).")


def _matter(tmp_path, edit=None, action=True) -> Matter:
    d = tmp_path / "hinge"
    shutil.copytree(HINGE, d)
    m = json.loads((d / "matter.json").read_text(encoding="utf-8"))
    if action:
        (d / "action.txt").write_text(ACTION, encoding="utf-8")
        m["references"].append({"id": "action", "kind": "office_action", "citation": "Office Action",
                                "short": "Action", "text_file": "action.txt"})
    if edit:
        edit(m)
    (d / "matter.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    return Matter.from_json(d / "matter.json")


def _rej(m, rid):
    return next(r for r in m["rejections"] if r["id"] == rid)


def _two_refs_for_3a(m, smith_where=""):
    """rej-103 over Smith and Jones; 3.a listed under Smith (nothing cited unless smith_where) and cited in Jones."""
    r = _rej(m, "rej-103")
    r["references"] = ["smith", "jones"]
    r["mappings"].insert(0, {"element": "3.a", "reference": "smith", "where": smith_where, "feature": "",
                             "examiner_words": "the hinge defines a pivot axis parallel to a rear edge of the base "
                                               "Jones discloses:"})


# ---- A: the examiner's position names the reference the examiner cited -------------------------------------------
def test_position_names_the_reference_the_examiner_cited(tmp_path):
    m = _matter(tmp_path, _two_refs_for_3a)
    rej, e = m.rejection("rej-103"), m.claims[3].element("a")
    assert rej.mapping(e).reference.id == "jones"  # the pointed mapping first, not the bare listing under Smith
    assert [x.reference.id for x in rej.positions(e)] == ["jones"]
    d = _Doc(m.respond(name="t"))
    sid = d.mapping_position(rej, e, "s")
    text = next(s["text"] for s in d.sentences if s["id"] == sid)
    assert "Smith discloses" not in text and text.startswith("The Office Action asserts that Jones discloses “the hinge")
    assert "at [0021]" in text
    # the examiner's feature is quoted (it is the action's words), never pasted into the sentence
    assert "pointing to “rod 40”" in text and "Jones's rod 40" not in text


def test_position_names_every_reference_cited(tmp_path):
    m = _matter(tmp_path, lambda x: _two_refs_for_3a(x, smith_where="2:5-10"))
    rej, e = m.rejection("rej-103"), m.claims[3].element("a")
    d = _Doc(m.respond(name="t"))
    sid = d.mapping_position(rej, e, "s")
    text = next(s["text"] for s in d.sentences if s["id"] == sid)
    assert "Smith discloses “the hinge defines" in text and "and that Jones discloses it at [0021]" in text


def test_position_with_nothing_behind_it_is_an_integrity_error(tmp_path):
    def bare(m, words):
        mp = _rej(m, "rej-102")["mappings"][2]
        assert mp["element"] == "1.c"
        mp.update(where="", feature="", examiner_words=words)

    absent = None
    for words, expect in (("a hinge pivotally coupling the lid to the base;", True),
                          ("Smith teaches a hinge pivotally coupling the lid to the base", False)):
        m = _matter(tmp_path / str(expect), lambda x: bare(x, words))
        absent = Absent(m.references["smith"], "any hinge or other pivotal coupling between the lid and the base",
                        terms=("hinge", "pivot", "rotat", "swing"))
        r = m.respond(name="t")
        r.attack(m.rejection("rej-102"), MissingElement(m.claims[1].element("c"), absent))
        codes = [i.code for i in r.check().issues]
        assert ("position-not-in-record" in codes) is expect, (words, codes)


# ---- A (load): a pinpoint-less mapping beside one that cites another reference is not created --------------------
def test_loader_drops_a_bare_mapping_when_another_reference_is_cited(event, tmp_path):
    from lexpile.patentprosecution.officeaction.load import reading as rd
    from lexpile.patentprosecution.officeaction.load.event import load_event
    q = {k: v[:30] for k, v in rd.QUESTIONS.items()}

    def reader(concede):
        def ask(prompt):
            if prompt.startswith(q["mappings"]) and "Regarding claim 1" not in prompt:
                el = "wherein teh hinge defines a pivot axis parallel to a rear edge of the base"
                return [{"claim": 3, "element": el, "reference": "Smith", "where": None, "features": [],
                         "quote": "the hinge defines a pivot axis parallel to a rear edge of the base."},
                        {"claim": 3, "element": el, "reference": "Jones", "where": "col. 3, lines 1-5",
                         "features": [{"feature": "a rear pivot", "where": "col. 3, lines 1-5", "kind": "text"}],
                         "quote": "Jones teaches a rear pivot (col. 3, lines 1-5)."}]
            if prompt.startswith(q["concessions"]) and not concede:
                return []
            return stub_reader(prompt)
        return ask

    for concede in (False, True):
        out = tmp_path / f"case{concede}"
        load_event(event, out, reader=reader(concede), reader_name="stub", ocr=False)
        d = json.loads((out / "matter.json").read_text(encoding="utf-8"))
        r2 = next(r for r in d["rejections"] if r["id"] == "R2")
        smith = [mp for mp in r2.get("mappings", []) if mp["element"].startswith("3.") and mp["reference"] == "smith"]
        if concede:  # the action concedes Smith lacks it: an acknowledged-missing mapping, not a "Smith discloses"
            assert smith and all(mp.get("acknowledged_missing") for mp in smith)
            assert any("entered as acknowledged missing" in c for c in d["caveats"])
        else:
            assert not smith
            assert any("reading mapping to smith not entered" in c for c in d["caveats"])
        assert any(mp["reference"] == "jones" and mp["element"].startswith("3.") for mp in r2["mappings"])


# ---- B: "quoted above" only for a quotation printed above ---------------------------------------------------------
def test_point_back_says_quoted_only_for_what_was_quoted(tmp_path):
    m = _matter(tmp_path)
    d = _Doc(m.respond(name="t"))
    d.source("smith", kind="prior_art", citation="Smith {pin}", short="Smith {pin}")
    loc = {"scheme": "pinpoint", "text": "2:5-10"}
    q = "The container includes a base 10 having four side walls."
    cited = d.add("fact", "Smith describes the base", "s", support=[{"source": "smith", "locator": loc, "quote": q}])
    quoted = d.add("fact", f"Smith states: “{q}”", "s",
                   support=[{"source": "smith", "locator": {"scheme": "pinpoint", "text": "4:10-25"}, "quote": q}])
    before = len(d.sentences)
    sid = d.point_back([cited], before, "s")
    text = next(s["text"] for s in d.sentences if s["id"] == sid)
    assert "quoted above" not in text and text.endswith("Smith 2:5-10, cited above")
    sid = d.point_back([quoted], before + 1, "s")
    assert next(s["text"] for s in d.sentences if s["id"] == sid).endswith("Smith 4:10-25, quoted above")
    # an amendment is named by the answer that rests on it; its support passage is not pointed back to
    am = d.add("amendment", "Claim 1 is amended to recite “x”", "amendments",
               support=[{"source": "smith", "locator": loc, "quote": q}])
    assert d.point_back([am], len(d.sentences), "s") is None


def test_a_fact_shared_by_two_answers_is_cited_by_the_second(tmp_path):
    m = _matter(tmp_path)
    smith = m.references["smith"]
    latch = Teaches(smith.cite("A latch 22 is mounted on the front wall", "4:10-25"))
    absent = Absent(smith, "any hinge or other pivotal coupling between the lid and the base",
                    terms=("hinge", "pivot", "rotat", "swing"))
    r = m.respond(name="t")
    rej = m.rejection("rej-102")
    r.attack(rej, Argue("no-anticipation-missing-element", m.claims[1].element("c"), absent, latch))
    r.attack(rej, Argue("no-anticipation-missing-element", m.claims[2].element("a"),
                        Absent(smith, "a transparent lid", terms=("transparent",)), latch))
    doc = compile_response(r)
    texts = [s["text"] for s in doc["sentences"] if s["section"] == "rej-102"]
    assert sum(t.startswith("Smith states: “A latch 22") for t in texts) == 1
    assert any(t.startswith("As to this position, Applicant also relies on") and "Smith, col. 4, ll. 10" in t
               and t.endswith("quoted above") for t in texts)


# ---- C: a claim with its own item and amendment is not a rider on its parent --------------------------------------
def _with_112(m):
    m["rejections"].append({"id": "rej-112", "ground": "112b", "statute": "112(b)", "claims": [1, 3], "oa_page": "",
                            "items": [{"id": "i-pivot", "text": "the term pivot axis is unclear", "claims": [1, 3],
                                       "oa_page": "", "examiner_words": "The term pivot axis in claims 1 and 3 is "
                                                                        "unclear because the rear edge has no stated "
                                                                        "position."}]})


@pytest.mark.parametrize("split", [False, True])
def test_dependent_claim_with_its_own_item_is_answered_in_its_own_right(tmp_path, split):
    m = _matter(tmp_path, _with_112)
    r = m.respond(name="t")
    rej = m.rejection("rej-112")
    item = rej.items[0]
    a1 = r.amend(1, replace=("pivotally coupling", "pivotally and releasably coupling"))
    a3 = r.amend(3, replace=("parallel to a rear edge", "along a rear edge"))
    if split:
        r.attack(rej, Argue("indefiniteness-cured-by-amendment", item, a1))
        r.attack(rej, Argue("indefiniteness-cured-by-amendment", item, a3))
    else:
        r.attack(rej, Argue("indefiniteness-cured-by-amendment", item, a1, a3))
    doc = compile_response(r)
    texts = [s["text"] for s in doc["sentences"] if s["section"] == "rej-112"]
    assert not any("depends from" in t or "for at least the same reasons" in t for t in texts), texts
    if split:
        assert any(t.endswith("answered by the amendment of claim 1") for t in texts)
        assert any(t.endswith("answered by the amendment of claim 3") for t in texts)
    else:  # the combined cure names every amendment it is given
        assert any(t.endswith("answered by the amendments of claims 1 and 3") for t in texts), texts
    concl = [t for t in texts if t.endswith("is therefore answered")]
    assert concl and "claims 1 and 3" in concl[0]
    # the examiner's words, verbatim in an action with no pages, are quoted, not paraphrased
    assert any(t.startswith("The Office Action states: “The term pivot axis in claims 1 and 3") for t in texts)


# ---- D -----------------------------------------------------------------------------------------------------------
def test_reason_to_combine_prints_once(tmp_path):
    m = _matter(tmp_path)
    jones, smith = m.references["jones"], m.references["smith"]
    why = Inference("Smith's lid is removed for washing, so a fixed rod would defeat the purpose of Smith's lid",
                    Teaches(smith.cite("so that the lid and the base can be washed separately", "1:5-9")))
    r = m.respond(name="t")
    r.attack(m.rejection("rej-103"), NoRationale(why))
    doc = compile_response(r)
    texts = [s["text"] for s in doc["sentences"]]
    assert sum(why.conclusion in t for t in texts) == 1, texts
    assert any(t.startswith("For the reasons stated above, the Office Action does not articulate") for t in texts)
    assert jones is not None


def test_an_absence_over_the_action_reads_as_the_action(tmp_path):
    m = _matter(tmp_path)
    d = _Doc(m.respond(name="t"))
    f = Absent(m.references["action"], "any part of Jones designated for a spring", terms=("spring",))
    sid = d.fact(f, "s")
    text = next(s["text"] for s in d.sentences if s["id"] == sid)
    assert text == "The Office Action does not identify any part of Jones designated for a spring"
    assert f.text.startswith("Action does not disclose")  # the judge's statement is unchanged


def test_examiner_position_quotes_the_action_or_reads_neutrally(tmp_path):
    m = _matter(tmp_path)
    d = _Doc(m.respond(name="t"))
    words = "The term pivot axis in claims 1 and 3 is unclear because the rear edge has no stated position."
    a = d.examiner(words, "the examiner says the term is unclear", "", "s")
    b = d.examiner(words, "anything", "", "s")
    assert a == b  # the same words in one section print once
    assert next(s["text"] for s in d.sentences if s["id"] == a).startswith("The Office Action states: “The term pivot")
    c = d.examiner("words not in the action", "the examiner says the searching is a mental process", "", "s")
    assert next(s["text"] for s in d.sentences if s["id"] == c) == \
        "The Office Action takes the position that the searching is a mental process"
    e = d.examiner("", "the examiner rejects claims 1 and 3 as indefinite", "", "s")
    assert next(s["text"] for s in d.sentences if s["id"] == e) == "The Office Action rejects claims 1 and 3 as indefinite"


def test_heading_case_and_no_double_period():
    assert _prose.heading_upper("Rejection of Claims 1–20 under 35 U.S.C. § 102(a)(1)") == \
        "REJECTION OF CLAIMS 1–20 UNDER 35 U.S.C. § 102(a)(1)"
    assert _prose.heading_upper("Rejection of Claims 1 and 7 under 35 U.S.C. § 112(b)").endswith("§ 112(b)")
    doc = {"sources": [], "sections": [{"id": "s", "heading": "H"}],
           "sentences": [{"id": "s1", "type": "fact", "section": "s", "text": "Krishnan states: “It is relocated.”"},
                         {"id": "s2", "type": "fact", "section": "s", "text": "Claim 1 recites “a base”"}]}
    text = _prose.units(doc)[0][1][0]["text"]
    assert text == "Krishnan states: “It is relocated.” Claim 1 recites “a base”."


from test_event_loader import event, stub_reader  # noqa: E402,F401  (the event-loader fixture and its reader)
