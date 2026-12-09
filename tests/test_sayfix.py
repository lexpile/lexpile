"""Lane SAYFIX: what the paper attributes to someone is checked by code; a terminal disclaimer section says only what is
true; a figure range is a figure-only citation; an element the action cites nothing for.

Synthetic fixtures built on a copy of examples/hinge; no model.
"""
import json
import shutil
from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import (Argue, ByAmendment, Definition, ExaminerSays, Matter,
                                                    Mischaracterized, MissingLimitation, PrimaFacieNotMade, Recites,
                                                    Teaches, TerminalDisclaimer, prose)
from lexpile.patentprosecution.officeaction.facts import Inference, NoPartDesignated, bare_figure_mapping
from lexpile.patentprosecution.officeaction.model import cited_parts, no_pinpoint

HINGE = Path(__file__).resolve().parents[1] / "examples" / "hinge"
ACTION = ("Claims 1 and 2 are rejected under 35 U.S.C. 102(a)(1) as anticipated by Smith. Smith discloses a hinge "
          "pivotally coupling the lid to the base (latch 22, 4:10-25). Smith does not expressly disclose a transparent "
          "lid. Jones discloses: the hinge defines a pivot axis parallel to a rear edge of the base (rod 40, [0021]).\n\n"
          "Claims 1-3 are rejected on the ground of nonstatutory double patenting over Jones.")
REAL = "Smith discloses a hinge pivotally coupling the lid to the base"
FAKE = "the examiner says Smith teaches a purple hinge button"


def _matter(tmp_path, edit=None, action=ACTION, pages=None) -> Matter:
    d = tmp_path / "hinge"
    shutil.copytree(HINGE, d)
    m = json.loads((d / "matter.json").read_text(encoding="utf-8"))
    if action is not None:
        (d / "action.txt").write_text(action, encoding="utf-8")
        ref = {"id": "action", "kind": "office_action", "citation": "Office Action", "short": "Action",
               "text_file": "action.txt"}
        if pages:
            ref["passages"] = pages
        m["references"].append(ref)
    if edit:
        edit(m)
    (d / "matter.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    return Matter.from_json(d / "matter.json")


def _rej(m, rid):
    return next(r for r in m["rejections"] if r["id"] == rid)


def _codes(rep, sev=None):
    return [i.code for i in rep.issues if sev is None or i.severity == sev]


# ---- A: every ExaminerSays is the action's own words, on every path ------------------------------------------------
def _mis(m, said):
    e = m.claims[1].element("c")
    latch = Teaches(m.references["smith"].cite("A latch 22 is mounted on the front wall", "4:10-25"))
    return m.rejection("rej-102"), Mischaracterized(e, [Recites(e), latch, ExaminerSays(said, reference="smith")])


def _nested(m, said):
    e = m.claims[1].element("c")
    latch = Teaches(m.references["smith"].cite("A latch 22 is mounted on the front wall", "4:10-25"))
    inf = Inference("Smith's latch is not a hinge.", latch, ExaminerSays(said, reference="smith"))
    return m.rejection("rej-102"), Mischaracterized(e, [Recites(e), latch, inf])


def _by_amendment(m, said, r):
    a = r.amend(2, add="wherein the lid is tinted")
    return m.rejection("rej-102"), ByAmendment(a, acknowledged=ExaminerSays(said))


def _missing_limitation(m, said):
    e = m.claims[3].element("a")
    return m.rejection("rej-103"), MissingLimitation(e, [ExaminerSays(said, reference="smith")])


@pytest.mark.parametrize("form", ["mischaracterized", "inside-inference", "by-amendment", "missing-limitation"])
def test_invented_examiner_statement_is_an_integrity_error(tmp_path, form):
    m = _matter(tmp_path)
    for said, bad in ((FAKE, True), (REAL if form != "missing-limitation" else
                                    "Smith does not expressly disclose a transparent lid", False)):
        r = m.respond(name=form)
        rej, arg = {"mischaracterized": lambda: _mis(m, said), "inside-inference": lambda: _nested(m, said),
                    "by-amendment": lambda: _by_amendment(m, said, r),
                    "missing-limitation": lambda: _missing_limitation(m, said)}[form]()
        r.attack(rej, arg)
        rep = r.check("draft")
        hits = [i for i in rep.issues if i.code == "examiner-statement-not-in-action"]
        if bad:
            assert hits and hits[0].severity == "error" and hits[0].figure == "integrity", form
            assert not rep.ok
        else:
            assert not hits, (form, [str(i) for i in hits])


def test_examiner_statement_with_no_action_text_is_unchecked(tmp_path):
    m = _matter(tmp_path, action=None)
    r = m.respond(name="t")
    r.attack(*_mis(m, FAKE))
    draft, file = r.check("draft"), r.check("file")
    assert "examiner-statement-unchecked" in _codes(draft, "warning")
    assert "examiner-statement-not-in-action" not in _codes(draft)
    assert "examiner-statement-unchecked" in _codes(file, "error")


def test_examiner_statement_at_another_page(tmp_path):
    pages = {"p. 2": "Claims 1 and 2 are rejected under 35 U.S.C. 102(a)(1) as anticipated by Smith.",
             "p. 3": REAL + " (latch 22, 4:10-25)."}
    m = _matter(tmp_path, action=" ".join(pages.values()), pages=pages)
    r = m.respond(name="t")
    # on page 3, named as page 2: print quotes it at page 3 (compile `examiner` finds the page), so it is verified
    assert r.examiner_said(ExaminerSays(REAL, "2"))[0] == "verified"
    assert r.examiner_said(ExaminerSays(REAL, "3"))[0] == "verified"
    # verbatim in the action but on no one page (it runs across pages 2 and 3), named as page 2: print would cite 2
    rej, arg = _mis(m, "as anticipated by Smith. " + REAL)
    arg.shows[-1].oa_page = "2"
    r.attack(rej, arg)
    assert "examiner-page-off" in _codes(r.check("draft"), "warning")
    assert "examiner-page-off" in _codes(r.check("file"), "error")


def test_html_entities_and_record_statements(tmp_path):
    m = _matter(tmp_path, action=ACTION.replace("Smith discloses a hinge", "Smith&apos;s text discloses a hinge"))
    r = m.respond(name="t")
    assert r.examiner_said(ExaminerSays("Smith's text discloses a hinge"))[0] == "verified"
    ack = ExaminerSays("claim 2 would be allowable if rewritten in independent form")
    ack.from_record = ("objected-allowable", 2)
    assert r.examiner_said(ack)[0] == "failed"  # the hinge record does not list claim 2 as allowable


def test_definition_with_a_failed_quotation_is_an_error_on_any_path(tmp_path):
    from lexpile.patentprosecution.officeaction import judge as _judge
    m = _matter(tmp_path)
    with _judge.lenient():  # strict mode raises at build; a lenient run carries the failed status to the check
        d = Definition("pivot axis", m.spec.cite("the pivot axis means a purple line", "[0041]"))
    assert d.status == "failed"
    e = m.claims[1].element("c")
    latch = Teaches(m.references["smith"].cite("A latch 22 is mounted on the front wall", "4:10-25"))
    r = m.respond(name="t")
    r.attack(m.rejection("rej-102"), Mischaracterized(e, [Recites(e), latch, Inference("No hinge.", latch, d)]))
    assert "quote-not-found" in _codes(r.check("draft"), "error")


# ---- B: a terminal disclaimer obviates the rejection; ownership only as the applicant's statement ------------------
def _odp(m):
    m["rejections"].append({"id": "rej-dp", "ground": "odp", "statute": "odp", "claims": [1, 2, 3],
                            "references": ["jones"], "oa_page": ""})


@pytest.mark.parametrize("ownership", ["common", ""])
def test_terminal_disclaimer_section(tmp_path, ownership):
    m = _matter(tmp_path, _odp)
    r = m.respond(name="t")
    r.attack(m.rejection("rej-dp"), TerminalDisclaimer(None, over="U.S. Patent No. 9,999,999", ownership=ownership))
    rep = r.check("draft")
    if not ownership:
        assert "td-ownership-not-stated" in _codes(rep, "error")
        return
    assert "ownership-taken-as-given" in _codes(rep, "info")
    doc = r.compile(force=True)
    sec = " ".join(s["text"] for s in doc["sentences"] if s["section"] == "rej-dp")
    assert "patentable over" not in sec and "for at least the same reasons" not in sec
    assert "the application and the reference are commonly owned" not in sec
    assert "Applicant states that this application and U.S. Patent No. 9,999,999 are commonly owned" in sec
    assert sec.count("terminal disclaimer over U.S. Patent No. 9,999,999") == 1
    assert "Without conceding the merits of the rejection" in sec
    assert "The terminal disclaimer obviates the double patenting rejection of claims 1–3" in sec
    assert "recites “The container of claim 1”" not in sec  # no dependency litany


# ---- C: a figure range is a figure-only citation -------------------------------------------------------------------
@pytest.mark.parametrize("where,figs", [("Fig. 1-2", ["1", "2"]), ("Figs. 1 and 2", ["1", "2"]),
                                        ("FIGS. 2A-2C", ["2A", "2B", "2C"]), ("Figures 1 to 3", ["1", "2", "3"]),
                                        ("Fig. 4C", ["4C"])])
def test_figure_ranges_parse(where, figs):
    assert [p[1] for p in cited_parts(where) if p[0] == "fig"] == figs
    assert all(p[0] == "fig" for p in cited_parts(where))


def test_figure_range_is_not_read_beyond_the_marker():
    assert cited_parts("Fig. 1, 45") == [("fig", "1"), ("other", "45")]  # 45 may be a paragraph: left unresolved
    assert cited_parts("Figs. 5-3") == [("other", "Figs. 5-3")]  # a backwards range is not guessed


def test_designation_argument_on_a_figure_range(tmp_path):
    words = "a hinge pivotally coupling the lid to the base (e.g. Fig. 1-2)"
    action = ACTION.replace("a hinge pivotally coupling the lid to the base (latch 22, 4:10-25)", words)

    def edit(m):
        mp = _rej(m, "rej-102")["mappings"][2]
        mp.update(where="Fig. 1-2", feature="", examiner_words=words)
    m = _matter(tmp_path, edit, action=action)
    rej, e = m.rejection("rej-102"), m.claims[1].element("c")
    assert bare_figure_mapping(rej, e)[0] == ["Fig. 1", "Fig. 2"]
    n = NoPartDesignated(m.references["action"], rej, e)
    assert n.status == "verified", n.reason


# ---- D: an element the action cites nothing for --------------------------------------------------------------------
def _uncited(words, action):
    def edit(m):
        mp = _rej(m, "rej-102")["mappings"][2]
        mp.update(where="not specified", feature="", examiner_words=words)
    return edit, action


def test_no_passage_identified_when_the_sentence_cites_nothing(tmp_path):
    action = ACTION.replace(" (latch 22, 4:10-25)", "")
    m = _matter(tmp_path, _uncited(REAL, action)[0], action=action)
    rej, e = m.rejection("rej-102"), m.claims[1].element("c")
    n = NoPartDesignated(m.references["action"], rej, e)
    assert n.status == "verified" and n.uncited, n.reason
    r = m.respond(name="t")
    r.attack(rej, PrimaFacieNotMade(e, Recites(e), n))
    text = prose(r, force=True)
    assert ("The Office Action does not identify any passage of Smith for “a hinge pivotally coupling the lid to the "
            "base”") in text
    assert "at not specified" not in text  # the placeholder is no pinpoint in print


def test_no_passage_refused_when_the_sentence_cites_something(tmp_path):
    m = _matter(tmp_path, _uncited(REAL, ACTION)[0])  # the sentence ends "(latch 22, 4:10-25)"
    n = NoPartDesignated(m.references["action"], m.rejection("rej-102"), m.claims[1].element("c"))
    assert n.status == "failed" and n.code == "passage-cited"


def test_placeholders_are_no_pinpoint():
    assert all(no_pinpoint(x) for x in ("", "  ", "not specified", "Not stated", "none", "n/a", "-"))
    assert not any(no_pinpoint(x) for x in ("Fig. 1", "[0021]", "4:10-25", "claim 3"))
