import asyncio
import copy
import json
from importlib.util import find_spec
from pathlib import Path

import pytest

from lexpile import basis, errata, load_document, load_pack, render_audit, render_filing, standing, validate, work_queue
from lexpile.cli import main as cli_main
from lexpile.ops import OpsError, Store
from lexpile.packs import PackError
from lexpile.render import _end_sentence, format_citation

requires_mcp = pytest.mark.skipif(
    find_spec("mcp") is None, reason="mcp missing. Install lexpile[mcp] or lexpile[test]."
)
requires_eyecite = pytest.mark.skipif(
    find_spec("eyecite") is None, reason="eyecite missing. Install lexpile[caselaw] or lexpile[test]."
)

EXAMPLE = Path(__file__).parent.parent / "examples" / "core" / "oa-response-102.json"


@pytest.fixture
def doc():
    return load_document(EXAMPLE)


def inf(doc, iid):
    return next(i for i in doc["inferences"] if i["id"] == iid)


def codes(report, sid=None):
    return {i.code for i in report.issues if sid is None or i.sentence == sid}


def find(doc, sid):
    return next(s for s in doc["sentences"] if s["id"] == sid)


# --- packs --------------------------------------------------------------------

def test_pack_inherits_core():
    pack = load_pack("us-patent-prosecution@0.3")
    assert pack.chain == ["core@0.3.1", "us-patent-prosecution@0.3.5"]
    assert "connective" in pack.types and "rule" in pack.types
    assert "{cite}" in pack.citation_templates["col-line"]


def test_pack_version_mismatch():
    with pytest.raises(PackError, match="wanted 2"):
        load_pack("us-patent-prosecution@2")


def test_pack_not_found():
    with pytest.raises(PackError, match="not found"):
        load_pack("nope")


def _write_pack(tmp_path, data):
    (tmp_path / f"{data['id']}.json").write_text(json.dumps(data))


def test_circular_extends(tmp_path, monkeypatch):
    _write_pack(tmp_path, {"id": "a", "version": "1", "extends": "b", "types": {}})
    _write_pack(tmp_path, {"id": "b", "version": "1", "extends": "a", "types": {}})
    monkeypatch.setenv("LEXPILE_PACK_PATH", str(tmp_path))
    with pytest.raises(PackError, match="circular"):
        load_pack("a")


def test_inconsistent_pack_rejected(tmp_path, monkeypatch):
    _write_pack(tmp_path, {"id": "bad", "version": "1", "extends": "core", "types": {
        "claim": {"description": "x", "requires": [{"support": {"kinds": ["ghost"]}}]}}})
    monkeypatch.setenv("LEXPILE_PACK_PATH", str(tmp_path))
    with pytest.raises(PackError, match="unknown source kind 'ghost'"):
        load_pack("bad")


def test_child_pack_overrides_type(tmp_path, monkeypatch):
    _write_pack(tmp_path, {"id": "child", "version": "1", "extends": "core", "types": {
        "note": {"description": "now exportable", "exportable": True}}})
    monkeypatch.setenv("LEXPILE_PACK_PATH", str(tmp_path))
    assert load_pack("child").types["note"]["exportable"] is True


# --- validation ---------------------------------------------------------------

def test_example_passes_draft_with_no_warnings(doc):
    r = validate(doc)
    assert r.ok and not r.issues


def test_review_requires_mechanical_verification(doc):
    r = validate(doc, level="review")
    assert not r.ok
    assert codes(r) == {"unverified"} and codes(r, "s7") == {"unverified"}


def test_file_requires_human_confirmation(doc):
    r = validate(doc, level="file")
    unconfirmed = {i.sentence for i in r.issues if i.code == "unconfirmed"}
    assert unconfirmed == {"s1", "s2", "s4", "s5", "s6"}  # s4's MPEP link is verified, not confirmed
    assert all(i.attack == "undermine" for i in r.errors)


def test_fully_confirmed_document_is_fileable(doc):
    for s in doc["sentences"]:
        for link in s.get("support", []):
            link["verification"] = {"status": "confirmed", "by": "attorney"}
    assert validate(doc, level="file").ok


def test_failed_support_is_always_an_error(doc):
    find(doc, "s6")["support"][0]["verification"] = {"status": "failed"}
    r = validate(doc, level="draft")
    assert "support-failed" in codes(r, "s6")


def test_rule_without_support_is_undermined(doc):
    find(doc, "s4").pop("support")
    r = validate(doc)
    issue = next(i for i in r.issues if i.sentence == "s4")
    assert issue.code == "missing-support" and issue.attack == "undermine"


def test_missing_locator_and_quote(doc):
    link = find(doc, "s5")["support"][0]
    link.pop("locator")
    link.pop("quote")
    assert {"missing-locator", "missing-quote"} <= codes(validate(doc), "s5")


def test_support_of_wrong_kind_does_not_count(doc):
    find(doc, "s6")["support"] = [{"source": "mpep", "locator": {"scheme": "section", "section": "2131"}}]
    assert "missing-support" in codes(validate(doc), "s6")


def test_argument_without_rule_is_undercut(doc):
    inf(doc, "i1")["premises"] = ["s5", "s6"]
    r = validate(doc)
    issue = next(i for i in r.issues if i.sentence == "s9" and i.code == "missing-premise")
    assert issue.attack == "undercut"


def test_argument_may_not_carry_support(doc):
    find(doc, "s9")["support"] = [{"source": "smith", "locator": {"scheme": "col-line", "col": 1, "lines": "1"}}]
    assert "forbidden-field" in codes(validate(doc), "s9")


def test_request_any_of(doc):
    s11 = find(doc, "s11")
    doc["inferences"] = [i for i in doc["inferences"] if i["id"] != "i3"]
    assert "missing-alternative" in codes(validate(doc), "s11")
    s11["support"] = [{"source": "mpep", "locator": {"scheme": "section", "section": "714"}}]
    assert "missing-alternative" not in codes(validate(doc), "s11")


def test_dangling_reference_and_self_reference(doc):
    inf(doc, "i2")["premises"] = ["s9", "s99", "s10"]
    r = validate(doc)
    assert {"dangling-reference", "self-reference"} <= {i.code for i in r.for_inference("i2")}
    find(doc, "s9")["challenges"] = ["s9"]
    assert "self-reference" in codes(validate(doc), "s9")


def test_cycle_detected(doc):
    doc["inferences"].append({"id": "i9", "conclusion": "s4", "premises": ["s10"]})
    assert "cycle" in codes(validate(doc))


def test_unknown_type_section_source_kind(doc):
    find(doc, "s3")["type"] = "flourish"
    find(doc, "s3")["section"] = "nowhere"
    doc["sources"][0]["kind"] = "tweet"
    c = codes(validate(doc))
    assert {"unknown-type", "unknown-section", "unknown-source-kind"} <= c


def test_duplicate_ids(doc):
    doc["sentences"].append(copy.deepcopy(find(doc, "s3")))
    assert "duplicate-id" in codes(validate(doc))


def test_schema_error_short_circuits(doc):
    find(doc, "s3").pop("text")
    r = validate(doc)
    assert codes(r) == {"schema"}


def test_unused_premise_warning(doc):
    inf(doc, "i1")["premises"] = ["s4", "s5", "s6"]
    r = validate(doc)
    assert r.ok
    assert {(i.sentence, i.code) for i in r.issues} == {("s7", "unused-premise")}


# --- rendering ----------------------------------------------------------------

def test_filing_render(doc):
    text = render_filing(doc)
    assert "consider amending" not in text  # internal note excluded
    assert "Verdegaal Bros. v. Union Oil Co. of Cal., 814 F.2d 628, 631 (Fed. Cir. 1987); MPEP § 2131." in text
    assert "See Smith, U.S. Pat. No. X,XXX,XXX (fictional), col. 4, ll. 10–25." in text  # first use: full
    assert "See Smith, col. 5, ll. 3–8." in text  # later use: short form
    assert "lid to the base.” Claim 1." in text
    assert text.index("## Rejection") < text.index("## Conclusion")


def test_audit_render_shows_everything(doc):
    text = render_audit(doc)
    assert "DOES NOT PASS" in text
    assert "not filed" in text and "**s8**" in text
    assert "`unverified` [undermine]" in text
    assert "type confirmed by reviewing attorney (human)" in text


def test_end_sentence():
    assert _end_sentence("Done") == "Done."
    assert _end_sentence("Done?") == "Done?"
    assert _end_sentence("recites “a hinge”") == "recites “a hinge.”"
    assert _end_sentence("recites “a hinge.”") == "recites “a hinge.”"


def test_citation_pin_without_locator():
    src = {"id": "c", "kind": "case", "citation": "X v. Y, 1 F.3d 2, {pin} (Fed. Cir. 2000)"}
    assert format_citation(src, None, {}, True) == "X v. Y, 1 F.3d 2 (Fed. Cir. 2000)"


# --- operations / store -------------------------------------------------------

def test_store_workflow(tmp_path):
    st = Store(tmp_path)
    st.create("d1", "Test", "us-patent-prosecution@0.3")
    st.add_source("d1", {"id": "mpep", "kind": "mpep", "citation": "MPEP"})
    issues = st.add_sentence("d1", {"id": "r1", "type": "rule", "text": "A rule"})
    assert any(i["code"] == "missing-support" for i in issues)
    issues = st.update_sentence("d1", "r1", {"support": [
        {"source": "mpep", "locator": {"scheme": "section", "section": "2131"}}]})
    assert not [i for i in issues if i["severity"] == "error"]
    st.add_sentence("d1", {"id": "c0", "type": "connective", "text": "First"}, after=None)
    st.move_sentence("d1", "c0", after=None)
    assert [s["id"] for s in st.get("d1")["sentences"]] == ["c0", "r1"]
    st.set_verification("d1", "r1", 0, "verified", by="tester")
    assert st.check("d1", "review")["ok"]
    assert "MPEP § 2131" in st.render("d1", "filing")


def test_store_refuses_bad_changes(tmp_path):
    st = Store(tmp_path)
    st.create("d1", "Test", "us-patent-prosecution@0.3")
    st.add_sentence("d1", {"id": "a", "type": "connective", "text": "A"})
    st.add_sentence("d1", {"id": "b", "type": "note", "text": "B"})
    st.add_inference("d1", {"id": "i1", "conclusion": "b", "premises": ["a"]})
    with pytest.raises(OpsError, match="used by"):
        st.remove_sentence("d1", "a")
    with pytest.raises(OpsError, match="already used"):
        st.add_inference("d1", {"id": "a", "conclusion": "b", "premises": ["a"]})
    with pytest.raises(OpsError, match="already exists"):
        st.add_sentence("d1", {"id": "a", "type": "connective", "text": "dup"})
    with pytest.raises(OpsError, match="schema"):
        st.add_sentence("d1", {"id": "c", "type": "connective"})  # no text
    with pytest.raises(OpsError, match="invalid document id"):
        st.get("../etc/passwd")
    with pytest.raises(PackError):
        st.create("d2", "Bad", "ghost@1")


# --- CLI and MCP --------------------------------------------------------------

def test_cli_exit_codes(capsys):
    assert cli_main(["validate", str(EXAMPLE)]) == 0
    assert cli_main(["validate", str(EXAMPLE), "--level", "review"]) == 1
    assert cli_main(["render", str(EXAMPLE)]) == 0
    assert "Verdegaal" in capsys.readouterr().out


@requires_mcp
def test_mcp_tools_registered_and_confirm_blocked(tmp_path, monkeypatch):
    monkeypatch.setenv("LEXPILE_HOME", str(tmp_path))
    from lexpile import mcp_server
    mcp_server._store = None
    names = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert {"create_document", "add_sentence", "check_document", "render_document", "set_verification"} <= names
    mcp_server.create_document("d", "T")
    mcp_server.add_source("d", {"id": "m", "kind": "mpep", "citation": "MPEP"})
    mcp_server.add_sentence("d", {"id": "r", "type": "rule", "text": "R",
                                  "support": [{"source": "m", "locator": {"scheme": "section", "section": "1"}}]})
    assert "error" in mcp_server.set_verification("d", "r", 0, "confirmed")
    assert mcp_server.set_verification("d", "r", 0, "hunch")["verification"]["status"] == "hunch"


# --- inferences (AIF-style) and migration -----------------------------------

def test_two_inferences_one_complete_passes(doc):
    doc["inferences"].append({"id": "i9", "conclusion": "s9", "premises": ["s6"]})  # incomplete on its own
    assert not codes(validate(doc), "s9")


def test_requirements_not_pooled_across_inferences(doc):
    i1 = inf(doc, "i1")
    i1["premises"] = ["s4"]  # rule only
    doc["inferences"].append({"id": "i9", "conclusion": "s9", "premises": ["s5", "s6", "s7"]})  # facts only
    assert "missing-premise" in codes(validate(doc), "s9")


def test_conclusion_of_forbidden_type(doc):
    doc["inferences"].append({"id": "i9", "conclusion": "s3", "premises": ["s4"]})  # s3 is a connective
    assert "forbidden-field" in {i.code for i in validate(doc).for_inference("i9")}


def test_inference_id_collides_with_sentence(doc):
    inf(doc, "i1")["id"] = "s1"
    assert "duplicate-id" in codes(validate(doc))


def test_scheme_must_be_declared_by_pack(doc):
    inf(doc, "i1")["scheme"] = "argument-from-vibes"
    r = validate(doc)
    assert not r.ok and "unknown-scheme" in {i.code for i in r.for_inference("i1")}
    inf(doc, "i2")["scheme"] = "default"  # inherited from core
    assert not validate(doc).for_inference("i2")


def test_failed_inference_is_an_undercut(doc):
    inf(doc, "i1")["verification"] = {"status": "rejected", "by": "panel"}
    issue = next(i for i in validate(doc).issues if i.code == "inference-rejected")
    assert issue.attack == "undercut" and issue.sentence == "s9"


def test_audit_lists_inferences(doc):
    text = render_audit(doc)
    assert "## Inferences" in text and "s4, s5, s6, s7 [side: s7a] \u21d2 s9" in text
    assert "inferred by i1 from: s4, s5, s6, s7; side premises: s7a" in text


def test_migrate_v01():
    from lexpile import migrate
    old = {"lexpile": "0.1", "id": "x", "title": "T", "pack": "us-patent-prosecution@0.1", "sources": [],
           "sentences": [{"id": "a", "type": "connective", "text": "A"},
                         {"id": "b", "type": "note", "text": "B", "depends_on": ["a"]}]}
    new = migrate(old)
    assert new["lexpile"] == "0.3" and new["pack"] == "us-patent-prosecution@0.3"
    assert new["inferences"] == [{"id": "i-b", "conclusion": "b", "premises": ["a"]}]
    assert "depends_on" not in new["sentences"][1]
    assert validate(new).ok


def test_force_remove_cleans_inferences(tmp_path):
    st = Store(tmp_path)
    st.create("d", "T", "us-patent-prosecution@0.3")
    for sid in ("a", "b", "c"):
        st.add_sentence("d", {"id": sid, "type": "note", "text": sid.upper()})
    st.add_inference("d", {"id": "i1", "conclusion": "c", "premises": ["a", "b"]})
    st.add_inference("d", {"id": "i2", "conclusion": "b", "premises": ["a"]})
    out = st.remove_sentence("d", "a", force=True)
    assert out["removed_inferences"] == ["i2"]
    assert st.get("d")["inferences"] == [{"id": "i1", "conclusion": "c", "premises": ["b"]}]


# --- v0.3: schemes, side premises, absence claims -----------------------------

def test_scheme_slots_are_checked(doc):
    inf(doc, "i1").pop("side_premises")
    r = validate(doc)
    issue = next(i for i in r.for_inference("i1") if i.code == "scheme-missing-side-premise")
    assert issue.attack == "undercut" and issue.sentence == "s9"
    assert ("s7a", "unused-premise") in {(i.sentence, i.code) for i in r.issues}


def test_absence_needs_whole_source_search(doc):
    link = find(doc, "s7a")["support"][0]
    link.pop("search")
    assert "missing-search" in codes(validate(doc), "s7a")
    find(doc, "s7a")["support"] = [{"source": "smith", "locator": {"scheme": "col-line", "col": 1, "lines": "1"}}]
    assert "missing-search" in codes(validate(doc), "s7a")  # a pinpoint cannot prove an absence


def test_premise_cannot_also_be_side_premise(doc):
    inf(doc, "i1")["side_premises"] = ["s7a", "s6"]
    assert "duplicate-premise" in {i.code for i in validate(doc).for_inference("i1")}


def test_side_premises_count_for_cycles(doc):
    doc["inferences"].append({"id": "i9", "conclusion": "s7a", "premises": ["s4"], "side_premises": ["s10"]})
    assert "cycle" in codes(validate(doc))


def test_absence_renders_with_its_signal(doc):
    assert "between the lid and the base. See generally Smith." in render_filing(doc)


# --- v0.3: declarations and scopes ---------------------------------------------

def test_needs_support_warns_then_blocks_filing(doc):
    s = find(doc, "s4")
    s.pop("support")
    s["declaration"] = "needs_support"
    draft = validate(doc)
    assert draft.ok and ("s4", "needs-support") in {(i.sentence, i.code) for i in draft.issues}
    assert "needs-support" in {i.code for i in validate(doc, level="file").errors}


def test_inference_gap_warns_then_blocks_filing(doc):
    inf(doc, "i2")["declaration"] = "needs_support"
    assert validate(doc).ok
    assert "inference-needs-support" in {i.code for i in validate(doc, level="file").errors}


def _with_scope(doc):
    """Even if Smith's latch were a hinge, it would not couple the lid to the base."""
    doc["sentences"] += [
        {"id": "h1", "type": "fact", "section": "rej-102", "scope": "alt", "declaration": "assumed",
         "text": "Smith's latch 22 is a hinge"},
        {"id": "h2", "type": "argument", "section": "rej-102", "scope": "alt",
         "text": "On that reading the latch would still join the lid to the frame, not to the base"},
        {"id": "h3", "type": "argument", "section": "rej-102",
         "text": "Even if Smith's latch were regarded as a hinge, it would not couple the lid to the base"},
    ]
    doc["scopes"] = [{"id": "alt", "label": "even if the latch is a hinge", "assumptions": ["h1"], "conclusion": "h3"}]
    doc["inferences"] += [
        {"id": "ia", "conclusion": "h2", "premises": ["s4", "h1", "s7"]},
        {"id": "ib", "conclusion": "h3", "premises": ["s4", "s5", "h2"]},
    ]
    return doc


def test_scope_lets_an_assumption_go_unsupported(doc):
    r = validate(_with_scope(doc))
    assert r.ok and not codes(r, "h1") and codes(r, "h2") == {"leans-on-context"}  # "On that reading..." is flagged as advice
    assert codes(r, "h3") == {"unused-premise"}  # nothing concludes from h3 yet; that is only advice
    text = render_filing(doc)
    assert "Smith's latch 22 is a hinge." not in text  # a hypothesis is never printed as a statement
    assert "Even if Smith's latch were regarded as a hinge" in text


def test_scope_leak_is_an_undercut(doc):
    _with_scope(doc)
    inf(doc, "i2")["premises"] = ["s9", "h2"]  # s10 sits outside the scope and is not its conclusion
    issue = next(i for i in validate(doc).issues if i.code == "scope-leak")
    assert issue.inference == "i2" and issue.attack == "undercut"


def test_assumption_outside_a_scope(doc):
    s = find(doc, "s6")
    s["declaration"] = "assumed"
    assert validate(doc).ok and "unscoped-assumption" in codes(validate(doc), "s6")
    assert "unscoped-assumption" in {i.code for i in validate(doc, level="file").errors}


def test_scope_structure_errors(doc):
    _with_scope(doc)
    find(doc, "h1").pop("declaration")
    find(doc, "h3")["scope"] = "alt"
    find(doc, "s3")["scope"] = "nowhere"
    c = codes(validate(doc))
    assert {"scope-assumption", "scope-conclusion", "unknown-scope"} <= c


# --- v0.3: doubts --------------------------------------------------------------

def _doubt(**kw):
    d = {"id": "d1", "target": {"kind": "support", "id": "s6", "index": 0}, "kind": "undermine",
         "text": "The cited lines describe a catch but say nothing about pivoting.", "status": "open",
         "raised_by": {"kind": "model", "name": "reviewer"}}
    d.update(kw)
    return d


def _confirm_all(doc):
    for s in doc["sentences"]:
        for link in s.get("support", []):
            link["verification"] = {"status": "confirmed", "by": "attorney"}
    return doc


def test_open_doubt_warns_then_blocks_filing(doc):
    _confirm_all(doc)["doubts"] = [_doubt()]
    draft = validate(doc)
    issue = next(i for i in draft.issues if i.code == "open-doubt")
    assert draft.ok and issue.severity == "warning" and issue.attack == "undermine" and issue.sentence == "s6"
    assert [i.code for i in validate(doc, level="file").errors] == ["open-doubt"]


def test_closing_a_doubt_needs_a_record_and_a_human(doc):
    _confirm_all(doc)["doubts"] = [_doubt(status="refuted")]
    assert "doubt-resolution" in {i.code for i in validate(doc).for_doubt("d1")}
    doc["doubts"] = [_doubt(status="refuted", resolution={"sentences": ["s7"]},
                            resolved_by={"kind": "model", "name": "drafter"})]
    assert validate(doc).ok
    assert [i.code for i in validate(doc, level="file").errors] == ["doubt-closure-unconfirmed"]
    doc["doubts"][0]["resolved_by"] = {"kind": "human", "name": "attorney"}
    assert validate(doc, level="file").ok


def test_only_a_human_accepts_residual_doubt(doc):
    doc["doubts"] = [_doubt(status="accepted", resolution={"note": "Minor; the figures show it too."},
                            resolved_by={"kind": "model", "name": "drafter"})]
    assert "doubt-acceptance" in {i.code for i in validate(doc).errors}


def test_doubt_targets_and_staleness(doc):
    doc["doubts"] = [_doubt(target={"kind": "support", "id": "s6", "index": 5}),
                     _doubt(id="d2", target={"kind": "doubt", "id": "d2"}),
                     _doubt(id="d3", target={"kind": "inference", "id": "i1"}, kind="undercut",
                            target_fingerprint="0000000000000000")]
    r = validate(doc)
    assert {i.code for i in r.for_doubt("d1")} == {"dangling-reference"}
    assert {i.code for i in r.for_doubt("d2")} == {"self-reference"}
    assert {i.code for i in r.for_doubt("d3")} == {"stale-doubt", "open-doubt"}
    assert next(i for i in r.for_doubt("d3") if i.code == "open-doubt").inference == "i1"


def test_doubt_ops_and_audit(tmp_path, doc):
    st = Store(tmp_path)
    st.put(doc)
    d = st.add_doubt(doc["id"], {"id": "d1", "target": {"kind": "sentence", "id": "s6"}, "text": "Check the figures."})
    assert d["status"] == "open" and len(d["target_fingerprint"]) == 16
    st.update_sentence(doc["id"], "s6", {"text": "Smith's latch 22 slides"})
    assert "stale-doubt" in {i["code"] for i in st.check(doc["id"])["issues"]}
    out = st.update_doubt(doc["id"], "d1", "addressed", {"kind": "human", "name": "attorney"}, note="Reworded.")
    assert out["doubt"]["status"] == "addressed"
    with pytest.raises(OpsError, match="missing"):
        st.add_doubt(doc["id"], {"id": "d2", "target": {"kind": "sentence", "id": "zzz"}, "text": "?"})
    text = st.render(doc["id"], "audit")
    assert "## Doubts" in text and "resolution by attorney (human): Reworded." in text


# --- v0.3: mechanical checks ---------------------------------------------------

def test_unresolved_is_not_failed(doc):
    find(doc, "s6")["support"][0]["verification"] = {"status": "unresolved", "checks": {"exists": "unresolved"}}
    draft = validate(doc)
    assert draft.ok and "support-unresolved" in codes(draft, "s6")
    assert "unverified" in codes(validate(doc, level="review"), "s6")


def test_checks_must_agree_with_status(doc):
    find(doc, "s5")["support"][0]["verification"] = {"status": "verified", "checks": {"exists": "pass", "quote": "fail"}}
    assert "check-inconsistent" in codes(validate(doc), "s5")


def test_verified_cannot_have_an_unresolved_check(doc):
    find(doc, "s5")["support"][0]["verification"] = {"status": "verified", "checks": {"locator": "unresolved"}}
    assert "check-inconsistent" in codes(validate(doc), "s5")
    find(doc, "s5")["support"][0]["verification"]["status"] = "confirmed"
    assert "check-unresolved" in codes(validate(doc), "s5") and validate(doc).ok


def test_status_derived_from_checks(tmp_path, doc):
    st = Store(tmp_path)
    st.put(doc)
    ok = {"exists": "pass", "identity": "pass", "locator": "pass", "quote": "na"}
    assert st.set_verification(doc["id"], "s7", 0, checks=ok)["verification"]["status"] == "verified"
    assert st.set_verification(doc["id"], "s7", 0, checks={**ok, "locator": "fail"})["verification"]["status"] == "failed"
    assert st.set_verification(doc["id"], "s7", 0, checks={"exists": "unresolved"})["verification"]["status"] == "unresolved"
    with pytest.raises(OpsError, match="status"):
        st.set_verification(doc["id"], "s7", 0)


# --- v0.3: reliance queries ----------------------------------------------------

def test_basis_lists_every_leaf(doc):
    b = basis(doc, "s11")
    rest = ["support:s5#0", "support:s6#0", "support:s7#0", "support:s7a#0"]
    # s4 cites Verdegaal and the MPEP; each supports the rule alone, so there are two lines
    assert b["sets"] == [["support:s4#0"] + rest, ["support:s4#1"] + rest] and not b["truncated"]


def test_basis_has_one_set_per_independent_argument(doc):
    doc["inferences"].append({"id": "i9", "conclusion": "s10", "premises": ["s4", "s5"]})
    sets = basis(doc, "s10")["sets"]
    assert sets == [["support:s4#0", "support:s5#0"], ["support:s4#1", "support:s5#0"]]  # the longer lines are supersets
    doc["inferences"][-1]["premises"] = ["s1"]
    assert len(basis(doc, "s10")["sets"]) == 3


def test_basis_shows_assumptions_and_gaps(doc):
    _with_scope(doc)
    assert any("assumed:h1" in s for s in basis(doc, "h3")["sets"])
    inf(doc, "i2")["declaration"] = "needs_support"
    assert any("gap:i2" in s for s in basis(doc, "s11")["sets"])


def test_standing_separates_own_from_inherited(doc):
    st = standing(doc, "s10")
    assert st["own"] is None and st["inherited"] == "unchecked" and st["held_back_by"] == ["s7", "s7a"]
    assert standing(doc, "s4") == {"sentence": "s4", "own": "verified", "inherited": "verified", "held_back_by": []}
    doc["doubts"] = [_doubt(target={"kind": "inference", "id": "i2"})]
    st = standing(doc, "s11")
    assert st["inherited"] == "doubted" and st["held_back_by"] == ["i2"]


def test_standing_follows_the_strongest_line(doc):
    _confirm_all(doc)
    find(doc, "s7")["support"][0]["verification"] = {"status": "failed"}
    assert standing(doc, "s9")["inherited"] == "failed"
    doc["inferences"].append({"id": "i9", "conclusion": "s9", "premises": ["s4", "s5", "s6"]})
    assert standing(doc, "s9")["inherited"] == "confirmed"


def test_errata_fall_versus_weakened(doc):
    e = errata(doc, "smith")
    assert e["fall"] == ["s6", "s7", "s7a", "s9", "s10", "s11"] and not e["weakened"]
    doc["inferences"].append({"id": "i9", "conclusion": "s10", "premises": ["s1"]})
    e = errata(doc, "smith")
    assert "s10" in e["weakened"] and "s11" in e["weakened"] and "s9" in e["fall"]
    with pytest.raises(KeyError):
        errata(doc, "nope")


def test_work_queue_orders_premises_first(doc):
    q = work_queue(doc)
    ids = [item["id"] for item in q]
    assert ids == ["s1", "s2", "s4", "s5", "s6", "s7", "s7a"]
    assert q[-1]["reasons"][0]["code"] == "unverified"
    doc["doubts"] = [_doubt(target={"kind": "inference", "id": "i2"})]
    q = work_queue(doc)
    assert q[-1] == {"kind": "doubt", "id": "d1", "anchor": "s10",
                     "reasons": [{"code": "open-doubt", "message": q[-1]["reasons"][0]["message"]}]}
    assert work_queue(_confirm_all(load_document(EXAMPLE))) == []


# --- v0.3: store, CLI, MCP, migration ------------------------------------------

def test_force_remove_cleans_scopes_doubts_and_side_premises(tmp_path, doc):
    st = Store(tmp_path)
    doc = _with_scope(doc)
    doc["doubts"] = [_doubt(target={"kind": "sentence", "id": "h1"})]
    st.put(doc)
    with pytest.raises(OpsError, match="used by"):
        st.remove_sentence(doc["id"], "s7a")
    st.remove_sentence(doc["id"], "s7a", force=True)
    out = st.remove_sentence(doc["id"], "h1", force=True)
    after = st.get(doc["id"])
    assert out["removed_scopes"] == ["alt"] and "scopes" not in after and "doubts" not in after
    assert "side_premises" not in inf(after, "i1") and "scope" not in find(after, "h2")


def test_judgment_log(tmp_path, doc):
    st = Store(tmp_path)
    st.put(doc)
    j = {"target": {"kind": "support", "id": "s6", "index": 0}, "by": {"kind": "model", "name": "reviewer-a"},
         "shown": "col. 4, ll. 10-25 ...", "answer": "supports", "span": "slides along the rail", "flag": False}
    assert st.record_judgment(doc["id"], j) == {"recorded": 1}
    with pytest.raises(OpsError, match="missing"):
        st.record_judgment(doc["id"], {**j, "target": {"kind": "inference", "id": "zz"}})
    assert "1 recorded judgment(s)" in st.render(doc["id"], "audit")


def test_cli_query(capsys):
    assert cli_main(["query", "work-queue", str(EXAMPLE)]) == 0
    assert "sentence s7a" in capsys.readouterr().out
    assert cli_main(["query", "status", str(EXAMPLE), "s10"]) == 0
    assert "held back by: s7, s7a" in capsys.readouterr().out
    assert cli_main(["query", "basis", str(EXAMPLE), "s9", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["sentence"] == "s9"
    assert cli_main(["query", "errata", str(EXAMPLE), "verdegaal"]) == 0
    # s4 cites Verdegaal and the MPEP; each supports the rule alone, so losing one only weakens it
    out = capsys.readouterr().out
    assert "fall: (none)" in out and "weakened, another line remains: s4, s9, s10, s11" in out
    assert cli_main(["query", "status", str(EXAMPLE)]) == 2
    assert cli_main(["query", "basis", str(EXAMPLE), "nope"]) == 2


@requires_mcp
def test_mcp_v03_tools(tmp_path, monkeypatch):
    monkeypatch.setenv("LEXPILE_HOME", str(tmp_path))
    from lexpile import mcp_server
    mcp_server._store = None
    names = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert {"add_scope", "add_doubt", "update_doubt", "record_judgment", "query_work_queue",
            "query_status", "query_basis", "query_errata"} <= names
    mcp_server.create_document("d", "T")
    mcp_server.add_source("d", {"id": "m", "kind": "mpep", "citation": "MPEP"})
    mcp_server.add_sentence("d", {"id": "r", "type": "rule", "text": "R",
                                  "support": [{"source": "m", "locator": {"scheme": "section", "section": "1"}}]})
    assert mcp_server.add_doubt("d", "d1", {"kind": "sentence", "id": "r"}, "Is this still good law?")["status"] == "open"
    assert "error" in mcp_server.update_doubt("d", "d1", "accepted", note="fine")
    out = mcp_server.update_doubt("d", "d1", "refuted", note="Checked the current revision.")
    assert out["doubt"]["resolved_by"] == {"kind": "model", "name": "model"}
    assert mcp_server.check_document("d", "file")["ok"] is False
    assert mcp_server.set_verification("d", "r", 0, checks={"exists": "pass"})["verification"]["status"] == "verified"
    assert mcp_server.query_status("d", "r")["own"] == "verified"
    assert "error" in mcp_server.query_basis("d", "zz")


def test_migrate_v02():
    from lexpile import migrate
    old = {"lexpile": "0.2", "id": "x", "title": "T", "pack": "us-patent-prosecution@0.2", "sources": [],
           "sentences": [{"id": "a", "type": "connective", "text": "A"}, {"id": "b", "type": "note", "text": "B"}],
           "inferences": [{"id": "i", "conclusion": "b", "premises": ["a"], "scheme": "made-up"}]}
    new = migrate(old)
    assert new["lexpile"] == "0.3" and new["pack"] == "us-patent-prosecution@0.3"
    assert old["lexpile"] == "0.2"  # the input is not modified
    assert "unknown-scheme" in {i.code for i in validate(new).issues}  # free-text schemes now surface
    with pytest.raises(ValueError):
        migrate({"lexpile": "9"})


def test_pack_rejects_scheme_with_unknown_type(tmp_path, monkeypatch):
    _write_pack(tmp_path, {"id": "bad", "version": "1", "extends": "core", "types": {},
                           "schemes": {"s": {"description": "x", "premises": [{"types": ["ghost"]}]}}})
    monkeypatch.setenv("LEXPILE_PACK_PATH", str(tmp_path))
    with pytest.raises(PackError, match="scheme 's'"):
        load_pack("bad")


def test_every_type_has_a_protocol():
    pack = load_pack("us-patent-prosecution")
    assert all(t.get("protocol", {}).get("test") for t in pack.types.values())


# --- resolvers ------------------------------------------------------------------

from lexpile.resolve import (CaseLawResolver, CourtListenerClient, TextResolver, find_quote, names_match,
                             normalize, page_spans, run_resolvers)

OPINION = """*630 The district court entered judgment on the verdict. *631 Anticipation is a question
of fact. A claim is anticipated only if each and every element as set forth in the claim is
found, either expressly or inherently described, in a single prior art reference. *632 The
“identical invention” must be shown — in as complete detail as is contained in the claim."""


def test_normalize_and_find_quote():
    assert normalize("a\u00a0\u201chinge\u201d \u2014  b\n c") == 'a "hinge" - b c'
    assert find_quote("each and every element", OPINION)
    assert find_quote("each and  every\nelement", OPINION)  # whitespace is not text
    assert find_quote('"identical invention" must be shown - in as complete detail', OPINION)
    assert find_quote("A claim is anticipated only if ... a single prior art reference.", OPINION)
    assert find_quote("[a] claim is anticipated only if each", OPINION)  # bracketed alteration
    assert find_quote("each and every limitation", OPINION) is None
    assert find_quote("a single prior art reference ... A claim is anticipated", OPINION) is None  # order matters
    assert find_quote("...", OPINION) is None


def test_page_spans():
    spans = page_spans(normalize(OPINION))
    assert list(spans) == ["630", "631", "632"]
    assert page_spans("no markers here [1] and footnote 2") == {}


def _link(doc, sid, n=0):
    return find(doc, sid)["support"][n]


def test_text_resolver_verifies_quote_and_page(doc):
    new, results = run_resolvers(doc, [TextResolver(texts={"verdegaal": OPINION})], recheck=True, now="2026-12-07T00:00:00Z")
    v = _link(new, "s4")["verification"]
    assert v["checks"] == {"exists": "pass", "identity": "na", "locator": "pass", "quote": "pass"}
    assert v["status"] == "confirmed"  # a passing mechanical check leaves a human judgment alone
    assert _link(new, "s4")["quote_context"]["prefix"].endswith("question of fact. ")
    assert _link(doc, "s4")["verification"].get("checks") is None  # the input is not modified
    assert {r["sentence"] for r in results if "skipped" in r} >= {"s1", "s6"}  # no text supplied for those


def test_text_resolver_catches_wrong_page_and_misquote(doc):
    _link(doc, "s4")["locator"]["page"] = "630"
    new, _ = run_resolvers(doc, [TextResolver(texts={"verdegaal": OPINION})], recheck=True)
    v = _link(new, "s4")["verification"]
    assert v["status"] == "failed" and v["checks"]["locator"] == "fail" and "page 631, not page 630" in v["note"]
    assert "support-failed" in codes(validate(new), "s4")

    _link(doc, "s4")["locator"]["page"] = "631"
    _link(doc, "s4")["quote"] = "A claim is anticipated if most elements are found in the prior art."
    new, _ = run_resolvers(doc, [TextResolver(texts={"verdegaal": OPINION})], recheck=True)
    assert _link(new, "s4")["verification"]["checks"]["quote"] == "fail"


def test_text_resolver_is_honest_about_what_it_cannot_check(doc):
    texts = {"smith": "The latch 22 slides along rail 24. The lid 12 lifts off the base 10.",
             "verdegaal": "A claim is anticipated only if each and every element as set forth in the claim is found, "
                          "either expressly or inherently described, in a single prior art reference."}
    new, _ = run_resolvers(doc, [TextResolver(texts=texts)], recheck=True)
    assert _link(new, "s7")["verification"]["status"] == "unresolved"  # col-line pinpoint, plain text
    assert "cannot be checked from plain text" in _link(new, "s7")["verification"]["note"]
    assert _link(new, "s7a")["verification"]["status"] == "verified"  # whole-source: only existence applies
    assert _link(new, "s6")["verification"]["status"] == "hunch"  # judged link keeps its status...
    assert _link(new, "s6")["verification"]["checks"]["locator"] == "unresolved"  # ...but the check is recorded
    r = validate(new)
    assert r.ok and "check-unresolved" in codes(r, "s6")  # the validator flags it without blocking the draft
    assert _link(new, "s4")["verification"]["checks"]["locator"] == "unresolved"  # no page markers in this copy


def test_judged_links_are_skipped_without_recheck(doc):
    new, results = run_resolvers(doc, [TextResolver(texts={"verdegaal": OPINION})])
    assert "checks" not in _link(new, "s4")["verification"]
    assert {"sentence": "s4", "index": 0, "source": "verdegaal", "before": "confirmed",
            "skipped": "already confirmed"} in results


def test_text_resolver_reads_only_its_folder(tmp_path):
    (tmp_path / "src1.txt").write_text("Paragraph [0034] The widget rotates. [0035] It also slides.", "utf-8")
    r = TextResolver(tmp_path)
    assert r.text_for("src1") and r.text_for("../etc/passwd") is None and r.text_for("missing") is None
    ok = r.check({"id": "src1", "kind": "application"},
                 {"source": "src1", "locator": {"scheme": "paragraph", "para": "0034"}, "quote": "The widget rotates."}, {})
    assert ok.checks == {"exists": "pass", "identity": "na", "locator": "pass", "quote": "pass"} and ok.status == "verified"
    bad = r.check({"id": "src1", "kind": "application"}, {"source": "src1", "locator": {"scheme": "paragraph", "para": "99"}}, {})
    assert bad.checks["locator"] == "fail"


def test_names_match():
    name = "Verdegaal Brothers, Inc. v. Union Oil Co. of California"
    assert names_match("Verdegaal Bros.", name) and names_match("Union Oil Co. of Cal.", name)
    assert names_match("Smith", name) is False and names_match(None, name) is None


def _client(status, clusters=(), message=""):
    def post(url, fields, headers):
        post.calls.append((url, fields, headers))
        return [{"citation": "x", "status": status, "error_message": message, "clusters": list(clusters)}]
    post.calls = []
    return CourtListenerClient(token="t0ken", post=post), post


VERDEGAAL = {"id": "verdegaal", "kind": "case",
             "citation": "Verdegaal Bros. v. Union Oil Co. of Cal., 814 F.2d 628, {pin} (Fed. Cir. 1987)"}
PIN = {"source": "verdegaal", "locator": {"scheme": "page", "page": "631"}, "quote": "each and every element"}


@requires_eyecite
def test_caselaw_resolver_found_and_named_correctly():
    client, post = _client(200, [{"case_name": "Verdegaal Brothers, Inc. v. Union Oil Co. of California"}])
    r = CaseLawResolver(client).check(VERDEGAAL, PIN, {})
    assert post.calls[0][1] == {"volume": "814", "reporter": "F.2d", "page": "628"}
    assert post.calls[0][2] == {"Authorization": "Token t0ken"}
    assert r.checks == {"exists": "pass", "identity": "pass", "locator": "unresolved", "quote": "unresolved"}
    assert r.status == "unresolved" and "no opinion text supplied" in r.note  # found is not the same as verified

    full = CaseLawResolver(client, texts=TextResolver(texts={"verdegaal": OPINION})).check(VERDEGAAL, PIN, {})
    assert full.status == "verified" and full.checks["locator"] == "pass" and full.checks["quote"] == "pass"


@requires_eyecite
def test_caselaw_resolver_wrong_case_name_fails_identity():
    client, _ = _client(200, [{"case_name": "Jones v. Hardy"}])
    r = CaseLawResolver(client).check(VERDEGAAL, {"source": "verdegaal"}, {})
    assert r.checks["exists"] == "pass" and r.checks["identity"] == "fail" and r.status == "failed"
    assert "'Jones v. Hardy'" in r.note


@requires_eyecite
def test_caselaw_resolver_not_found_is_unresolved_not_failed():
    client, _ = _client(404)
    r = CaseLawResolver(client).check(VERDEGAAL, {"source": "verdegaal"}, {})
    assert r.checks["exists"] == "unresolved" and r.status == "unresolved" and "not evidence" in r.note
    client, _ = _client(400, message="Unknown reporter")
    assert CaseLawResolver(client).check(VERDEGAAL, {"source": "verdegaal"}, {}).status == "failed"


@requires_eyecite
def test_caselaw_resolver_offline_unparseable_and_bad_pin():
    assert CaseLawResolver().check({"id": "m", "kind": "mpep", "citation": "MPEP"}, {"source": "m"}, {}) is None
    r = CaseLawResolver().check({"id": "c", "kind": "case", "citation": "Some Case, unreported"}, {"source": "c"}, {})
    assert r.status == "unresolved" and "could not be parsed" in r.note
    r = CaseLawResolver().check(VERDEGAAL, {"source": "verdegaal", "locator": {"scheme": "page", "page": "12"}}, {})
    assert r.checks["locator"] == "fail" and "before the case's first page" in r.note

    def down(url, fields, headers):
        raise OSError("network unreachable")
    r = CaseLawResolver(CourtListenerClient(post=down)).check(VERDEGAAL, {"source": "verdegaal"}, {})
    assert r.status == "unresolved" and "could not be reached" in r.note


def test_cli_resolve(tmp_path, capsys):
    (tmp_path / "verdegaal.txt").write_text(OPINION, "utf-8")
    out = tmp_path / "out.json"
    assert cli_main(["resolve", str(EXAMPLE)]) == 2
    assert cli_main(["resolve", str(EXAMPLE), "--texts", str(tmp_path), "--recheck", "-o", str(out)]) == 0
    printed = capsys.readouterr().out
    assert "confirmed  s4#0 (verdegaal): exists pass, locator pass, quote pass" in printed
    assert "skipped    s1#0 (oa): no resolver handles this source" in printed
    assert _link(load_document(out), "s4")["verification"]["by"] == "text-resolver"


@requires_mcp
def test_store_and_mcp_resolve(tmp_path, monkeypatch, doc):
    texts = tmp_path / "texts"
    texts.mkdir()
    (texts / "verdegaal.txt").write_text(OPINION, "utf-8")
    monkeypatch.setenv("LEXPILE_HOME", str(tmp_path / "docs"))
    from lexpile import mcp_server
    mcp_server._store = None
    mcp_server.store().put(doc)
    assert "error" in mcp_server.resolve_document(doc["id"])
    monkeypatch.setenv("LEXPILE_TEXTS", str(texts))
    results = mcp_server.resolve_document(doc["id"], recheck=True)
    assert any(r.get("after") == "confirmed" and r["sentence"] == "s4" for r in results)
    assert _link(mcp_server.get_document(doc["id"]), "s4")["verification"]["checks"]["quote"] == "pass"


# --- patent pack: situations and schemes -------------------------------------------

def test_patent_pack_situations_are_consistent():
    pack = load_pack("us-patent-prosecution")
    assert {"102", "103", "101", "112a-written-description", "112b", "double-patenting", "restriction"} <= set(pack.grounds)
    used = {s for g in pack.grounds.values() for s in g["schemes"]}
    assert used == set(pack.schemes) - {"default"}  # every scheme answers some situation
    for name, s in pack.schemes.items():
        if name != "default":
            assert s["authority"] and s["critical_questions"], name


def test_pack_rejects_ground_with_unknown_scheme(tmp_path, monkeypatch):
    _write_pack(tmp_path, {"id": "bad", "version": "1", "extends": "core", "types": {},
                           "grounds": {"g": {"title": "G", "examiner_must_show": ["x"], "schemes": ["ghost"]}}})
    monkeypatch.setenv("LEXPILE_PACK_PATH", str(tmp_path))
    with pytest.raises(PackError, match="unknown scheme 'ghost'"):
        load_pack("bad")


def _obviousness(doc):
    doc["sentences"] += [
        {"id": "o1", "type": "examiner_position", "section": "rej-102", "text": "The Office Action combines Smith with Jones",
         "support": [{"source": "oa", "locator": {"scheme": "page", "page": "4"}}]},
        {"id": "o2", "type": "fact", "section": "rej-102", "text": "Smith states that hinged lids leak and should be avoided",
         "support": [{"source": "smith", "locator": {"scheme": "col-line", "col": 2, "lines": "1–9"}}]},
        {"id": "o3", "type": "argument", "section": "rej-102", "text": "Smith teaches away from adding a hinge"},
    ]
    doc["inferences"].append({"id": "io", "conclusion": "o3", "premises": ["s4", "o2"], "scheme": "teaching-away"})
    return doc


def test_teaching_away_scheme(doc):
    r = validate(_obviousness(doc))
    assert not r.for_inference("io") and not codes(r, "o3") - {"unused-premise"}
    inf(doc, "io")["premises"] = ["s4", "o1"]  # no fact quoting the discouraging passage
    assert "scheme-missing-premise" in {i.code for i in validate(doc).for_inference("io")}


def test_amendment_and_terminal_disclaimer_schemes(doc):
    doc["sources"].append({"id": "spec", "kind": "application", "citation": "Specification"})
    doc["sentences"] += [
        {"id": "a1", "type": "amendment", "section": "rej-102", "text": "Claim 1 is amended to recite that the hinge defines a pivot axis",
         "support": [{"source": "spec", "locator": {"scheme": "paragraph", "para": "0021"}}]},
        {"id": "a2", "type": "argument", "section": "rej-102", "text": "As amended, claim 1 recites a pivot axis that Smith lacks"},
        {"id": "t1", "type": "procedural", "section": "closing", "text": "A terminal disclaimer over U.S. Patent No. X is filed herewith"},
        {"id": "t2", "type": "conclusion", "section": "closing", "text": "The double patenting rejection is thereby obviated"},
    ]
    doc["inferences"] += [
        {"id": "ia1", "conclusion": "a2", "premises": ["s4", "a1"], "side_premises": ["s7a"], "scheme": "distinguished-by-amendment"},
        {"id": "it", "conclusion": "t2", "premises": ["t1"], "scheme": "terminal-disclaimer-filed"},
    ]
    r = validate(doc)
    assert not r.errors, [i.to_dict() for i in r.errors]
    inf(doc, "ia1").pop("side_premises")
    assert "scheme-missing-side-premise" in {i.code for i in validate(doc).for_inference("ia1")}
    doc["inferences"].append({"id": "ix", "conclusion": "t1", "premises": ["s4"]})  # a procedural act is not argued for
    assert "forbidden-field" in {i.code for i in validate(doc).for_inference("ix")}


def test_cure_by_amendment_concludes_as_a_conclusion(doc):
    """A cure by amendment is a result reached by an act (pack 0.3.4): a conclusion resting on the examiner's
    position and the amendment, with no rule. As an argument it still lacks a rule premise."""
    doc["sources"].append({"id": "spec", "kind": "application", "citation": "Specification"})
    doc["sentences"] += [
        {"id": "ox", "type": "examiner_position", "section": "rej-102", "text": "The Office Action objects to claim 1 for a typographical error",
         "support": [{"source": "oa", "locator": {"scheme": "page", "page": "2"}}]},
        {"id": "oa1", "type": "amendment", "section": "rej-102", "text": "Claim 1 is amended to correct the typographical error",
         "support": [{"source": "spec", "locator": {"scheme": "paragraph", "para": "0021"}}]},
        {"id": "oc", "type": "conclusion", "section": "rej-102", "text": "The objection to claim 1 is answered by the amendment of claim 1"},
    ]
    doc["inferences"].append({"id": "io", "conclusion": "oc", "premises": ["ox", "oa1"], "scheme": "objection-cured-by-amendment"})
    r = validate(doc)
    assert not codes(r, "oc") - {"unused-premise"} and not r.for_inference("io")
    find(doc, "oc")["type"] = "argument"
    assert "missing-premise" in codes(validate(doc), "oc")


def test_objection_traversed_needs_its_rule(doc):
    pack = load_pack("us-patent-prosecution")
    assert pack.schemes["objection-traversed"]["premises"][0]["types"] == ["rule"]
    doc["sources"].append({"id": "spec", "kind": "application", "citation": "Specification"})
    doc["sentences"] += [
        {"id": "ox", "type": "examiner_position", "section": "rej-102", "text": "The Office Action objects to the drawings for not showing the hinge",
         "support": [{"source": "oa", "locator": {"scheme": "page", "page": "2"}}]},
        {"id": "sf", "type": "fact", "section": "rej-102", "text": "FIG. 2 shows the hinge 12",
         "support": [{"source": "spec", "locator": {"scheme": "paragraph", "para": "0021"}}]},
        {"id": "ot", "type": "argument", "section": "rej-102", "text": "The drawings show the hinge, so the objection is not well taken"},
    ]
    doc["inferences"].append({"id": "it2", "conclusion": "ot", "premises": ["ox", "sf"], "scheme": "objection-traversed"})
    assert "scheme-missing-premise" in {i.code for i in validate(doc).for_inference("it2")}
    inf(doc, "it2")["premises"].insert(0, "s4")  # a rule premise (the example's rule stands in for 37 CFR 1.83(a))
    assert not validate(doc).for_inference("it2") and "missing-premise" not in codes(validate(doc), "ot")


def test_objection_traversed_rule_slot_takes_authority_only(doc):
    """Pack 0.3.5: the rule premise of a traversal is a sentence of statute, regulation or MPEP. A rule citing a case,
    or the examiner's own words dressed as a rule, does not fill the slot."""
    pack = load_pack("us-patent-prosecution")
    assert pack.schemes["objection-traversed"]["premises"][0]["kinds"] == ["statute", "regulation", "mpep"]
    doc["sources"].append({"id": "spec", "kind": "application", "citation": "Specification"})
    doc["sentences"] += [
        {"id": "ox", "type": "examiner_position", "section": "rej-102", "text": "The Office Action objects to the drawings for not showing the hinge",
         "support": [{"source": "oa", "locator": {"scheme": "page", "page": "2"}}]},
        {"id": "sf", "type": "fact", "section": "rej-102", "text": "FIG. 2 shows the hinge 12",
         "support": [{"source": "spec", "locator": {"scheme": "paragraph", "para": "0021"}}]},
        {"id": "rc", "type": "rule", "section": "rej-102", "text": "A case-law rule",
         "support": [{"source": "verdegaal", "locator": {"scheme": "page", "page": "631"}}]},
        {"id": "rx", "type": "rule", "section": "rej-102", "text": "The examiner's words, put as a rule",
         "support": [{"source": "oa", "locator": {"scheme": "page", "page": "2"}}]},
        {"id": "rm", "type": "rule", "section": "rej-102", "text": "A form requirement in the MPEP",
         "support": [{"source": "mpep", "locator": {"scheme": "section", "section": "608.02"}}]},
        {"id": "ot", "type": "argument", "section": "rej-102", "text": "The drawings show the hinge, so the objection is not well taken"},
    ]
    doc["inferences"].append({"id": "it3", "conclusion": "ot", "premises": ["rc", "ox", "sf"], "scheme": "objection-traversed"})
    assert "scheme-missing-premise" in {i.code for i in validate(doc).for_inference("it3")}
    inf(doc, "it3")["premises"] = ["rx", "ox", "sf"]
    r = validate(doc)
    assert "scheme-missing-premise" in {i.code for i in r.for_inference("it3")} and "missing-support" in codes(r, "rx")
    inf(doc, "it3")["premises"] = ["rm", "ox", "sf"]
    assert not validate(doc).for_inference("it3")


def test_record_correction_concludes_as_a_conclusion_without_a_rule(doc):
    """Pack 0.3.5: objection-defect-not-in-record. The examiner's position (the words said to be in the paper, and the
    place) and the paper of record at that place: a conclusion, no rule. Neither premise alone concludes anything."""
    pack = load_pack("us-patent-prosecution")
    s = pack.schemes["objection-defect-not-in-record"]
    assert [x["types"] for x in s["premises"]] == [["examiner_position"], ["fact", "claim_language"]]
    assert not any("rule" in x["types"] for x in s["premises"] + s.get("side_premises", []))
    assert "objection-defect-not-in-record" in pack.grounds["objection"]["schemes"]
    doc["sentences"] += [
        {"id": "ox", "type": "examiner_position", "section": "rej-102",
         "text": "The Office Action states that lines 2 and 3 of claim 1 read “wherein , and when”",
         "support": [{"source": "oa", "locator": {"scheme": "page", "page": "2"}}]},
        {"id": "cl", "type": "claim_language", "section": "rej-102", "text": "Claim 1 reads “a lid and a base”",
         "support": [{"source": "claims", "locator": {"scheme": "pinpoint", "text": "claim 1"}, "quote": "a lid and a base"}]},
        {"id": "oc", "type": "conclusion", "section": "rej-102", "text": "The objection does not apply to claim 1 of record"},
    ]
    doc["inferences"].append({"id": "ir", "conclusion": "oc", "premises": ["ox", "cl"], "scheme": "objection-defect-not-in-record"})
    r = validate(doc)
    assert not codes(r, "oc") - {"unused-premise"} and not r.for_inference("ir"), [i.to_dict() for i in r.issues]
    inf(doc, "ir")["premises"] = ["cl"]  # the paper of record alone
    assert "missing-alternative" in codes(validate(doc), "oc")
    inf(doc, "ir")["premises"] = ["ox"]  # the examiner's position alone
    assert "missing-alternative" in codes(validate(doc), "oc")
    inf(doc, "ir")["premises"] = ["ox", "cl"]
    find(doc, "oc")["type"] = "argument"  # as an argument it would need a rule
    assert "missing-premise" in codes(validate(doc), "oc")


def test_conclusion_widening_admits_only_examiner_position_with_record():
    """Pack 0.3.5: the loader check (every scheme meets some derived type) still refuses a scheme of a lone fact,
    a lone claim language or a lone examiner position; it admits one of an examiner position WITH a fact."""
    from lexpile.packs import _slots_meet
    pack = load_pack("us-patent-prosecution")
    derived = [t for t in pack.types.values() if t.get("kind") == "derived"]

    def concludable(*types, as_=None):
        slots = [{"types": [t], "min": 1} for t in types]
        reqs = [pack.types[as_]] if as_ else derived
        return any(_slots_meet(slots, t.get("requires", [])) for t in reqs)

    assert not concludable("fact") and not concludable("examiner_position") and not concludable("absence")
    assert not concludable("rule") and not concludable("claim_language", as_="conclusion")
    assert not concludable("fact", "claim_language", as_="conclusion")  # record without the examiner's position
    assert concludable("examiner_position", "fact", as_="conclusion")
    assert concludable("examiner_position", "claim_language", as_="conclusion")
    assert concludable("examiner_position", "amendment", as_="conclusion") and concludable("procedural", as_="conclusion")


def test_held_in_abeyance_is_for_form_objections_only():
    """37 CFR 1.111(b): only objections or requirements as to form not necessary to further consideration of
    the claims; MPEP 804 I.B.1: a double patenting rejection is not held in abeyance (pack 0.3.4)."""
    pack = load_pack("us-patent-prosecution")
    s = pack.schemes["held-in-abeyance"]
    assert [x["types"] for x in s["premises"]] == [["rule"], ["examiner_position"]]
    assert "held-in-abeyance" in pack.grounds["objection"]["schemes"]
    assert not [g for g, d in pack.grounds.items() if g != "objection" and "held-in-abeyance" in d["schemes"]]
    assert not [m for m in pack.grounds["double-patenting"]["moves"] if "abeyance" in m]

def test_pack_rejects_scheme_no_derived_type_can_conclude(tmp_path, monkeypatch):
    _write_pack(tmp_path, {"id": "bad", "version": "1", "extends": "core", "types": {
        "r": {"description": "a rule", "kind": "posited"}, "f": {"description": "a fact", "kind": "posited"},
        "a": {"description": "an argument", "kind": "derived", "requires": [
            {"premises": {"types": ["r"], "min": 1}}, {"premises": {"types": ["f"], "min": 1}}]}},
        "schemes": {"ok": {"description": "x", "premises": [{"types": ["r"]}, {"types": ["f"]}]},
                    "s": {"description": "x", "premises": [{"types": ["f"]}], "side_premises": [{"types": ["r"]}]}}})
    monkeypatch.setenv("LEXPILE_PACK_PATH", str(tmp_path))
    with pytest.raises(PackError, match="scheme 's': its premises meet the premise requirements of no derived type") as e:
        load_pack("bad")
    assert "'ok'" not in str(e.value)


def test_claim_construction_type(doc):
    doc["sentences"].append({"id": "cc", "type": "claim_construction", "section": "rej-102",
                             "text": "A hinge pivotally coupling two parts requires rotation about an axis"})
    assert "missing-premise" in codes(validate(doc), "cc")
    doc["inferences"].append({"id": "icc", "conclusion": "cc", "premises": ["s5", "s6"], "scheme": "claim-construction"})
    # s6 cites Smith; the scheme wants a fact from the specification
    assert "citing a source of kind ['application']" in validate(doc).for_inference("icc")[0].message
    doc["sources"].append({"id": "spec", "kind": "application", "citation": "Specification"})
    doc["sentences"].append({"id": "sp", "type": "fact", "section": "rej-102", "text": "The specification describes the hinge as rotating about pin 14",
                             "support": [{"source": "spec", "locator": {"scheme": "paragraph", "para": "0021"}}]})
    inf(doc, "icc")["premises"] = ["s5", "sp"]
    assert not codes(validate(doc), "cc") - {"unused-premise"} and not validate(doc).for_inference("icc")


def test_cli_types_lists_situations(capsys):
    assert cli_main(["types"]) == 0
    out = capsys.readouterr().out
    assert "103: Obviousness" in out and "teaching-away" in out


# --- slot source kinds, attributes, the added situations ------------------------------

def test_objective_indicia_needs_a_declaration(doc):
    """An attorney's statement is not evidence: the fact must cite a declaration of record."""
    doc["sentences"] += [
        {"id": "e1", "type": "fact", "section": "rej-102", "text": "Sales of the claimed container tripled in the first year",
         "support": [{"source": "smith", "locator": {"scheme": "col-line", "col": 1, "lines": "1"}}]},
        {"id": "e2", "type": "argument", "section": "rej-102", "text": "The commercial success of the claimed container shows it was not obvious"},
    ]
    doc["inferences"].append({"id": "ie", "conclusion": "e2", "premises": ["s4", "e1"], "side_premises": ["s6"], "scheme": "objective-indicia"})
    assert "scheme-missing-premise" in {i.code for i in validate(doc).for_inference("ie")}
    doc["sources"].append({"id": "decl", "kind": "declaration", "citation": "Declaration of J. Doe under 37 C.F.R. § 1.132"})
    find(doc, "e1")["support"] = [{"source": "decl", "locator": {"scheme": "paragraph", "para": "7"}}]
    assert not validate(doc).for_inference("ie")


def test_mapping_state_must_be_answered(doc):
    s2 = find(doc, "s2")
    s2["attrs"] = {"mapping": "mischaracterized"}
    assert validate(doc).ok and "unanswered" not in codes(validate(doc), "s2")  # s9 challenges s2 in the example
    find(doc, "s9").pop("challenges")
    draft = validate(doc)
    assert draft.ok and "unanswered" in codes(draft, "s2")
    assert "unanswered" in {i.code for i in validate(doc, level="file").errors}
    s2["attrs"] = {"mapping": "mapped"}
    assert "unanswered" not in codes(validate(doc), "s2")
    s2["attrs"] = {"mapping": "wrong"}
    assert "invalid-attribute" in codes(validate(doc), "s2")
    s2["attrs"] = {"mood": "cross"}
    assert "unknown-attribute" in codes(validate(doc), "s2")


def test_pack_rejects_bad_slot_kind_and_attribute(tmp_path, monkeypatch):
    _write_pack(tmp_path, {"id": "bad", "version": "1", "extends": "core", "types": {
        "t": {"description": "x", "attributes": {"a": {"values": ["p"], "needs_answer": ["q"]}}}},
        "schemes": {"s": {"description": "x", "premises": [{"types": ["t"], "kinds": ["ghost"]}]}}})
    monkeypatch.setenv("LEXPILE_PACK_PATH", str(tmp_path))
    with pytest.raises(PackError) as e:
        load_pack("bad")
    assert "unknown source kind 'ghost'" in str(e.value) and "needs_answer" in str(e.value)


def test_dependency_and_official_notice_schemes(doc):
    doc["sentences"] += [
        {"id": "d1", "type": "claim_language", "section": "rej-102", "text": "Claim 2 depends from claim 1",
         "support": [{"source": "claims", "locator": {"scheme": "pinpoint", "text": "claim 2"}, "quote": "The container of claim 1"}]},
        {"id": "d2", "type": "conclusion", "section": "rej-102", "text": "Claim 2 is patentable for at least the same reasons"},
        {"id": "n1", "type": "examiner_position", "section": "rej-102", "attrs": {"mapping": "assumed"},
         "text": "The Office Action takes official notice that hinged lids are well known",
         "support": [{"source": "oa", "locator": {"scheme": "page", "page": "5"}}]},
        {"id": "n2", "type": "argument", "section": "rej-102", "text": "The noticed fact is not capable of instant and unquestionable demonstration"},
    ]
    doc["inferences"] += [
        {"id": "id", "conclusion": "d2", "premises": ["s10", "d1"], "scheme": "allowable-by-dependency"},
        {"id": "in", "conclusion": "n2", "premises": ["s4", "n1", "s6"], "scheme": "official-notice-traversed"},
    ]
    r = validate(doc)
    assert not r.errors, [i.to_dict() for i in r.errors]
    assert "unanswered" not in codes(r, "n1")  # the traverse answers it


# --- coverage ledger -------------------------------------------------------------------

def test_coverage_ledger_is_consistent():
    import importlib.util
    root = Path(__file__).parent.parent
    spec = importlib.util.spec_from_file_location("coverage_report", root / "tools" / "coverage_report.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ledger = json.loads((root / "coverage" / "us-patent-prosecution.json").read_text("utf-8"))
    assert mod.problems(ledger, load_pack(ledger["pack"])) == []
    stats = mod.stats(ledger, load_pack(ledger["pack"]))
    assert stats["moves"] == sum(len(e["moves"]) for e in ledger["examples"]) and stats["none"] >= 1


# --- philosophy pack: a second domain ------------------------------------------------------

PHIL = Path(__file__).parent.parent / "examples" / "core" / "chinese-room-llm.json"


def test_philosophy_example_is_open_but_well_formed():
    d = load_document(PHIL)
    r = validate(d)
    assert r.ok and {i.code for i in r.issues} == {"open-doubt"} and len(r.issues) == 2
    assert {i.code for i in validate(d, level="file").errors} >= {"open-doubt", "unverified"}
    text = render_filing(d)
    assert "## An objection and a reply" in text and "See Cole, Chinese Room § 4.1." in text
    assert standing(d, "t1")["inherited"] == "doubted" and "p2" in standing(d, "t1")["held_back_by"]
    # the argument's own starting points are listed, like axioms
    assert basis(d, "t1")["sets"] == [["posited:n1", "posited:p1", "posited:p2", "support:e1#0"],
                                      ["posited:n1", "posited:p1", "posited:p2", "support:e1#1"]]


def test_thought_experiment_needs_a_verdict_and_a_bridge():
    d = load_document(PHIL)
    inf(d, "i1")["premises"] = ["e1"]
    inf(d, "i1").pop("side_premises")
    got = {i.code for i in validate(d).for_inference("i1")}
    assert got == {"scheme-missing-premise", "scheme-missing-side-premise"}


def test_exposition_needs_a_source_but_a_premise_does_not():
    d = load_document(PHIL)
    find(d, "e2").pop("support")
    assert "missing-support" in codes(validate(d), "e2") and not codes(validate(d), "p1")


# --- issues, paragraphs, the record, grouped links, kinds ---------------------------------

def test_issue_must_be_resolved(doc):
    assert validate(doc).ok and not validate(doc).issues  # the example resolves its one issue
    find(doc, "s10").pop("resolves")
    draft = validate(doc)
    assert draft.ok and "unresolved-issue" in {i.code for i in draft.issues}
    assert "unresolved-issue" in {i.code for i in validate(doc, level="file").errors}
    find(doc, "s6")["resolves"] = ["rej-102-smith"]  # a fact cannot dispose of a rejection
    assert "cannot-resolve" in codes(validate(doc), "s6")
    find(doc, "s6")["resolves"] = ["nope"]
    doc["issues"][0]["ground"] = "999"
    c = {i.code for i in validate(doc).issues}
    assert {"dangling-reference", "unknown-ground"} <= c


@requires_mcp
def test_issue_ops_and_mcp(tmp_path, monkeypatch, doc):
    monkeypatch.setenv("LEXPILE_HOME", str(tmp_path))
    from lexpile import mcp_server
    mcp_server._store = None
    mcp_server.store().put(doc)
    out = mcp_server.add_issue(doc["id"], "obj-drawings", "Objection to Figure 2", ground="objection", raised_by=["s1"])
    assert [i["code"] for i in out] == ["unresolved-issue"]
    assert "error" in mcp_server.add_issue(doc["id"], "obj-drawings", "again")
    assert "resolved by **nothing**" in mcp_server.render_document(doc["id"], "record")


def test_paragraph_labels_break_paragraphs():
    text = render_filing(load_document(PHIL))
    body = text.split("## The argument")[1].split("## An objection")[0].strip().split("\n\n")
    assert len(body) == 3 and body[1].startswith("A computer running a program")


def test_grouped_links_count_as_one(doc):
    s4 = find(doc, "s4")
    assert len(basis(doc, "s4")["sets"]) == 2
    for link in s4["support"]:
        link["group"] = "g"
    assert basis(doc, "s4")["sets"] == [["support:s4#0", "support:s4#1"]]
    assert "s4" in errata(doc, "verdegaal")["fall"]


def test_link_signal_overrides_type_signal(doc):
    find(doc, "s6")["support"].append({"source": "smith", "signal": "See also", "locator": {"scheme": "col-line", "col": 6, "lines": "1–4"}})
    assert "ll. 10–25. See also Smith, col. 6, ll. 1–4." in render_filing(doc)


def test_verification_record(doc, capsys):
    from lexpile import render_record
    text = render_record(doc)
    assert "State: **open**" in text and "| s4 | Verdegaal, 814 F.2d at 631 |" in text and "rej-102-smith" in text and "resolved by s10" in text
    assert "## Outstanding" in text and "`unconfirmed` s1" in text
    assert "State: **closed**" in render_record(_confirm_all(doc)) and "## Outstanding" not in render_record(doc)
    assert cli_main(["render", str(EXAMPLE), "--mode", "record"]) == 0
    assert "Verification record" in capsys.readouterr().out


def test_kinds_are_declared_and_checked(tmp_path, monkeypatch):
    for name in ("us-patent-prosecution", "philosophy"):
        pack = load_pack(name)
        missing = [t for t, d in pack.types.items() if "kind" not in d]
        assert missing in ([], ["objection"]), (name, missing)  # an objection may be reported or the author's own
    _write_pack(tmp_path, {"id": "bad", "version": "1", "extends": "core", "types": {
        "a": {"description": "x", "kind": "sourced"}, "b": {"description": "x", "kind": "derived"}}})
    monkeypatch.setenv("LEXPILE_PACK_PATH", str(tmp_path))
    with pytest.raises(PackError) as e:
        load_pack("bad")
    assert "no support requirement" in str(e.value) and "no premises requirement" in str(e.value)


def test_acts_and_definitions_are_not_listed_as_posited(doc):
    doc["sentences"] += [
        {"id": "t1", "type": "procedural", "section": "closing", "text": "A terminal disclaimer is filed herewith"},
        {"id": "t2", "type": "conclusion", "section": "closing", "text": "The double patenting rejection is obviated"}]
    doc["inferences"].append({"id": "it", "conclusion": "t2", "premises": ["t1"], "scheme": "terminal-disclaimer-filed"})
    assert basis(doc, "t2")["sets"] == [[]]


def test_reads_alone_advice(doc):
    find(doc, "s9")["text"] = "It therefore does not describe every element of claim 1"
    r = validate(doc)
    issue = next(i for i in r.issues if i.code == "leans-on-context")
    assert issue.severity == "info" and issue.sentence == "s9" and r.ok
    find(doc, "s9")["text"] = "This application claims a hinge"  # a named thing, not a bare pointer
    assert "leans-on-context" not in codes(validate(doc), "s9")
