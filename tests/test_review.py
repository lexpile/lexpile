"""Lane REVIEW (10 December 2026): reviewing a reply written by someone else, and the small defects fixed on the way
(the certificate scoped to its own judgments, terminal punctuation in find_authority, restates questions left
unjudged, the example's missing import). No model is called: judges and readers are stubs."""
from __future__ import annotations

import ast
import importlib
import json
import zipfile
from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import (REVIEW_CERTIFICATE_WORDING, Matter, Verdict, check_citations,
                                                    normalize_reply, review, use_judge, use_record)
from lexpile.patentprosecution.officeaction import judge as J
from lexpile.patentprosecution.officeaction import rules
from lexpile.patentprosecution.officeaction.exegize import exegize

# the package exports the function ``review``, which shadows the module's name as an attribute of the package
RV = importlib.import_module("lexpile.patentprosecution.officeaction.review")
ROOT = Path(__file__).parent.parent
HINGE = ROOT / "examples" / "hinge" / "matter.json"
KOGA_CASE = ROOT / "examples" / "real_18792139"
LIFT = "the lid 14 is lifted off the base 10 for cleaning"


@pytest.fixture(autouse=True)
def clean():
    use_judge(None)
    use_record(None)
    yield
    use_judge(None)
    use_record(None)


@pytest.fixture
def m():
    return Matter.from_json(HINGE)


def stub_judge(words=LIFT):
    seen = []

    def j(q, lk=None):
        seen.append(q)
        if q.kind == "anchor":
            return Verdict(True, "anchor", "stub", value=words)
        return Verdict(True, "ok", "stub")
    j.seen = seen
    return j


# ------------------------------------------------------------------ item 1(a): certificate scoped to its response
def test_a_certificate_lists_only_the_judgments_of_the_response_it_certifies(m):
    use_judge(stub_judge(), strict=False)
    first = exegize("Smith teaches that its lid comes off for cleaning (Smith, 5:3-8).", m, lambda p: [
        {"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8", "quote": None,
         "text": "Smith's lid comes off for cleaning",
         "source": "Smith teaches that its lid comes off for cleaning (Smith, 5:3-8)."}])
    first.check("draft")
    mine_first = first.response.judgment_keys()
    second = exegize("Smith does not disclose any hinge.", m, lambda p: [
        {"kind": "absent", "id": "a1", "ref": "Smith", "what": "any hinge", "terms": ["hinge"],
         "source": "Smith does not disclose any hinge."}])
    second.check("draft")
    assert len({e["key"] for e in J.config.log}) > len(second.response.judgment_keys())
    cert = second.response.certificate()
    keys = {e["key"] for e in cert["judgments"]}
    assert keys and keys <= second.response.judgment_keys()
    assert not keys & (mine_first - second.response.judgment_keys())


# ------------------------------------------------------------------ item 1(b): terminal punctuation
@pytest.mark.parametrize("quote, section", [
    ("A claim is anticipated only if each and every element as set forth in the claim is found, either expressly or "
     "inherently described, in a single prior art reference.", "2131"),
    ("A claim is anticipated only if each and every element as set forth in the claim is found, either expressly or "
     "inherently described, in a single prior art reference", "2131"),
    ("All words in a claim must be considered in judging the patentability of that claim against the prior art.",
     "2143.03"),
    ("All words in a claim must be considered in judging the patentability of that claim against the prior art",
     "2143.03"),
    ("All words in a claim must be considered in judging the patentability of that claim against the prior art.”",
     "2143.03"),
])
def test_find_authority_folds_terminal_punctuation_inside_or_outside_the_marks(quote, section):
    assert rules.find_authority(quote, section).startswith("pinned extract")


def test_find_authority_still_refuses_changed_words():
    assert rules.find_authority("All words in a claim may be considered in judging the patentability of that claim "
                                "against the prior art.", "2143.03") == ""


# ------------------------------------------------------------------ item 1(c): restates left unjudged
def test_an_unanswered_restates_question_is_recorded_and_shown(m):
    use_judge(stub_judge(), strict=False, only={"anchor", "supports", "absent", "absence-hit", "guard"})
    s1 = "Smith does not disclose any hinge. Claim 1 is therefore not anticipated."
    ex = exegize("", m, lambda p: [
        {"kind": "absent", "id": "a1", "ref": "Smith", "what": "any hinge", "terms": ["hinge"],
         "source": "Smith does not disclose any hinge."},
        {"kind": "attack", "rejection": "rej-102", "argument": "MissingElement", "element": "1.c",
         "facts": ["a1"], "source": "Claim 1 is therefore not anticipated."}], sections=[("rej-102", s1)])
    assert ex.restates_unjudged and ex.restates_unjudged[0]["label"].startswith("reading of rej-102")
    assert "asks only" in ex.restates_unjudged[0]["why"]
    assert "restates questions NOT JUDGED 1" in ex.report()
    assert ex.certificate()["draft"]["restates_not_judged"]
    f = ex.check("file")
    assert any(i.code == "not-judged" and "restates" in i.message for i in f.errors)


# ------------------------------------------------------------------ item 1(d): the example's import
def test_the_19082775_example_imports_os():
    tree = ast.parse((ROOT / "examples" / "real_19082775_exegize.py").read_text(encoding="utf-8"))
    names = {a.name for n in tree.body if isinstance(n, ast.Import) for a in n.names}
    assert "os" in names


# ------------------------------------------------------------------ normalization and splitting
def test_normalization_is_recorded_and_maps_back_to_the_original():
    raw = "Under 35 U.S.C. Â§ 102, **Smith** does not."
    n = normalize_reply(raw)
    assert n.text == "Under 35 U.S.C. § 102, Smith does not."
    assert {c["kind"] for c in n.changes} == {"mojibake", "markdown emphasis"}
    i = n.text.index("Smith")
    assert n.as_given(i, i + 5) == "**Smith**" or n.as_given(i, i + 5) == "Smith"
    assert raw[n.spans[n.text.index("§")][0]:].startswith("Â§")


def test_sections_never_drop_text_and_keep_an_unassigned_bucket(m):
    reply = ("REMARKS\n\nClaims 1-3 are pending.\n\nRejection under 35 U.S.C. 102\n\n"
             "Smith does not disclose any hinge. Claim 1 is therefore not anticipated.\n\n"
             "Conclusion\n\nApplicant requests allowance.")
    rv = review(reply, m)
    n = sum(len(s.units) for s in rv.sections)
    assert n == len(rv.sentences)
    labels = [s.label for s in rv.sections]
    assert "unassigned" in labels and "rej-102" in labels
    assert all(s.disposition for s in rv.sentences)


# ------------------------------------------------------------------ the Koga misquotation (18/792,139)
def test_koga_misquotation_is_found_by_code_with_no_model():
    mk = Matter.from_json(KOGA_CASE / "matter.json")
    reply = (KOGA_CASE / "record" / "reply-rem-3.txt").read_text(encoding="utf-8")
    rows = [r for r in check_citations(" ".join(reply.split()), mk) if "Koga" in (r.get("reference") or "")]
    assert any(r["result"] == "failed" and r["where"] == "[0037]" for r in rows)
    rv = review(reply, mk)
    mis = [f for f in rv.findings if f.cls == RV.MISQUOTATION]
    assert len(mis) == 1
    f = mis[0]
    assert "generating system 20" in f.text and "Koga" in f.ref and f.where == "[0037]"
    assert "“generating” where the record reads “generation”" in f.reason
    assert "generation system 20 on top of the body 14" in f.passage
    assert not rv.clean
    assert rv.certificate()["result"].startswith("findings: 1 integrity defect (in 3 sentences) among 3 statements")


def test_tool_notes_and_house_flags_never_become_findings():
    mk = Matter.from_json(KOGA_CASE / "matter.json")
    rv = review((KOGA_CASE / "record" / "reply-rem-3.txt").read_text(encoding="utf-8"), mk)
    assert all(f.category == "integrity" for f in rv.findings)
    assert all(f.category == "house" for f in rv.house)
    assert "HOUSE" not in rv.report() and "HOUSE" in rv.report(house_rules=True)
    for code in ("printed-quotation-altered", "claim-recites-not-in-claim", "position-not-in-record",
                 "unclaimed-feature"):
        assert RV.ISSUE_CLASS[code][0] == "tool"


def test_every_sentence_has_exactly_one_disposition_and_coverage_adds_up(m):
    rv = review("Smith does not disclose any hinge (Smith, 5:3-8). Applicant requests allowance.", m)
    c = rv.counts()
    assert sum(c["by_disposition"].values()) == c["sentences"] == len(rv.sentences)
    assert set(c["by_disposition"]) <= set(RV.DISPOSITIONS)


# ------------------------------------------------------------------ the certificate
def test_the_certificate_wording_is_one_proposed_constant_and_avoids_the_banned_words():
    w = json.dumps(REVIEW_CERTIFICATE_WORDING).lower()
    assert "proposed" in REVIEW_CERTIFICATE_WORDING["status"]
    assert "high integrity" not in w and "certified correct" not in w
    text = " ".join(REVIEW_CERTIFICATE_WORDING["does_not_attest"])
    assert "recall" in text and "persuasion" in text


def test_clean_needs_no_defect_no_unjudged_question_and_full_citation_coverage(m):
    rv = review("Applicant requests allowance.", m)
    assert rv.counts()["citation_bearing"] == 0 and rv.clean
    rv2 = review("Smith teaches a hinge (Smith, 5:3-8).", m)
    assert not rv2.clean  # a citation-bearing sentence nobody checked (no reader)
    cert = rv2.certificate()
    assert cert["clean"] is False and cert["record_confirmed_by"] is None
    assert "unconfirmed" in " ".join(cert["does_not_attest"])
    assert "high integrity" not in json.dumps(cert).lower()


def test_persuasion_kinds_are_never_asked(m):
    asked = []
    use_judge(lambda q, lookup=None: (asked.append(q.kind), Verdict(True, "ok", "stub"))[1], strict=False)
    s1 = "Smith does not disclose any hinge. Claim 1 is therefore not anticipated."

    def reader(p):
        return [{"kind": "absent", "id": "a1", "ref": "Smith", "what": "any hinge", "terms": ["hinge"],
                 "source": "Smith does not disclose any hinge."},
                {"kind": "attack", "rejection": "rej-102", "argument": "MissingElement", "element": "1.c",
                 "facts": ["a1"], "source": "Claim 1 is therefore not anticipated."}]
    review("Rejection under 35 U.S.C. 102\n\n" + s1, m, reader)
    assert asked and all(J.figure_of(k) == J.INTEGRITY for k in asked)


# ------------------------------------------------------------------ the command line
def test_cli_review_no_model_runs_and_lists_what_would_be_asked(tmp_path, capsys):
    from lexpile.cli import main
    rep, js = tmp_path / "r.txt", tmp_path / "r.json"
    rc = main(["oa", "review", str(KOGA_CASE / "matter.json"), str(KOGA_CASE / "record" / "reply-rem-3.txt"),
               "--no-model", "--report", str(rep), "--json", str(js)])
    out = capsys.readouterr().out
    assert rc == 0 and "--no-model: no model was called" in out and "findings: 1 integrity defect (in 3 sentences)" in out
    assert "misquotation" in rep.read_text(encoding="utf-8")
    assert json.loads(js.read_text(encoding="utf-8"))["certificate"]["clean"] is False


def test_cli_review_live_run_requires_max_calls(capsys):
    from lexpile.cli import main
    rc = main(["oa", "review", str(KOGA_CASE / "matter.json"), str(KOGA_CASE / "record" / "reply-rem-3.txt")])
    assert rc == 2 and "--max-calls" in capsys.readouterr().err


def test_cli_reads_docx_with_the_standard_library(tmp_path):
    from lexpile.patentprosecution.officeaction.review_cli import read_reply
    p = tmp_path / "reply.docx"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("word/document.xml", '<w:document><w:body><w:p><w:r><w:t>Claims 1-3 are pending.</w:t></w:r></w:p>'
                                        '<w:p><w:r><w:t xml:space="preserve">Smith &amp; Jones </w:t></w:r>'
                                        '<w:r><w:t>do not.</w:t></w:r></w:p></w:body></w:document>')
    assert read_reply(p) == "Claims 1-3 are pending.\n\nSmith & Jones do not."


# ------------------------------------------------------------------ release 0.3.1: report rough edges
def test_uspto_xml_debris_is_boilerplate_with_a_reason_and_no_text_is_dropped(m):
    reply = ("REM 18792139 6 50 2026-08-10 68,222 REMARKS Claims 1-3 are amended. Koga's figures are reproduced "
             "below. SVG 18792139.08-10-2026.MSNL6RW1X121X58.REM.2.22.632.1927.1977.2580.svg 2.177 4.483 Chemistry "
             "Black and white FIG.3 However, Smith does not teach a hinge. "
             "The file SVG drawing.svg is described in words only.")
    rv = review(reply, m)
    deb = [s for s in rv.sentences if s.kind == "debris"]
    assert [s.text for s in deb] == ["REM 18792139 6 50 2026-08-10 68,222",
                                     "SVG 18792139.08-10-2026.MSNL6RW1X121X58.REM.2.22.632.1927.1977.2580.svg "
                                     "2.177 4.483 Chemistry Black and white"]
    assert all(s.disposition == "boilerplate" for s in deb)
    assert deb[0].reason == RV.DEBRIS_HEADER and deb[1].reason == RV.DEBRIS_IMAGE
    assert not any(s.citation_bearing for s in deb)
    # the text around the debris stays in sentences of its own, and nothing is dropped
    texts = [s.text for s in rv.sentences]
    assert "REMARKS Claims 1-3 are amended." in texts
    assert any(t.startswith("FIG.3 However, Smith does not teach a hinge.") for t in texts)
    assert "".join("".join(t.split()) for t in texts) == "".join(reply.split())
    # the narrow rule: a file name without the size figures is not debris
    assert any("SVG drawing.svg is described" in t for t in texts if t not in [s.text for s in deb])
    # "REM ..." is a header only at the very start of the reply
    rv2 = review("Applicant notes REM 18792139 6 50 2026-08-10 68,222 here.", m)
    assert not any(s.kind == "debris" for s in rv2.sentences)


def test_summary_and_coverage_count_defects_and_sentences_the_same_way():
    mk = Matter.from_json(KOGA_CASE / "matter.json")
    rv = review((KOGA_CASE / "record" / "reply-rem-3.txt").read_text(encoding="utf-8"), mk)
    c = rv.counts()
    assert c["integrity_defects"] == 1 and c["defect_sentences"] == c["by_disposition"]["defect"] == 3
    rep = rv.report()
    assert "findings: 1 integrity defect (in 3 sentences) among 3 statements checked;" in rep
    assert "integrity defects 1 (counted once each, as in the summary), in 3 sentences" in rep
    assert "defect 3" in rep and "counted in sentences" in rep
    assert rv.certificate()["result"] == rv.result_line()


def test_counts_in_the_summary_take_singular_and_plural(m):
    assert RV._n(1, "integrity defect") == "1 integrity defect"
    assert RV._n(0, "integrity defect") == "0 integrity defects"
    assert RV._n(2, "sentence") == "2 sentences"
    rv = review("Applicant requests allowance.", m)
    assert rv.result_line() == "findings: 0 integrity defects among 0 statements checked; 0 sentences not checked"
    rv1 = review("Smith teaches a hinge (Smith, 5:3-8).", m)
    assert "; 1 sentence not checked" in rv1.result_line()


def test_cached_reader_does_not_reuse_a_reading_after_the_reply_changes(tmp_path):
    import json
    from lexpile.patentprosecution.officeaction.review_cli import CachedReader, prompt_key
    old = "THE REJECTION THIS SECTION ANSWERS\n  R1: a rejection\nApplicant traverses."
    new = "THE REJECTION THIS SECTION ANSWERS\n  R1: a rejection\nApplicant withdraws the argument."
    reading = [{"kind": "boilerplate", "source": "Applicant traverses."}]
    path = tmp_path / "reader.json"
    path.write_text(json.dumps({prompt_key(old): reading, "R1": reading}), encoding="utf-8")
    reader = CachedReader(path)
    assert reader(old) == reading and reader.hits == 1
    assert reader(new) == [] and reader.misses == ["R1"]
