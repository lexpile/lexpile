"""Tests for lexpile.patentprosecution.officeaction.adapters. No model is called: every adapter gets a fake runner."""
import json
import os
import sys
from pathlib import Path

import pytest

from lexpile.patentprosecution.officeaction import Matter, Question, Verdict, judge as _judge, use_judge
from lexpile.patentprosecution.officeaction import adapters as ad
from lexpile.patentprosecution.officeaction.adapters import RunResult

HERE = Path(__file__).resolve().parent.parent
HINGE = HERE / "examples" / "hinge"
LEXPILE_SRC = Path("lexpile-0.2-src")


def envelope(text, model="claude-sonnet-5-5", **extra):
    return json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": text,
                       "modelUsage": {model: {}}, "usage": {"input_tokens": 1, "output_tokens": 1}, **extra})


class Fake:
    """A runner that replays answers and records exactly what it was given."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.seen = []

    def __call__(self, argv, stdin, timeout):
        self.seen.append({"argv": argv, "stdin": stdin, "timeout": timeout})
        a = self.answers.pop(0)
        return a if isinstance(a, RunResult) else RunResult(0, envelope(a) if isinstance(a, str) else envelope(*a))


@pytest.fixture(autouse=True)
def no_judge():
    use_judge(None)
    yield
    use_judge(None)


Q = Question("supports", "Smith's lid is clear", "The lid 14 is molded from clear acrylic.", label="SECRET-LABEL")


# ---------------------------------------------------------------- the CLI line
def test_cli_argv_has_no_tools_and_no_outside_config():
    a = ad.cli_argv("claude-sonnet-5-5", "SYS")
    assert a[1] == "-p" and a[a.index("--model") + 1] == "claude-sonnet-5-5"
    assert a[a.index("--output-format") + 1] == "json"
    assert a[a.index("--tools") + 1] == ""
    assert "--strict-mcp-config" in a and "--no-session-persistence" in a
    assert a[a.index("--setting-sources") + 1] == ""
    assert a[a.index("--system-prompt") + 1] == "SYS"


def test_child_env_strips_keys(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("OPENAI_API_KEY", "y")
    monkeypatch.setenv("CLAUDECODE", "1")
    env = ad.child_env()
    assert "ANTHROPIC_API_KEY" not in env and "OPENAI_API_KEY" not in env and "CLAUDECODE" not in env


def test_extract_json_variants():
    assert ad.extract_json('{"ok": true}') == {"ok": True}
    assert ad.extract_json('```json\n{"ok": false, "reason": "r"}\n```') == {"ok": False, "reason": "r"}
    assert ad.extract_json('Here: {"ok": true, "reason": "x"} done') == {"ok": True, "reason": "x"}
    assert ad.extract_json('[{"kind": "a"}]') == [{"kind": "a"}]
    with pytest.raises(ValueError):
        ad.extract_json("no json here")


# ---------------------------------------------------------------- judge
def test_judge_pass_and_by():
    f = Fake('{"ok": true, "reason": "clear acrylic is clear"}')
    v = ad.claude_judge(runner=f)(Q)
    assert v.ok and v.reason == "clear acrylic is clear"
    assert v.by == f"claude-sonnet-5-5 {ad.JUDGE_PROMPT}"


def test_judge_sees_only_statement_shown_rubric():
    q = Question("sufficient", "STATEMENT-X", "SHOWN-Y", ("RUBRIC-Z",), label="SECRET-LABEL")
    f = Fake('{"ok": false, "reason": "r"}')
    ad.claude_judge(runner=f)(q)
    call = f.seen[0]
    assert call["stdin"] == q.prompt()  # the question's own prompt, nothing added
    assert "STATEMENT-X" in call["stdin"] and "SHOWN-Y" in call["stdin"] and "RUBRIC-Z" in call["stdin"]
    blob = json.dumps(call["argv"]) + call["stdin"]
    assert "SECRET-LABEL" not in blob  # the label is for the log, never shown
    # the only other content is the fixed system framing, and no tools
    sp = call["argv"][call["argv"].index("--system-prompt") + 1]
    assert sp == ad.JUDGE_SYSTEM
    assert call["argv"][call["argv"].index("--tools") + 1] == ""


def test_judge_unknown_kind_still_asked():
    q = Question("term-hit-disclosure", "S", "T")
    f = Fake('{"ok": true, "reason": "r"}')
    v = ad.claude_judge(runner=f)(q)
    assert v.ok and "term-hit-disclosure" in f.seen[0]["stdin"] and "S" in f.seen[0]["stdin"]


def test_judge_routes_by_kind():
    f = Fake(('{"ok": true, "reason": "r"}', "claude-opus-5-5"), '{"ok": true, "reason": "r"}')
    j = ad.claude_judge("claude-sonnet-5-5", models={"sufficient": "claude-opus-5-5"}, runner=f)
    v1 = j(Question("sufficient", "a", "b"))
    v2 = j(Question("supports", "a", "b"))
    assert f.seen[0]["argv"][f.seen[0]["argv"].index("--model") + 1] == "claude-opus-5-5"
    assert f.seen[1]["argv"][f.seen[1]["argv"].index("--model") + 1] == "claude-sonnet-5-5"
    assert v1.by.startswith("claude-opus-5-5") and v2.by.startswith("claude-sonnet-5-5")


def test_judge_retries_once_then_parses():
    f = Fake("I think it is supported.", '{"ok": true, "reason": "r"}')
    v = ad.claude_judge(runner=f)(Q)
    assert v.ok and "(retried)" in v.by and len(f.seen) == 2
    assert "COULD NOT BE USED" in f.seen[1]["stdin"]


@pytest.mark.parametrize("bad", ["yes", '{"ok": "true", "reason": "r"}', '{"reason": "r"}', '[true]'])
def test_judge_unparseable_never_passes(bad):
    f = Fake(bad, bad)
    with pytest.raises(ad.ModelOutputError):
        ad.claude_judge(runner=f)(Q)
    assert len(f.seen) == 2


def test_judge_cli_error_raises():
    f = Fake(RunResult(1, "", "boom"))
    with pytest.raises(ad.ModelError):
        ad.claude_judge(runner=f)(Q)
    f = Fake(RunResult(0, json.dumps({"is_error": True, "subtype": "error", "result": "Usage limit reached"})))
    with pytest.raises(ad.ModelLimited):
        ad.claude_judge(runner=f)(Q)
    f = Fake(RunResult(-1, "", "", timed_out=True))
    with pytest.raises(ad.ModelError, match="timed out"):
        ad.claude_judge(runner=f)(Q)


def test_judge_installed_failure_raises_not_supported():
    """A real fact built with a failing judge is refused, as with any judge."""
    from lexpile.patentprosecution.officeaction import NotSupported, Teaches
    m = Matter.from_json(HINGE / "matter.json")
    use_judge(ad.claude_judge(runner=Fake('{"ok": false, "reason": "the passage says nothing of a hinge"}')))
    with pytest.raises(NotSupported):
        Teaches(m.references["smith"].cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"),
                "Smith's lid is hinged")


def test_judge_parse_failure_during_build_is_not_a_pass():
    from lexpile.patentprosecution.officeaction import Teaches
    m = Matter.from_json(HINGE / "matter.json")
    use_judge(ad.claude_judge(runner=Fake("garbage", "garbage")))
    with pytest.raises(ad.ModelOutputError):
        Teaches(m.references["smith"].cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"),
                "Smith's lid is lifted off")
    assert not _judge.config.cache  # nothing cached


# ---------------------------------------------------------------- panel
def _stub(ok, by):
    return lambda q: Verdict(ok, f"{by} says {ok}", by)


def test_panel_all_and_split_reason():
    v = ad.panel_judge([_stub(True, "a"), _stub(False, "b")])(Q)
    assert not v.ok and "SPLIT 1/2" in v.reason and "a says True" in v.reason and "b says False" in v.reason
    assert v.by == "panel(all): a + b"
    assert ad.panel_judge([_stub(True, "a"), _stub(True, "b")])(Q).ok


def test_panel_majority():
    assert ad.panel_judge([_stub(True, "a"), _stub(True, "b"), _stub(False, "c")], rule="majority")(Q).ok
    assert not ad.panel_judge([_stub(True, "a"), _stub(False, "b")], rule="majority")(Q).ok


def test_panel_juror_error_raises():
    def boom(q):
        raise ad.ModelOutputError("x")
    with pytest.raises(ad.ModelOutputError):
        ad.panel_judge([_stub(True, "a"), boom])(Q)


# ---------------------------------------------------------------- prefetch
def test_prefetch_fills_cache_and_ask_hits_it():
    calls = []

    def j(q):
        calls.append(q.statement)
        return Verdict(True, "fine", "stub")

    use_judge(j)
    qs = [Question("supports", f"s{i}", "t") for i in range(6)] + [Question("supports", "s0", "t")]
    out = ad.prefetch(qs, workers=4)
    assert len(out) == 6 and len(calls) == 6
    v = _judge.ask(Question("supports", "s3", "t"))
    assert v.ok and len(calls) == 6  # a cache hit


def test_prefetch_errors_are_not_cached():
    def j(q):
        raise ad.ModelOutputError("bad")
    use_judge(j)
    out = ad.prefetch([Question("supports", "s", "t")], j)
    assert isinstance(list(out.values())[0], ad.ModelOutputError)
    assert not _judge.config.cache


def test_recorder_collects_questions_of_a_response():
    sys.path.insert(0, str(HERE / "examples"))
    rec = ad.Recorder()
    use_judge(rec)
    import importlib
    import hinge_response
    importlib.reload(hinge_response)
    hinge_response.r.check()
    kinds = [q.kind for q in rec.questions]
    assert kinds.count("supports") == 3 and kinds.count("absent") == 1 and kinds.count("sufficient") == 2


# ---------------------------------------------------------------- reader and writer
def test_reader_parses_and_retries():
    items = (HINGE / "draft.items.json").read_text(encoding="utf-8")
    f = Fake("not json", ("```json\n" + items + "\n```", "claude-opus-5-5"))
    r = ad.claude_reader(runner=f)
    got = r("PROMPT")
    assert got == json.loads(items) and r.last["attempts"] == 2 and f.seen[0]["stdin"] == "PROMPT"
    assert f.seen[0]["argv"][f.seen[0]["argv"].index("--model") + 1] == "claude-opus-5-5"


def test_reader_rejects_items_without_source():
    f = Fake('[{"kind": "boilerplate"}]', '[{"kind": "boilerplate"}]')
    with pytest.raises(ad.ModelOutputError):
        ad.claude_reader(runner=f)("P")


def test_reader_in_exegize_matches_hand_reading():
    from lexpile.patentprosecution.officeaction import exegize
    m = Matter.from_json(HINGE / "matter.json")
    items = (HINGE / "draft.items.json").read_text(encoding="utf-8")
    ex = exegize((HINGE / "draft.txt").read_text(encoding="utf-8"), m, ad.claude_reader(runner=Fake(items)))
    codes = {i.code for i in ex.check().issues}
    assert "quote-not-found" in codes and "unmapped-statement" in codes


def test_writer_and_prose_guard():
    from lexpile.patentprosecution.officeaction import prose
    sys.path.insert(0, str(HERE / "examples"))
    import hinge_response
    paras = []

    def runner(argv, stdin, timeout):
        p = stdin.split("PARAGRAPH:\n", 1)[1]
        paras.append(p)
        # keep everything for even paragraphs; drop the citations from odd ones
        out = p if len(paras) % 2 else p.split(" \u27e6")[0]
        return RunResult(0, envelope(json.dumps({"paragraph": out})))

    w = ad.claude_writer(runner=runner)
    text = prose(hinge_response.r, w)
    assert len(w.log) == len(paras) and "were refused" in text


# ---------------------------------------------------------------- round trip
def test_round_trip_identity_with_stub_reader():
    """A stub writer that changes nothing and a reader built from the response itself: no differences."""
    sys.path.insert(0, str(HERE / "examples"))
    import hinge_response as h
    items = [
        {"kind": "absent", "id": "a1", "ref": "smith", "what": h.no_hinge.what, "terms": list(h.no_hinge.terms),
         "source": "Smith does not disclose any hinge or other pivotal coupling between the lid and the base."},
        {"kind": "teaches", "id": "f0", "ref": "smith", "where": "1:5-9",
         "quote": h.purpose.cite.quote, "text": h.purpose.text,
         "source": h.purpose.text + "."},
        {"kind": "teaches", "id": "f1", "ref": "smith", "where": "5:3-8",
         "quote": "the lid 14 is lifted off the base 10 for cleaning", "text": h.lifts_off.text,
         "source": "Smith's lid is lifted off the base for cleaning."},
        {"kind": "teaches", "id": "f2", "ref": "jones", "where": "[0034]",
         "quote": "the cover 12 cannot be separated from the tray 8", "text": h.retained.text,
         "source": "In Jones, the cover cannot be separated from the tray once it is mounted on the rod."},
        {"kind": "attack", "rejection": "rej-102", "argument": "MissingElement", "element": "1.c", "facts": ["a1"],
         "source": "Smith therefore does not anticipate claim 1."},
        {"kind": "attack", "rejection": "rej-103", "argument": "DefeatsReference", "facts": ["f0", "f1", "f2"],
         "source": "The proposed modification would render Smith unsatisfactory for its intended purpose."},
    ]
    rt = ad.round_trip(h.r, lambda p: p, lambda prompt: json.loads(json.dumps(items)))
    assert rt.differences == [] and rt.refused == 0


def test_round_trip_reports_a_changed_pincite():
    sys.path.insert(0, str(HERE / "examples"))
    import hinge_response as h
    items = [
        {"kind": "absent", "id": "a1", "ref": "smith", "what": h.no_hinge.what, "source": "x"},
        {"kind": "teaches", "id": "f1", "ref": "smith", "where": "2:11-15", "text": "t", "source": "x"},
        {"kind": "teaches", "id": "f2", "ref": "jones", "where": "[0034]", "text": "t", "source": "x"},
        {"kind": "attack", "rejection": "rej-102", "argument": "MissingElement", "element": "1.c", "facts": ["a1"],
         "source": "x"},
        {"kind": "attack", "rejection": "rej-103", "argument": "DefeatsReference", "facts": ["f1", "f2"], "source": "x"},
    ]
    rt = ad.round_trip(h.r, lambda p: p, lambda prompt: items)
    assert any("rej-103" in d for d in rt.differences)
    assert not any("rej-102" in d and "lost" in d for d in rt.differences)


def test_where_key():
    assert ad._where_key("col. 5, ll. 3\u20138") == "5:3-8"
    assert ad._where_key("5:3-8") == "5:3-8"
    assert ad._where_key("\u00b6 [0034]") == "[0034]"


# ---------------------------------------------------------------- the Lexpile validator (v0.3)
LEXPILE_SRC = Path(__file__).resolve().parents[1] / "src"


@pytest.mark.skipif(not (LEXPILE_SRC / "lexpile" / "validate.py").exists(),
                    reason="Lexpile v0.3 absent (set LEXPILE_ROOT to its folder)")
def test_lexpile03_validator_on_hinge():
    """The operator's Lexpile v0.3 validator on the compiled hinge responses, no conversion.

    Draft level must be clean. At review and file the only errors allowed are the known gaps:
    links nothing mechanically verified (office action, MPEP, case law, absences with no resolver run)
    and the human confirmation Lexpile's file level requires. See lanes/ADAPT/openlaw03/.
    """
    pytest.importorskip("jsonschema")
    sys.path.insert(0, str(LEXPILE_SRC))
    sys.path.insert(0, str(HERE / "examples"))
    from lexpile.validate import validate
    import hinge_explore
    for s in hinge_explore.strategies:
        r = hinge_explore.m.respond(s)
        if not r.check().ok:
            continue  # amend_only and one_reference do not compile in patents, by design
        doc = r.compile()
        assert [i.to_dict() for i in validate(doc, "draft").errors] == [], s.__name__
        for lvl in ("review", "file"):
            odd = [i.to_dict() for i in validate(doc, lvl).errors if i.code not in ("unverified", "unconfirmed")]
            assert odd == [], (s.__name__, lvl)


# ---------------------------------------------------------------- citations read by a model
def test_check_citations_with_reader_holds_to_draft_and_runs_pincite():
    from lexpile.patentprosecution.officeaction import check_citations
    m = Matter.from_json(HINGE / "matter.json")
    text = ("Smith's latch is a catch (Smith [4:10-25], \u201cThe latch 22 is a sliding catch\u201d).\n\n"
            "Jones says the cover \u201cis welded shut\u201d (Jones [0034]). Smith says nothing more.")
    answers = {
        0: [{"reference": "Smith", "cite": "Smith [4:10-25]", "where": "4:10-25",
             "quote": "The latch 22 is a sliding catch", "statement": "latch"}],
        1: [{"reference": "Jones", "cite": "Jones [0034]", "where": "[0034]", "quote": "is welded shut",
             "statement": "x"},
            {"reference": "Jones", "cite": "Jones [0099]", "where": "[0099]", "quote": None, "statement": "x"},
            {"reference": "Brown", "cite": "Smith says", "where": "1", "quote": None, "statement": "x"}],
    }
    seen = []

    def reader(prompt):
        seen.append(prompt)
        return answers[0] if "latch is a catch" in prompt else answers[1]

    rows = check_citations(text, m, reader)
    assert len(seen) == 2 and all("Smith: " in p for p in seen)  # one paragraph per call, names listed
    assert "Jones says" not in seen[0]  # narrow: the other paragraph is not shown
    res = [(r.get("reference"), r["result"]) for r in rows]
    assert res[0] == ("Smith", "verified")
    assert res[1] == ("Jones", "failed")
    assert res[2][1] == "not-in-draft"  # the cite string the reader gave is not in the paragraph
    assert res[3][1] == "reference-not-of-record"


def test_check_citations_reader_error_is_reported_not_dropped():
    from lexpile.patentprosecution.officeaction import check_citations
    m = Matter.from_json(HINGE / "matter.json")

    def reader(prompt):
        raise ad.ModelOutputError("bad")
    rows = check_citations("One paragraph.", m, reader)
    assert rows[0]["result"] == "not-read"


def test_citation_reader_accepts_empty_list():
    r = ad.claude_citation_reader(runner=Fake("[]"))
    assert r("P") == []


def test_exegize_warns_on_a_stated_fact_no_argument_uses():
    from lexpile.patentprosecution.officeaction import exegize
    m = Matter.from_json(HINGE / "matter.json")
    draft = (HINGE / "draft.txt").read_text(encoding="utf-8")
    items = json.loads((HINGE / "draft.items.json").read_text(encoding="utf-8"))
    items[-2] = {"kind": "asserted", "id": "x9", "text": "Smith's lid is biased by a torsion spring that Jones lacks",
                 "source": "Moreover, Smith's lid is biased by a torsion spring that Jones lacks."}
    ex = exegize(draft, m, lambda p: items)
    msgs = [i.message for i in ex.issues if i.code == "fact-left-out"]
    assert any("torsion spring" in x for x in msgs)


# ---------------------------------------------------------------- look-ups
def _lookup(texts, bound=3):
    served = []

    def fn(doc, where):
        served.append((doc, where))
        return texts.get((doc, where))
    fn.index = [{"id": "smith", "kind": "prior_art", "title": "Smith", "pinpoints": ["1:5-9", "5:3-8"]}]
    fn.bound = bound
    fn.served = served
    return fn


def test_lookup_verdict_straight_away():
    f = Fake('{"ok": true, "reason": "r"}')
    j = ad.claude_judge(runner=f)
    v = j(Q, lookup=_lookup({}))
    assert v.ok and len(f.seen) == 1 and "RECORD you may consult" in f.seen[0]["stdin"]
    assert j.log[-1]["lookups"] == []


def test_lookup_once_then_verdict():
    lk = _lookup({("smith", "1:5-9"): "It is an object of the invention ..."})
    f = Fake('{"lookup": {"doc": "smith", "where": "1:5-9"}}', '{"ok": true, "reason": "the object says so"}')
    j = ad.claude_judge(runner=f)
    v = j(Q, lookup=lk)
    assert v.ok and lk.served == [("smith", "1:5-9")] and "(1 look-up(s))" in v.by
    assert "LOOK-UP 1 (smith, 1:5-9):\nIt is an object" in f.seen[1]["stdin"]
    assert f.seen[1]["stdin"].startswith(Q.prompt())  # same question, text appended; no tools
    assert f.seen[1]["argv"][f.seen[1]["argv"].index("--tools") + 1] == ""
    assert j.log[-1]["lookups"][0]["found"] is True


def test_lookup_bound_exceeded_requires_verdict():
    ask = '{"lookup": {"doc": "smith", "where": "5:3-8"}}'
    f = Fake(ask, ask, '{"ok": false, "reason": "still not shown"}')
    j = ad.claude_judge(runner=f)
    v = j(Q, lookup=_lookup({("smith", "5:3-8"): "text"}, bound=2))
    assert not v.ok and len(f.seen) == 3 and "No more look-ups" in f.seen[2]["stdin"]
    f = Fake(ask, ask, ask)  # asking again after the bound is malformed: one retry, then raise
    with pytest.raises(ad.ModelOutputError):
        ad.claude_judge(runner=f)(Q, lookup=_lookup({}, bound=1))


def test_lookup_unknown_document_is_not_in_record():
    lk = _lookup({})
    f = Fake('{"lookup": {"doc": "brown", "where": "p. 1"}}', '{"ok": false, "reason": "r"}')
    j = ad.claude_judge(runner=f)
    j(Q, lookup=lk)
    assert lk.served == [] and "not in the record" in f.seen[1]["stdin"]
    assert j.log[-1]["lookups"][0]["found"] is False


def test_panel_jurors_do_their_own_lookups():
    lk = _lookup({("smith", "1:5-9"): "object"})
    fa = Fake('{"lookup": {"doc": "smith", "where": "1:5-9"}}', '{"ok": true, "reason": "a"}')
    fb = Fake('{"ok": true, "reason": "b"}')
    p = ad.panel_judge([ad.claude_judge(runner=fa), ad.claude_judge(runner=fb), _stub(True, "c")], parallel=False)
    v = p(Q, lookup=lk)
    assert v.ok and len(fa.seen) == 2 and len(fb.seen) == 1 and lk.served == [("smith", "1:5-9")]


def test_matter_lookup_stopgap():
    m = Matter.from_json(HINGE / "matter.json")
    index, fn = ad.matter_lookup(m)
    assert {d["id"] for d in index} >= {"smith", "jones"}
    assert "permanently retained" in fn("jones", "[0034]")
    assert "object of the invention" in fn("smith", "object of the invention")
    assert fn("smith", "no such words") is None


def test_judge_system_line_is_neutral_across_kinds():
    # adapt-judge/0.4: the system line must not ask the `supports` question of every kind
    # (RULE-SENTENCES-PROPOSAL.md D.3); a change of line bumps the prompt version, which salts cache names.
    # 0.5 (lane APPLY): the format clause defers to the question (a classification kind also returns a value).
    assert ad.JUDGE_PROMPT == "adapt-judge/0.5"
    s = ad.JUDGE_SYSTEM
    assert "statement as written" not in s and "bears out" not in s
    assert "answer to the" in s and "cannot be told, answer false" in s and '"ok"' in s
