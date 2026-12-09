"""Lane RECFIX: the printed claims are the claims as amended; record errors the loader can catch; a reference text's
header is not its text; pinpoints a paragraph-keyed patent cannot resolve; no combination question for one reference.

Synthetic fixtures built on a copy of examples/hinge (and the event-loader fixture); no model, no network.
"""
import importlib
import json
import re
import shutil
from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import Absent, Matter, MissingElement, prose

_prose = importlib.import_module("lexpile.patentprosecution.officeaction.prose")
HINGE = Path(__file__).resolve().parents[1] / "examples" / "hinge"


def _matter(tmp_path, edit=None) -> Matter:
    d = tmp_path / "hinge"
    shutil.copytree(HINGE, d)
    m = json.loads((d / "matter.json").read_text(encoding="utf-8"))
    if edit:
        edit(m)
    (d / "matter.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    return Matter.from_json(d / "matter.json")


def _rej(m, rid):
    return next(r for r in m["rejections"] if r["id"] == rid)


# ---- A: "Claim N recites" is the claim as amended ----------------------------------------------------------------
def test_recites_sentences_follow_the_amended_claims(tmp_path):
    """Claim 3 is cancelled into claim 1; claim 4 (which depended from 3) now depends from claim 1. The paper must not
    print "Claim 4 recites “The container of claim 3”" nor "Claim 3 recites …" nor "every element of claim 3"."""
    def edit(m):
        _rej(m, "rej-102")["claims"] = [1, 2, 3, 4]  # every claim under the one 102 rejection
        _rej(m, "rej-102")["mappings"].append({"element": "3.a", "reference": "smith", "where": "4:10-25",
                                                "feature": "latch 22"})
        _rej(m, "rej-102")["mappings"].append({"element": "4.a", "reference": "smith", "where": "4:10-25",
                                                "feature": "latch 22"})
        m["rejections"] = [_rej(m, "rej-102")]
    m = _matter(tmp_path, edit)
    smith = m.references["smith"]
    r = m.respond(name="t")
    r.amend(1, incorporate=3)
    assert r.claim_text(4).startswith("The container of claim 1,")  # the dependency follows the amendment
    assert r.host_claim(3) == 1 and r.host_claim(4) == 4
    r.attack(m.rejection("rej-102"), MissingElement(m.claims[3].element("a"), Absent(
        smith, "a pivot axis parallel to a rear edge of the base", terms=("axis", "rear edge", "parallel"))))
    rep = r.check()
    assert "claim-recites-not-in-claim" not in [i.code for i in rep.issues], rep
    text = prose(r)
    assert "Claim 4 recites “The container of claim 1”" in text
    assert "of claim 3”" not in text
    assert "Claim 3 recites" not in text and "every element of claim 3" not in text
    assert "Claim 1, as amended, recites “the hinge defines a pivot axis parallel to a rear edge of the base”" in text
    assert "every element of claim 1 as amended" in text


def test_a_recites_sentence_not_in_the_amended_claim_is_an_integrity_error(tmp_path):
    m = _matter(tmp_path)
    r = m.respond(name="t")
    r.amend(1, incorporate=3)
    r.depend(2, 1)
    doc = {"sources": [{"id": "claims", "kind": "claims"}]}

    def issues(sentence):
        para = {"heading": "x", "template": sentence, "sentences": [({"type": "claim_language", "support": []},
                                                                     sentence)]}
        return [i.code for i in _prose.output_issues(r, doc, type("R", (), {"paragraphs": [para]})())]

    assert "claim-recites-not-in-claim" not in issues("Claim 4 recites “The container of claim 1”.")
    # the original wording of a claim whose parent was cancelled into another claim is no longer true
    assert "claim-recites-not-in-claim" in issues("Claim 4 recites “The container of claim 3”.")
    # a cancelled claim recites nothing
    assert "claim-recites-not-in-claim" in issues(
        "Claim 3 recites “the hinge defines a pivot axis parallel to a rear edge of the base”.")
    # words of another claim are not this claim's
    assert "claim-recites-not-in-claim" in issues("Claim 2 recites “a spring biasing the lid toward an open position”.")
    assert "claim-recites-not-in-claim" not in issues("Claim 2 recites “the lid is transparent”.")


# ---- B: a loader's header lines are not the reference's text; the publication's own citation -----------------------
def test_header_lines_are_not_reference_text():
    from lexpile.patentprosecution.officeaction.model import Matter as M, document_text
    text = ("Boivin et al. (US 20230016127, VIBRATION DAMPING MOUNTS FOR BATTERIES) (full text; [NNNN] = ...)\n"
            "Source: Google Patents page https://example.invalid, fetched 2026-12-09. Replaces the as-filed text.\n\n"
            "TITLE: Pack through eject panel\n\nINVENTORS: Claude Boivin; Eric Boivin\n\n"
            "=== ABST (publication US20230016127A1, published 2023-01-19) ===\nA waste collecting device.\n\n"
            "=== SPEC (publication US20230016127A1, published 2023-01-19) ===\n[0001] An ejector panel 34 pushes waste.\n")
    body = document_text(text)
    assert body.startswith("Pack through eject panel\n\n=== ABST")
    assert "BATTERIES" not in body and "Source:" not in body and "INVENTORS" not in body
    # a text that opens with its first section, or has none, is unchanged
    assert document_text("=== ABST (as filed) ===\nx") == "=== ABST (as filed) ===\nx"
    assert document_text("plain text") == "plain text"
    m = M.from_dict({"application": "x", "claims": [{"number": 1, "text": "A device.", "elements": {}}],
                     "references": [{"id": "boivin", "citation": "Boivin", "short": "Boivin", "text": text,
                                     "passages": {"[0001]": "An ejector panel 34 pushes waste."}}],
                     "rejections": []})
    ab = Absent(m.references["boivin"], "any battery", terms=("batter",))
    assert ab.term_hits == [] and ab.status == "verified"  # the header's "BATTERIES" is not a hit
    assert m.record.find("VIBRATION DAMPING") == []


def test_publication_citation_replaces_a_wrong_title_with_a_caveat():
    from lexpile.patentprosecution.officeaction.load.event import publication_citation
    head = ("US20230016127A1 (Pack through eject panel) (full text)\nSource: x. Replaces y.\n\nTITLE: Pack through eject "
            "panel\n\nINVENTORS: Claude Boivin; Eric Boivin; Hugo MARSAN\n\n=== ABST (publication) ===\nA device.\n")
    e = {"citation": "Boivin et al. (US 20230016127, VIBRATION DAMPING MOUNTS FOR BATTERIES IN ELECTRIC REFUSE VEHICLE)"}
    notes = publication_citation(e, head)
    assert e["citation"] == "Boivin et al. (US 20230016127, Pack through eject panel)"
    assert e["action_citation"].startswith("Boivin et al. (US 20230016127, VIBRATION")
    assert notes and "VIBRATION DAMPING" in notes[0] and "Pack through eject panel" in notes[0]
    ok = {"citation": "Boivin et al. (US 20230016127, PACK THROUGH EJECT PANEL)"}
    assert publication_citation(ok, head) == [] and "action_citation" not in ok  # case aside, it agrees
    wrong_name = {"citation": "Koga et al. (US 20230016127)"}
    assert publication_citation(wrong_name, head) and wrong_name["citation"] == "Boivin et al. (US 20230016127)"
    assert publication_citation({"citation": "Wiryadinata et al. U.S. PGPub 2014/0251965"}, head) == []


# ---- C: record errors the loader catches ------------------------------------------------------------------------
def test_express_negative_is_a_concession_not_a_mapping():
    from lexpile.patentprosecution.officeaction.load.build import _express_negative
    el = "wherein a portion of the floor is curved inward to define a space corresponding to the battery compartment."
    words = ("Koga discloses the claimed invention except for a portion of the floor is curved inward to define a "
             "space corresponding to the battery compartment. it would have been an obvious matter of design choice")
    assert _express_negative(words, "Koga", el).startswith("Koga discloses the claimed invention except for")
    assert _express_negative("Smith does not disclose a rear pivot axis parallel to the edge", "Smith",
                             "a rear pivot axis parallel to the edge")
    # a negative about another reference, a positive mapping, a dependency preamble: not conceded
    assert not _express_negative(words, "Murphy", el)
    assert not _express_negative("Koga discloses a portion of the floor is curved inward (item 20)", "Koga", el)
    assert not _express_negative("Koga fails to teach as disclosed by Boivin: The refuse collection vehicle of claim 3",
                                 "Koga", "The refuse collection vehicle of claim 3")


def test_loader_enters_a_conceded_row_as_acknowledged_and_repairs_pinpoints(event, tmp_path):
    from lexpile.patentprosecution.officeaction.load import reading as rd
    from lexpile.patentprosecution.officeaction.load.event import load_event
    q = {k: v[:30] for k, v in rd.QUESTIONS.items()}
    el = "wherein teh hinge defines a pivot axis parallel to a rear edge of the base"

    def reader(prompt):
        if prompt.startswith(q["mappings"]) and "Regarding claim 1" not in prompt:
            # a pinpoint on the Smith row (the reader's): PRINTFIX's rule takes only bare rows, this one is C1's
            return [{"claim": 3, "element": el, "reference": "Smith", "where": "[0011]", "features": [],
                     "quote": "Smith fails to teach the hinge defines a pivot axis parallel to a rear edge of the base."},
                    {"claim": 3, "element": el, "reference": "Jones", "where": "col. 9", "features": [
                        {"feature": "a rear pivot", "where": "col. 3, lines 1-5", "kind": "text"}],
                     "quote": "Jones teaches a rear pivot (col. 3, lines 1-5)."}]
        return stub_reader(prompt)

    load_event(event, tmp_path / "case", reader=reader, reader_name="stub", ocr=False)
    d = json.loads((tmp_path / "case" / "matter.json").read_text(encoding="utf-8"))
    r1, r2 = (next(r for r in d["rejections"] if r["id"] == i) for i in ("R1", "R2"))
    smith = [mp for mp in r2["mappings"] if mp["reference"] == "smith"]
    jones = [mp for mp in r2["mappings"] if mp["reference"] == "jones"]
    assert smith and all(mp.get("acknowledged_missing") for mp in smith)  # C1 (PRINTFIX's rule needs a bare row)
    assert jones[0]["where"] == "col. 3, lines 1-5"  # C5: "col. 9" is in none of the examiner's words for the row
    assert r2.get("builds_on") == "R1"  # C2: claim 3 depends from claim 1, rejected over Smith in R1
    assert any("express negative about Smith" in c for c in d["caveats"])
    assert any("builds_on set to R1 by rule" in c for c in d["caveats"])
    assert any("pinpoint is set to 'col. 3, lines 1-5'" in c for c in d["caveats"])
    # C6: a row with a pinpoint and no named feature is not "wholly unmapped"
    assert not any(mp.get("unmapped_part") for mp in r1["mappings"] if (mp.get("where") or "").strip())


def test_builds_on_rule_needs_one_unambiguous_earlier_rejection():
    from lexpile.patentprosecution.officeaction.load.build import _builds_on_by_rule
    by_num = {1: {}, 2: {"depends_on": 1}, 3: {"depends_on": 2}, 4: {"depends_on": 1}}

    def rejs(**over):
        r = [{"id": "R1", "ground": "102", "claims": [1, 2], "references": ["koga"]},
             {"id": "R2", "ground": "103", "claims": [3], "references": ["koga", "boivin"],
              "mappings": [{"element": "3.a", "reference": "boivin"}]}]
        r[1].update(over)
        return r
    r = rejs()
    assert _builds_on_by_rule(r, by_num) and r[1]["builds_on"] == "R1"
    for over in ({"references": ["boivin", "koga"]},  # another primary reference
                 {"mappings": [{"element": "1.a", "reference": "koga"}]},  # it maps the base claim itself
                 {"mappings": []},  # nothing shows what it addresses
                 {"claims": [2, 3]}):  # a parallel ground on a claim R1 rejects
        r = rejs(**over)
        assert not _builds_on_by_rule(r, by_num) and "builds_on" not in r[1], over
    r = rejs(claims=[4], mappings=[{"element": "4.a", "reference": "boivin"}])
    r.insert(1, {"id": "R0", "ground": "103", "claims": [1], "references": ["koga"]})
    assert not _builds_on_by_rule(r, by_num)  # two earlier rejections fit: ambiguous


def test_reference_list_item_is_dropped():
    from lexpile.patentprosecution.officeaction.load.reading import _reference_list_item
    assert _reference_list_item({"claims": [], "quote": "Reference of prior art Koga et al. (US 20220097633, VIBRATION "
                                                        "DAMPING MOUNTS FOR BATTERIES IN ELECTRIC REFUSE VEHICLE)."})
    assert _reference_list_item({"claims": [], "quote": "The prior art made of record and not relied upon is "
                                                        "considered pertinent to applicant's disclosure."})
    assert not _reference_list_item({"claims": [12], "quote": "Reference of prior art Koga (US 20220097633)."})
    assert not _reference_list_item({"claims": [], "quote": "The term pivot axis in claims 1 and 3 is unclear."})


def test_numerals_of_another_reference_repoint_the_mapping():
    from lexpile.patentprosecution.officeaction.load.build import _numerals_name_another_reference
    texts = {"koga": "the refuse container 60 is lifted", "murphy": "the batteries 60 sit in two columns 3060"}
    r = [{"id": "R5", "references": ["koga", "murphy"], "mappings": [
        {"element": "22.a", "reference": "koga", "where": "items 60 arranged in 3060 left top side"},
        {"element": "22.c", "reference": "koga", "where": "item 60"}]}]
    notes = _numerals_name_another_reference(r, texts, {"koga": "Koga", "murphy": "Murphy"})
    assert r[0]["mappings"][0]["reference"] == "murphy" and len(notes) == 1  # 3060 is only Murphy's
    assert r[0]["mappings"][1]["reference"] == "koga"  # 60 is a numeral of Koga too: left as read


def test_spec_paragraph_run_that_restarts_is_split():
    from lexpile.patentprosecution.officeaction.load.passages import paragraphs
    t = ("[0001] One. [0002] Two, see [0009]. [0003] Three. [0010] Ten. [0011] Eleven. [0012] Twelve. HEADING WORDS "
         "[0004] Four. [0005] Five. [0006] Six.")
    p = paragraphs(t)
    assert p["[0003]"] == "Three." and p["[0012]"] == "Twelve." and p["[0004]"] == "Four."
    assert p["[0002]"] == "Two, see [0009]."  # a cross-reference inside a paragraph stays text


# ---- D: pinpoints a paragraph-keyed patent cannot read --------------------------------------------------------------
def test_col_line_and_item_pinpoints_on_a_paragraph_keyed_patent():
    from lexpile.patentprosecution.officeaction import Teaches
    from lexpile.patentprosecution.officeaction.model import Reference
    from lexpile.patentprosecution.officeaction.response import Response
    words = "the batteries 60 are arranged in two longitudinal columns 3060"
    ref = Reference("murphy", "Murphy (US 12502942)", "Murphy", text="[0001] Intro. [0002] " + words + ".",
                    passages={"[0001]": "Intro.", "[0002]": words + "."}, source_kind="patent")
    t = Teaches(ref.cite(words, "col. 16, ll. 48-61"))
    assert t.cite.status == "found" and t.cite.code == "pinpoint-form-unresolvable"
    assert "granted patent's printed text" in t.cite.note and "never verified at its place" in t.cite.note
    t2 = Teaches(ref.cite(words, "items 60, 3060"))
    assert t2.cite.status == "found" and not getattr(t2.cite, "code", "")  # never verified at a numeral
    assert [k for k, _ in ref.item_passages("items 60 arranged in 3060")] == ["[0002]"]
    msg = Response._unchecked_pinpoint(t2)
    assert "names a reference numeral, not a passage" in msg and "[0002]" in msg and "candidates only" in msg


def test_same_passage_question_is_shown_the_paragraphs_naming_the_numeral(tmp_path):
    from lexpile.patentprosecution.officeaction import Mischaracterized, Recites, Teaches, use_judge
    from lexpile.patentprosecution.officeaction.judge import Verdict

    def edit(m):
        mp = _rej(m, "rej-102")["mappings"][2]
        assert mp["element"] == "1.c"
        mp.update(where="item 22", feature="")
    m = _matter(tmp_path, edit)
    asked = []

    def judge(q):
        asked.append(q)
        return Verdict(True, "ok", "stub")
    use_judge(judge, name="stub")
    try:
        e = m.claims[1].element("c")
        lid = Teaches(m.references["smith"].cite("A lid 14 rests on the upper rim of the base 10", "2:11-15"))
        r = m.respond(name="t")
        r.attack(m.rejection("rej-102"), Mischaracterized(e, [Recites(e), lid]))
        r.check()
    finally:
        use_judge(None)
    sp = [q for q in asked if q.kind == "same-passage"]
    assert sp and "EXAMINER CITED Smith item 22: [Smith, 4:10-25, naming numeral 22]" in sp[0].shown


from test_event_loader import event, stub_reader  # noqa: E402,F401  (the event-loader fixture and its reader)
