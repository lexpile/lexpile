"""Lane OBJ, part A: label-first reasons with escalation (the adapter's recheck switch). No model is called: every
adapter gets a fake runner."""
import json

import pytest

from lexpile.patentprosecution.officeaction import Matter, Question, Verdict, judge as J, use_judge
from lexpile.patentprosecution.officeaction import adapters as ad
from lexpile.patentprosecution.officeaction.adapters import RunResult

SONNET, OPUS = "claude-sonnet-5-5", "claude-opus-5-5"


def envelope(text, model=SONNET):
    return json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": text,
                       "modelUsage": {model: {}}, "usage": {"input_tokens": 1, "output_tokens": 1}})


class Fake:
    """Replays answers (text, or (text, model)); records each call's argv and stdin."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.seen = []

    def __call__(self, argv, stdin, timeout):
        self.seen.append({"argv": argv, "stdin": stdin, "model": argv[argv.index("--model") + 1]})
        a = self.answers.pop(0)
        text, model = (a, argv[argv.index("--model") + 1]) if isinstance(a, str) else a
        return RunResult(0, envelope(text, model))


@pytest.fixture(autouse=True)
def no_judge():
    use_judge(None)
    yield
    use_judge(None)


Q = Question("supports", "Smith's lid is clear", "[Smith, 4:1-3] The lid 14 is molded from clear acrylic.",
             label="t")


def test_switch_is_off_by_default_and_the_plain_format_is_unchanged():
    f = Fake('{"ok": true, "reason": "clear acrylic is clear"}')
    j = ad.claude_judge(runner=f)
    assert j.recheck is False and j.prompt_version == ad.JUDGE_PROMPT
    v = j(Q)
    assert v.ok and v.recheck is None and len(f.seen) == 1
    assert f.seen[0]["stdin"] == Q.prompt() and "approve:" not in f.seen[0]["stdin"]


def test_label_first_prompt_keeps_the_kind_line_and_asks_reason_before_ok():
    plain, lf = Q.prompt(), Q.prompt(label_first=True)
    assert plain.split("\nAnswer with JSON:")[0] == lf.split("\nAnswer with JSON:")[0]  # only the answer line differs
    ans = lf.split("\nAnswer with JSON:")[1]
    assert ans.index('"reason"') < ans.index('"ok"') and "approve:" in ans and "disapprove:" in ans
    fig = Question("follows", "s", "t").prompt(label_first=True).split("Answer with JSON:")[1]
    assert fig.index('"reason"') < fig.index('"value"') < fig.index('"ok"')


def test_agreeing_label_is_final_with_one_read():
    f = Fake('{"reason": "approve: clear acrylic is clear", "ok": true}')
    j = ad.claude_judge(runner=f, recheck=True)
    assert j.prompt_version == ad.RECHECK_PROMPT
    v = j(Q)
    assert v.ok and len(f.seen) == 1 and "approve:" in f.seen[0]["stdin"]
    rc = v.recheck
    assert rc["mismatch"] is False and rc["escalated"] is False and rc["final_ok"] is True and rc["judged"]
    assert rc["reads"] == [{"model": SONNET, "label": "approve", "ok": True, "reason": "approve: clear acrylic is clear"}]


def test_disapprove_agreeing_with_false_is_a_refusal_without_escalation():
    f = Fake('{"reason": "disapprove: nothing says clear", "ok": false}')
    v = ad.claude_judge(runner=f, recheck=True)(Q)
    assert v.ok is False and len(f.seen) == 1 and not v.recheck["escalated"]


def test_mismatch_escalates_to_opus_with_the_same_prompt_and_opus_is_final():
    f = Fake('{"reason": "disapprove: acrylic need not be clear", "ok": true}',
             '{"reason": "disapprove: the text does not say clear", "ok": false}')
    v = ad.claude_judge(runner=f, recheck=True)(Q)
    assert len(f.seen) == 2 and f.seen[1]["model"] == OPUS and f.seen[1]["stdin"] == f.seen[0]["stdin"]
    assert v.ok is False and v.reason == "disapprove: the text does not say clear"
    rc = v.recheck
    assert rc["mismatch"] and rc["escalated"] and "disagrees" in rc["why"] and rc["final_ok"] is False
    assert rc["escalation"] == {"model": OPUS, "label": "disapprove", "ok": False, "mismatch": False}
    assert [r["model"] for r in rc["reads"]] == [SONNET, OPUS] and rc["reads"][0]["label"] == "disapprove"
    assert v.by.startswith(OPUS) and "escalation" in v.by


def test_opus_self_mismatch_is_not_judged_and_cached_so_reruns_are_free(tmp_path):
    f = Fake('{"reason": "approve: yes", "ok": false}', '{"reason": "approve: it is", "ok": false}')
    j = ad.claude_judge(runner=f, recheck=True)
    use_judge(j, cache=tmp_path / "c.json")
    assert J.ask(Q) is None
    assert "not judged" in J.config.last_not_judged and J.config.malformed[-1]["returned"] == "not judged"
    hit = next(iter(J.config.cache.values()))
    assert hit["not_judged"] and hit["recheck"]["judged"] is False and len(hit["recheck"]["reads"]) == 2
    assert J.ask(Q) is None and len(f.seen) == 2  # from the cache: no new call
    assert J.recheck_summary()["supports"] == {"asked": 1, "mismatch": 1, "escalated": 1, "escalation_final": 0,
                                               "not_judged": 1}


def test_missing_prefix_or_wrong_order_is_malformed_and_retried_once():
    f = Fake('{"reason": "the text says clear", "ok": true}', '{"reason": "approve: clear", "ok": true}')
    v = ad.claude_judge(runner=f, recheck=True)(Q)
    assert v.ok and len(f.seen) == 2 and "YOUR PREVIOUS ANSWER COULD NOT BE USED" in f.seen[1]["stdin"]
    f = Fake('{"ok": true, "reason": "approve: clear"}', '{"ok": true, "reason": "approve: clear"}')
    with pytest.raises(ad.ModelOutputError):
        ad.claude_judge(runner=f, recheck=True)(Q)


def test_value_kinds_carry_their_value_through_the_recheck():
    f = Fake('{"reason": "approve: it follows", "value": "follows", "ok": true}')
    v = ad.claude_judge(runner=f, recheck=True)(Question("follows", "s", "t"))
    assert v.ok and v.value == "follows" and v.recheck["reads"][0]["value"] == "follows"


def test_cache_keys_differ_by_switch():
    use_judge(ad.claude_judge(runner=Fake()))
    k_off = Q.key()
    use_judge(ad.claude_judge(runner=Fake(), recheck=True))
    k_on = Q.key()
    use_judge(ad.with_measured(ad.claude_judge(runner=Fake()), runner=Fake()))
    k_off_routed = Q.key()
    use_judge(ad.with_measured(ad.claude_judge(runner=Fake(), recheck=True), runner=Fake()))
    k_on_routed = Q.key()
    assert len({k_off, k_on, k_off_routed, k_on_routed}) == 4
    use_judge(ad.claude_judge(runner=Fake()))
    assert Q.key() == k_off  # off is exactly as before


def test_switch_on_sonnet_uses_its_own_measured_record():
    """Lane DRAFTFIX: the ET1 judge_recheck re-read (same items, switch on) is the record for supports/absent on single
    Sonnet under the switch; the switch-off records stay with the switch off."""
    use_judge(ad.claude_judge(runner=Fake()))
    off = {k: J.measured_record(k) for k in ("supports", "absent")}
    assert all(r["configuration"]["adapter_prompt"] == ad.JUDGE_PROMPT for r in off.values())
    assert J.rates("supports")["basis"] == "measured" and J.rates("absent")["basis"] == "measured"
    for j in (ad.claude_judge(runner=Fake(), recheck=True),
              ad.with_measured(ad.claude_judge(runner=Fake(), recheck=True), runner=Fake())):
        use_judge(j)
        for kind, counts in (("supports", (600, 1, 200, 0)), ("absent", (300, 0, 60, 0))):
            rec = J.measured_record(kind)
            assert rec is not None and rec["configuration"]["adapter_prompt"] == ad.RECHECK_PROMPT
            assert (rec["bad"], rec["false_accepts"], rec["sound"], rec["false_rejects"]) == counts
            assert rec["independent"] is False and rec["escalations_observed"] == 0 and "SAME" in rec["limits"]
            r = J.rates(kind)
            assert r["basis"] == "measured" and "judge_recheck" in r["source"] and J.measured_mismatch(kind) == ""
    from lexpile.patentprosecution.officeaction.response import _not_measured_why
    assert _not_measured_why("supports") == "" and _not_measured_why("guard") == ""


def test_switch_on_other_model_falls_back_and_says_why():
    use_judge(ad.claude_judge("claude-haiku-5-5", runner=Fake(), recheck=True))
    assert J.measured_record("absent") is None and J.rates("absent")["basis"] == "assumed"
    assert "recheck format is on" in J.measured_mismatch("absent")


def test_an_escalated_verdict_is_taken_at_assumed_rates(tmp_path):
    f = Fake('{"reason": "disapprove: acrylic need not be clear", "ok": true}',
             '{"reason": "approve: the text says clear acrylic", "ok": true}',
             '{"reason": "approve: clear", "ok": true}')
    use_judge(ad.claude_judge(runner=f, recheck=True), cache=tmp_path / "c.json")
    assert J.ask(Q).ok
    k_esc = J.config.last_key
    q2 = Question("supports", "Smith's lid is acrylic", Q.shown, label="t2")
    assert J.ask(q2).ok
    k_plain = J.config.last_key
    assert J.rates("supports", k_esc)["basis"] == "assumed" and "escalat" in J.rates("supports", k_esc)["assumed_because"]
    assert J.rates("supports", k_plain)["basis"] == "measured"
    use_judge(ad.claude_judge(runner=Fake(), recheck=True), cache=tmp_path / "c.json")  # from the cache: same rule
    J.ask(Q)
    assert k_esc in J.config.assumed_keys and J.rates("supports", k_esc)["basis"] == "assumed"


def test_panel_with_a_not_judged_juror_is_not_judged():
    a = ad.claude_judge(SONNET, runner=Fake('{"reason": "approve: y", "ok": true}'), recheck=True)
    b = ad.claude_judge(OPUS, runner=Fake(('{"reason": "approve: y", "ok": false}', OPUS),
                                          ('{"reason": "disapprove: n", "ok": true}', OPUS)), recheck=True)
    v = ad.panel_judge([a, b], parallel=False)(Q)
    assert v.recheck["judged"] is False and "not judged" in v.reason


def test_certificate_counts_escalations_per_kind(tmp_path):
    from pathlib import Path
    m = Matter.from_json(Path(__file__).resolve().parent.parent / "examples" / "hinge" / "matter.json")
    answers = iter(['{"reason": "disapprove: odd", "ok": true}'] + ['{"reason": "approve: fine", "ok": true}'] * 200)
    runner = lambda argv, stdin, timeout: RunResult(0, envelope(next(answers), argv[argv.index("--model") + 1]))
    use_judge(ad.claude_judge(runner=runner, recheck=True), strict=False)
    J.ask(Question("supports", "x", "y"))
    k1 = J.config.last_key
    J.ask(Question("guard", "", "a sentence"))
    k2 = J.config.last_key
    r = m.respond(name="t")
    r.extra_keys = [k1, k2]  # lane REVIEW: a certificate counts only its own response's judgments
    cert = r.certificate("draft")
    rc = cert["judge"]["recheck"]
    assert rc["on"] and rc["format"] == ad.RECHECK_PROMPT and rc["escalation_model"] == OPUS
    assert rc["by_kind"]["supports"]["escalated"] == 1 and rc["by_kind"]["guard"]["escalated"] == 0
