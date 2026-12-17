"""Tests for lexpile.patentprosecution.officeaction.load: a pipeline run's case pack into a matter.json."""
import json
from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import Matter
from lexpile.patentprosecution.officeaction.load import hold, load_run, question, read_action, split_claims
from lexpile.patentprosecution.officeaction.load.pages import PageFinder
from lexpile.patentprosecution.officeaction.load.passages import paragraphs, reference_passages, spec_passages

EXAMPLES = Path(__file__).parent.parent / "examples"

CLAIMS = """# Claims as pending

1. A container comprising: a base; a lid; and a hinge pivotally coupling the lid to the base.

2. The container of claim 1, wherein the lid is transparent.

3. The container of claim 1, wherein the hinge defines a pivot axis parallel to a rear edge of the base.
"""

ACTION = ("Office Action mailed 2026-01-05, application 00/000,001, body text as captured.\n\n"
          "DETAILED ACTION Claims 1-2 are rejected under 35 U.S.C. 102(a)(1) as being anticipated by Smith "
          "(US 20200000001 A1). Regarding claim 1, Smith teaches a container comprising: a base (10); a lid (14) "
          "and a hinge pivotally coupling the lid to the base (latch 22, see Figure 3). Regarding claim 2, Smith "
          "teaches the lid is transparent (paragraph 0012). Claim 3 is rejected under 35 U.S.C. 103 as being "
          "unpatentable over Smith (US 20200000001 A1). Smith teaches all elements as set forth in claim 1 above. "
          "Smith fails to teach the hinge defines a pivot axis parallel to a rear edge of the base. It would have "
          "been obvious to move the hinge to the rear edge in order to save space.")

PAGES = ("Every page of the action's PDF, read by local OCR.\n\n[PDF page 1]\nform\n\n[PDF page 2]\n"
         "Application/Control Number: 00/000,001 Page 2\nDETAILED ACTION Claims 1-2 are rejected under 35 U.S.C. "
         "102(a)(1) as being anticipated by Smith\n(US 20200000001 A1). Regarding claim 1, Smith teaches a container "
         "comprising: a base (10); a lid (14)\nand a hinge pivotally coupling the lid to the base (latch 22, see "
         "Figure 3). Regarding claim 2, Smith\nteaches the lid is transparent (paragraph 0012).\n\n[PDF page 3]\n"
         "Application/Control Number: 00/000,001 Page 3\nClaim 3 is rejected under 35 U.S.C. 103 as being "
         "unpatentable over Smith (US 20200000001 A1). Smith teaches all elements as set forth in claim 1 above. "
         "Smith fails to teach the hinge defines a pivot axis parallel to a rear edge of the base. It would have "
         "been obvious to move the hinge to the rear edge in order to save space.\n")

SMITH = ("Smith US 2020/0000001 A1 (full text)\n\nTITLE: Box\n\nABSTRACT\nA box with a lid.\n\n"
         "DETAILED DESCRIPTION\n\n[0010] The container includes a base 10 having four side walls.\n"
         "[0011] A lid 14 rests on the base 10. A latch 22 holds the lid closed.\n"
         "[0012] The lid 14 is molded from clear acrylic.\n\nCLAIMS\n\n"
         "Claims ( 2 ) What is claimed is: 1 . A box comprising a lid. 2 . The box of claim 1, wherein the lid is clear.\n")

PAGELINE = "Specification as filed\n\np.1 l.1 | A container has a base and\np.1 l.2 | a lid joined by a hinge 16.\n"


def _row(id, claim, element, cite, figs=()):
    return {"id": id, "kind": "element", "ground": "G1" if claim < 3 else "G2", "claim": claim,
            "element": element, "reference": "Smith", "examiner_cite": cite, "figures": list(figs)}


@pytest.fixture
def run(tmp_path):
    r = tmp_path / "00000001-20260101-000000"
    m = r / "01-pack" / "matter"
    for d in ("record/oa", "record/app", "record/refs", "cache"):
        (m / d).mkdir(parents=True)
    (m / "record/oa/oa.txt").write_text(ACTION, encoding="utf-8")
    (m / "record/oa/oa-pages.txt").write_text(PAGES, encoding="utf-8")
    (m / "record/app/claims.md").write_text(CLAIMS, encoding="utf-8")
    (m / "record/app/spec.txt").write_text("Specification (text copy)\n\nA container has a base and a lid joined "
                                           "by a hinge 16.\n", encoding="utf-8")
    (m / "record/app/SPEC-PAGELINE.txt").write_text(PAGELINE, encoding="utf-8")
    (m / "record/biblio.json").write_text(json.dumps({"application": "00/000,001", "oa_mailed": "2026-01-05",
                                                      "filing_date": "2025-01-01"}), encoding="utf-8")
    (m / "record/refs/US20200000001A1_Smith.txt").write_text(SMITH, encoding="utf-8")
    (m / "cache/US20200000001A1.json").write_text(json.dumps({"country": "US", "description": [], "claims": []}),
                                                  encoding="utf-8")
    (r / "01-pack/pack-info.json").write_text(json.dumps({"refs": [
        {"name": "Smith", "number": "US20200000001A1", "label": "Smith US 2020/0000001 A1",
         "text": "record/refs/US20200000001A1_Smith.txt", "cache": "cache/US20200000001A1.json", "sheets": 0}]}),
        encoding="utf-8")
    (r / "02-et").mkdir()
    (r / "02-et/ELEMENT-TABLE.json").write_text(json.dumps({
        "model": {"model": "stub"}, "prompt_version": "t",
        "grounds": [{"gid": "G1", "statute": "35 USC 102", "claims": [1, 2], "references": [{"name": "Smith"}]},
                    {"gid": "G2", "statute": "35 USC 103", "claims": [3], "references": [{"name": "Smith"}]}],
        "rows": [_row("E1", 1, "a base", "a base (10)"),
                 _row("E2", 1, "a lid", "a lid (14)"),
                 _row("E3", 1, "a hinge pivotally coupling the lid to the base",
                      "a hinge pivotally coupling the lid to the base (latch 22, see Figure 3)", ["3"]),
                 _row("E4", 2, "the lid is transparent", "the lid is transparent (paragraph 0012)"),
                 _row("E5", 3, "the hinge defines a pivot axis parallel to a rear edge of the base",
                      "Smith fails to teach the hinge defines a pivot axis parallel to a rear edge of the base")]}),
        encoding="utf-8")
    (r / "03-b/matter/OUT").mkdir(parents=True)
    (r / "03-b/matter/OUT/inventory.json").write_text(json.dumps({
        "type": "nonfinal", "claims": {"rejected": [1, 2, 3]}, "objections": [],
        "rejections": [
            {"id": "R1", "basis": "102", "statute": "35 U.S.C. 102(a)(1)", "claims": [1, 2],
             "refs": [{"name": "Smith", "canonical": "US20200000001A1"}],
             "text": "Claims 1-2 are rejected under 35 U.S.C. 102(a)(1) as being anticipated by Smith (US 20200000001 A1)."},
            {"id": "R2", "basis": "103", "statute": "35 U.S.C. 103", "claims": [3],
             "refs": [{"name": "Smith", "canonical": "US20200000001A1"}],
             "text": "Claim 3 is rejected under 35 U.S.C. 103 as being unpatentable over Smith (US 20200000001 A1)."}]}),
        encoding="utf-8")
    return r


def stub_reader(prompt: str):
    """Stands in for a model: answers each narrow question from the fixture action."""
    kind = next(k for k, q in __import__("lexpile.patentprosecution.officeaction.load.reading", fromlist=["QUESTIONS"]).QUESTIONS.items()
                if prompt.startswith(q))
    if kind == "rationale":
        return {"text": "it would have been obvious to move the hinge to the rear edge in order to save space",
                "quote": "It would have been obvious to move the hinge to the rear edge in order to save space."}
    if kind == "relies_on":
        if "as set forth in claim 1 above" in prompt:
            return {"builds_on_claims": [1], "builds_on_quote": "as set forth in claim 1 above", "by_reference": []}
        return {"builds_on_claims": [], "by_reference": []}
    if kind == "concessions":
        if "fails to teach" in prompt:
            return [{"claim": 3, "reference": "Smith", "quote": "Smith fails to teach the hinge defines a pivot axis"}]
        return []
    if kind == "pointers":
        if "latch 22" in prompt:
            return {"where": "Fig. 3", "features": [{"feature": "latch 22", "where": "Fig. 3", "kind": "figure"}],
                    "unmapped_part": None}
        if "0012" in prompt:
            return {"where": "[0012]", "features": [{"feature": "paragraph 0012", "where": "[0012]", "kind": "text"}],
                    "unmapped_part": None}
        return {"where": "", "features": [], "unmapped_part": None}
    if kind == "final":
        return {"final": False, "quote": None}
    if kind == "arguments":
        return None
    return []


# ------------------------------------------------------------------ pieces
def test_split_claims_both_layouts():
    assert split_claims(CLAIMS)[2] == "The container of claim 1, wherein the lid is transparent."
    runon = "What is claimed is: 1 1. An aperture unit comprising a blade. 2 2. The aperture unit as claimed in claim 1, wherein the blade is flat."
    c = split_claims(runon)
    assert c == {1: "An aperture unit comprising a blade.",
                 2: "The aperture unit as claimed in claim 1, wherein the blade is flat."}


def test_passage_index_paragraphs_claims_and_lines():
    p = reference_passages(SMITH)
    assert p["[0011]"] == "A lid 14 rests on the base 10. A latch 22 holds the lid closed."
    assert p["claim 2"] == "The box of claim 1, wherein the lid is clear."
    assert p["abstract"] == "A box with a lid."
    s = spec_passages("x", PAGELINE)
    assert s["p. 1, l. 2"] == "a lid joined by a hinge 16."
    assert s["p. 1"] == "A container has a base and a lid joined by a hinge 16."
    # a cross-reference to an earlier paragraph is not a new paragraph
    assert list(paragraphs("[0001] One. [0002] Two, see [0001] above. [0003] Three.")) == ["[0001]", "[0002]", "[0003]"]


def test_page_finder_uses_the_running_header():
    f = PageFinder(PAGES)
    assert f.find("Smith fails to teach the hinge defines a pivot axis") == "3"
    assert f.find("the lid is transparent (paragraph 0012)") == "2"


def test_question_is_narrow():
    q = question("rationale", "one rejection's text only")
    assert "one rejection's text only" in q and "CLAIMS" not in q


# ------------------------------------------------------------------ the whole load
def test_load_with_reader(run, tmp_path):
    out = tmp_path / "out"
    b = load_run(run, out, reader=stub_reader, reader_name="stub")
    assert (out / "action.reading.json").is_file() and b.dropped == []
    m = Matter.from_json(out / "matter.json")
    assert not [i for i in m.audit() if i.severity == "error"]
    assert m.claims[1].element("hinge").text == "a hinge pivotally coupling the lid to the base"
    for c in m.claims.values():
        for e in c.elements:
            assert e.text.lower() in c.text.lower()
    r1, r2 = m.rejection("R1"), m.rejection("R2")
    assert r2.builds_on is r1
    assert r2.rationale.text.startswith("it would have been obvious") and r2.rationale.oa_page == "3"
    hinge_map = r1.mapping(m.claims[1].element("hinge"))
    assert hinge_map.where == "Fig. 3" and hinge_map.oa_page == "2" and hinge_map.has_figure
    assert any(mp.acknowledged_missing for mp in r2.mappings)
    with __import__("lexpile.patentprosecution.officeaction", fromlist=["x"]).lenient():
        assert m.references["smith"].cite("A latch 22 holds the lid closed", "[0011]").note == "quote found at the pinpoint"
    data = json.loads((out / "matter.json").read_text(encoding="utf-8"))
    assert data["parse_confirmed_by"] is None and data["read_by"]["rejections.rationale/builds_on/by_reference/items/acknowledged"]
    assert all(len(f["sha256"]) == 64 for f in data["source"]["files"].values())
    assert (out / "refs" / "US20200000001A1.txt").is_file()


def test_load_without_reading_still_loads(run, tmp_path):
    out = tmp_path / "bare"
    load_run(run, out)
    m = Matter.from_json(out / "matter.json")
    assert m.rejection("R2").rationale is None
    assert any("NO READING" in c for c in json.loads((out / "matter.json").read_text(encoding="utf-8"))["caveats"])


def test_reader_held_to_the_action(run):
    from lexpile.patentprosecution.officeaction.load.pack import pack_rejections, read_pack
    p = read_pack(run)
    reading = read_action(stub_reader, p.action_text, p.claims, pack_rejections(p), p.rows)
    reading["rejections"][1]["rationale"]["quote"] = "It would have been obvious to make it out of gold."
    reading["row_notes"]["E3"]["unmapped_part"] = "a hinge made of gold"
    reading["rejections"][0]["mappings"] = [{"claim": 1, "element": "a golden hinge", "reference": "Smith",
                                             "quote": "a base (10)"}]
    kept, dropped = hold(reading, p.action_text, p.claims, {r["id"]: r for r in p.rows}, {"R1", "R2"})
    assert kept["rejections"][1]["rationale"] is None
    assert kept["row_notes"]["E3"]["unmapped_part"] is None
    assert kept["rejections"][0]["mappings"] == []
    assert len(dropped) == 3


def test_cli(run, tmp_path, capsys):
    from lexpile.patentprosecution.officeaction.load.__main__ import main
    assert main([str(run), str(tmp_path / "cli")]) == 0
    assert "00/000,001" in capsys.readouterr().out


# ------------------------------------------------------------------ the three real cases
@pytest.mark.parametrize("app", ["19082775", "19658292", "18411942"])
def test_real_examples_load_and_audit(app):
    path = EXAMPLES / f"real_{app}" / "matter.json"
    if not path.is_file():
        pytest.skip("example not built")
    m = Matter.from_json(path)
    assert not [i for i in m.audit() if i.severity == "error"]
    assert m.rejections and m.parse_confirmed_by is None
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["read_by"] and data["caveats"] and data["source"]["reading"]["dropped_by_code"] == []
    for c in m.claims.values():
        for e in c.elements:
            assert e.text.lower() in c.text.lower()


# ------------------------------------------------------------------ the file history ("record")
def test_record_from_wrapper_pdfs(run, tmp_path):
    fitz = pytest.importorskip("fitz", reason="PDF test requires PyMuPDF (install the test extra)")
    w = run / "01-pack" / "matter" / "record" / "wrapper"
    w.mkdir()

    def pdf(name, pages):
        doc = fitz.open()
        for text in pages:
            pg = doc.new_page()
            if text:
                pg.insert_text((72, 72), text)
        doc.save(w / name)

    pdf("2025-01-01_APP.TEXT_abc123.pdf", ["A container has a base.", "[0002] The lid is clear."])
    pdf("2025-01-01_CLM_CLM0000001.pdf", [""])                      # page image only: no text layer
    pdf("2026-01-05_CTNF_OA00000001.pdf", [""])                     # the action itself
    pdf("2026-03-01_REM_REM0000001.pdf", ["Remarks filed later."])  # after the action: not entered
    out = tmp_path / "rec"
    load_run(run, out, reader=stub_reader)
    data = json.loads((out / "matter.json").read_text(encoding="utf-8"))
    rec = {e["id"]: e for e in data["record"]}
    app_text = next(e for e in rec.values() if e.get("code") == "APP.TEXT")
    assert app_text["passages"]["p. 1"] == "A container has a base." and app_text["passages"]["[0002]"] == "The lid is clear."
    assert (out / app_text["text_file"]).is_file()
    clm = next(e for e in rec.values() if e.get("code") == "CLM")
    assert clm["text"] is None and "no text layer" in clm["text_status"]
    assert next(e for e in rec.values() if e.get("code") == "CTNF")["same_as"] == "action"
    assert not any(e.get("code") == "REM" for e in rec.values())
    assert rec["app"]["same_as"] == "app" and rec["ref-smith"]["same_as"] == "smith"
    assert rec["claims-examined"]["passages"]["claim 2"].startswith("The container of claim 1")
    assert any("first action" in n for n in data["record_notes"])
    assert any("postdate the action" in n for n in data["record_notes"])
    assert all(len(data["source"]["files"][f"record:{e['id']}"]["sha256"]) == 64 for e in rec.values() if e.get("file"))
    Matter.from_json(out / "matter.json")  # still loads


@pytest.mark.parametrize("app", ["19082775", "19658292", "18411942"])
def test_real_examples_have_a_record(app):
    path = EXAMPLES / f"real_{app}" / "matter.json"
    if not path.is_file():
        pytest.skip("example not built")
    data = json.loads(path.read_text(encoding="utf-8"))
    kinds = {e["kind"] for e in data["record"]}
    assert {"office_action", "specification", "claims_version", "reference"} <= kinds
    assert any(e.get("same_as") == "action" for e in data["record"])
    assert any("only the current round" in n for n in data["record_notes"])


# ---- lane REAL, from ET1's free checks
def test_feature_outside_the_rows_words_is_flagged(run):
    from lexpile.patentprosecution.officeaction.load.pack import pack_rejections, read_pack
    p = read_pack(run)
    reading = read_action(stub_reader, p.action_text, p.claims, pack_rejections(p), p.rows)
    reading["row_notes"]["E1"]["features"] = [{"feature": "lid (14)", "where": "", "kind": "text"}]  # E2's words
    kept, dropped = hold(reading, p.action_text, p.claims, {r["id"]: r for r in p.rows}, {"R1", "R2"})
    assert any("E1" in d and "not in the row's examiner words" in d for d in dropped)


def test_skipped_element_row_is_listed(run, tmp_path):
    et = run / "02-et/ELEMENT-TABLE.json"
    d = json.loads(et.read_text(encoding="utf-8"))
    d["rows"].append(_row("E9", 1, "a golden spoon", "a golden spoon (99)"))
    et.write_text(json.dumps(d), encoding="utf-8")
    b = load_run(run, tmp_path / "o", reader=stub_reader, reader_name="stub")
    assert any("E9" in x and "skipped" in x for x in b.dropped)


def test_page_finder_skips_form_pages():
    f = PageFinder("[PDF page 1]\nthe lid is transparent form copy\n\n" + PAGES.split("\n\n", 1)[1])
    assert "form 1" not in f.pages and f.find("the lid is transparent (paragraph 0012)") == "2"
