"""Lane FIG2: the sheet inventory (presence as a lookup), upright sheets, text-first figure facts, three-valued visual
readings (shown / not-shown / cannot-tell), the human review notice, the designation argument for a bare figure
mapping, NoRationale and `follows`, new claim numbering, the interview note, and the scheme rule change.
No model is called: fake runners and stub judges stand in."""
import json

import pytest

import lexpile.patentprosecution.officeaction
from lexpile.patentprosecution.officeaction import Matter, Teaches, use_judge
from lexpile.patentprosecution.officeaction import adapters as ad
from lexpile.patentprosecution.officeaction import judge, rules
from lexpile.patentprosecution.officeaction import response as _response
from lexpile.patentprosecution.officeaction.adapters import RunResult
from lexpile.patentprosecution.officeaction.judge import Question, Verdict
from lexpile.patentprosecution.officeaction.load import inventory as inv
from lexpile.patentprosecution.officeaction.model import quoted_numerals


def _sheet(tmp_path, name, w=6, h=4, seed=0):
    px = bytes((x * 40 + y * 7 + seed) % 256 for y in range(h) for x in range(w))
    p = tmp_path / name
    digest = inv.write_png_gray(p, w, h, px)
    return p, digest


def _read(orient=0, figs=None, un=()):
    return inv.parse_inventory({"orientation": orient, "unattributed": list(un),
                                "figures": [{"label": k, "numerals": v} for k, v in (figs or {}).items()]})


def _matter(tmp_path, *, inventory=True, oa_words="see Figure 5", record=None):
    p4, d4 = _sheet(tmp_path, "S_4.png", seed=1)
    p5, d5 = _sheet(tmp_path, "S_5.png", seed=2)
    s4 = {"sheet": 4, "file": p4.name, "sha256": d4}
    s5 = {"sheet": 5, "file": p5.name, "sha256": d5}
    if inventory:
        s4["inventory"] = inv.combine([_read(0, {"4": ["10", "12"]}), _read(0, {"4": ["10", "12"]})], ["a", "b"])
        s5["inventory"] = inv.combine([_read(90, {"5": ["78", "22"]}), _read(90, {"5": ["78"]})], ["a", "b"])
        s5["upright"] = inv.upright_copy(p5, 90, tmp_path / "upright")
        s5["upright"]["file"] = "upright/" + s5["upright"]["file"]
    d = {
        "application": "00/000,099 (fictional)",
        "spec": {"text": "[0003] The rail 4 is long.", "passages": {"[0003]": "The rail 4 is long."}},
        "claims": [{"number": 1, "text": "A rack comprising a rail extending in a first direction, and a latch "
                                         "movable in the first direction.",
                    "elements": {"a": "a rail extending in a first direction",
                                 "b": "a latch movable in the first direction"}}],
        "references": [
            {"id": "s", "citation": "Smith US 1", "short": "Smith",
             "text": "[0010] FIG. 5 is a side view.\n\n[0011] The surface 78 is flat and the latch 22 slides.\n\n"
                     "[0012] The bar 99 is round.",
             "passages": {"[0010]": "FIG. 5 is a side view.",
                          "[0011]": "The surface 78 is flat and the latch 22 slides.",
                          "[0012]": "The bar 99 is round."},
             "figures": {"FIG. 4": {"sheets": [s4], "map_by": "t"}, "FIG. 5": {"sheets": [s5], "map_by": "t"}}},
            {"id": "oa", "citation": "Office Action", "short": "Action", "kind": "office_action",
             "text": f"Smith teaches a rail extending in a first direction (Figure 4) and a latch movable in the first "
                     f"direction ({oa_words}).", "passages": {}}],
        "rejections": [{"id": "R1", "ground": "102", "claims": [1], "references": ["s"],
                        "mappings": [
                            {"element": "1.a", "reference": "s", "where": "Figure 4", "examiner_words": "Figure 4"},
                            {"element": "1.b", "reference": "s", "where": "Figure 5", "examiner_words": oa_words}]}],
    }
    if record:
        d["record"] = record
    m = Matter.from_dict(d, tmp_path)
    m.parse_confirmed_by = "x"
    return m


class Seeing:
    """A stub judge shown images; ``answer(q)`` -> figure value; every other kind passes."""

    sees_images = True
    figure_identity = "stub-figure 0"

    def __init__(self, answer=lambda q: "shown"):
        self.qs, self.answer = [], answer

    def __call__(self, q):
        self.qs.append(q)
        if q.kind == "figure":
            val = self.answer(q)
            return Verdict(val == "shown", "[stub-a] %s: read | [stub-b] %s: read" % (val, val), by="stub", value=val)
        return Verdict(True, "stub", by="stub")


@pytest.fixture(autouse=True)
def _nojudge():
    yield
    use_judge(None)


# ---------------------------------------------------------------- the inventory
def test_inventory_reads_combine_present_uncertain_and_disagreements():
    a = _read(0, {"FIG. 12": ["152", "20", "24a"]})
    b = _read(0, {"12": ["152", "20"]}, un=["31"])
    c = inv.combine([a, b], ["sonnet", "opus"])
    assert c["labels"] == ["Fig. 12"] and c["read_by"] == ["sonnet", "opus"]
    assert c["figures"]["Fig. 12"]["present"] == ["20", "152"]
    assert set(c["figures"]["Fig. 12"]["uncertain"]) == {"24a", "31"}
    assert c["orientation"] == 0 and any("only one read" in x for x in c["disagreements"])
    split = inv.combine([_read(90, {"3": ["1"]}), _read(270, {"3": ["1"]})], ["a", "b"])
    assert split["orientation"] is None and any("orientation" in x for x in split["disagreements"])
    with pytest.raises(ValueError):
        inv.parse_inventory({"orientation": 45, "figures": []})
    with pytest.raises(ValueError):
        inv.parse_inventory({"orientation": 0, "figures": [{"label": "sheet 4/24", "numerals": []}]})
    sheets = [{"inventory": c}]
    assert inv.presence(sheets, "FIG. 12", "152") == "present"
    assert inv.presence(sheets, "Fig. 12", "24a") == "uncertain"
    assert inv.presence(sheets, "Fig. 12", "99") == "absent"
    assert inv.presence([{}], "Fig. 12", "152") is None


def test_upright_copy_rotates_by_slicing(tmp_path):
    p, _ = _sheet(tmp_path, "x.png", w=3, h=2)
    w, h, px = inv.read_png_gray(p)
    assert (w, h) == (3, 2)
    w2, h2, r90 = inv.rotate_gray(w, h, px, 90)
    assert (w2, h2) == (2, 3)
    # clockwise: the new top row is the old first column read bottom to top
    assert r90[:2] == bytes([px[3], px[0]])
    assert inv.rotate_gray(*inv.rotate_gray(w, h, px, 90), 270)[2] == px
    assert inv.rotate_gray(w, h, px, 180)[2] == px[::-1]
    up = inv.upright_copy(p, 270, tmp_path / "up")
    assert up["rotation"] == 270 and (tmp_path / "up" / up["file"]).is_file()
    assert inv.read_png_gray(tmp_path / "up" / up["file"])[:2] == (2, 3)


def test_inventory_sheets_reads_twice_caches_and_writes_upright(tmp_path):
    p, d = _sheet(tmp_path, "figures/s/S_1.png".replace("/", "_"))
    (tmp_path / "figures" / "s").mkdir(parents=True)
    q = tmp_path / "figures" / "s" / "S_1.png"
    q.write_bytes(p.read_bytes())
    matter = {"references": [{"id": "s", "figures": {"Fig. 1": {"sheets": [{"sheet": 1, "file": "figures/s/S_1.png",
                                                                             "sha256": d}]}}}]}
    calls = []

    def reader(name, orient):
        def r(path):
            calls.append(name)
            return _read(orient, {"1": ["5", "7"] if name == "a" else ["5"]})
        r.name = name
        return r
    st = inv.inventory_sheets(matter, tmp_path, [reader("a", 90), reader("b", 90)], only={"s": {"Fig. 1"}})
    assert st["read"] == 2 and calls == ["a", "b"]
    s = matter["references"][0]["figures"]["Fig. 1"]["sheets"][0]
    assert s["inventory"]["figures"]["Fig. 1"]["present"] == ["5"] and s["upright"]["rotation"] == 90
    assert (tmp_path / s["upright"]["file"]).is_file()
    st2 = inv.inventory_sheets(matter, tmp_path, None, only={"s": {"Fig. 1"}})
    assert st2["read"] == 0 and st2["cached"] == 2 and len(calls) == 2


def test_the_inventory_reader_sends_the_sheet_and_parses_json(tmp_path):
    p, _ = _sheet(tmp_path, "s.png")
    seen = []

    def runner(argv, stdin, timeout):
        seen.append(json.loads(stdin))
        ans = json.dumps({"orientation": 0, "figures": [{"label": "FIG. 2", "numerals": ["14", "16'"]}],
                          "unattributed": []})
        return RunResult(0, "\n".join([json.dumps({"type": "result", "subtype": "success", "is_error": False,
                                                   "result": ans, "modelUsage": {"claude-sonnet-5-5": {}},
                                                   "usage": {}})]))
    r = ad.claude_inventory_reader("claude-sonnet-5-5", runner=runner)
    got = r(str(p))
    assert got["figures"] == {"Fig. 2": ["14", "16'"]}
    assert any(b["type"] == "image" for b in seen[0]["message"]["content"])
    assert inv.INVENTORY_VERSION in r.name


# ---------------------------------------------------------------- the figure panel: three answers
def test_panel_combines_three_values():
    V = lambda v: Verdict(v == "shown", "r", by="m", value=v)  # noqa: E731
    assert ad.combine_figure_reads([V("shown"), V("shown")])[:2] == (True, "shown")
    assert ad.combine_figure_reads([V("shown"), V("not-shown")])[:2] == (False, "not-shown")
    assert ad.combine_figure_reads([V("shown"), V("cannot-tell")])[:2] == (False, "cannot-tell")
    assert ad.combine_figure_reads([V("cannot-tell"), V("not-shown")])[:2] == (False, "not-shown")
    assert ad.combine_figure_reads([V("cannot-tell"), V("beyond-drawing")])[:2] == (False, "beyond-drawing")
    assert "SPLIT 1/2" in ad.combine_figure_reads([V("shown"), V("cannot-tell")])[2]
    assert "cannot-tell" in judge.VALUE_KINDS["figure"] and judge.KIND_VERSION["figure"].endswith("figure.2")
    assert judge.kind_sha("figure") == judge.KIND_SHA256["figure"]


# ---------------------------------------------------------------- facts
def test_quoted_numerals_reads_parts_not_figures_or_paragraphs():
    assert quoted_numerals("the arms 152 cradle the measuring bar 20 (FIG. 12), see claim 3 and paragraph 7") == [
        "152", "20"]


def test_text_first_depicts_is_a_lookup_and_a_quotation(tmp_path):
    m = _matter(tmp_path)
    s = m.references["s"]
    j = Seeing()
    use_judge(j, strict=False)
    d = lexpile.patentprosecution.officeaction.Depicts(s.figure("FIG. 5"), numerals=(78,), text=s.cite("The surface 78 is flat", "[0011]"))
    assert d.status == "verified" and d.lookup and not d.visual and not j.qs
    assert d.figure == "Fig. 5" and "surface 78" in d.text
    nq = lexpile.patentprosecution.officeaction.Depicts(s.figure("FIG. 5"), numerals=(22,), text=s.cite("The surface 78 is flat", "[0011]"))
    assert nq.status == "failed" and nq.code == "numeral-not-quoted"
    absent = lexpile.patentprosecution.officeaction.Depicts(s.figure("FIG. 4"), numerals=(78,), text=s.cite("The surface 78 is flat", "[0011]"))
    assert absent.status == "failed" and absent.code == "numeral-not-in-figure"
    # one read only: a narrow presence question to the figure judge, shown the upright sheet
    one = lexpile.patentprosecution.officeaction.Depicts(s.figure("FIG. 5"), numerals=(22,), text=s.cite("the latch 22 slides", "[0011]"))
    assert one.status == "hunch" and j.qs[-1].kind == "figure" and "upright" in j.qs[-1].images[0][0]
    assert j.qs[-1].images[0][2] == s.figure("Fig. 5")["sheets"][0]["upright"]["sha256"]
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[1], nq))
    assert "numeral-not-quoted" in r.check("draft").codes()


def test_a_cannot_tell_visual_reading_is_undetermined_not_refused(tmp_path):
    m = _matter(tmp_path)
    use_judge(Seeing(lambda q: "cannot-tell"), strict=True)
    d = lexpile.patentprosecution.officeaction.Depicts(m.references["s"], "Fig. 5", "Smith's latch 22 sits above the surface 78")
    assert d.status == "undetermined" and d.visual
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[1], d))
    rep = r.check("draft")
    assert "figure-undetermined" in rep.codes() and "not-supported" not in rep.codes()
    assert not [i for i in rep.errors if i.kind == "figure"]
    integ = rep.confidence["response"][judge.INTEGRITY]
    assert integ["figure_undetermined"] >= 1 and integ["refused"] == 0
    assert rep.confidence["figure_readings"]["undetermined"] >= 1
    assert [i for i in rep.issues if i.code == "figure-undetermined"][0].severity == "warning"
    assert [i for i in r.check("file", figure_review=True).issues if i.code == "figure-undetermined"][0].severity == "error"


def test_a_visual_reading_of_our_own_drawings_is_refused(tmp_path):
    m = _matter(tmp_path)
    m.spec.figures = {"Fig. 1": {"sheets": []}}
    j = Seeing()
    use_judge(j, strict=False)
    d = lexpile.patentprosecution.officeaction.Depicts(m.spec, "Fig. 1", "our rail is above the latch")
    assert not j.qs and d.status == "unchecked"
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[1], d))
    assert "own-document-paraphrase" in r.check("draft").codes()


# ---------------------------------------------------------------- the dispute: sheets, values, review notice
def _dispute(m, fact):
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[1], fact))
    return r


def test_dispute_shows_antecedent_figures_and_reads_three_ways(tmp_path):
    m = _matter(tmp_path)
    s = m.references["s"]
    j = Seeing(lambda q: "cannot-tell" if "(dispute)" in q.label else "shown")
    use_judge(j, strict=False)
    # lane FRICTION2: the dispute is read on the sheets because the argument asserts something about the figure
    fact = lexpile.patentprosecution.officeaction.Depicts(s, "Fig. 5", "Smith's latch 22 slides across the drawn rail")
    r = _dispute(m, fact)
    rep = r.check("draft")
    dq = [q for q in j.qs if "(dispute)" in q.label][0]
    labels = [x[0] for x in dq.images]
    assert len(labels) == 2 and "sheet 5" in labels[0] and "sheet 4" in labels[1]  # 1.b's "the first direction" -> 1.a
    assert "mapping of 1.a" in labels[1] and "upright" in labels[0]
    assert "figure-undetermined" in rep.codes() and "figure-shows-mapping" not in rep.codes()
    assert "figure-unchecked" not in r.check("file").codes()
    # the presence of latch 22 in Fig. 5 is one read only: a visual reading; surface 78 would be a lookup
    use_judge(Seeing(lambda q: "not-shown" if "(dispute)" in q.label else "shown"), strict=False)
    assert "figure-shows-mapping" in r.check("draft").codes()


def test_inventory_settles_a_figure_only_mapping_without_a_judgment(tmp_path):
    m = _matter(tmp_path)
    s = m.references["s"]
    fact = Teaches(s.cite("The surface 78 is flat", "[0011]"), "Smith's surface 78 is flat")
    j = Seeing()
    use_judge(j, strict=False)
    r = _dispute(m, fact)
    rep = r.check("draft")
    # lane FRICTION2: a text-only dispute asks no figure judgment at all; the inventory lookup settles relevance,
    # which costs no integrity (no printed statement rests on it) and is still counted in the FIGURES line
    assert not [q for q in j.qs if q.kind == "figure"]
    assert not rep.confidence["response"][judge.INTEGRITY]["allowance_classes"].get("sheet-inventory")
    assert rep.confidence["figure_readings"]["inventory_lookups"] == 1
    suff = [q for q in j.qs if q.kind == "sufficient"]
    assert suff and "SHEET INVENTORY (Smith Fig. 5)" in suff[-1].shown
    assert [i for i in rep.issues if i.code == "figure-not-read"]
    bad = Teaches(s.cite("The bar 99 is round", "[0012]"), "Smith's bar 99 is round")
    r2 = _dispute(m, bad)
    use_judge(j2 := Seeing(lambda q: "not-shown"), strict=False)
    rep2 = r2.check("draft")
    # nothing settles it by code: the text relevance question, never the figure (nor same-passage against a drawing)
    assert not [q for q in j2.qs if q.kind in ("figure", "same-passage")] and [q for q in j2.qs if q.kind == "relevant"]
    assert "different-passage" not in rep2.codes()
    assert "figure-unchecked" not in r2.check("file").codes()


def test_review_notice_lists_readings_and_a_confirmation_counts_as_exact(tmp_path):
    m = _matter(tmp_path)
    s = m.references["s"]
    use_judge(Seeing(lambda q: "cannot-tell" if "(dispute)" in q.label else "shown"), strict=False)
    fact = lexpile.patentprosecution.officeaction.Depicts(s, "Fig. 5", "Smith's surface 78 faces the latch 22")  # FRICTION2: a figure fact
    r = _dispute(m, fact)
    rep = r.check("file", figure_review=True)
    rd = [x for x in r.figure_readings() if x["reads"][0]["answer"] == "cannot-tell"]
    assert rd and rd[0]["sheets"][0]["file"].endswith(".png") and rd[0]["reads"][0]["answer"] == "cannot-tell"
    assert "figure readings for human review" in str(rep)
    with pytest.raises(ValueError):
        r.confirm_figure(rd[0], by="", answer="shown")
    r.confirm_figure(rd[0], by="A. Person", answer="shown")
    rep2 = r.check("file", figure_review=True)
    assert "figure-undetermined" not in rep2.codes()
    assert rep2.confidence["response"][judge.INTEGRITY]["figure_confirmed"] == 1
    cert = r.certificate("file", figure_review=True)
    sec = cert["figure_readings_for_human_review"]
    assert [x for x in sec if x.get("confirmed")][0]["confirmed"]["by"] == "A. Person"
    use_judge(Seeing(lambda q: "shown"), strict=False)
    r3 = _dispute(m, fact)
    assert "figure-unconfirmed" in r3.check("file", figure_review=True).codes()
    assert "figure-unconfirmed" not in r3.check("file").codes()


# ---------------------------------------------------------------- the designation argument
def test_survey_flags_a_bare_figure_mapping_and_offers_the_designation_argument(tmp_path):
    m = _matter(tmp_path)
    use_judge(Seeing(), strict=False)
    bare = [x for x in m.survey() if x.kind == "bare-figure-mapping"]
    assert {x.mapping.element.id for x in bare} == {"1.a", "1.b"}
    assert bare[0].code == "bare-figure-mapping" and bare[0].severity == "info" and bare[0].holds is None
    arg = [x for x in bare if x.mapping.element.id == "1.b"][0].candidate()
    nd = [f for f in arg.facts() if isinstance(f, lexpile.patentprosecution.officeaction.facts.NoPartDesignated)][0]
    assert nd.status == "verified" and nd.judgment is None and "see Figure 5" in nd.text
    assert arg.scheme == "prima-facie-case-not-made"
    r = m.respond()
    r.attack(m.rejection("R1"), arg)
    rep = r.check("draft")
    assert not [i for i in rep.errors if i.kind == "figure"] and "figure-unchecked" not in rep.codes()


def test_a_mapping_that_names_a_numeral_is_not_bare(tmp_path):
    m = _matter(tmp_path, oa_words="latch 22 in Figure 5")
    use_judge(Seeing(), strict=False)
    assert {x.mapping.element.id for x in m.survey() if x.kind == "bare-figure-mapping"} == {"1.a"}
    nd = lexpile.patentprosecution.officeaction.facts.NoPartDesignated(m.references["oa"], m.rejection("R1"), m.claims[1].elements[1])
    assert nd.status == "failed" and nd.code == "part-designated"


def test_the_designation_rules_are_pinned_word_for_word():
    for k in ("particular-part", "pertinence-explained"):
        assert rules.verified(k), k
        rec = rules.pinned(k)
        assert rules.fold(rules.RULES[k].text) in rules.fold(rec["text"])
    assert "pertinence-explained" in rules.SCHEME_RULE_OPTIONS["prima-facie-case-not-made"]
    assert rules.SCHEME_RULE["indefiniteness-cured-by-amendment"] == () and "amend-ambiguous" in rules.RULES


# ---------------------------------------------------------------- NoRationale, numbering, interview
def test_new_claim_numbering_37_cfr_1_126(tmp_path):
    m = _matter(tmp_path)
    r = m.respond()
    r.add_claim(2, "The rack of claim 1, wherein the rail is long.", depends_on=1)
    rep = r.check("draft")
    assert "new-claim-number" not in rep.codes() and "confirm-highest-claim" in rep.codes()
    r.add_claim(4, "The rack of claim 1, wherein the latch is short.", depends_on=1)
    assert [i for i in r.check("draft").issues if i.code == "new-claim-number"][0].severity == "error"
    m2 = _matter(tmp_path, record=[{"id": "cv", "kind": "claims_version", "text": "1. A rack."}])
    r2 = m2.respond()
    r2.add_claim(2, "The rack of claim 1, wherein the rail is long.", depends_on=1)
    assert "confirm-highest-claim" not in r2.check("draft").codes()


def test_interview_summary_in_the_record_adds_the_substance_note(tmp_path):
    m = _matter(tmp_path, record=[{"id": "is", "kind": "interview_summary", "text": "Interview held."}])
    rep = m.respond().check("draft")
    note = [i for i in rep.issues if i.code == "interview-substance-needed"]
    assert note and note[0].severity == "info" and "1.133" in note[0].message and "complete written statement" in \
        note[0].message
    assert "interview-substance-needed" not in _matter(tmp_path).respond().check("draft").codes()
    assert "interview" not in " ".join(judge.KINDS.values()).lower()


def test_designation_argument_and_text_first_fact_compile_and_validate(tmp_path):
    import os
    import sys
    from pathlib import Path
    pytest.importorskip("jsonschema")
    ol = Path(__file__).resolve().parents[1]
    if not (ol / "src").is_dir():
        pytest.skip("Lexpile 0.3 not found")
    if str(ol / "src") not in sys.path:
        sys.path.insert(0, str(ol / "src"))
    from lexpile.validate import validate
    m = _matter(tmp_path)
    s = m.references["s"]
    use_judge(Seeing(), strict=False)
    bare = [x for x in m.survey() if x.kind == "bare-figure-mapping" and x.mapping.element.id == "1.a"][0]
    d = lexpile.patentprosecution.officeaction.Depicts(s.figure("FIG. 5"), numerals=(78,), text=s.cite("The surface 78 is flat", "[0011]"))
    r = m.respond()
    r.attack(m.rejection("R1"), bare.candidate())
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[1], d))
    doc = r.compile(force=True)
    errs = [i.to_dict() for i in validate(doc, "draft").issues if i.severity == "error"]
    assert errs == [], errs
    absn = [x for x in doc["sentences"] if x["type"] == "absence"]
    assert absn and absn[0]["support"][0]["whole_source"] and absn[0]["support"][0]["source"] == "oa"
    fig = [x for x in doc["sentences"] if x["type"] == "fact" and "FIG. 5" in x["text"]][0]
    assert fig["support"][1]["quote"] == "The surface 78 is flat"
