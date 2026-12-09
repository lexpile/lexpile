"""Lane EXEG (8 December 2026): measured rates for supports and absent (Part 1), the wrong-reference check in code
(Part 2), and grounding a draft read by exegize (Part 3). No model is called: judges are stubs or adapters with a fake
runner."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import lexpile.patentprosecution.officeaction
from lexpile.patentprosecution.officeaction import Absent, Inference, Matter, Teaches, Verdict, use_judge, use_record
from lexpile.patentprosecution.officeaction import adapters as ad
from lexpile.patentprosecution.officeaction import judge as J
from lexpile.patentprosecution.officeaction import response as R
from lexpile.patentprosecution.officeaction.adapters import RunResult
from lexpile.patentprosecution.officeaction.exegize import exegize, fitting, prompt

ROOT = Path(__file__).parent.parent
MATTER = ROOT / "examples" / "hinge" / "matter.json"
SONNET, HAIKU, OPUS = "claude-sonnet-5-5", "claude-haiku-5-5", "claude-opus-5-5"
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
    return Matter.from_json(MATTER)


def envelope(text, model=SONNET):
    return json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": text,
                       "modelUsage": {model: {}}, "usage": {"input_tokens": 1, "output_tokens": 1}})


class Runner:
    """A fake CLI: answers by the question's kind line (the first line of the prompt)."""

    def __init__(self, answer=None, model=SONNET):
        self.answer = answer or (lambda prompt: {"ok": True, "reason": "stub"})
        self.model = model
        self.prompts = []

    def __call__(self, argv, stdin, timeout):
        self.prompts.append(stdin)
        return RunResult(0, envelope(json.dumps(self.answer(stdin)), self.model))


def sonnet(answer=None):
    return ad.claude_judge(SONNET, runner=Runner(answer))


# ================================================================== Part 1: measured rates
def test_the_measured_file_holds_the_seats_counts():
    # the switch-off records (lane DRAFTFIX added switch-on records for the same model and kinds)
    recs = {(r["model"], r["kind"]): r for r in J.MEASURED["records"]
            if r["configuration"]["adapter_prompt"] == ad.JUDGE_PROMPT}
    s, a = recs[(SONNET, "supports")], recs[(SONNET, "absent")]
    # two sets pooled (judge_expand 1/300, 1/100; judge_expand2 0/300, 0/100), coordinator's order 8 Dec 2026
    assert (s["bad"], s["false_accepts"], s["sound"], s["false_rejects"]) == (600, 1, 200, 1)
    assert s["pooled"]["first"]["bad"] + s["pooled"]["second"]["bad"] == 600 and "plainer" in s["limits"]
    assert "judge_expand2" in J.MEASURED["source"] and "judge_expand" in J.MEASURED["source"]
    assert (a["bad"], a["false_accepts"], a["sound"], a["false_rejects"]) == (300, 0, 60, 0)
    h, ha = recs[(HAIKU, "supports")], recs[(HAIKU, "absent")]
    assert (h["false_accepts"], h["false_rejects"], ha["false_accepts"], ha["false_rejects"]) == (9, 0, 0, 5)
    assert s["configuration"]["kind_version"] == "patents-judge/0.2+supports.2" == J.kind_version("supports")
    assert a["configuration"]["kind_version"] == "patents-judge/0.2" == J.kind_version("absent")
    assert s["configuration"]["kind_sha256"] == J.kind_sha("supports") and a["configuration"]["kind_sha256"] == J.kind_sha("absent")
    assert s["configuration"]["adapter_prompt"] == ad.JUDGE_PROMPT
    import hashlib
    assert s["configuration"]["system_sha256"] == hashlib.sha256(ad.JUDGE_SYSTEM.encode()).hexdigest()
    assert "08c29f4" in J.MEASURED["study"] and "judge_expand" in J.MEASURED["source"] and J.MEASURED["date"] == "2026-12-08"
    assert ad.DEFAULT_MODELS["judge"] == SONNET  # the default integrity model stays Sonnet


def test_upper_bounds_are_exact_clopper_pearson():
    assert J.upper_bound(1, 300) == pytest.approx(0.0157, abs=5e-5)
    assert J.upper_bound(0, 300) == pytest.approx(0.0099, abs=5e-5)
    assert J.upper_bound(1, 100) == pytest.approx(0.0466, abs=5e-5)
    assert J.upper_bound(0, 60) == pytest.approx(0.0487, abs=5e-5)
    assert J.upper_bound(9, 300) == pytest.approx(0.0518, abs=5e-5)


def test_a_single_sonnet_read_uses_the_measured_rates():
    use_judge(sonnet())
    for kind, fa, fr in (("supports", 1 / 600, 1 / 200), ("absent", 0.0, 0.0)):
        r = J.rates(kind)
        assert r["basis"] == "measured" and r["reject_basis"] == "measured", kind
        assert r["false_accept"] == pytest.approx(fa) and r["false_reject"] == pytest.approx(fr)
        assert r["false_accept_upper"] > r["false_accept"] and "Clopper-Pearson" in r["bound"]
        assert r["record"].startswith("shipped: claude-sonnet-5-5")
    assert J.rates("guard")["basis"] == "assumed" and J.rates("sufficient")["basis"] == "assumed"


def test_haiku_shows_its_own_worse_figures():
    use_judge(ad.claude_judge(HAIKU, runner=Runner(model=HAIKU)))
    s, a = J.rates("supports"), J.rates("absent")
    assert s["basis"] == "measured" and s["false_accept"] == pytest.approx(0.03)
    assert a["false_reject"] == pytest.approx(5 / 60) and a["false_reject_upper"] > 0.15


@pytest.mark.parametrize("make", [
    lambda: ad.claude_judge(OPUS, runner=Runner(model=OPUS)),                                   # another model
    lambda: ad.claude_judge(SONNET, runner=Runner(), effort="high"),                            # another effort
    lambda: ad.claude_judge(SONNET, runner=Runner(), system="Another system line."),            # another system line
    lambda: ad.claude_judge(OPUS, models={"supports": OPUS}, runner=Runner(model=OPUS)),        # routed elsewhere
    lambda: ad.panel_judge([ad.claude_judge(SONNET, runner=Runner()),
                            ad.claude_judge(OPUS, runner=Runner(model=OPUS))]),                  # a panel
    lambda: (lambda q: Verdict(True, "stub", "stub")),                                          # a stub judge
])
def test_any_other_judge_falls_back_to_assumed_rates(make):
    use_judge(make())
    r = J.rates("supports")
    assert r["basis"] == "assumed" and r["false_accept"] == J.ASSUMED_FALSE_ACCEPT and "bound" not in r
    assert J.measured_record("supports") is None


def test_another_prompt_version_falls_back(monkeypatch):
    j = sonnet()
    use_judge(j)
    assert J.measured_record("supports") is not None
    j.prompt_version = "adapt-judge/0.6"
    assert J.measured_record("supports") is None and "adapter_prompt" in J.measured_mismatch("supports")
    j.prompt_version = ad.JUDGE_PROMPT
    monkeypatch.setitem(J.KIND_VERSION, "supports", "patents-judge/0.2+supports.3")
    assert J.measured_record("supports") is None and J.rates("supports")["basis"] == "assumed"


def test_measured_records_can_be_turned_off_and_a_supplied_record_wins():
    use_judge(sonnet(), measured=False)
    assert J.rates("supports")["basis"] == "assumed"
    use_judge(sonnet(), records={"supports": lexpile.patentprosecution.officeaction.TrackRecord(1000, 0, "a study")})
    assert J.rates("supports")["false_accept"] == 0.0 and J.rates("supports")["record"].startswith("supplied")


def test_with_measured_routes_supports_and_absent_to_one_sonnet_read():
    panel = ad.panel_judge([ad.claude_judge(SONNET, runner=Runner()), ad.claude_judge(OPUS, runner=Runner(model=OPUS))])
    use_judge(panel)
    k_panel = J.Question("sufficient", "s", "t").key()
    j = ad.with_measured(panel, runner=Runner())
    use_judge(j)
    assert J.rates("supports")["basis"] == "measured" and J.rates("absent")["basis"] == "measured"
    assert J.rates("sufficient")["basis"] == "assumed" and J.rates("sufficient")["panel"] == 2
    assert J.jurors("supports") == 1 and J.jurors("sufficient") == 2
    assert J.Question("sufficient", "s", "t").key() == k_panel  # the panel's cached verdicts keep their keys
    v = J.ask(J.Question("supports", "Smith's lid is clear", "The lid is clear."))
    assert v.ok and v.by.startswith(SONNET) and "panel" not in v.by
    fig = ad.with_figures(j, lambda q: Verdict(True, "x", "fig"))
    use_judge(fig)
    assert J.rates("supports")["basis"] == "measured"


def test_a_measured_kind_is_asked_as_it_was_measured_without_lookups(m):
    use_judge(sonnet())
    use_record(m.record)
    assert not J.lookups_offered("supports") and not J.lookups_offered("absent")
    assert J.lookups_offered("sufficient")
    assert J.rates("supports")["basis"] == "measured"
    use_record(m.record, lookups_for_measured=True)  # look-ups anyway: the prompt differs, so the rates are assumed
    assert J.lookups_offered("supports") and J.rates("supports")["basis"] == "assumed"
    assert "lookups" in J.measured_mismatch("supports")


def good(m, r):
    smith = m.references["smith"]
    no_hinge = Absent(smith, "any hinge or other pivotal coupling between the lid and the base", terms=("hinge", "pivot"))
    lifts = Teaches(smith.cite(LIFT, "5:3-8"), "Smith's lid comes off for cleaning")  # a paraphrase: supports
    r.attack(m.rejection("rej-102"), lexpile.patentprosecution.officeaction.MissingElement(m.claims[1].element("hinge"), no_hinge))
    r.attack(m.rejection("rej-103"), lexpile.patentprosecution.officeaction.DefeatsReference(lifts))


def test_the_integrity_figure_uses_the_upper_bound_and_keeps_the_point(m):
    use_judge(sonnet())
    r = m.respond(lambda r: good(m, r))
    rep = r.check()
    i = rep.confidence["response"][J.INTEGRITY]
    sup = i["q_by_kind"]["supports"]
    a_up, b_up = J.upper_bound(1, 600), J.upper_bound(1, 200)
    assert sup["q"] == pytest.approx(R.residual(0.05, a_up, b_up), abs=1e-6)
    assert sup["q_point"] == pytest.approx(R.residual(0.05, 1 / 600, 1 / 200), abs=1e-6)
    assert i["all_correct_point"] >= i["all_correct"]
    assert i["kinds_status"]["supports"]["status"] == "measured" and i["kinds_status"]["supports"]["n_bad"] == 600
    assert i["kinds_status"]["absent"]["n_sound"] == 60
    text = str(rep)
    assert "integrity partly measured: " in text and "supports" in i["measured_status"] and "absent" in i["measured_status"]
    assert re.search(r"measured; \d+ kinds assumed", i["measured_status"]) and "prior pi assumed" in i["measured_status"]
    if rep.ok:
        # some kinds measured, some assumed: "partly measured" (lane GATE: the estimate is advisory, not a gate)
        assert "compiles (integrity estimate on partly measured rates: advisory" in text.splitlines()[0]
    assert "supports MEASURED" in text and "figure uses the upper bounds" in text
    cert = r.certificate("draft")
    assert cert["judge"]["status_by_kind"]["supports"]["status"] == "measured"
    assert cert["judge"]["kinds_used"]["supports"]["measured"] is True
    assert all("why_no_measured_record" in v for k, v in cert["judge"]["kinds_used"].items() if k not in ("supports", "absent"))


def test_status_line_wording():
    assert R.status_line({}) == R.NOT_MEASURED
    s = R.status_line({"supports": {"status": "measured"}, "absent": {"status": "measured"},
                       "guard": {"status": "assumed"}, "absence-hit": {"status": "assumed"}})
    assert s.startswith("integrity partly measured: supports, absent measured; 2 kinds assumed")


# ================================================================== Part 2: names another reference
REFS = {"references": [
    {"id": "strempke", "citation": "Strempke US 2020/0056873 A1", "short": "Strempke", "number": "US20200056873A1",
     "text": "[0111] the width of flange 74 is wider than the middle section 68.",
     "passages": {"[0111]": "the width of flange 74 is wider than the middle section 68."}},
    {"id": "friedebach", "citation": "Friedebach US 2020/0215713 A1", "short": "Friedebach",
     "text": "[0025] a track 8 having a T- slot 9.", "passages": {"[0025]": "a track 8 having a T- slot 9."}},
    {"id": "denton", "citation": "Denton US 2026/0221221 A1", "short": "Denton", "inventor": "Ruth Denton",
     "text": "[0105] the tech-bio exploration system 902 can generate experimental results.",
     "passages": {"[0105]": "the tech-bio exploration system 902 can generate experimental results."}},
    {"id": "vladimirova", "citation": "Vladimirova US 2020/0105413 A1", "short": "Vladimirova",
     "text": "[0046] first stage model 452 can be trained using transfer learning techniques.",
     "passages": {"[0046]": "first stage model 452 can be trained using transfer learning techniques."}},
    {"id": "action", "citation": "Office Action", "short": "Action", "kind": "office_action",
     "text": "[p. 2] Strempke teaches the flange.", "passages": {"p. 2": "Strempke teaches the flange."}}]}


def wrong_ref_matter():
    d = {"application": "00/000,099 (fictional)", "spec": {"text": "x", "passages": {}},
         "claims": [{"number": 1, "text": "A rack comprising a rail.", "elements": {"a": "a rail"}}],
         **REFS,
         "rejections": [{"id": "R1", "ground": "102", "claims": [1], "references": ["strempke"],
                         "mappings": [{"element": "1.a", "reference": "strempke", "where": "[0111]", "feature": "rail"}]}]}
    return Matter.from_dict(d)


# The seat's t7 examples (MISSES.md): the text shown is one reference's; the statement names another.
MISSES = [
    ("strempke", "[0111]", "the width of flange 74 is wider than the middle section 68",
     "Friedebach discloses that the width of flange 74 is wider than the middle section 68"),          # S-sx3-t7
    ("denton", "[0105]", "the tech-bio exploration system 902 can generate experimental results",
     "Vladimirova describes a tech-bio exploration system that can generate experimental results"),    # S-dx10-t7
    ("vladimirova", "[0046]", "first stage model 452 can be trained using transfer learning techniques",
     "Denton discloses that first stage model 452 can be trained using transfer learning"),            # S-vy3-t7
    ("vladimirova", "[0046]", "first stage model 452 can be trained using transfer learning techniques",
     "Denton's training setup trains first stage model 452 by transfer learning"),                     # S-vy6-t7
]


@pytest.mark.parametrize("ref, where, quote, statement", MISSES)
def test_a_statement_naming_another_reference_is_an_integrity_error(ref, where, quote, statement):
    m = wrong_ref_matter()
    use_judge(lambda q: Verdict(True, "a judge that passes it, as Haiku did", "stub"))
    t = Teaches(m.references[ref].cite(quote, where), statement)
    assert t.status == "hunch"  # the judge passed it
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], t))
    rep = r.check()
    hit = [i for i in rep.errors if i.code == "names-other-reference"]
    assert len(hit) == 1 and hit[0].figure == J.INTEGRITY and not rep.ok
    assert m.references[ref].short in hit[0].message


@pytest.mark.parametrize("statement", [
    "Strempke discloses that the width of flange 74 is wider than the middle section 68",          # names the cited one
    "Strempke, unlike Friedebach, discloses that the flange 74 is wider than section 68",          # names both
    "The reference discloses that the width of flange 74 is wider than section 68",               # names none
    "Strempke's flange 74 is wider than its middle section 68",                                   # possessive
])
def test_naming_the_cited_reference_or_none_is_no_error(statement):
    m = wrong_ref_matter()
    use_judge(lambda q: Verdict(True, "ok", "stub"))
    t = Teaches(m.references["strempke"].cite("the width of flange 74 is wider than the middle section 68", "[0111]"),
                statement)
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], t))
    assert "names-other-reference" not in r.check().codes()


def test_names_are_a_closed_list_matched_as_whole_tokens():
    from lexpile.patentprosecution.officeaction.model import names_other_reference, references_named
    m = wrong_ref_matter()
    refs = list(m.references.values())
    s, d = m.references["strempke"], m.references["denton"]
    assert references_named("US 2020/0056873 A1 shows", refs) == []          # the citation is matched whole
    assert references_named("strempke us 2020/0056873 a1 shows", refs) == [s]  # citations: case aside
    assert references_named("Dentonite is a mineral", refs) == []            # whole tokens only
    assert references_named("Ruth Denton's system", refs) == [d]            # inventor name as held in the record
    assert references_named("the US20200056873A1 publication", refs) == [s]  # the number
    assert names_other_reference("Denton says so", s, refs) == [d]
    assert names_other_reference("Denton says so", m.references["action"], refs) == []  # the action names art freely


def test_an_inference_naming_a_reference_its_premises_do_not_cite_is_refused():
    m = wrong_ref_matter()
    use_judge(lambda q: Verdict(True, "ok", "stub", value="follows" if q.kind == "follows" else ""))
    t = Teaches(m.references["strempke"].cite("the width of flange 74 is wider than the middle section 68", "[0111]"))
    bad = Inference("Friedebach's flange is therefore wider than its middle section", t)
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], bad))
    assert "names-other-reference" in {i.code for i in r.check().errors}
    ok = Inference("Strempke's flange is therefore wider than its middle section", t)
    r2 = m.respond()
    r2.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], ok))
    assert "names-other-reference" not in r2.check().codes()


def test_an_exegized_sentence_naming_another_reference_is_refused():
    m = wrong_ref_matter()
    draft = "Friedebach discloses that the width of flange 74 is wider than the middle section 68 (Strempke [0111])."
    items = [{"kind": "teaches", "id": "f1", "ref": "strempke", "where": "[0111]",
              "quote": "", "text": "the width of flange 74 is wider than the middle section 68", "source": draft}]
    ex = exegize(draft, m, lambda p: items, ground=False)
    assert any(i.code == "names-other-reference" for i in ex.issues)
    assert "names another reference" in ex.grades[0]["flags"]


# ================================================================== Part 3: grounding
DRAFT = "Smith teaches that its lid comes off for cleaning (Smith, 5:3-8)."
ITEM = {"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8", "quote": None,
        "text": "Smith's lid comes off for cleaning", "source": DRAFT}


def anchor_judge(words="the lid 14 is lifted off the base 10 for cleaning", supports=True, reason="fair", lookup=None):
    """A stub judge: the anchor kind returns ``words``; supports returns ``supports``; anything else passes."""
    seen = []

    def j(q, lk=None):
        seen.append(q)
        if q.kind == "anchor":
            if lookup and lk is not None:
                lk(*lookup)
            return Verdict(words not in ("none", ""), "anchor", "stub", value=words)
        if q.kind == "supports":
            return Verdict(supports, reason, "stub")
        return Verdict(True, "ok", "stub")
    j.seen = seen
    return j


def test_a_fair_restatement_is_anchored_and_passes_supports(m):
    j = anchor_judge()
    use_judge(j)
    ex = exegize(DRAFT, m, lambda p: [ITEM])
    g = ex.grades[0]
    assert g["grade"] == "fair restatement" and g["supports_ok"] is True
    assert g["fix"] == f"Smith states: “{LIFT}” (Smith, 5:3-8)."
    a = next(q for q in j.seen if q.kind == "anchor")
    assert a.shown.startswith("[Smith, 5:3-8] To clean the container") and a.statement == ITEM["text"]
    sup = next(q for q in j.seen if q.kind == "supports")
    assert "Smith's lid comes off" in sup.statement
    assert "anchor found by the grounding step" in ex.code and "smith.cite(" in ex.code


def test_an_overstatement_shows_the_reason(m):
    use_judge(anchor_judge(supports=False, reason="the passage does not say the lid is dishwasher safe"))
    item = dict(ITEM, text="Smith's lid comes off and is dishwasher safe")
    ex = exegize(DRAFT, m, lambda p: [item])
    g = ex.grades[0]
    assert g["grade"] == "overstatement" and "dishwasher" in g["reason"] and g["fix"]
    assert ex.estimate()["integrity_errors_as_drafted"] >= 1  # counted though no argument uses the fact


def test_a_non_verbatim_anchor_is_discarded_not_repaired(m):
    use_judge(anchor_judge(words="the lid is lifted off for cleaning"))  # not the source's words
    ex = exegize(DRAFT, m, lambda p: [ITEM])
    g = ex.grades[0]
    assert g["grade"] == "unsupported" and "discarded" in g["reason"] and g["fix"] is None
    assert "no-anchor" in {i.code for i in ex.check().errors}
    assert "smith.at('5:3-8')" in ex.code


def test_no_anchor_is_unsupported(m):
    use_judge(anchor_judge(words="none"))
    ex = exegize(DRAFT, m, lambda p: [ITEM])
    assert ex.grades[0]["grade"] == "unsupported" and "no-anchor" in ex.check().codes()


def test_an_anchor_found_only_elsewhere_is_wrong_place(m):
    use_judge(anchor_judge(words="whose lid can be removed entirely", lookup=("smith", "1:5-9")))
    item = dict(ITEM, text="Smith's lid can be removed entirely")
    ex = exegize(DRAFT, m, lambda p: [item])
    g = ex.grades[0]
    assert g["grade"] == "wrong place" and "1:5-9" in g["reason"]
    assert g["fix"] == "Smith states: “whose lid can be removed entirely” (Smith, 1:5-9)."
    assert "wrong-pinpoint" in {i.code for i in ex.check().errors}


def test_no_pinpoint_is_looked_up_and_marked_supplied_by_the_reader(m):
    j = anchor_judge(lookup=("smith", "5:3-8"))
    use_judge(j)
    draft = "Smith teaches that its lid comes off for cleaning."
    item = dict(ITEM, where="", source=draft)
    ex = exegize(draft, m, lambda p: [item])
    g = ex.grades[0]
    assert g["grade"] == "fair restatement" and g["pinpoint_supplied"] and "supplied by the reader" in g["reason"]
    a = next(q for q in j.seen if q.kind == "anchor")
    assert "No passage is shown" in a.shown and [x[0] for x in a.lookups] == ["smith"]  # the named reference only


def test_exact_quotations_and_own_document_grades(m):
    use_judge(anchor_judge())
    draft = (f"Smith states: “{LIFT}” (Smith, 5:3-8). The specification teaches a pivoting lid (Spec. [0041]).")
    items = [{"kind": "teaches", "id": "q1", "ref": "smith", "where": "5:3-8", "quote": LIFT, "text": "",
              "source": f"Smith states: “{LIFT}” (Smith, 5:3-8)."},
             {"kind": "teaches", "id": "o1", "ref": "app", "where": "[0041]", "quote": None,
              "text": "The specification teaches a pivoting lid", "source": "The specification teaches a pivoting lid (Spec. [0041])."}]
    m.references["app"] = m.spec  # so the reader's "app" resolves to our own document
    ex = exegize(draft, m, lambda p: items)
    by = {g["id"]: g for g in ex.grades}
    assert by["q1"]["grade"] == "exact quotation" and by["q1"]["fix"] is None
    assert by["o1"]["grade"] == "own-document characterization"
    assert not [q for q in J.config.log if q["kind"] == "anchor"]  # our own document is never grounded


def test_conventional_is_flagged_by_the_guard_on_a_trigger(m):
    def j(q, lk=None):
        if q.kind == "guard":
            return Verdict(False, "calls the lid conventional", "stub")
        if q.kind == "anchor":
            return Verdict(True, "a", "stub", value=LIFT)
        return Verdict(True, "ok", "stub")
    use_judge(j)
    draft = "Smith's conventional lid comes off for cleaning (Smith, 5:3-8)."
    ex = exegize(draft, m, lambda p: [dict(ITEM, source=draft)])
    assert "conventional/well-known (guard)" in ex.grades[0]["flags"]
    assert "forbidden-statement" in {i.code for i in ex.check().errors}


def test_report_lists_defects_by_default_and_all_on_request(m):
    use_judge(anchor_judge(supports=False, reason="adds dishwasher safety"))
    draft = (f"Smith states: “{LIFT}” (Smith, 5:3-8). Smith's lid is dishwasher safe (Smith, 5:3-8).")
    items = [{"kind": "teaches", "id": "q1", "ref": "smith", "where": "5:3-8", "quote": LIFT, "text": "",
              "source": f"Smith states: “{LIFT}” (Smith, 5:3-8)."},
             dict(ITEM, id="f2", text="Smith's lid is dishwasher safe",
                  source="Smith's lid is dishwasher safe (Smith, 5:3-8).")]
    ex = exegize(draft, m, lambda p: items)
    rep = ex.report()
    assert rep.startswith("DRAFT READ FROM PROSE (estimate for a draft read from prose; all statements FOUND were "
                          "checked; reader recall not measured)")
    body, appendix = rep.split("APPENDIX")
    assert "[overstatement]" in body and "[exact quotation]" not in body and "[exact quotation]" in appendix
    assert "offered quotation: Smith states:" in body
    assert "exact quotations 1 and fair restatements 0" in rep
    full = ex.report(list="all")
    assert "APPENDIX" not in full and "[exact quotation]" in full and "[overstatement]" in full
    with pytest.raises(ValueError):
        ex.report(list="some")


def test_a_draft_read_from_prose_never_reads_compiles(m):
    use_judge(anchor_judge())
    ex = exegize(DRAFT, m, lambda p: [ITEM])
    head = str(ex.check()).splitlines()[0]
    assert "compiles" not in head and "DRAFT READ FROM PROSE" in head and "reader recall not measured" in head
    est = ex.estimate()
    assert est["label"].startswith("estimate for a draft read from prose") and est["statements_found"] == 1
    assert est["with_offered_quotations"] >= est["as_drafted"] and est["paraphrases_replaced"] == 1
    use_judge(None)
    assert "not judged" in exegize(DRAFT, m, lambda p: [ITEM]).estimate()["label"]


def test_without_a_judge_nothing_is_grounded(m):
    ex = exegize(DRAFT, m, lambda p: [ITEM])
    assert ex.grades[0]["grade"] == "not grounded" and "citation-without-quotation" in {i.code for i in ex.issues}


# ---- scheme picking: the reader is given the section's ground and only the valid schemes
def test_a_section_prompt_offers_only_the_schemes_valid_for_its_ground(m):
    rej = m.rejection("rej-103")
    p = prompt("section text", m, rej)
    assert "THE REJECTION THIS SECTION ANSWERS" in p and "rej-102" not in p
    assert "MissingElement" not in p.split("THE ONLY ARGUMENTS VALID FOR THIS GROUND")[1].split("\n")[0]
    assert "no-anticipation" not in p and "unplaced" in p
    assert set(fitting(rej)) <= set(re.findall(r"\w+", p))


def test_an_attack_that_does_not_fit_its_ground_is_an_unplaced_paragraph_not_forced(m):
    draft = "Smith does not disclose any hinge. Claim 1 is therefore not anticipated."
    items = [{"kind": "absent", "id": "a1", "ref": "Smith", "what": "any hinge", "terms": ["hinge"],
              "source": "Smith does not disclose any hinge."},
             {"kind": "attack", "rejection": "rej-103", "argument": "MissingElement", "element": "1.c", "facts": ["a1"],
              "source": "Claim 1 is therefore not anticipated."}]
    ex = exegize(draft, m, lambda p: items)
    assert len(ex.unplaced) == 1 and "MissingElement does not answer" in ex.unplaced[0]["why"]
    assert "unplaced-paragraph" in {i.code for i in ex.issues}
    rep = ex.check()
    assert "scheme-does-not-fit-ground" not in rep.codes()  # never built, so never forced
    assert "r.attack(" not in ex.code


def test_sections_are_read_one_rejection_at_a_time_and_built_into_one_response(m):
    seen = []
    s1 = "Smith does not disclose any hinge. Claim 1 is therefore not anticipated."
    s2 = f"Smith's lid lifts off: “{LIFT}”. Smith, col. 5, ll. 3–8. The combination would defeat Smith's purpose."

    def reader(p):
        seen.append(p)
        if "rej-102:" in p:
            return [{"kind": "absent", "id": "a1", "ref": "Smith", "what": "any hinge", "terms": ["hinge"],
                     "source": "Smith does not disclose any hinge."},
                    {"kind": "attack", "rejection": "rej-102", "argument": "MissingElement", "element": "1.c",
                     "facts": ["a1"], "source": "Claim 1 is therefore not anticipated."}]
        return [{"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8", "quote": LIFT,
                 "text": "Smith's lid lifts off", "source": f"Smith's lid lifts off: “{LIFT}”. Smith, col. 5, ll. 3–8."},
                {"kind": "attack", "rejection": "rej-102", "argument": "MissingElement", "element": "1.c",
                 "facts": ["a1"], "source": "The combination would defeat Smith's purpose."}]
    ex = exegize("", m, reader, sections=[("rej-102", s1), ("rej-103", s2)])
    assert len(seen) == 2 and "THE REJECTION THIS SECTION ANSWERS" in seen[0]
    assert {it["id"] for it in ex.items if it.get("id")} == {"s1_a1", "s2_f1"}
    assert len(ex.unplaced) == 1 and "in the section that answers rej-103" in ex.unplaced[0]["why"]
    assert "r.attack(rej_102, MissingElement(e1, s1_a1))" in ex.code
    assert ex.text.startswith("Smith does not disclose")


def test_the_anchor_kind_is_pinned_and_integrity():
    assert J.kind_version("anchor") == "patents-judge/0.2+anchor.1" and J.KIND_SHA256["anchor"] == J.kind_sha("anchor")
    assert J.figure_of("anchor") == J.INTEGRITY and "anchor" in J.ADDED_KINDS
    q = J.Question("anchor", "s", "t")
    assert '"value": "the exact words copied from the TEXT, or none"' in q.prompt()


def test_only_listed_kinds_are_asked(m):
    asked = []
    use_judge(lambda q: (asked.append(q.kind), Verdict(True, "ok", "stub"))[1], only={"supports", "absent"})
    r = m.respond(lambda r: good(m, r))
    rep = r.check()
    assert set(asked) <= {"supports", "absent"} and "not-judged" in rep.codes()
