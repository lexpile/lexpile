"""Lane APPLY (8 Dec 2026): the rule sentences, kind lines and inputs of RULE-SENTENCES-PROPOSAL.md parts D and
E.1, under the operator's rulings, and the fixes the three real cases exposed. No model, no network."""
import copy
import json
import os
from pathlib import Path

import pytest

import lexpile.patentprosecution.officeaction
from lexpile.patentprosecution.officeaction import Matter, Verdict, judge, prose, rules, use_judge
from lexpile.patentprosecution.officeaction.facts import AcknowledgeAllowable, Authority, FallsWith, Filed, TerminalDisclaimerFiled

DATA = Path(rules.__file__).with_name("data")
CACHE = Path(os.environ.get("PATENTS_MPEP_CACHE",
                            "mpep_cache"))


@pytest.fixture(autouse=True)
def _reset():
    use_judge(None)
    yield
    use_judge(None)


class Rec:
    def __init__(self, no=()):
        self.qs, self.no = [], set(no)

    def __call__(self, q):
        self.qs.append(q)
        return Verdict(q.kind not in self.no, "stub", "stub")


def small(**changes):
    d = {
        "application": "00/000,009 (fictional)",
        "spec": {"text": "A lever 5 is pivoted at a pin 6.", "passages": {"[0010]": "A lever 5 is pivoted at a pin 6."}},
        "claims": [
            {"number": 1, "text": "A tool comprising: a frame; and a lever on the frame.",
             "elements": {"a": "a frame", "b": "a lever on the frame"}},
            {"number": 2, "depends_on": 1, "text": "The tool of claim 1, wherein the lever is pivoted.",
             "elements": {"a": "the lever is pivoted"}},
            {"number": 3, "depends_on": 2, "status": "objected-allowable",
             "text": "The tool of claim 2, wherein the pin is steel.", "elements": {"a": "the pin is steel"}},
        ],
        "references": [{"id": "ref", "citation": "U.S. Patent 1,000,000", "short": "Ref", "text": "1. A tool.",
                        "passages": {"claim 1": "A tool."}}],
        "rejections": [
            {"id": "D1", "ground": "odp", "claims": [1, 2], "references": ["ref"],
             "statement": "Claims 1-2 are rejected on the ground of nonstatutory double patenting."},
            {"id": "X1", "ground": "objection", "claims": [3],
             "items": [{"id": "o-1", "text": "Claim 3 is objected to as depending from a rejected base claim, but "
                                             "would be allowable if rewritten in independent form.", "claims": [3]}]},
        ],
    }
    d.update(changes)
    return Matter.from_dict(copy.deepcopy(d))


# ================================================================ E.1, the sixteen
def test_e1_every_span_is_in_its_pinned_extract():
    for k, r in rules.RULES.items():
        rec = rules.pinned(k)
        assert rec is not None, k
        for sp in r.spans:
            assert rules.fold(sp) in rules.fold(rec["text"]), (k, sp)


def test_e1_a_quotation_is_its_span_but_for_one_bracketed_first_letter():
    for k, r in rules.RULES.items():
        if r.form != "quote":
            continue
        assert len(r.spans) == 1, k
        t = r.text
        if t[0] == "[":
            assert t[2] == "]" and t[1].isupper() and r.spans[0] in (t, t[1].lower() + t[3:]), k
        else:
            assert r.spans[0] == t, k


def test_e1_a_one_word_edit_unverifies_a_rule():
    k = "intended-purpose"
    assert rules.verified(k)
    old = rules.RULES[k]
    try:
        rules.RULES[k] = old._replace(text=old.text.replace("may be no", "is no"))
        assert rules.verified(k) is None
    finally:
        rules.RULES[k] = old
    assert rules.verified(k)


def test_e1_extract_hash_and_revision_match_the_verification_record():
    for k in rules.RULES:
        rec = rules.pinned(k)
        assert rec["sha256"] == rec["body_sha256"], k
        assert rec["revision"] == rules.VERIFIED[k]["revision"], k


def test_e1_every_rule_is_cited_and_pinned():
    for k, r in rules.RULES.items():
        assert r.links, k
        for src, loc in r.links:
            assert src in rules.SOURCES, k
            kind = rules.SOURCES[src]["kind"]
            if kind == "case":
                assert loc.get("page"), k
            if kind == "mpep":
                assert loc.get("section"), k


def test_e1_scheme_table_and_pack_rule_slots_agree():
    pack = json.loads(rules.PACK_FILE.read_text(encoding="utf-8"))
    for name, s in pack["schemes"].items():
        keys = rules.SCHEME_RULE[name]
        assert all(k in rules.RULES for k in keys), name
        slot = any("rule" in p["types"] for p in s.get("premises", []) + s.get("side_premises", []))
        if slot and name == "objection-traversed":
            # pack 0.3.4 added this rule slot. Lane OBJ pinned the objection rules (OBJECTION_RULES, each with a
            # role); the author names one with rules=, no default is invented, and claims-differ is never offered
            # (no traversal of a duplicate-claim objection on the merits).
            opts = rules.SCHEME_RULE_OPTIONS[name]
            assert keys == () and "drawings-show" in opts and "claims-differ" not in opts
            assert set(opts) == set(rules.OBJECTION_RULES) - set(rules.NO_TRAVERSAL_RULES)
        elif slot:
            assert keys, f"{name} has a rule slot and no rule"
    for opts in rules.SCHEME_RULE_OPTIONS.values():
        assert all(k in rules.RULES for k in opts)


def test_e1_no_statute_sentence_is_a_judging_standard():
    print_only = {k for k, r in rules.RULES.items() if r.print_only}
    assert print_only == {"written-description", "definiteness", "eligibility"}
    used = {k for v in rules.SCHEME_RULE.values() for k in v} | {k for v in rules.SCHEME_RULE_OPTIONS.values()
                                                                 for k in v}
    used |= {v for v in rules.GROUND_RULE.values() if v}
    used |= {k for g in ("102", "103", "112a", "112b", "101", "odp", "objection", "other")
             for b in ("", "112a-written-description", "112a-enablement") for k in rules.ground_rule(g, b)}
    assert not used & print_only


def test_e1_word_limits():
    for k, r in rules.RULES.items():
        n = len(r.text.split())
        if r.form == "paraphrase" and k not in rules.LONG_PARAPHRASE:
            assert n <= 45, (k, n)
        if r.form == "quote" and not r.print_only:
            assert n <= 60, (k, n)
    for kind, line in judge.KINDS.items():
        assert len(line.split()) <= 40, kind


def test_e1_forbidden_words():
    for k, r in rules.RULES.items():
        low = r.text.lower()
        assert "interview" not in low, k
        if any(w in low for w in ("conventional", "routine", "well known", "well-known")):
            assert r.form == "quote" and k in rules.WORDS_ALLOWED, k
    for kind, line in judge.KINDS.items():
        assert "interview" not in line.lower(), kind


def test_e1_printing_convention():
    for k, r in rules.RULES.items():
        assert not r.text.endswith("."), k
        first = r.text[1] if r.text.startswith("[") else r.text[0]
        assert first.isupper(), k


def test_e1_prose_refuses_a_writer_that_changes_a_rule(monkeypatch):
    m = small()
    use_judge(Rec())
    r = m.respond()
    r.attack(m.rejection("D1"), TerminalDisclaimerFiled(None, Filed("A terminal disclaimer is filed", ownership="common")))
    r.attack(m.rejection("X1"), AcknowledgeAllowable("o-1"))
    text = rules.RULES["terminal-disclaimer"].text
    good = prose(r)
    assert "\u201c" + text + ".\u201d" in good  # a quotation prints in quotation marks
    bad = prose(r, writer=lambda p: p.replace("can be avoided", "is avoided"))
    assert "were refused" in bad and "\u201c" + text + ".\u201d" in bad


def test_e1_kinds_hash_is_pinned_to_the_prompt_version():
    assert judge.KINDS_SHA256[judge.PROMPT_VERSION] == judge.kinds_sha()


def test_e1_kind_lines_name_only_blocks_the_prompt_has():
    for kind, line in judge.KINDS.items():
        assert "STATEMENT" in line or "TEXT" in line, kind
        assert "below" not in line, kind


def test_e1_lookups_are_declared_from_the_fixed_document_types():
    types = {"reference", "specification", "office_action", "drawings", "claims_version", "response", "amendment", "*"}
    assert set(judge.LOOKUPS) == set(judge.KINDS)
    for kind, docs in judge.LOOKUPS.items():
        assert set(docs) <= types, kind
    assert judge.LOOKUPS["matches"] == () and judge.LOOKUPS["guard"] == () and judge.LOOKUPS["restates"] == ()


def test_e1_the_rule_reaches_the_judge_labelled_and_unaltered():
    m = small()
    rec = Rec()
    use_judge(rec)
    r = m.respond()
    r.attack(m.rejection("D1"), TerminalDisclaimerFiled(None, Filed("A terminal disclaimer is filed", ownership="common")))
    r.check()
    q = next(q for q in rec.qs if q.kind == "sufficient")
    assert q.shown.startswith("RULE:\n- " + rules.RULES["terminal-disclaimer"].text + " (")
    assert "PREMISES:" in q.shown


@pytest.mark.skipif(not (CACHE / "mpep_units.jsonl").exists(), reason="the local MPEP cache is not here")
def test_e1_optional_every_span_is_in_the_full_local_cache_unit():
    units = {}
    for line in (CACHE / "mpep_units.jsonl").open(encoding="utf-8"):
        u = json.loads(line)
        units[u["sub_section"]] = rules.fold(u["text"])
    cfr = {}
    for line in (CACHE / "cfr_units.jsonl").open(encoding="utf-8"):
        u = json.loads(line)
        cfr[u["section"]] = rules.fold(u["text"])
    for k, r in rules.RULES.items():
        for kind, sec in r.pin:
            if kind == "mpep":
                hay = units[sec]
                assert any(rules.fold(sp) in hay for sp in r.spans), (k, sec)
            elif kind == "cfr":
                assert all(rules.fold(sp) in cfr[f"37 CFR {sec}"] for sp in r.spans), (k, sec)


# ================================================================ the operator's rulings and the brief
def test_every_quotation_rule_is_found_verbatim_in_its_pinned_authority_offline(monkeypatch):
    import socket

    def no_net(*a, **k):
        raise AssertionError("no network")
    monkeypatch.setattr(socket, "create_connection", no_net)
    monkeypatch.setattr(socket.socket, "connect", no_net)
    for k, r in rules.RULES.items():
        if r.form == "quote":
            assert rules.fold(r.spans[0]) in rules.fold(rules.pinned(k)["text"]), k


def test_paraphrases_are_marked_and_cited_with_see():
    paraphrases = sorted(k for k, r in rules.RULES.items() if r.form == "paraphrase")
    assert len(paraphrases) == 7
    m = small()
    use_judge(Rec())
    r = m.respond()
    r.attack(m.rejection("D1"), TerminalDisclaimerFiled(None, Filed("A terminal disclaimer is filed", ownership="common")))
    r.attack(m.rejection("X1"), AcknowledgeAllowable("o-1"))
    doc = r.compile()
    rule_links = [l for s in doc["sentences"] if s["type"] == "rule" for l in s["support"]]
    assert rule_links and all(l.get("quote") for l in rule_links)
    d = r._Doc if hasattr(r, "_Doc") else None
    from lexpile.patentprosecution.officeaction.compile import _Doc
    dd = _Doc(r)
    sid = dd.rule("drawing-corrections", "x")
    s = next(x for x in dd.sentences if x["id"] == sid)
    assert all(l.get("signal") == "See" and "quote" not in l for l in s["support"])


def test_model_check_is_recorded_and_stated_in_the_certificate():
    m = small()
    m.parse_confirmed_by = "x"
    use_judge(Rec())
    r = m.respond()
    r.attack(m.rejection("D1"), TerminalDisclaimerFiled(None, Filed("A terminal disclaimer is filed", ownership="common")))
    r.attack(m.rejection("X1"), AcknowledgeAllowable("o-1"))
    rep = r.check("file")
    assert "rule-unchecked" not in rep.codes() and "rules-checked-by-model" in rep.codes()
    cert = r.certificate("file")
    assert "by a model, not a person" in cert["rules_note"]
    assert all(x["checked_by"] == "model" for x in cert["rules"])


def test_filed_premise_is_taken_as_given_and_listed_in_the_certificate():
    m = small()
    rec = Rec()
    use_judge(rec)
    r = m.respond()
    r.attack(m.rejection("D1"), TerminalDisclaimerFiled(None, Filed("A terminal disclaimer over U.S. Patent 1,000,000 "
                                                                    "is attached", ownership="common")))
    r.attack(m.rejection("X1"), AcknowledgeAllowable("o-1"))
    r.check()
    q = next(q for q in rec.qs if q.kind == "sufficient")
    assert "(the applicant's own paper, taken as given) A terminal disclaimer over" in q.shown
    assert not any(q.kind == "supports" and "terminal disclaimer" in q.statement for q in rec.qs)
    cert = r.certificate("draft")
    assert cert["filed"][0]["status"] == "asserted by the applicant's own filing, not checked"
    assert cert["filed"][0]["ownership"] == "common"


def test_terminal_disclaimer_ownership_is_a_named_field_checked_by_code():
    m = small()
    use_judge(Rec())
    r = m.respond()
    r.attack(m.rejection("D1"), TerminalDisclaimerFiled(None, Filed("A terminal disclaimer is filed")))
    assert "td-ownership-not-stated" in r.check().codes()
    r2 = m.respond()
    r2.attack(m.rejection("D1"), lexpile.patentprosecution.officeaction.TerminalDisclaimer(ownership="joint-research-agreement"))
    assert "td-ownership-not-stated" not in r2.check().codes()
    # the ownership question of the pack is structural: never put to the judge
    rec = Rec()
    use_judge(rec)
    m.respond(lambda r: r.attack(m.rejection("D1"), lexpile.patentprosecution.officeaction.TerminalDisclaimer(ownership="common"))).check()
    q = next(q for q in rec.qs if q.kind == "sufficient")
    assert not any("commonly owned" in x for x in q.rubric)


def test_cq_tags_cover_every_pack_question_for_this_pack_version():
    tags = json.loads(rules.CQ_TAGS_FILE.read_text(encoding="utf-8"))
    assert tags["pack"]["version"] == rules.PACK["version"] and tags["pack"]["sha256"] == rules.PACK["sha256"]
    for name, s in rules.PACK["schemes"].items():
        qs = s.get("critical_questions", [])
        tagged = [t["question"] for t in tags["tags"][name]]
        assert tagged == qs, name
        for t in rules.SCHEMES[name]["cq"]:
            assert t["tag"] in rules.CQ_TAGS_VALUES and not t.get("untagged"), name


def test_the_shipped_pack_file_is_byte_identical():
    import hashlib
    raw = rules.PACK_FILE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == rules.PACK["sha256"]
    assert rules.PACK["sha256"].startswith("ef0fe9b2") and rules.PACK["sha256"].endswith("1004b45")
    assert rules.PACK["version"] == "0.3.5"


def test_only_test_questions_reach_the_judge_and_advice_returns_as_a_note():
    m = small()
    rec = Rec()
    use_judge(rec)
    r = m.respond()
    r.attack(m.rejection("D1"), lexpile.patentprosecution.officeaction.PatentablyDistinct(None, lexpile.patentprosecution.officeaction.Recites(m.claims[1].elements[0]),
                                                            lexpile.patentprosecution.officeaction.Teaches(m.references["ref"].cite("A tool.", "claim 1"),
                                                                            "Ref's claim 1 recites a tool")))
    rep = r.check()
    q = next(q for q in rec.qs if q.kind == "sufficient")
    advice = [t["question"] for t in rules.SCHEMES["claims-patentably-distinct"]["cq"] if t["tag"] == "advice"]
    assert advice and not any(a in x for a in advice for x in q.rubric)
    note = next(i for i in rep.issues if i.code == "author-note")
    assert note.severity == "info" and advice[0] in note.message


def test_interview_moves_are_dropped_at_load():
    raw = json.loads(rules.PACK_FILE.read_text(encoding="utf-8"))
    assert any("interview" in mv for g in raw["grounds"].values() for mv in g.get("moves", []))
    assert not any("interview" in str(mv).lower() for g in rules.PACK["grounds"].values() for mv in g.get("moves", []))
    assert rules.PACK["dropped_moves"]


def test_guard_has_the_third_fault_and_is_never_asked_on_rule_text():
    assert any("conventional, routine or well known" in x for x in lexpile.patentprosecution.officeaction.response.GUARD_RUBRIC)
    m = small()
    rec = Rec()
    use_judge(rec)
    r = m.respond()
    td = lexpile.patentprosecution.officeaction.Filed("A terminal disclaimer is filed herewith", ownership="common")
    r.attack(m.rejection("D1"), lexpile.patentprosecution.officeaction.TerminalDisclaimerFiled(None, td, lexpile.patentprosecution.officeaction.Inference(
        "The terminal disclaimer obviates the rejection", td)))
    r.check()
    guards = [q for q in rec.qs if q.kind == "guard"]
    assert guards and all(q.statement == "" for q in guards)
    texts = {r_.text for r_ in rules.RULES.values()}
    assert not any(q.shown in texts or any(t in q.shown for t in texts) for q in guards)
    assert "STATEMENT" not in guards[0].prompt()


def test_missing_limitation_gets_both_rules_and_step_2b_gets_the_wrc_sentence():
    assert rules.SCHEME_RULE["no-obviousness-missing-limitation"] == ("all-limitations", "differences-explained")
    assert "step-2b-support" in rules.SCHEME_RULE["eligible-significantly-more"]
    assert "official-notice-scope" in rules.SCHEME_RULE["official-notice-traversed"]


def test_no_rule_slot_means_none_and_nothing_is_shown():
    m = small(rejections=[{"id": "X1", "ground": "objection", "claims": [1],
                           "items": [{"id": "o-1", "text": "Claim 1 reads \"a lever on on the frame\".",
                                      "claims": [1]}]}])
    rec = Rec()
    use_judge(rec)
    r = m.respond()
    r.attack(m.rejection("X1"), lexpile.patentprosecution.officeaction.ObjectionCured("o-1", r.amend(1, replace=("a lever on", "a lever mounted on"))))
    r.check()
    q = next(q for q in rec.qs if q.kind == "sufficient")
    # no rule text is shown; the judge is told why (pass 3: it read a missing RULE as a missing premise)
    assert q.shown.startswith("RULE: none is shown, because the pack's scheme for this answer has no rule slot\n")
    assert "37 CFR" not in q.shown.split("PREMISES:")[0]
    assert r.rule_keys(m.rejection("X1"), r.attacks[0][1]) == ()


def test_statute_text_is_never_the_ground_fallback():
    assert rules.ground_rule("112a") == () and rules.ground_rule("112a", "written-description") == ("possession",)
    assert rules.ground_rule("101") == ("eligibility-burden",) and rules.ground_rule("objection") == ()


def test_classification_value_is_parsed_and_cached():
    from lexpile.patentprosecution.officeaction import adapters as ad
    p = ad.parse_verdict('{"ok": true, "value": "G", "reason": "TSM"}')
    assert tuple(p) == (True, "TSM") and p.value == "G"
    v = ad._verdict_with(True, "x", "m", [], "G")
    assert v.value == "G"


# ================================================================ the new answers
def test_acknowledge_allowable_clears_only_with_its_base():
    m = small()
    use_judge(Rec())
    r = m.respond()
    r.attack(m.rejection("D1"), lexpile.patentprosecution.officeaction.TerminalDisclaimer(ownership="common"))
    r.attack(m.rejection("X1"), AcknowledgeAllowable("o-1"))
    rep = r.check()
    assert rep.ok, str(rep)
    assert all(s.overcome for s in rep.standing if s.rejection == "X1")
    # base still rejected: the objection stands
    use_judge(Rec(no=("sufficient",)))
    r2 = m.respond()
    r2.attack(m.rejection("D1"), lexpile.patentprosecution.officeaction.TerminalDisclaimer(ownership="common"))
    r2.attack(m.rejection("X1"), AcknowledgeAllowable("o-1"))
    assert not any(s.overcome for s in r2.check().standing if s.rejection == "X1")
    # a claim not indicated allowable cannot be acknowledged
    bad = small(rejections=[{"id": "X1", "ground": "objection", "claims": [2],
                             "items": [{"id": "o-1", "text": "Claim 2 is objected to.", "claims": [2]}]}])
    rb = bad.respond(lambda r: r.attack(bad.rejection("X1"), AcknowledgeAllowable("o-1")))
    assert "not-allowable" in rb.check().codes()


def test_acknowledge_allowable_compiles_and_validates_shape():
    m = small()
    use_judge(Rec())
    r = m.respond()
    r.attack(m.rejection("D1"), lexpile.patentprosecution.officeaction.TerminalDisclaimer(ownership="common"))
    r.attack(m.rejection("X1"), AcknowledgeAllowable("o-1"))
    doc = r.compile()
    proc = [s for s in doc["sentences"] if s["type"] == "procedural" and "acknowledges the indication" in s["text"]]
    assert proc
    assert not any(i["conclusion"] == proc[0]["id"] for i in doc["inferences"])  # procedural: no inference


def test_insert_and_replace_amendments():
    m = small()
    use_judge(Rec())
    r = m.respond()
    a = r.amend(2, replace=("the lever is pivoted", "the lever is pivoted at a pin"),
                support=m.spec.cite("A lever 5 is pivoted at a pin 6", "[0010]"))
    b = r.amend(1, insert=("rigid", "a lever on the"))
    assert a.words == "the lever is pivoted at a pin" and b.words == "rigid"
    assert r.claim_text(2) == "The tool of claim 1, wherein the lever is pivoted at a pin."
    assert "a lever on the rigid frame" in r.claim_text(1)
    rep = r.check()
    assert any(i.code == "amendment-unsupported" and "claim 1" in i.message for i in rep.issues)  # b has no support
    assert [e.text for e in r.elements(2) if e.claim == 2] == ["the lever is pivoted at a pin"]


def test_authority_premise_checked_against_pinned_copy():
    good = Authority("MPEP 804.02", "A terminal disclaimer avoids a nonstatutory double patenting rejection",
                     quote="can be avoided by filing a terminal disclaimer in the application", section="804.02")
    assert good.status == "found" and "terminal-disclaimer.txt" in good.found_in
    bad = Authority("MPEP 804.02", "x", quote="can never be avoided by anything")
    assert bad.status == "not-found"
    loose = Authority("MPEP 804, subsection II.B.3", "a proposition")
    assert loose.status == "unchecked"
    m = small()
    m.parse_confirmed_by = "x"
    use_judge(Rec())
    r = m.respond()
    r.attack(m.rejection("D1"), TerminalDisclaimerFiled(None, Filed("A TD is filed", ownership="common"), loose))
    r.attack(m.rejection("X1"), AcknowledgeAllowable("o-1"))
    assert "authority-unchecked" in r.check().codes() and r.check().ok
    assert "authority-unchecked" in {i.code for i in r.check("file").errors}


def test_falls_with_follows_its_items():
    m = small(rejections=[{"id": "R1", "ground": "112b", "claims": [1, 2],
                           "items": [{"id": "b-1", "text": "Claim 1 recites \"the lever\" without antecedent basis.",
                                      "claims": [1]},
                                     {"id": "b-2", "text": "Claim 2 is rejected as depending from claim 1.",
                                      "claims": [2]}]}])
    rec = Rec()
    use_judge(rec)
    teach = lexpile.patentprosecution.officeaction.Teaches(m.spec.cite("A lever 5 is pivoted", "[0010]"))
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.DefiniteAsWritten("b-1", lexpile.patentprosecution.officeaction.Recites(m.claims[1].elements[1]), teach))
    r.attack(m.rejection("R1"), FallsWith("b-2", with_="b-1"))
    rep = r.check()
    assert rep.ok, str(rep)
    assert not any(q.label.startswith("R1 falls-with") for q in rec.qs)
    use_judge(Rec(no=("sufficient",)))
    assert "claim-still-rejected" in r.check().codes()


# ================================================================ inputs the real cases exposed
def test_relevance_inputs_show_inherited_mappings_and_skip_after_same_passage():
    d = {
        "application": "00/000,010 (fictional)", "spec": {"text": "x", "passages": {}},
        "claims": [{"number": 1, "text": "A rack comprising a connecting rail.", "elements": {"a": "a connecting rail"}},
                   {"number": 2, "depends_on": 1, "text": "The rack of claim 1, wherein the connecting rail is bent.",
                    "elements": {"a": "the connecting rail is bent"}}],
        "references": [{"id": "s", "citation": "Smith US 1", "short": "Smith",
                        "text": "[0010] FIG. 5 is a side view.\n\n[0011] The forward surface 78 is flat.",
                        "passages": {"[0010]": "FIG. 5 is a side view.", "[0011]": "The forward surface 78 is flat."}}],
        "rejections": [{"id": "R1", "ground": "102", "claims": [1, 2], "references": ["s"],
                        "mappings": [{"element": "1.a", "reference": "s", "where": "P0011", "feature": "surface 78"},
                                     {"element": "2.a", "reference": "s", "where": "P0010", "feature": "bend"}]}],
    }
    m = Matter.from_dict(d)
    rec = Rec()
    use_judge(rec)
    flat = lexpile.patentprosecution.officeaction.Teaches(m.references["s"].cite("The forward surface 78 is flat", "[0011]"), "Smith's surface 78 is flat")
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[2].elements[0], flat))
    r.check()
    rel = [q for q in rec.qs if q.kind == "relevant"]
    same = [q for q in rec.qs if q.kind == "same-passage"]
    if same:  # the fact passed same-passage: relevance is not asked again
        assert not rel
    else:
        assert rel and "INHERITED (claim 1" in rel[0].shown and "FIG. 5 is a side view" in rel[0].shown
    # "the the" is gone from the template
    assert "the the" not in r.argument_text(m.rejection("R1"), r.attacks[0][1])


def test_exegize_offers_only_the_arguments_that_fit_each_ground():
    from lexpile.patentprosecution.officeaction.exegize import fitting, prompt
    m = small(rejections=[{"id": "A", "ground": "102", "claims": [1], "references": ["ref"]},
                          {"id": "B", "ground": "103", "claims": [1], "references": ["ref"],
                           "rationale": {"text": "to combine"}}])
    assert "MissingElement" in fitting(m.rejection("A")) and "MissingLimitation" not in fitting(m.rejection("A"))
    assert "MissingLimitation" in fitting(m.rejection("B")) and "MissingElement" not in fitting(m.rejection("B"))
    p = prompt("draft", m)
    assert "arguments that fit this ground" in p


def test_cures_is_shown_the_claim_as_amended():
    m = small(rejections=[{"id": "X1", "ground": "objection", "claims": [1],
                           "items": [{"id": "o-1", "text": "Claim 1: \"a lever on the frame\" lacks a comma.",
                                      "claims": [1]}]}])
    rec = Rec()
    use_judge(rec)
    r = m.respond()
    r.attack(m.rejection("X1"), lexpile.patentprosecution.officeaction.CureByAmendment("o-1", r.amend(1, delete=" and")))
    r.check()
    q = next(q for q in rec.qs if q.kind == "cures")
    assert "THE CLAIM AS AMENDED (claim 1): A tool comprising: a frame; a lever on the frame." in q.shown


def test_a_figure_only_mapping_is_a_draft_warning_and_a_file_error():
    d = {
        "application": "00/000,011 (fictional)", "spec": {"text": "x", "passages": {}},
        "claims": [{"number": 1, "text": "A rack comprising a rail.", "elements": {"a": "a rail"}}],
        "references": [{"id": "s", "citation": "Smith US 1", "short": "Smith",
                        "text": "[0010] FIG. 5 is a side view.\n\n[0011] The surface 78 is flat.",
                        "passages": {"[0010]": "FIG. 5 is a side view.", "[0011]": "The surface 78 is flat."}}],
        "rejections": [{"id": "R1", "ground": "102", "claims": [1], "references": ["s"],
                        "mappings": [{"element": "1.a", "reference": "s", "where": "Fig. 5", "feature": "rail"}]}],
    }
    m = Matter.from_dict(d)
    m.parse_confirmed_by = "x"
    rec = Rec()
    use_judge(rec)
    # lane FRICTION2: a dispute resting on the text is not flagged; the text relevance question decides
    flat = lexpile.patentprosecution.officeaction.Teaches(m.references["s"].cite("The surface 78 is flat", "[0011]"), "Smith's surface 78 is flat")
    r0 = m.respond()
    r0.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], flat))
    rep0 = r0.check()
    assert "figure-only-mapping" not in rep0.codes() and any(q.kind == "relevant" for q in rec.qs)
    assert "figure-unchecked" not in r0.check("file").codes() and "figure-not-read" in rep0.codes()
    # an argument that asserts something about the figure, which no one can read (no sheet): the warning stands
    fig = lexpile.patentprosecution.officeaction.Depicts(m.references["s"], "Fig. 5", "Smith's Fig. 5 draws the surface 78 as a rail")
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], fig))
    rep = r.check()
    assert "figure-unchecked" in {i.code for i in r.check("file").errors}

    # a `sufficient` refusal on that element is the figure warning, told to the judge in one labelled line
    rec2 = Rec(no=("sufficient",))
    use_judge(rec2)
    rep2 = r.check()
    assert "insufficient-argument" not in {i.code for i in rep2.errors}
    assert any(i.code == "figure-only-mapping" for i in rep2.warnings)
    assert any("FIGURE NOT SHOWN: the examiner relied on Fig. 5 alone" in q.shown for q in rec2.qs if q.kind == "sufficient")
    assert "figure-unchecked" in {i.code for i in r.check("file").errors}
    # the text-only one refused by `sufficient` is a refusal like any other
    assert "insufficient-argument" in {i.code for i in r0.check().errors}


def test_prefetch_keeps_lookups_so_the_pinpoint_rule_still_applies():
    from lexpile.patentprosecution.officeaction import adapters as ad
    from lexpile.patentprosecution.officeaction.judge import Question

    def j(q, lookup=None):
        return Verdict(True, "found at [0011]", "stub", ({"doc": "s", "where": "[0011]", "found": True, "text": "x"},))
    use_judge(j)
    q = Question("supports", "A statement", "[s, [0010]] text")
    ad.prefetch([q], j)
    v = judge.ask(q)
    assert judge.elsewhere(v, "s", "[0010]") == "[0011]"


def test_adapter_reads_core_lookup_index_tuples():
    from lexpile.patentprosecution.officeaction import adapters as ad
    assert ad._index_entry(("s", "reference", "", "Smith", ("[0010]",)))["pinpoints"] == ("[0010]",)
    assert "s: Smith" in ad._index_lines([("s", "reference", "", "Smith", ("[0010]",))])
