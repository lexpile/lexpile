"""Tests for lexpile.patentprosecution.officeaction.load.event (lane REALSET): a public event folder into a matter.json. Synthetic fixtures, no model.

Kept under lanes/REALSET because this lane may not write under tests/; run with
    python -m pytest lanes/REALSET/test_event_loader.py -q
"""
import json
from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import Matter
from lexpile.patentprosecution.officeaction.load import reading as rd
from lexpile.patentprosecution.officeaction.load.event import (STATEMENTS, drafter_view, hold_statements, load_event, match_ref, read_event,
                                reference_passages_event, sections, split_listing)

ACTION = ("CTFR 00/000,001 CTFR 12345 DETAILED ACTION Notice of Pre-AIA or AIA Status The present application is "
          "examined under the AIA. Response to Arguments Applicant's arguments filed 1/2/2026 have been fully "
          "considered but they are not persuasive. The applicant argues that Smith lacks a hinge; the examiner "
          "disagrees because Smith's latch 22 pivots. Claim Objections Claim 3 is objected to because of the "
          "following informalities: \"teh\" should read \"the\". Appropriate correction is required. Claim "
          "Rejections - 35 USC § 102 Claims 1-2 are rejected under 35 U.S.C. 102(a)(1) as being anticipated by "
          "Smith (US 2020/0000001 A1). Regarding claim 1, Smith teaches a container comprising: a base (base 10, "
          "[0010]); a lid (lid 14, [0011]); and a hinge pivotally coupling the lid to the base (latch 22, [0011]). "
          "Regarding claim 2, Smith teaches wherein the lid is transparent ([0012]). Claim Rejections - 35 USC § 103 "
          "Claim 3 is rejected under 35 U.S.C. 103 as being unpatentable over Smith in view of Jones (US 9,999,999 "
          "B2). Smith fails to teach the hinge defines a pivot axis parallel to a rear edge of the base. Jones "
          "teaches a rear pivot (col. 3, lines 1-5). It would have been obvious to move the hinge to the rear edge "
          "in order to save space. Allowable Subject Matter Claim 4 is objected to as being dependent upon a "
          "rejected base claim, but would be allowable if rewritten in independent form. Conclusion THIS ACTION IS "
          "MADE FINAL.")

CLAIMS_EXAMINED = ("CLM 00000001 2 4 2025-12-01 Listing of Claims: 1 1. (Currently amended) A container comprising: a "
                   "base; a lid; and a hinge pivotally coupling the lid to the base. Currently amended 2 2. (Original) "
                   "The container of claim 1, wherein the lid is transparent. Original Application No. 00/000,001 "
                   "Attorney Docket No. X-1 3 3. (Original) The container of claim 1, wherein teh hinge defines a "
                   "pivot axis parallel to a rear edge of the base. Original 4 4. (Original) The container of claim 3, "
                   "wherein the base is square. Original Page 2 of 5 2 3 4 5")

CLAIMS_AMENDED = ("<u>AMENDMENTS TO THE CLAIMS</u> 1 1. (Currently Amended) A container comprising: a base; a "
                  "<s>lid</s><u>transparent lid</u>; and a hinge pivotally coupling the lid to the base. Currently "
                  "amended 2 2. (Cancelled) Canceled 3 3. (Original) The container of claim 1, wherein teh hinge "
                  "defines a pivot axis parallel to a rear edge of the base. Original 4 4. (Original) The container of "
                  "claim 3, wherein the base is square. Original")

SMITH = ("=== ABST (as filed, 2019-01-01) ===\nABST 16000001 1 1 2019-01-01 A box with a lid.\n\n"
         "=== SPEC (as filed, 2019-01-01) ===\nSPEC 16000001 3 30 2019-01-01 BOX DETAILED DESCRIPTION [0010] The "
         "container includes a base 10 having four side walls. [0011] A lid 14 rests on the base 10. A latch 22 holds "
         "the lid closed. [0012] The lid 14 is molded from clear acrylic.\n\n"
         "=== CLM (as filed, 2019-01-01) ===\nCLM 16000001 1 2 2019-01-01 1 1. A box comprising a lid. 2 2. The box of "
         "claim 1, wherein the lid is clear.\n")

JONES = ("=== ABST (as filed, 2015-01-01) ===\nABST 14000001 1 1 2015-01-01 A tray with a rear pivot.\n\n"
         "=== SPEC (as filed, 2015-01-01) ===\nSPEC 14000001 3 30 2015-01-01 TRAY The tray 8 has a cover 12 that "
         "pivots about a rear pivot 30.\n\n=== CLM (as filed, 2015-01-01) ===\nCLM 14000001 1 1 2015-01-01 1 1. A "
         "tray with a rear pivot.\n")

SPEC = ("=== ABSTRACT (as filed), 2024-01-01 ===\nABST 00000001 1 1 2024-01-01 A container with a hinged lid.\n\n"
        "=== SPEC (as filed), 2024-01-01 ===\nSPEC 00000001 5 50 2024-01-01 CONTAINER [0001] A container has a base "
        "and a lid joined by a hinge 16. [0002] The hinge 16 sits at the rear edge.\n")

REM = ("REM 00000001 3 10 2026-03-01 REMARKS Claims 1, 3 and 4 are pending. Claim 1 has been amended to recite a "
       "transparent lid. Smith's latch 22 is not a hinge. Claim 3 has been amended to correct a typographical error.")

NEXT = "NOA 00/000,001 NOA 12345 Notice of Allowability. Claims 1, 3 and 4 are allowed."


def _write(p: Path, text: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


@pytest.fixture
def event(tmp_path):
    data = tmp_path / "data"
    d = data / "TUNING" / "T-900"
    i = d / "inputs"
    _write(i / "01_office_action_N.txt", ACTION)
    _write(i / "02a_claims_as_examined.txt", CLAIMS_EXAMINED)
    _write(i / "02b_claims_as_amended_marked.txt", CLAIMS_AMENDED)
    _write(i / "03_reply" / "2026-03-01_REM_03.txt", REM)
    _write(i / "03_reply" / "2026-03-01_A_NE_00.txt", "RESPONSE TO FINAL OFFICE ACTION (cover)")
    _write(i / "04_references" / "US20200000001.txt", SMITH)
    _write(i / "04_references" / "US9999999.txt", JONES)
    _write(i / "05_earlier" / "2025-09-01_CTNF_010.txt", "CTNF 00/000,001 an earlier non-final action")
    _write(i / "05_earlier" / "2025-12-01_REM_012.txt", "REM earlier remarks")
    _write(i / "08_specification.txt", SPEC)
    _write(i / "05_docket.json", json.dumps([{"date": "2025-09-01", "code": "CTNF", "desc": "Non-Final Rejection",
                                               "doc_id": "AAA"}, {"date": "2024-01-01", "code": "ADS",
                                                                  "desc": "Application Data Sheet", "doc_id": "BBB"}]))
    _write(i / "07_metadata.json", json.dumps({"filingDate": "2024-01-01", "inventionTitle": "CONTAINER",
                                                "groupArtUnitNumber": "3648"}))
    _write(i / "applied_references.json", json.dumps({"applied_references": [
        {"id": "US20200000001", "short_name": "Smith", "kind": "publication", "citation": "Smith (US 2020/0000001 A1)",
         "status": "fetched", "file": "04_references/US20200000001.txt"},
        {"id": "US9999999", "short_name": "Jones", "kind": "patent", "citation": "Jones (US 9,999,999 B2)",
         "status": "fetched", "file": "04_references/US9999999.txt"}]}))
    _write(i / "MANIFEST.json", json.dumps({"event_id": "T-900", "files": [
        {"path": "01_office_action_N.txt", "what": "Office Action N (CTFR mailed 2026-02-01), full text"},
        {"path": "03_reply/2026-03-01_REM_03.txt", "what": "reply paper: Applicant Arguments/Remarks (REM)"},
        {"path": "03_reply/2026-03-01_A_NE_00.txt", "what": "reply paper: Response After Final Action (A.NE)"}]}))
    k = data / "TUNING_keys" / "T-900"
    _write(k / "next_action.txt", NEXT)
    _write(k / "next_action.meta.json", json.dumps({"code": "NOA", "date": "2026-04-01", "text_source": "xml"}))
    _write(data / "baseline_inputs" / "T-900" / "r0.json", json.dumps({"oan_final": "yes", "claims_oan": [
        {"claim": 1, "rejected": "yes", "statutes": ["102"], "objected": "none", "withdrawn": "no"},
        {"claim": 2, "rejected": "yes", "statutes": ["102"], "objected": "none", "withdrawn": "no"},
        {"claim": 3, "rejected": "yes", "statutes": ["103"], "objected": "other", "withdrawn": "no"},
        {"claim": 4, "rejected": "no", "statutes": [], "objected": "allowable-if-rewritten", "withdrawn": "no"}]}))
    return d


def stub_reader(prompt: str):
    """Answers keyed by the question asked; quotes copied from the synthetic action."""
    if prompt.startswith(STATEMENTS[:40]):
        return {"rejections": [
            {"id": "R1", "ground": "102", "statute": "102(a)(1)", "claims": [1, 2], "references": ["Smith"],
             "quote": "Claims 1-2 are rejected under 35 U.S.C. 102(a)(1) as being anticipated by Smith (US "
                      "2020/0000001 A1)."},
            {"id": "R2", "ground": "103", "statute": "103", "claims": [3, 9], "references": ["Smith", "Jones '999",
                                                                                             "Brown"],
             "quote": "Claim 3 is rejected under 35 U.S.C. 103 as being unpatentable over Smith in view of Jones "
                      "(US 9,999,999 B2)."},
            {"id": "R3", "ground": "101", "claims": [1], "quote": "Claim 1 is rejected under 35 U.S.C. 101."}],
            "tail": "Allowable Subject Matter Claim 4 is objected to as being dependent upon"}
    q = {k: v[:30] for k, v in rd.QUESTIONS.items()}
    if prompt.startswith(q["rationale"]):
        return {"text": "moving the hinge to the rear edge saves space",
                "quote": "It would have been obvious to move the hinge to the rear edge in order to save space."}
    if prompt.startswith(q["relies_on"]):
        return {"builds_on_claims": [], "builds_on_quote": None, "by_reference": []}
    if prompt.startswith(q["concessions"]):
        if "Smith fails to teach" in prompt:
            return [{"claim": 3, "reference": "Smith", "quote": "Smith fails to teach the hinge defines a pivot axis "
                                                                "parallel to a rear edge of the base."}]
        return []
    if prompt.startswith(q["mappings"]):
        if "Regarding claim 1" in prompt:
            return [{"claim": 1, "element": "a base", "reference": "Smith", "where": "[0010]",
                     "features": [{"feature": "base 10", "where": "[0010]", "kind": "text"}],
                     "quote": "a base (base 10, [0010])"},
                    {"claim": 1, "element": "a hinge pivotally coupling the lid to the base", "reference": "Smith",
                     "where": "[0011]", "features": [{"feature": "latch 22", "where": "[0011]", "kind": "text"}],
                     "quote": "a hinge pivotally coupling the lid to the base (latch 22, [0011])"},
                    {"claim": 2, "element": "wherein the lid is transparent", "reference": "Smith (US 2020/0000001)",
                     "where": "[0012]", "features": [], "quote": "wherein the lid is transparent ([0012])"}]
        return [{"claim": 3, "element": "wherein teh hinge defines a pivot axis parallel to a rear edge of the base",
                 "reference": "Jones", "where": "col. 3, lines 1-5",
                 "features": [{"feature": "a rear pivot", "where": "col. 3, lines 1-5", "kind": "text"}],
                 "quote": "Jones teaches a rear pivot (col. 3, lines 1-5)."}]
    if prompt.startswith(q["final"]):
        return {"final": True, "quote": "THIS ACTION IS MADE FINAL."}
    if prompt.startswith(q["status"]):
        return [{"claims": [4], "status": "objected-allowable", "note": "allowable if rewritten",
                 "quote": "would be allowable if rewritten in independent form"}]
    if prompt.startswith(q["objections"]):
        return [{"claims": [3], "text": "teh should read the", "quote": "Claim 3 is objected to because of the following "
                 "informalities", "cited": [], "target": "claims", "quoted": [{"words": "teh", "place": "claim 3"}]}]
    if prompt.startswith(q["interpretations"]):
        return []
    if prompt.startswith(q["arguments"]):
        return {"arguments": [{"id": "A1", "rejection_ground": "102", "scheme": "missing element",
                               "element_text": "a hinge pivotally coupling the lid to the base",
                               "summary": "Smith lacks a hinge"}],
                "examiner_reply": [{"answers": "A1", "text": "Smith's latch pivots",
                                    "quote": "the examiner disagrees because Smith's latch 22 pivots"}]}
    if prompt.startswith(q["issues"]):
        return []
    raise AssertionError("unexpected question: " + prompt[:80])


# ------------------------------------------------------------------ claim listings
def test_split_listing_doubled_form_status_and_furniture():
    cl, canc, log = split_listing(CLAIMS_EXAMINED)
    assert sorted(cl) == [1, 2, 3, 4] and canc == []
    assert cl[1] == "A container comprising: a base; a lid; and a hinge pivotally coupling the lid to the base."
    assert cl[2] == "The container of claim 1, wherein the lid is transparent."
    assert cl[4] == "The container of claim 3, wherein the base is square."
    assert any("Application No." in x for x in log[2]) and "(Original)" in log[2]


def test_split_listing_markup_and_cancelled():
    cl, canc, _ = split_listing(CLAIMS_AMENDED)
    assert canc == [2] and cl[2] == "(Cancelled)"
    assert "a transparent lid;" in cl[1] and "<u>" not in cl[1]


def test_split_listing_bracket_and_tight_forms():
    cl, _, _ = split_listing("CLAIMS 1 [Claim 1] A pump comprising a rotor. 2 [Claim 2] The pump of claim 1, wherein "
                             "the rotor is steel. HITACHI-1 31 32 33")
    assert cl == {1: "A pump comprising a rotor.", 2: "The pump of claim 1, wherein the rotor is steel."}
    cl, _, _ = split_listing("WHAT IS CLAIMED IS: 1 1.A vehicle comprising a body. 2 2. The vehicle of claim 1, wherein "
                             "the body is long.")
    assert cl[1] == "A vehicle comprising a body." and cl[2].endswith("is long.")


def test_split_listing_cancelled_range():
    cl, canc, _ = split_listing("1 1 - 3. (Cancelled) Canceled 4 4. (New) A cup with a handle. New")
    assert canc[:3] == [1, 2, 3] and cl[4] == "A cup with a handle."


# ------------------------------------------------------------------ references
def test_reference_sections_and_passages():
    s = sections(SMITH)
    assert s["ABST"] == "A box with a lid." and s["SPEC"].startswith("BOX")
    p, notes = reference_passages_event(SMITH, "publication", claims_issued=False)
    assert p["abstract"] == "A box with a lid."
    assert p["[0012]"] == "The lid 14 is molded from clear acrylic."
    assert p["claim 2"] == "The box of claim 1, wherein the lid is clear."
    p, notes = reference_passages_event(JONES, "patent", claims_issued=False)
    assert "claim 1" not in p and any("column:line" in n for n in notes) and any("as filed" in n for n in notes)


def test_match_ref():
    refs = [{"name": "Smith", "number": "US20200000001", "label": "Smith (US 2020/0000001 A1)"},
            {"name": "Jones", "number": "US9999999", "label": "Jones (US 9,999,999 B2)"}]
    assert match_ref("Jones '999", refs) == "Jones"
    assert match_ref("US 2020/0000001", refs) == "Smith"
    assert match_ref("Brown", refs) is None


def test_hold_statements_drops_and_lists(event):
    ev = read_event(event)
    cl, _, _ = split_listing(CLAIMS_EXAMINED)
    from lexpile.patentprosecution.officeaction.load.event import ref_entries
    rj, tail, dropped = hold_statements(stub_reader(STATEMENTS), ev.action_text, cl, ref_entries(ev))
    assert [r["id"] for r in rj] == ["R1", "R2"]  # R3's statement is not in the action
    assert rj[1]["claims"] == [3] and [x["name"] for x in rj[1]["refs"]] == ["Smith", "Jones"]
    assert tail.startswith("Allowable Subject Matter")
    assert any("[9]" in d for d in dropped) and any("'Brown'" in d for d in dropped)
    assert any("R3" in d and "not found" in d for d in dropped)


def test_spans_tail_ends_last_rejection():
    a = "Intro. Claim 1 is rejected under 101 for reasons. Claim 2 is rejected under 102 over X. Allowable Subject " \
        "Matter Claim 3 would be allowable. Conclusion."
    rj = [{"id": "R1", "text": "Claim 1 is rejected under 101"}, {"id": "R2", "text": "Claim 2 is rejected under 102"}]
    part, rest = rd.spans(a, rj, tail="Allowable Subject Matter Claim 3")
    assert part["R2"] == "Claim 2 is rejected under 102 over X. "
    assert "Allowable Subject Matter" in rest and "Intro." in rest
    part, rest = rd.spans(a, rj)  # unchanged without a tail
    assert part["R2"].endswith("Conclusion.")


def test_sealed_sets_refused(tmp_path):
    d = tmp_path / "data" / "HOLDOUT" / "H-001"
    (d / "inputs").mkdir(parents=True)
    with pytest.raises(PermissionError):
        read_event(d)


# ------------------------------------------------------------------ end to end
def test_load_event_end_to_end(event, tmp_path):
    out = tmp_path / "real_00000001"
    b = load_event(event, out, reader=stub_reader, reader_name="stub", ocr=False)
    m = Matter.from_json(out / "matter.json")
    m.audit()  # runs
    d = json.loads((out / "matter.json").read_text(encoding="utf-8"))
    assert d["application"] == "00000001" and d["final"] is True
    ids = [r["id"] for r in d["rejections"]]
    assert ids[:2] == ["R1", "R2"] and any(r["ground"] == "objection" for r in d["rejections"])
    r1, r2 = d["rejections"][0], d["rejections"][1]
    assert r1["references"] == ["smith"] and r2["references"] == ["smith", "jones"]
    assert r1["statement"].startswith("Claims 1-2 are rejected under 35 U.S.C. 102(a)(1)")
    assert {mp["element"] for mp in r1["mappings"]} >= {"1.a", "1.c"} or len(r1["mappings"]) == 3
    assert any(mp["reference"] == "smith" for mp in r1["mappings"] if mp["element"].startswith("2."))
    assert r2["rationale"]["text"].startswith("moving the hinge")
    assert any(mp.get("acknowledged_missing") for mp in r2.get("mappings", [])) or r2.get("acknowledged")
    assert m.claims[4].status == "objected-allowable"
    assert d["prior_rounds"] and d["prior_rounds"][0]["examiner_reply"]
    # passages in this source's layout
    smith = next(r for r in d["references"] if r["id"] == "smith")
    jones = next(r for r in d["references"] if r["id"] == "jones")
    assert smith["passages"]["[0011]"].startswith("A lid 14") and "claim 1" in smith["passages"]
    assert "claim 1" not in jones["passages"]
    assert m.references["smith"].cite("molded from clear acrylic", "[0012]").status == "verified"
    assert d["spec"]["passages"]["[0002]"] == "The hinge 16 sits at the rear edge."
    # the record: reply and next action dated after the action, with text and sha256
    later = [e for e in d["record"] if e.get("postdates_action")]
    kinds = {e["id"]: e["kind"] for e in later}
    assert kinds["reply-rem-3"] == "response" and kinds["reply-a-ne-0"] == "amendment"
    assert kinds["reply-claims-amended"] == "amendment" and kinds["next-action"] == "office_action"
    assert all(e.get("sha256") and e.get("text_file") and e["date"] > d["mailed"] for e in later)
    nxt = next(e for e in later if e["id"] == "next-action")
    assert nxt["code"] == "NOA" and nxt["date"] == "2026-04-01"
    amended = next(e for e in later if e["id"] == "reply-claims-amended")
    assert amended["passages"]["claim 1"].startswith("A container comprising: a base; a transparent lid;")
    assert (out / "next_action.txt").read_text(encoding="utf-8") == NEXT
    reply = (out / "as_filed_reply.txt").read_text(encoding="utf-8")
    assert REM in reply and "<s>lid</s>" in reply
    assert any(e["kind"] == "office_action" and e.get("code") == "CTNF" and not e.get("postdates_action")
               for e in d["record"])
    # the record loads into the matter's history
    assert m.record.get("next-action") is not None
    # the drafter's view leaves the later papers out, on disk too
    dv = json.loads((out / "matter.drafter.json").read_text(encoding="utf-8"))
    assert not any(e.get("postdates_action") for e in dv["record"]) and "next_action" not in dv
    assert Matter.from_json(out / "matter.drafter.json").record.get("next-action") is None
    assert drafter_view(d)["record"] == dv["record"]
    # provenance and caveats
    assert d["source"]["loader"] == "lexpile.patentprosecution.officeaction.load.event" and "next_action" in d["source"]["files"]
    assert any(c.startswith("STATEMENTS:") for c in d["caveats"])
    assert any(c.startswith("SOURCE: public USPTO") for c in d["caveats"])
    assert b.stats["rejections"] >= 2


def test_load_event_rerun_uses_saved_reading(event, tmp_path):
    out = tmp_path / "real_00000001"
    load_event(event, out, reader=stub_reader, ocr=False)
    first = (out / "matter.json").read_text(encoding="utf-8")

    def no_calls(prompt):
        raise AssertionError("a rerun must not ask")
    load_event(event, out, reader=no_calls, ocr=False)
    assert json.loads((out / "matter.json").read_text(encoding="utf-8"))["rejections"] == json.loads(first)["rejections"]


def test_load_event_without_reader_has_no_rejections_and_says_so(event, tmp_path):
    out = tmp_path / "plain"
    b = load_event(event, out, ocr=False)
    d = json.loads((out / "matter.json").read_text(encoding="utf-8"))
    assert d["rejections"] == [] and any("NO STATEMENTS READ" in c for c in d["caveats"])
    assert b.stats["mechanically_cut_claims"] == [1, 2, 3, 4]
    Matter.from_json(out / "matter.json").audit()


def test_paragraph_marker_forms_and_carry_over():
    """Examiners' paragraph forms from the real set: "par. 35, 41", "para [0014]", "paras [0005] and [0059]",
    "¶43-45, 50 and 55". The marker carries over the list it opens; a figure or other marker ends it; a bare number
    with no marker stays unresolved."""
    from lexpile.patentprosecution.officeaction.model import Reference, cited_parts
    assert cited_parts("par. 35, 41") == [("para", 35, 35), ("para", 41, 41)]
    assert cited_parts("para [0014]") == [("para", 14, 14)]
    assert cited_parts("paras [0005] and [0059]") == [("para", 5, 5), ("para", 59, 59)]
    assert cited_parts("¶43-45, 50 and 55; Fig. 3") == [("para", 43, 45), ("para", 50, 50), ("para", 55, 55), ("fig", "3")]
    assert cited_parts("fig. 2, par. 12, 13") == [("fig", "2"), ("para", 12, 12), ("para", 13, 13)]
    assert cited_parts("Fig. 4, 5") == [("fig", "4"), ("other", "5")]
    assert cited_parts("5-6") == [("other", "5-6")]
    ref = Reference("r", "R", passages={"[0005]": "a", "[0035]": "b", "[0041]": "c", "[0059]": "d"})
    assert ref.resolve("par. 35, 41") == (["[0035]", "[0041]"], [])
    assert ref.resolve("paras [0005] and [0059]") == (["[0005]", "[0059]"], [])
    assert ref.resolve("par. 35, 77") == (["[0035]"], ["77"])


# ------------------------------------------------------------------ lane LOADFIX
def test_statement_with_no_reference_takes_its_heading(event):
    """Item 3 (real_18449618 R2): "Claim 20 is rejected under the same analysis as claim 4." was read with no
    reference and printed "unpatentable over ."; it takes the references of the statement that heads it."""
    ev = read_event(event)
    cl, _, _ = split_listing(CLAIMS_EXAMINED)
    from lexpile.patentprosecution.officeaction.load.event import ref_entries
    action = ev.action_text.replace("in order to save space.", "in order to save space. Claim 3 is rejected under "
                                    "the same analysis as claim 1.")
    ans = stub_reader(STATEMENTS)
    ans["rejections"] = ans["rejections"][:2] + [
        {"id": "R3", "ground": "103", "statute": "103", "claims": [3], "references": [],
         "quote": "Claim 3 is rejected under the same analysis as claim 1."},
        {"id": "R4", "ground": "102", "statute": "102", "claims": [4], "references": [],
         "quote": "Claim 4 is objected to as being dependent upon a rejected base claim"}]
    rj, _, dropped = hold_statements(ans, action, cl, ref_entries(ev))
    r3 = next(r for r in rj if r["id"] == "R3")
    assert [x["name"] for x in r3["refs"]] == ["Smith", "Jones"] and r3["refs_from"] == "R2"
    assert any("R3" in d and "sits under R2" in d for d in dropped)
    r4 = next(r for r in rj if r["id"] == "R4")  # claim 4 is under no earlier 102 statement: left with none, listed
    assert r4["refs"] == [] and any("R4" in d and "left with none" in d for d in dropped)


def test_check_refuses_an_art_rejection_with_no_references():
    from lexpile.patentprosecution.officeaction import Matter
    here = Path(__file__).resolve().parents[1] / "examples" / "hinge" / "matter.json"
    d = json.loads(here.read_text(encoding="utf-8"))
    for r in d["rejections"]:
        if r["id"] == "rej-103":
            r["references"] = []
            r.pop("builds_on", None)
    m = Matter.from_dict(d, base=here.parent)
    rep = m.respond(name="x").check()
    assert any(i.code == "art-rejection-no-references" and i.rejection == "rej-103" for i in rep.issues)
    assert not any(i.code == "art-rejection-no-references" and i.rejection == "rej-102" for i in rep.issues)


def test_publication_text_replaces_the_as_filed_copy(event, tmp_path):
    """Item 1: the publication's own text, with its printed [NNNN], is used when the case folder holds it; the as-
    filed copy is kept beside it; a rerun reproduces the same entry."""
    from lexpile.patentprosecution.officeaction.load.event import publication_text
    out = tmp_path / "real_00000001"
    (out / "refs").mkdir(parents=True)
    pub = publication_text(
        label="Smith (US 2020/0000001 A1)", number="US20200000001A1", published="2020-01-02",
        source="a test page", abstract="A box with a lid.",
        paragraphs=[("[0011]", "The container includes a base 10 having four side walls."),
                    ("[0012]", "A lid 14 rests on the base 10. A latch 22 holds the lid closed."),
                    ("[0013]", "The lid 14 is molded from clear acrylic. T(1)=[m(1) n(1)]")],
        claims=[(1, "1. A box comprising a lid."), (2, "2. -3. (canceled)"), (4, "4. The box of claim 1, wherein the "
                                                                              "lid is clear.")])
    (out / "refs" / "US20200000001.publication.txt").write_text(pub, encoding="utf-8")
    load_event(event, out, reader=stub_reader, ocr=False)
    d = json.loads((out / "matter.json").read_text(encoding="utf-8"))
    smith = next(r for r in d["references"] if r["id"] == "smith")
    assert smith["text_file"] == "refs/US20200000001.publication.txt"
    assert smith["as_filed_text_file"] == "refs/US20200000001.as_filed.txt"
    assert (out / "refs" / "US20200000001.as_filed.txt").read_text(encoding="utf-8").startswith("=== ABST (as filed")
    assert not (out / "refs" / "US20200000001.txt").exists()
    assert smith["passages"]["[0012]"].startswith("A lid 14") and smith["passages"]["abstract"] == "A box with a lid."
    assert smith["passages"]["claim 4"].startswith("The box of claim 1") and "claim 2" not in smith["passages"]
    assert "replaces the application-as-filed copy" in smith["source_note"]
    assert any("Smith: text replaced by the publication" in c for c in d["caveats"])
    assert "ref:Smith:publication" in d["source"]["files"]
    m = Matter.from_json(out / "matter.json")
    assert m.references["smith"].cite("molded from clear acrylic", "[0013]").status == "verified"
    dv = json.loads((out / "matter.drafter.json").read_text(encoding="utf-8"))
    assert next(r for r in dv["references"] if r["id"] == "smith")["passages"] == smith["passages"]
    first = (out / "matter.json").read_text(encoding="utf-8")
    load_event(event, out, reader=stub_reader, ocr=False)  # a rerun: the same matter
    assert (out / "matter.json").read_text(encoding="utf-8") == first
    with pytest.raises(ValueError):
        publication_text(label="x", number="US1", published=None, source="s", abstract=None,
                         paragraphs=[("p1", "synthesized label")], claims=[])


def test_amendment_markings_cleaned_and_statuses_kept(event, tmp_path):
    """Item 2: "[[;]]" deletions and stray underline markers are removed by code and logged; struck words the text
    lost are left in with a caveat; each claim's 1.121 status identifier stays on the record's claims passage."""
    from lexpile.patentprosecution.officeaction.load.event import NOT_CLEANED, amendment_marks, claim_statuses
    t, log = amendment_marks("setting the location as the reference location[[;]],and calculating it by_ determining "
                             "a relationship of x_1 between a[[,]] and b.")
    assert t == "setting the location as the reference location, and calculating it by determining a relationship " \
                "of x_1 between a and b."
    assert sum("double-bracket" in x for x in log) == 2 and sum("underline" in x for x in log) == 1
    t2, log2 = amendment_marks("determining a position based on the angle. calculate the location based on the "
                               "reference, e.g. a landmark.")
    assert t2.endswith("e.g. a landmark.") and "calculate the location" in t2
    assert [x for x in log2 if x.startswith(NOT_CLEANED)] and len(log2) == 1
    cl, _, lg = split_listing("1 1. (Currently amended) A box[[;]], comprising by_ a lid. Currently amended "
                              "2 2. (Original) The box of claim 1. Original")
    assert cl[1] == "A box, comprising by a lid." and claim_statuses(lg) == {1: "Currently amended", 2: "Original"}
    out = tmp_path / "real_00000001"
    load_event(event, out, reader=stub_reader, ocr=False)
    d = json.loads((out / "matter.json").read_text(encoding="utf-8"))
    ce = next(e for e in d["record"] if e["id"] == "claims-examined")
    assert ce["passages"]["claim 1"].startswith("(Currently amended) A container") and ce["statuses"]["2"] == "Original"
    assert d["claims"][0]["text"].startswith("A container comprising")
    r = Matter.from_json(out / "matter.json").respond(name="x")
    assert 1 in r.claims_presented_before()  # the model reads the identifier there (Previously Presented next time)


def test_item_naming_another_statute_is_dropped():
    """Item 6 (real_18695072): the §103 heading read in as an item of the §101 rejection."""
    action = ("Claims 1-2 are rejected under 35 U.S.C. 101 because the claimed invention is directed to an abstract "
              "idea. The deciding pertains to a mental process. The following is a quotation of 35 U.S.C. 103 which "
              "forms the basis for all obviousness rejections set forth in this Office action.")
    reading = {"rejections": [{"id": "R1", "ground": "101", "claims": [1, 2],
                               "quote": "Claims 1-2 are rejected under 35 U.S.C. 101",
                               "items": [{"id": "c1", "claims": [1], "text": "mental process",
                                          "quote": "The deciding pertains to a mental process"},
                                         {"id": "h", "claims": [], "text": "a 103 heading",
                                          "quote": "The following is a quotation of 35 U.S.C. 103 which forms the "
                                                   "basis for all obviousness rejections"},
                                         {"id": "all", "claims": [], "text": "the whole ground",
                                          "quote": "rejected under 35 U.S.C. 101 because the claimed invention"}]}]}
    kept, dropped = rd.hold(reading, action, {1: "a", 2: "b"}, {}, {"R1"})
    assert [i["id"] for i in kept["rejections"][0]["items"]] == ["c1", "all"]
    assert any("item h names 35 U.S.C. 103" in x for x in dropped)
