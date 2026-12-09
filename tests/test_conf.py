"""Lane CONF (8 December 2026): two confidence figures, never multiplied together; integrity gates compiling;
persuasion is scored advice; the integrity figure is P(no bad item | all accepted) (ET1); facts are quotations.
Lane GATE (ruling of 9 December 2026): integrity refusals still block, but the estimate is figured per rejection,
for other matters and for the whole paper, and a figure under 0.99 is advice (integrity-estimate-low) unless
check(enforce_estimate=True) restores the whole-paper gate.

Operator: "there needs to be two different confidence levels. There is a confidence that all citations are good and
that we did not characterize our own specification or claims. Then there is the confidence that the arguments will
actually carry the day/ that the Examiner will agree with us." "integrity must be high around 99% to compile."
"We should always be quoting."
"""
from __future__ import annotations

from pathlib import Path

import pytest

import lexpile.patentprosecution.officeaction
from lexpile.patentprosecution.officeaction import Absent, DefeatsReference, Matter, MissingElement, Teaches, Verdict, use_judge
from lexpile.patentprosecution.officeaction import facts as F
from lexpile.patentprosecution.officeaction import judge
from lexpile.patentprosecution.officeaction import response as R

ROOT = Path(__file__).parent.parent
MATTER = ROOT / "examples" / "hinge" / "matter.json"
I, P = judge.INTEGRITY, judge.PERSUASION
LIFT = "the lid 14 is lifted off the base 10 for cleaning"


@pytest.fixture(autouse=True)
def clean():
    use_judge(None)
    yield
    use_judge(None)


@pytest.fixture
def m():
    return Matter.from_json(MATTER)


def yes(q, lookup=None):
    return Verdict(True, "ok", "stub")


def saying(**no):
    def j(q):
        return Verdict(q.kind not in no, no.get(q.kind, "ok"), "stub")
    return j


def good(m, r):
    smith = m.references["smith"]
    no_hinge = Absent(smith, "any hinge or other pivotal coupling between the lid and the base", terms=("hinge", "pivot"))
    lifts = Teaches(smith.cite(LIFT, "5:3-8"))  # the fact is the quotation
    r.attack(m.rejection("rej-102"), MissingElement(m.claims[1].element("hinge"), no_hinge))
    r.attack(m.rejection("rej-103"), DefeatsReference(lifts))


MEASURED = {k: lexpile.patentprosecution.officeaction.TrackRecord(1000, 0, "test record, not a study", rejected=1000, false_rejects=0)
            for k in judge.KINDS}


def q_of(pi, a, b):
    return pi * a / (pi * a + (1 - pi) * (1 - b))


# ------------------------------------------------------------------ the kind table
def test_every_kind_is_assigned_one_figure_with_a_reason():
    assert set(judge.KIND_FIGURE) == set(judge.KINDS)
    for kind, (fig, why) in judge.KIND_FIGURE.items():
        assert fig in (I, P) and why and "\n" not in why, kind
    assert set(judge.OPEN_FIGURE_ROWS) <= set(judge.KINDS)
    for kind in ("supports", "absent", "absence-hit", "figure", "matches", "described", "guard", "defines"):
        assert judge.figure_of(kind) == I, kind
    for kind in ("sufficient", "combination", "rationale-gap", "claimed", "differs", "engages", "cures", "relevant",
                 "corresponds"):
        assert judge.figure_of(kind) == P, kind


def test_the_table_is_printed_for_the_operator_row_by_row():
    for path in (ROOT / "docs" / "OFFICEACTION.md", ROOT / "lanes" / "CONF" / "NOTES-CONF.md"):
        if not path.exists():  # development notes are not part of the public tree
            assert path.parent.parent.name == "lanes"
            continue
        text = path.read_text(encoding="utf-8")
        for kind, (fig, why) in judge.KIND_FIGURE.items():
            assert f"| `{kind}` | {fig} | {why} |" in text, (path.name, kind)


# ------------------------------------------------------------------ quoting: the fact is the quotation
def test_a_quoted_fact_asks_no_judge_and_is_exact(m):
    use_judge(yes)
    t = Teaches(m.references["smith"].cite(LIFT, "5:3-8"))
    assert t.judgment is None and t.is_quotation and t.text == f"Smith states: “{LIFT}”"
    assert not [j for j in judge.config.log if j["kind"] == "supports"]
    rep = m.respond(lambda r: good(m, r)).check()
    assert rep.confidence["exact_checks"]["exact"] >= 1
    assert "supports" not in rep.confidence["response"][I]["by_kind"]


def test_own_document_paraphrase_is_refused_and_never_asked(m):
    use_judge(yes)
    t = Teaches(m.spec.cite("defines a pivot axis A", "[0041]"), "The specification teaches a pivoting lid")
    assert t.own_document and t.paraphrase and t.judgment is None  # not asked: no setting would let it pass

    def s(r):
        good(m, r)
        r.attacks[-1] = (r.attacks[-1][0], DefeatsReference(t))
    rep = m.respond(s).check()
    hit = [i for i in rep.errors if i.code == "own-document-paraphrase"]
    assert hit and hit[0].figure == I and "own specification or claims" in hit[0].message
    q = Teaches(m.spec.cite("defines a pivot axis A", "[0041]"))
    assert q.own_document and q.is_quotation and q.judgment is None


def test_prior_art_paraphrase_is_allowed_and_judged_by_supports(m):
    use_judge(yes)
    smith = m.references["smith"]
    t = Teaches(smith.cite(LIFT, "5:3-8"), "Smith's lid comes off for cleaning")
    assert t.paraphrase and not t.own_document and t.judgment and t.status == "hunch"
    q = next(j for j in judge.config.log if j["kind"] == "supports")
    assert "advocate" in judge.KINDS["supports"] and judge.kind_version("supports") == "patents-judge/0.2+supports.2"

    def s(r):
        good(m, r)
        r.attacks[-1] = (r.attacks[-1][0], DefeatsReference(t))
    rep = m.respond(s).check()
    assert not [i for i in rep.errors if i.code in ("not-a-quotation", "own-document-paraphrase")], str(rep)
    i = rep.confidence["response"][I]
    assert i["by_kind"].get("supports") == 1 and q["key"]
    fx = rep.confidence["facts"]
    assert fx["paraphrased_and_judged"] == 1 and fx["price"][0]["q"] > 0
    # the two integrity figures: as it is, and as if every paraphrase were its quotation (the price of paraphrase)
    assert fx["integrity_if_every_paraphrase_were_its_quotation"] > fx["integrity_as_is"]
    assert "if every paraphrase were its quotation" in str(rep)


def test_an_elided_quotation_of_prior_art_is_classed_not_refused(m):
    use_judge(yes)
    smith = m.references["smith"]
    t = Teaches(smith.cite("the lid 14 ... for cleaning", "5:3-8"))
    assert any(a.startswith("an elision") for a in t.cite.allowances) and t.judgment is None

    def s(r):
        good(m, r)
        r.attacks[-1] = (r.attacks[-1][0], DefeatsReference(t))
    rep = m.respond(s).check(integrity_threshold=None)
    assert "altered-quotation" not in rep.codes()
    assert rep.confidence["response"][I]["allowance_classes"] == {"elided quotation": 1}
    assert rep.confidence["exact_checks"]["allowance_classes"] == {"elided quotation": 1}


def test_a_fact_keeps_the_key_its_verdict_is_stored_under_when_a_record_is_installed(m):
    """Before lane CONF a fact kept q.key() of its question; with a record installed ask() adds the look-up index, so
    the fact's key missed the cache and the confidence figures silently left the judgment out."""
    from lexpile.patentprosecution.officeaction import use_record
    use_record(m.record)
    try:
        use_judge(yes)
        t = Teaches(m.references["smith"].cite(LIFT, "5:3-8"), "Smith's lid comes off for cleaning")
        assert t.judgment in judge.config.cache and judge.config.cache[t.judgment]["question"]["lookups"]
    finally:
        use_record(None)


def test_exegize_counts_citations_without_quotation(m):
    import json as _json
    from lexpile.patentprosecution.officeaction import exegize
    draft = "Smith teaches that its lid is lifted off for cleaning (Smith, 5:3-8)."
    items = [{"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8", "quote": None,
              "text": "Smith's lid is lifted off for cleaning", "source": draft}]
    ex = exegize(draft, m, lambda prompt: _json.dumps(items))
    hit = [i for i in ex.issues if i.code == "citation-without-quotation"]
    assert hit and hit[0].message.startswith("1 of 1")
    assert ex.response.source == "exegized attorney draft"


def test_prose_keeps_fact_sentences_word_for_word(m):
    from lexpile.patentprosecution.officeaction.prose import _protected
    para = f"Smith states: “{LIFT}”. ⟦Smith, col. 5, ll. 3–8⟧ The argument follows."
    assert f"Smith states: “{LIFT}”" in _protected(para)


# ------------------------------------------------------------------ the integrity arithmetic (ET1)
def test_q_is_the_residual_defect_rate_and_the_figure_is_the_product_of_one_minus_q(m):
    use_judge(yes)
    rep = m.respond(lambda r: good(m, r)).check()
    i = rep.confidence["response"][I]
    q_absent = q_of(0.05, 0.02, 0.05)
    assert abs(R.residual(0.05, 0.02, 0.05) - q_absent) < 1e-12 and q_absent == pytest.approx(0.00111, abs=1e-5)
    n = i["judgments"]
    assert n >= 1 and i["prior_bad"] == 0.05 and i["prior_bad_status"] == "assumed"
    assert i["all_correct"] == round((1 - q_absent) ** n, 4)
    assert i["expected_undetected_defects"] == round(q_absent * n, 4)
    assert i["catch_all_if_all_bad"] == round(0.98 ** n, 4)  # the old product: a diagnostic, not the confidence
    assert i["q_by_kind"]["absent"]["q"] == pytest.approx(q_absent, abs=1e-6)


def test_prior_bad_per_source_moves_the_figure(m):
    use_judge(yes)
    r = m.respond(lambda r: good(m, r))
    base = r.check().confidence["response"][I]["all_correct"]
    r.set_prior_bad(0.5, source="generator")
    i = r.check().confidence["response"][I]
    assert i["prior_bad"] == 0.5 and i["all_correct"] < base and r.check().confidence["source"] == "generator"
    with pytest.raises(ValueError):
        r.set_prior_bad(2)


def test_enforced_gate_on_q_refuses_below_threshold_and_names_the_costliest(m):
    # the 8 Dec rule, kept behind check(enforce_estimate=True) for when rates are measured (lane GATE)
    use_judge(yes, assume={k: 0.2 for k in judge.KINDS})
    r = m.respond(lambda r: good(m, r)).set_prior_bad(0.5)
    rep = r.check(enforce_estimate=True)
    hit = [i for i in rep.errors if i.code == "integrity-below-threshold"]
    assert len(hit) == 1 and hit[0].figure == I and rep.errors == hit, str(rep)
    assert "below 0.99" in hit[0].message and "absent 1 x q" in hit[0].message
    assert rep.confidence["gate"]["compared"] == "integrity P(no bad item | all accepted)"
    assert rep.confidence["gate"]["enforced"] and rep.confidence["gate"]["estimate_role"] == "gate"
    assert "ENFORCED" in str(rep) and "below the enforced threshold" in str(rep).splitlines()[0]
    assert R.ESTIMATE_LOW not in rep.codes()  # enforced: the error, not the advisory
    assert r.check(integrity_threshold=0.5, enforce_estimate=True).ok
    assert r.check(integrity_threshold=None, enforce_estimate=True).ok
    with pytest.raises(lexpile.patentprosecution.officeaction.DoesNotCompile):
        r.compile(enforce_estimate=True)
    cert = r.certificate("draft", enforce_estimate=True)
    assert not cert["compiles"] and "(enforced)" in cert["gate"]["rule"]


def test_estimate_under_threshold_is_advice_per_bucket_not_an_error(m):
    # operator ruling 9 Dec 2026: the estimate is figured per rejection, for other matters and for the whole paper;
    # a figure under 0.99 is advice with a stable code, and compiling is not blocked by it
    use_judge(yes, assume={k: 0.2 for k in judge.KINDS})
    r = m.respond(lambda r: good(m, r)).set_prior_bad(0.5)
    rep = r.check()
    assert rep.ok and not rep.errors, str(rep)
    assert "integrity-below-threshold" not in rep.codes()
    low = rep.estimate_advisories
    assert low and all(i.severity == "advice" and i.figure == I for i in low)
    g = rep.confidence["gate"]
    assert g["enforced"] is False and g["estimate_role"] == "advisory" and "2026-12-09" in g["ruling"]
    est = g["estimate"]
    assert set(est["rejections"]) == {"rej-102", "rej-103"} and "other" in est and est["whole"]["all_correct"] < 0.99
    assert est["rejections"]["rej-102"]["by_kind"]["absent"] == {"n": 1, "basis": "assumed"}
    buckets = {a["bucket"] for a in g["advisories"]}
    assert "whole" in buckets and "rej-102" in buckets
    a = next(a for a in g["advisories"] if a["bucket"] == "rej-102")
    assert a["code"] == R.ESTIMATE_LOW and a["threshold"] == 0.99 and a["counts"]["assumed"] >= 1
    rej_issue = next(i for i in low if i.rejection == "rej-102")
    assert "advisory, not a compile condition" in rej_issue.message and "absent 1 assumed" in rej_issue.message
    head = str(rep).splitlines()[0]
    assert "compiles (integrity estimate on assumed rates: advisory, not a compile condition)" in head
    assert f"{len(low)} integrity estimate advisory note" in head and "0 persuasion advice" in head
    assert "INTEGRITY ESTIMATE (advisory, not a compile condition; ruling 2026-12-09)" in str(rep)
    assert "rej-102 " in str(rep).splitlines()[1] and "other nothing estimated" in str(rep).splitlines()[1]
    doc = r.compile()  # not refused
    ie = doc["metadata"]["confidence"]["integrity_estimate"]
    assert ie["role"] == "advisory" and ie["threshold"] == 0.99 and set(ie["rejections"]) == {"rej-102", "rej-103"}
    assert ie["whole"]["all_correct"] == est["whole"]["all_correct"] and ie["advisories"]
    cert = r.certificate("draft")
    assert cert["compiles"] and "advisory" in cert["gate"]["rule"] and cert["gate"]["estimate_role"] == "advisory"
    assert cert["gate"]["estimate"]["rejections"]["rej-103"]["all_correct"] is not None
    assert not r.check(integrity_threshold=None).estimate_advisories  # no threshold, no advisory


def test_estimate_buckets_put_amendment_support_in_other(m):
    use_judge(yes)
    plain = m.respond(lambda r: good(m, r)).check().confidence["gate"]["estimate"]
    assert plain["other"]["judgments"] == 0

    def s(r):
        good(m, r)
        r.amend(1, add="wherein the hinge defines a pivot axis",
                support=m.spec.cite("The hinge 16 defines a pivot axis A", "[0041]"))
    rep = m.respond(s).check()
    est = rep.confidence["gate"]["estimate"]
    assert est["other"]["by_kind"].get("described", {}).get("n") == 1, est["other"]
    assert all("described" not in x["by_kind"] for x in est["rejections"].values())
    assert sum(x["judgments"] for x in est["rejections"].values()) + est["other"]["judgments"] >= est["whole"]["judgments"]


def test_status_wording_and_the_require_measured_switch(m):
    use_judge(yes)
    r = m.respond(lambda r: good(m, r))
    rep = r.check()
    head = str(rep).splitlines()[0]
    assert rep.ok and head.split(": ", 1)[1].startswith(
        "compiles (integrity estimate on assumed rates: advisory, not a compile condition)")
    assert R.NOT_MEASURED in str(rep) and rep.confidence["gate"]["status"] == R.NOT_MEASURED
    assert "integrity-not-measured" in r.check(require_measured=True).codes()
    use_judge(yes, records=MEASURED)
    r.set_prior_bad(0.05, status="measured")
    rep = r.check(require_measured=True)
    assert rep.ok and rep.measured and str(rep).splitlines()[0].split(": ", 1)[1].startswith(
        "compiles (integrity estimate on measured rates: advisory, not a compile condition)")
    assert str(r.check(require_measured=True, enforce_estimate=True)).splitlines()[0].split(": ", 1)[1].startswith(
        "compiles (integrity estimate on measured rates, at or above the enforced 0.99)")
    use_judge(None)
    text = str(m.respond(lambda r: good(m, r)).check())
    assert "compiles (no model judgments were made)" in text.splitlines()[0] and "INTEGRITY ESTIMATE" not in text


def test_a_panel_uses_its_joint_rate_never_a_product():
    def panel(q, lookup=None):
        return Verdict(True, "ok", "stub")
    panel.judges, panel.rule = [yes, yes], "all"
    use_judge(panel)
    r = judge.rates("supports")
    assert r["false_accept"] == 0.02 and r["panel"] == 2 and "no independence credit" in r["joint"]
    use_judge(panel, joint_false_accept={"supports": 0.004})
    r = judge.rates("supports")
    assert r["false_accept"] == 0.004 and r["joint"] == "supplied joint rate"


def test_attempts_raise_a_and_a_pass_after_a_refusal_is_noted(m):
    if True:  # a prior-art paraphrase is judged by `supports`, so it can be refused and reworded
        smith = m.references["smith"]
        use_judge(lambda q: Verdict("comes off" in q.statement or q.kind != "supports", "stub", "stub"), strict=False)
        Teaches(smith.cite(LIFT, "5:3-8"), "Smith's lid is welded on")  # refused
        t = Teaches(smith.cite(LIFT, "5:3-8"), "Smith's lid comes off for cleaning")  # reworded, passes

        def s(r):
            good(m, r)
            r.attacks[-1] = (r.attacks[-1][0], DefeatsReference(t))
        r = m.respond(s)
        rep = r.check(integrity_threshold=None)
        assert "reworded-after-refusal" in rep.codes()
        i = rep.confidence["response"][I]
        assert i["q_by_kind"]["supports"]["reworded_attempts"] == 1
        assert i["q_by_kind"]["supports"]["q"] == pytest.approx(q_of(0.05, 1 - 0.98 ** 2, 0.05), abs=1e-6)
        r.set_attempts(t, 4)
        i = r.check(integrity_threshold=None).confidence["response"][I]
        assert i["q_by_kind"]["supports"]["q"] == pytest.approx(q_of(0.05, 1 - 0.98 ** 4, 0.05), abs=1e-6)


def test_extraction_recall(m):
    use_judge(yes)
    r = m.respond(lambda r: good(m, r))
    assert r.check().confidence["extraction"]["recall"] == 1.0
    r.stages.append(lexpile.patentprosecution.officeaction.StageRecord("draft-reading", by="reader"))
    e = r.check().confidence["extraction"]
    assert e["recall"] is None and "citation recall not measured" in e["status"]


# ------------------------------------------------------------------ persuasion
def test_persuasion_prior_slot_is_shown_beside_the_judge_score_uncombined(m):
    use_judge(yes)
    r = m.respond(lambda r: good(m, r))
    rep = r.check()
    p = rep.confidence["response"][P]
    assert p["judge_only"] and p["base_rate"] is None and p["label"] == "judge only; no base rate set"
    assert "PERSUASION (judge only; no base rate set; truth label: the examiner's next action)" in str(rep)
    r.set_base_rate({"p_reject_next": 0.6, "posture": {"action_type": "non-final", "reply_kind": "argument",
                                                       "after_final": False}, "n_examiner": 120, "source": "study"})
    c = r.check().confidence
    p = c["response"][P]
    assert p["prior_p_reject_next"] == 0.6 and p["combined"] is None and p["combination"]["c1"] is None
    assert p["base_rate"]["unit"] == "independent claim rejected in next action"
    r.set_base_rate({"p_reject_next": 0.3}, rejection="rej-103")
    c = r.check().confidence
    assert c["rejections"]["rej-103"][P]["prior_p_reject_next"] == 0.3
    with pytest.raises(ValueError):
        r.set_base_rate(0.4)
    with pytest.raises(ValueError):
        r.set_base_rate({"p_reject_next": 1.5})


def test_persuasion_refusal_is_scored_advice_and_does_not_stop_compiling(m):
    use_judge(saying(sufficient="the premises do not make it out"))
    r = m.respond(lambda r: good(m, r))
    rep = r.check()
    adv = [i for i in rep.advice if i.code == "insufficient-argument"]
    assert rep.ok and adv and all(i.figure == P for i in adv), str(rep)
    assert all(s.overcome for s in rep.standing)
    p = rep.confidence["response"][P]
    assert p["refused"] == len(adv) and p["all_correct"] <= 0.05 ** len(adv)
    # lane INFER: the score is per rejection; the all-correct product is a diagnostic only
    assert rep.scores["persuasiveness"]["all_correct_product_diagnostic"] == p["all_correct"]
    view = rep.confidence["persuasion_by_rejection"]
    assert set(view["counts"]["answered-doubtful"]) == {"rej-102", "rej-103"}
    assert rep.scores["persuasiveness"]["score"] == view["weakest"]["estimate"] <= 0.05
    assert "advice  insufficient-argument" in str(rep)
    assert r.check("file").advice


def test_strict_switch_restores_persuasion_as_a_gate(m):
    use_judge(saying(sufficient="the premises do not make it out"))
    rep = m.respond(lambda r: good(m, r)).check(persuasion="gate")
    assert not rep.ok and any(i.code == "insufficient-argument" and i.severity == "error" for i in rep.errors)
    assert rep.errors_by_figure()[I] == 0 and "integrity errors 0: none" in str(rep).splitlines()[0]
    with pytest.raises(ValueError):
        m.respond(lambda r: good(m, r)).check(persuasion="maybe")


# ------------------------------------------------------------------ errors carry their figure
def test_issues_and_refusals_carry_their_figure_and_the_report_groups_them(m):
    use_judge(saying(absent="the reference shows a pivot", relevant="beside the point"), strict=False)
    r = m.respond(lambda r: good(m, r))
    rep = r.check()
    assert any(i.code == "not-supported" and i.figure == I and i.severity == "error" for i in rep.errors), str(rep)
    assert any(i.kind == "relevant" and i.figure == P and i.severity == "advice" for i in rep.issues), str(rep)
    for x in rep.confidence["refusals"]:
        assert x["figure"] == judge.figure_of(x["kind"])
    text = str(rep)
    assert "  integrity (" in text and "  persuasion (" in text
    cert = r.certificate("draft")
    assert all(x["figure"] in (I, P) for x in cert["issues"])
    assert cert["kind_figures"]["same-passage"]["open"] is True


def test_codes_without_a_kind_have_a_figure():
    assert R.Issue("rejection-unanswered", "error", "x").figure == P
    assert R.Issue("claim-still-rejected", "error", "x").figure == P
    assert R.Issue("quote-not-found", "error", "x").figure == I
    assert R.Issue("not-a-quotation", "error", "x").figure == I
    assert R.Issue("forbidden-statement", "error", "x", kind="guard").figure == I
    assert R.Issue("not-judged", "info", "x", kind="sufficient").figure == P
    assert R.Issue("some-new-code", "error", "x").figure == I  # unlisted: unsound until assigned


# ------------------------------------------------------------------ the scores
def test_score_slots_robustness_and_assertiveness_are_deferred(m):
    use_judge(yes)
    r = m.respond(lambda r: good(m, r))
    rep = r.check()
    for name in ("robustness", "assertiveness"):
        assert rep.scores[name]["score"] is None and rep.scores[name]["status"] == "not estimated (deferred)"
    assert rep.scores["persuasiveness"]["truth_label"] == "the examiner's next action"
    assert r.certificate("draft")["scores"]["robustness"]["status"] == "not estimated (deferred)"
    c = r.compile()["metadata"]["confidence"]
    assert c["scores"]["assertiveness"]["status"] == "not estimated (deferred)"
    assert c["integrity"]["measured_status"] == R.NOT_MEASURED and c["persuasion"]["combined"] is None
    row = lexpile.patentprosecution.officeaction.compare([r])[0]
    assert {"integrity (estimate)", "persuasiveness", "robustness", "assertiveness"} <= set(row)
    assert row["integrity (estimate)"].endswith("(advisory)")
    assert row["robustness"] == row["assertiveness"] == "not estimated (deferred)"


# ------------------------------------------------------------------ the guard: documents of record
def test_guard_rubric_names_the_document_fault_and_is_pinned():
    spec = R.GUARD_RUBRIC[-1]
    assert "applicant's own" in spec and "quoted above, does not disclose" in spec and "[0045]" in spec
    assert "Restating a prior-art reference or the Office Action" in spec  # lane INFER: guard.4
    v = judge.kind_version("guard")
    assert v == "patents-judge/0.2+guard.4"
    assert R.GUARD_RUBRIC_SHA256[v] == R.guard_rubric_sha()
    assert judge.kind_version("sufficient") == judge.PROMPT_VERSION
    assert judge.KINDS_SHA256[judge.PROMPT_VERSION] == judge.kinds_sha()


def _reader(q, lookup=None):
    """A stub standing in for a model reading the rubric: refuses a gloss on the specification, passes quoting and
    pointing. It tests the plumbing (which sentences reach the guard, what a refusal becomes), not a model."""
    if q.kind == "guard":
        gloss = any(w in q.shown for w in ("teaches the skilled person", "is directed to"))
        return Verdict(not gloss, "characterizes the specification" if gloss else "ok", "stub")
    return Verdict(True, "ok", "stub")


@pytest.mark.parametrize("sentence,refused", [
    ("The specification states: “the lid 14 is joined to the base 10 by a hinge 16” ([0041]).", False),
    ("The specification describes a hinge 16 at [0041].", False),
    ("The specification teaches the skilled person that any pivot would serve.", True),
    ("The specification is directed to a lid that never comes off.", True),
])
def test_guard_on_sentences_about_our_specification(m, sentence, refused):
    use_judge(_reader)
    m.findings = [lexpile.patentprosecution.officeaction.Finding("F1", "112f-interpretation", "the means for latching invokes 112(f)", [1])]
    rep = m.respond(lambda r: (good(m, r), r.address("F1", sentence))).check()
    hit = [i for i in rep.errors if i.code == "forbidden-statement"]
    assert bool(hit) is refused, str(rep)
    assert next(j for j in judge.config.log if j["kind"] == "guard" and j["shown"] == sentence)["key"]
    if refused:
        assert hit[0].figure == I and hit[0].kind == "guard"


def test_template_sentences_from_checked_facts_never_reach_the_guard(m):
    use_judge(_reader)
    rep = m.respond(lambda r: good(m, r)).check()
    shown = [j["shown"] for j in judge.config.log if j["kind"] == "guard"]
    assert not any(s.startswith(("Claim ", "The specification states")) or " states: “" in s for s in shown)
    assert rep.ok, str(rep)
