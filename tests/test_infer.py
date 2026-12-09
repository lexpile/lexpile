"""Lane INFER (8 December 2026): the Inference node, no free text= on arguments, composition counts, the per-rejection
persuasion view, styled rendering with locked spans, and a judge that returns None.

Operator: "the actual arguments are just a prose version of the legal standard and the cited passages. Arguments can
be reconstructed from that." What is left over is an explicit Inference (named premises, one conclusion sentence): the
only place an author writes a sentence of argument. "The rendered response allows us to import any style. The
rendering is done by an LLM with a starting text dictated by code."
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

import lexpile.patentprosecution.officeaction
from lexpile.patentprosecution.officeaction import (Absent, Argue, DefeatsReference, Filed, Inference, Matter, MissingElement, NoRationale, Teaches,
                     Verdict, use_judge)
from lexpile.patentprosecution.officeaction import adapters as ad
from lexpile.patentprosecution.officeaction import judge
from lexpile.patentprosecution.officeaction import response as R
from lexpile.patentprosecution.officeaction.prose import missing_locked, units

ROOT = Path(__file__).parent.parent
MATTER = ROOT / "examples" / "hinge" / "matter.json"
LEXPILE_ROOT = Path(__file__).resolve().parents[1]
LIFT = "the lid 14 is lifted off the base 10 for cleaning"
PURPOSE = ("a container whose lid can be removed entirely, so that the lid and the base can be washed separately")


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    # the shipped rule for persuasion (advice), with no integrity threshold: these tests are about structure and
    # persuasion; the gate's arithmetic on placeholder rates is tested in test_conf
    monkeypatch.setattr(R, "INTEGRITY_THRESHOLD", None)
    monkeypatch.setattr(R, "PERSUASION_MODE", "advice")
    use_judge(None)
    yield
    use_judge(None)


@pytest.fixture
def m():
    return Matter.from_json(MATTER)


def stub(no=None, values=None, seen=None):
    """ok for every kind except those in ``no``; ``values`` gives a value per kind (for follows)."""
    no, values = no or {}, values or {}

    def j(q):
        if seen is not None:
            seen.append(q)
        return Verdict(q.kind not in no, no.get(q.kind, "ok"), "stub", value=values.get(q.kind, ""))
    return j


def facts(m):
    smith = m.references["smith"]
    no_hinge = Absent(smith, "any hinge or other pivotal coupling between the lid and the base", terms=("hinge", "pivot"))
    lifts = Teaches(smith.cite(LIFT, "5:3-8"))
    purpose = Teaches(smith.cite(PURPOSE, "1:5-9"))
    return no_hinge, lifts, purpose


def with_inference(m, inf_factory):
    no_hinge, lifts, purpose = facts(m)
    inf = inf_factory(lifts, purpose)

    def s(r):
        r.attack(m.rejection("rej-102"), MissingElement(m.claims[1].element("hinge"), no_hinge))
        r.attack(m.rejection("rej-103"), DefeatsReference(purpose, lifts, inf))
    return s, inf


def conclusion(lifts, purpose):
    return Inference("Fixing Smith's lid to its base would defeat Smith's stated object of washing the lid and the "
                     "base separately", purpose, lifts)


# ------------------------------------------------------------------ 1. Inference
def test_inference_takes_facts_never_sentences():
    m = Matter.from_json(MATTER)
    _, lifts, purpose = facts(m)
    with pytest.raises(TypeError):
        Inference("Smith's lid comes off", "Smith says the lid comes off")
    with pytest.raises(ValueError):
        Inference("  ", lifts)
    nested = Inference("So the lid is removable", Inference("Smith's lid comes off", lifts))
    assert nested.premises[0].premises == [lifts]
    backed = Inference("Smith's lid comes off", lifts, backing="Declaration of Dr. Lid under 37 CFR 1.132")
    assert isinstance(backed.backing, Filed) and backed.backed
    assert lexpile.patentprosecution.officeaction.Inference is Inference


def test_inference_is_guarded_judged_by_follows_and_shown_only_its_premises(m):
    seen = []
    use_judge(stub(seen=seen))
    s, inf = with_inference(m, conclusion)
    rep = m.respond(s).check(integrity_threshold=None)
    assert rep.ok, str(rep)
    fq = [q for q in seen if q.kind == "follows"]
    assert len(fq) == 1 and fq[0].statement == inf.conclusion
    assert fq[0].shown.startswith("PREMISES:") and LIFT in fq[0].shown and PURPOSE in fq[0].shown
    assert "RULE" not in fq[0].shown and "Office Action" not in fq[0].shown  # nothing but the premises
    g = next(q for q in seen if q.kind == "guard" and q.shown.startswith(inf.conclusion))
    # the guard is told whose document each premise is (drafter friction 2): prior art may be restated
    assert "THE DOCUMENTS IT RESTS ON:" in g.shown and "a prior-art reference (restating it is allowed)" in g.shown
    assert judge.figure_of("follows") == judge.PERSUASION and "follows" in judge.ADDED_KINDS
    assert judge.kind_sha("follows") == judge.KIND_SHA256["follows"]
    unb = [i for i in rep.issues if i.code == "inference-unbacked"]
    assert unb and unb[0].severity == "advice" and "37 CFR 1.132" in unb[0].message
    # the sufficient question shows the inference among the premises, labelled as the applicant's own
    suf = next(q for q in seen if q.kind == "sufficient" and "rej-103" in q.label)
    assert "(the applicant's own inference, attorney argument, unbacked" in suf.shown


def test_follows_refusal_is_persuasion_advice_and_the_guard_is_integrity(m):
    use_judge(stub(no={"follows": "the quoted words do not show it"}))
    s, _ = with_inference(m, conclusion)
    rep = m.respond(s).check(integrity_threshold=None)
    i = next(i for i in rep.issues if i.code == "inference-does-not-follow")
    assert i.severity == "advice" and i.figure == judge.PERSUASION and rep.ok
    use_judge(stub(no={"guard": "it says what the claim covers"}))
    rep = m.respond(s).check(integrity_threshold=None)
    g = next(i for i in rep.errors if i.code == "forbidden-statement")
    assert g.figure == judge.INTEGRITY and not rep.ok


def test_backed_inference_carries_no_advice_line(m):
    use_judge(stub())
    s, _ = with_inference(m, lambda lifts, purpose: Inference(
        "Fixing the lid would defeat Smith's stated object", purpose, lifts,
        backing=Filed("Declaration of Dr. Lid under 37 CFR 1.132", ownership="")))
    rep = m.respond(s).check(integrity_threshold=None)
    assert "inference-unbacked" not in rep.codes()
    comp = rep.confidence["composition"]["response"]
    assert comp["inferences"] == 1 and comp["inferences_backed"] == 1 and comp["inferences_unbacked"] == 0


def test_restating_a_premise_is_flagged_by_code_and_by_the_judge(m):
    use_judge(stub())
    s, _ = with_inference(m, lambda lifts, purpose: Inference(LIFT, lifts))
    rep = m.respond(s).check(integrity_threshold=None)
    assert any(i.code == "inference-restates-premise" and i.severity == "info" and not i.kind for i in rep.issues)
    use_judge(stub(values={"follows": "restates"}))
    s, _ = with_inference(m, lambda lifts, purpose: Inference("Smith's lid can be lifted off for cleaning", lifts))
    rep = m.respond(s).check(integrity_threshold=None)
    assert any(i.code == "inference-restates-premise" and i.kind == "follows" for i in rep.issues)


def test_an_inference_with_no_premise_is_refused(m):
    use_judge(stub())
    s, _ = with_inference(m, lambda lifts, purpose: Inference("Smith's lid is plainly meant to come off"))
    rep = m.respond(s).check(integrity_threshold=None)
    assert any(i.code == "inference-no-premise" and i.severity == "error" for i in rep.errors)


def test_norationale_string_is_read_as_an_inference_on_the_examiners_words(m):
    seen = []
    use_judge(stub(seen=seen))
    r = m.respond(lambda r: (r.attack(m.rejection("rej-102"), MissingElement(m.claims[1].element("hinge"), facts(m)[0])),
                             r.attack(m.rejection("rej-103"), NoRationale("it gives no reason to give up a removable "
                                                                           "lid"))))
    rep = r.check(integrity_threshold=None)
    log = rep.confidence["composition"]["inferences"]
    assert len(log) == 1 and log[0]["implicit"] and log[0]["premises"][0].startswith("The Office Action states:")
    # lane FIG2 (PACK note 9): a NoRationale reason is not an inference from the examiner's words: never put to
    # `follows`; the guard still reads it, and the rationale-gap judgment of the argument decides it
    assert not [q for q in seen if q.kind == "follows"] and log[0]["follows"] == "not asked"
    assert any(q.kind == "guard" for q in seen)
    assert rep.confidence["composition"]["response"]["inferences_implicit"] == 1


# ------------------------------------------------------------------ 2. no free text=
def test_no_argument_takes_free_text(m):
    hinge, smith = m.claims[1].element("hinge"), m.references["smith"]
    no_hinge, lifts, _ = facts(m)
    for make in (lambda: MissingElement(hinge, no_hinge, text="x"),
                 lambda: DefeatsReference(lifts, text="x"),
                 lambda: Argue("no-anticipation-missing-element", hinge, no_hinge, text="x"),
                 lambda: lexpile.patentprosecution.officeaction.EligibleNoException("101-1", text="x"),
                 lambda: lexpile.patentprosecution.officeaction.Traverse("b-1", lifts, text="x")):
        with pytest.raises(TypeError):
            make()
    assert MissingElement(hinge, no_hinge).text is None  # old readers see None


def test_every_argument_sentence_comes_from_its_scheme(m):
    use_judge(stub())
    s, inf = with_inference(m, conclusion)
    r = m.respond(s)
    for rej, arg in r.attacks:
        assert r.argument_text(rej, arg)  # generated, never typed
        assert r._statement(rej, arg)
    doc = r.compile(integrity_threshold=None)
    authored = [x for x in doc["sentences"] if x.get("declaration") == "needs_support" and x["type"] == "argument"]
    assert [x["text"] for x in authored] == [inf.conclusion]  # the only author sentence in the document
    head = next(x for x in doc["inferences"] if x["conclusion"] == authored[0]["id"])
    assert "scheme" not in head and len(head["premises"]) == 2


@pytest.mark.skipif(not (LEXPILE_ROOT / "src" / "lexpile" / "validate.py").exists(), reason="Lexpile v0.3 not here")
def test_lexpile_validator_takes_an_inference_at_draft(m):
    pytest.importorskip("jsonschema")
    if str(LEXPILE_ROOT / "src") not in sys.path:
        sys.path.insert(0, str(LEXPILE_ROOT / "src"))
    from lexpile.validate import validate
    use_judge(stub(), name="stub")
    s, _ = with_inference(m, conclusion)
    doc = m.respond(s).compile(integrity_threshold=None)
    res = validate(doc, "draft")
    assert [i.to_dict() for i in res.issues if i.severity == "error"] == []
    assert any(i.code == "needs-support" for i in res.issues)  # attorney argument: Lexpile's open gap, by design


# ------------------------------------------------------------------ 3. composition, report and certificate
def test_composition_counts_per_response_and_per_rejection(m):
    use_judge(stub())
    s, _ = with_inference(m, conclusion)
    r = m.respond(s)
    rep = r.check(integrity_threshold=None)
    c = rep.confidence["composition"]
    w = c["response"]
    assert w["facts_quoted_only"] == 2 and w["facts_paraphrased"] == 0 and w["absences"] == 1
    assert w["arguments_by_scheme"] == {"combination-defeats-reference": 1, "no-anticipation-missing-element": 1}
    assert w["inferences"] == 1 and w["inferences_unbacked"] == 1
    assert c["rejections"]["rej-102"]["inferences"] == 0 and c["rejections"]["rej-103"]["inferences"] == 1
    text = str(rep)
    assert "COMPOSITION: facts quoted only 2" in text and "INFERENCES (the author's own sentences) 1" in text
    assert "follows: follows" in text and "UNBACKED" in text
    cert = r.certificate("draft", integrity_threshold=None)
    assert cert["composition"]["response"]["inferences"] == 1
    assert cert["inferences"][0]["follows"] == "follows" and cert["inferences"][0]["premises"]


# ------------------------------------------------------------------ 4. the per-rejection persuasion view
def test_persuasion_view_per_rejection(m):
    use_judge(stub())
    s, _ = with_inference(m, conclusion)
    rep = m.respond(s).check(integrity_threshold=None)
    v = rep.confidence["persuasion_by_rejection"]
    assert set(v["counts"]["answered-and-carrying"]) == {"rej-102", "rej-103"} and "unmeasured" in v["label"]
    assert rep.scores["persuasiveness"]["score"] == v["weakest"]["estimate"] > 0.5
    rows = {x["rejection"]: x for x in v["rejections"]}
    assert rows["rej-103"]["unbacked_inferences"] == 1
    # one refused judgment on one rejection: that rejection is doubtful, the other still carries (rej-103's own
    # argument carries it; it would also ride on rej-102's hinge argument, which is now doubtful)
    def one_no(q):
        bad = q.kind == "sufficient" and "rej-102" in q.label
        return Verdict(not bad, "does not carry" if bad else "ok", "stub", value="")
    use_judge(one_no)
    rep = m.respond(s).check(integrity_threshold=None)
    v = rep.confidence["persuasion_by_rejection"]
    assert v["counts"]["answered-doubtful"] == ["rej-102"] and v["counts"]["answered-and-carrying"] == ["rej-103"]
    assert v["weakest"]["rejection"] == "rej-102" and v["weakest"]["estimate"] <= 0.05
    # the follows refusal is advice on rej-103 and lowers nothing below the riding claims' carry
    use_judge(stub(no={"follows": "does not follow"}))
    rep = m.respond(s).check(integrity_threshold=None)
    assert "inference-does-not-follow" in rep.codes()
    assert rep.scores["persuasiveness"]["combined"] is None
    assert "PERSUASION BY REJECTION" in str(rep) and "rej-102 (§102" in str(rep)
    # an unanswered rejection
    rep = m.respond(lambda r: r.attack(m.rejection("rej-103"), DefeatsReference(facts(m)[2], facts(m)[1]))).check()
    v = rep.confidence["persuasion_by_rejection"]
    assert v["counts"]["unanswered"] == ["rej-102"]


def test_old_product_was_unusable_and_the_view_is_not(m):
    """One refused judgment used to take the whole response's score to <= 0.05; now only its rejection drops."""
    use_judge(stub(no={"relevant": "beside the point"}))
    s, _ = with_inference(m, conclusion)
    rep = m.respond(s).check(integrity_threshold=None)
    ps = rep.scores["persuasiveness"]
    assert ps["all_correct_product_diagnostic"] <= 0.05
    assert ps["counts"]["answered-doubtful"] >= 1


# ------------------------------------------------------------------ 5. styled rendering
def keep_writer(paragraph, style=None, locked=None):
    keep_writer.calls.append((style, list(locked or [])))
    return "Respectfully, " + paragraph


keep_writer.calls = []


def test_locked_spans_come_from_the_document(m):
    use_judge(stub())
    s, inf = with_inference(m, conclusion)
    r = m.respond(s)
    r.amend(3, replace=("a rear edge", "the rear edge"))
    doc = r.compile(integrity_threshold=None)
    spans = [x for _, ps in units(doc, [inf.conclusion]) for p in ps for x in p["locked"]]
    assert any(x.startswith("Claim 1 recites “a hinge") for x in spans)  # claim text
    assert any(x.startswith("Claim 3 is amended") for x in spans)  # amendment text
    assert f"“{LIFT}”" in spans  # a quotation
    assert inf.conclusion + "." in spans  # the author's counted sentence
    assert any("⟦" in x for x in spans)  # pinpoints
    rule = next(x for x in doc["sentences"] if x["type"] == "rule")
    assert any(rule["text"].rstrip(".")[:40] in x for x in spans)


def test_styled_rendering_keeps_or_rejects_by_locked_spans(m):
    use_judge(stub())
    s, inf = with_inference(m, conclusion)
    r = m.respond(s)
    keep_writer.calls.clear()
    out = r.render(keep_writer, style="Terse. Short sentences.", integrity_threshold=None) if False else \
        r.render(keep_writer, style="Terse. Short sentences.")
    assert out.rejected == 0 and not out.findings and "Respectfully," in out.text
    assert keep_writer.calls and all(c[0] == "Terse. Short sentences." for c in keep_writer.calls)
    assert r.last_rendering is out

    def altering(paragraph, style=None, locked=None):
        return paragraph.replace(LIFT, "the lid is lifted off for cleaning")

    out = r.render(altering, style="formal")
    assert out.rejected >= 1 and any(f.startswith("render-altered-locked") for f in out.findings)
    assert LIFT in out.text  # the template paragraph was kept

    def reorder(paragraph, style=None, locked=None):
        if inf.conclusion in paragraph and len(locked or []) > 1:
            return " ".join(reversed(locked))
        return paragraph
    out = r.render(reorder)
    assert any("out of order" in x for p in out.paragraphs for x in p["lost"]) or out.rejected
    assert missing_locked("b a", ["a", "b"]) == ["b  [out of order]"]
    text = r.prose(keep_writer, style="Terse.")
    assert text == r.last_rendering.text


def test_claude_writer_is_told_the_locked_spans_and_the_style():
    seen = []

    def runner(argv, stdin, timeout):
        seen.append(stdin)
        import json
        return ad.RunResult(0, json.dumps({"type": "result", "subtype": "success", "is_error": False,
                                           "result": '{"paragraph": "x"}', "modelUsage": {"claude-sonnet-5-5": {}},
                                           "usage": {"input_tokens": 1, "output_tokens": 1}}))
    w = ad.claude_writer(runner=runner)
    w("Para.", style="Terse.", locked=["“q”", "⟦Smith 5:3-8⟧"])
    assert "LOCKED (copy each exactly, in this order):\n1. “q”\n2. ⟦Smith 5:3-8⟧" in seen[0]
    assert "STYLE GUIDE:\nTerse." in seen[0]
    w("Para.", style="S" * 400)
    assert "STYLE SAMPLE" in seen[1]
    assert ad.WRITER_PROMPT == "adapt-writer/0.2"


def test_round_trip_prices_new_paraphrases(m):
    """The writer restates Smith's purpose in new words; the reader reads it back so; the price judges it."""
    seen = []
    use_judge(stub(seen=seen))
    no_hinge, lifts, purpose = facts(m)
    para = Teaches(m.references["smith"].cite(PURPOSE, "1:5-9"),
                   "Smith's object is a container whose lid can be removed so both parts are washed separately")
    r = m.respond(lambda r: (r.attack(m.rejection("rej-102"), MissingElement(m.claims[1].element("hinge"), no_hinge)),
                             r.attack(m.rejection("rej-103"), DefeatsReference(para, lifts))))

    def reader(prompt):
        return [{"kind": "teaches", "id": "p", "ref": "smith", "where": "1:5-9", "quote": None,
                 "text": "Smith wants a lid that comes off", "source": "x"},
                {"kind": "teaches", "id": "l", "ref": "smith", "where": "5:3-8", "quote": LIFT, "text": LIFT,
                 "source": "x"},
                {"kind": "absent", "id": "a", "ref": "smith", "what": no_hinge.what, "terms": ["hinge"], "source": "x"},
                {"kind": "attack", "rejection": "rej-102", "argument": "MissingElement", "element": "1.hinge",
                 "facts": ["a"], "source": "x"},
                {"kind": "attack", "rejection": "rej-103", "argument": "DefeatsReference", "facts": ["p", "l"],
                 "source": "x"}]
    rt = ad.round_trip(r, keep_writer, reader, style="Terse.")
    assert rt.price["new_paraphrases"] >= 1 and rt.price["judged"][0]["ok"] is True
    assert rt.price["integrity_factor"] < 1
    assert any(q.kind == "supports" and q.statement == "Smith wants a lid that comes off" for q in seen)
    d = rt.as_dict()
    assert "integrity_price" in d and "findings" in d and d["rendering"]["style"] == "Terse."


def test_exegize_reads_argue_and_inference_items(m):
    use_judge(stub())
    items = [
        {"kind": "teaches", "id": "l", "ref": "smith", "where": "5:3-8", "quote": LIFT, "text": LIFT, "source": "x"},
        {"kind": "inference", "id": "i", "conclusion": "Smith's lid is meant to come off", "premises": ["l"],
         "backing": None, "source": "x"},
        {"kind": "attack", "rejection": "rej-103", "argument": "Argue", "scheme": "combination-defeats-reference",
         "target": "rationale", "facts": ["l", "i"], "source": "x"},
    ]
    ex = lexpile.patentprosecution.officeaction.exegize("x", m, lambda p: items)
    (rej, arg), = ex.response.attacks
    assert arg.scheme == "combination-defeats-reference" and any(isinstance(f, Inference) for f in arg.facts())
    assert "i = Inference(\"Smith's lid is meant to come off\", l)" in ex.code


# ------------------------------------------------------------------ 7. a judge that returns None
def test_a_judge_returning_none_is_a_malformed_answer_not_a_crash(m):
    use_judge(lambda q: None, strict=False)
    no_hinge, lifts, purpose = facts(m)
    q = judge.Question("sufficient", "x", "y")
    assert judge.ask(q) is None and judge.config.malformed and judge.config.last_key is None
    assert not judge.config.cache
    rep = m.respond(lambda r: r.attack(m.rejection("rej-103"), DefeatsReference(purpose, lifts))).check()
    assert any(i.code == "not-judged" for i in rep.issues)
    use_judge(lambda q: object(), strict=False)  # no boolean ok either
    assert judge.ask(q) is None


# ------------------------------------------------------------------ the blind drafter's friction (19082775)
def test_guard_rubric_faults_only_our_own_documents_and_names_owners(m):
    """Friction 2: the guard refused "a paraphrase of a document of record" for a sentence about prior art. The
    rubric's document point is narrowed to the applicant's own documents (guard.4), and the guard is shown whose
    document each premise is."""
    spec = R.GUARD_RUBRIC[-1]
    assert spec.startswith("It states in its own words what the applicant's own specification")
    assert "Restating a prior-art reference or the Office Action in other words is NOT this fault" in spec
    assert judge.kind_version("guard") == "patents-judge/0.2+guard.4"
    assert R.GUARD_RUBRIC_SHA256["patents-judge/0.2+guard.4"] == R.guard_rubric_sha()
    seen = []
    use_judge(stub(seen=seen))
    spec_ref = m.spec if hasattr(m, "spec") else None
    _, lifts, purpose = facts(m)
    own = Teaches(m.spec.cite("The hinge 16 defines a pivot axis A", "[0041]")) if spec_ref is not None else None
    prem = [lifts] + ([own] if own is not None else []) + [lexpile.patentprosecution.officeaction.ExaminerSays("Smith teaches a lid", 4)]
    s, inf = with_inference(m, lambda lifts_, purpose_: Inference("The examiner reads Smith's lid as removable", *prem))
    m.respond(s).check(integrity_threshold=None)
    g = next(q for q in seen if q.kind == "guard" and q.shown.startswith(inf.conclusion))
    assert "Smith 5:3-8: a prior-art reference (restating it is allowed)" in g.shown
    assert "the Office Action (restating it is allowed)" in g.shown
    if own is not None:
        assert "the applicant's own specification (quotation only)" in g.shown


def _fig_matter(tmp_path):
    import hashlib
    p = tmp_path / "SHEET_5.png"
    p.write_bytes(b"\x89PNG five")
    d = {"application": "00/000,099 (fictional)", "spec": {"text": "x", "passages": {}},
         "claims": [{"number": 1, "text": "A rack comprising a rail.", "elements": {"a": "a rail"}}],
         "references": [{"id": "s", "citation": "Smith US 1", "short": "Smith",
                         "text": "[0010] FIG. 5 is a side view.\n\n[0011] The surface 78 is flat.",
                         "passages": {"[0010]": "FIG. 5 is a side view.", "[0011]": "The surface 78 is flat."},
                         "figures": {"FIG. 5": {"sheets": [{"sheet": 5, "file": p.name,
                                                            "sha256": hashlib.sha256(b"\x89PNG five").hexdigest()}],
                                                "numerals": [{"numeral": "78", "name": "surface", "where": "[0011]"}]}}}],
         "rejections": [{"id": "R1", "ground": "102", "claims": [1], "references": ["s"],
                         "mappings": [{"element": "1.a", "reference": "s", "where": "Figure 5",
                                       "feature": "top and bottom direction"}]}]}
    mm = Matter.from_dict(d, tmp_path)
    mm.parse_confirmed_by = "x"
    return mm


class _Seeing:
    sees_images = True
    figure_identity = "stub-figure 0"

    def __init__(self, ok, value):
        self.qs, self.ok, self.value = [], ok, value

    def __call__(self, q):
        self.qs.append(q)
        if q.kind == "figure":
            return Verdict(self.ok, "read", by="stub", value=self.value)
        return Verdict(True, "ok", by="stub")


def test_figure_read_for_a_disputed_mapping_takes_the_authors_polarity(tmp_path):
    """Friction 1: "does the figure show, as the examiner's feature, the part THE FACT names" put the dispute itself
    to the judge, so a "no" that agreed with the argument blocked compiling. Now the question is only whether the
    fact's part is drawn where the examiner pointed; the value tells shown / not-shown / beyond-drawing apart."""
    mm = _fig_matter(tmp_path)
    flat = Teaches(mm.references["s"].cite("The surface 78 is flat", "[0011]"), "Smith's surface 78 is flat")
    s = lambda r: r.attack(mm.rejection("R1"), Argue("no-anticipation-mischaracterized", mm.claims[1].elements[0], flat))
    j = _Seeing(True, "shown")
    use_judge(j, strict=False)
    r = mm.respond(s)
    rep = r.check("draft")
    # lane FRICTION2: a text-only dispute asks no figure judgment (the text ties 78 to Fig. 5: settled by code)
    assert not [q for q in j.qs if q.kind == "figure"] and "different-passage" not in rep.codes()
    # the reading itself, where an argument does rest on the figure, keeps the author's polarity
    rej, e = mm.rejection("R1"), mm.claims[1].elements[0]
    mp = rej.mappings_for(e)[0]
    imgs = mp.reference.figure_images(["Fig. 5"])
    v, key = r._figure_read(rej, e, mp, flat, ["Fig. 5"], imgs)
    fq = next(q for q in j.qs if q.kind == "figure")
    assert "as the examiner's feature" not in fq.statement and "draws the part THE FACT names" in fq.statement
    assert any("Do not judge whether the examiner's mapping is right" in x for x in fq.rubric)
    assert v.ok and key
    use_judge(_Seeing(False, "beyond-drawing"), strict=False)
    v, _ = r._figure_read(rej, e, mp, flat, ["Fig. 5"], imgs)
    assert v.value == "beyond-drawing"
    use_judge(_Seeing(False, "not-shown"), strict=False)
    v, _ = r._figure_read(rej, e, mp, flat, ["Fig. 5"], imgs)
    assert not v.ok and v.value == "not-shown"  # the fact names a part the figure does not draw at all


def test_narrow_questions_show_the_examiners_neighbouring_mappings():
    """Friction 3: "the TEXT does not say which parts the examiner treats as the 'connector'". Element 1.f of
    19082775 ("... a length direction of the connector ... perpendicular to the first direction") is shown how the
    examiner mapped the elements its wording refers back to, labelled as the examiner's; an element it does not
    refer to is left out."""
    real = Matter.from_json(ROOT / "examples" / "real_19082775" / "matter.json")
    r = real.respond()
    rej = real.rejection("R1")
    lines = r._neighbour_lines(rej, real.claims[1].element("f"))
    joined = "\n".join(lines)
    assert all(x.startswith("THE EXAMINER'S MAPPING OF ANOTHER ELEMENT (claim 1, element ") for x in lines)
    assert "element e," in joined and "element b," in joined  # the connector; the first direction
    assert "element c," not in joined  # "a top abutting plate": not referred to
    assert r._neighbour_lines(None, real.claims[1].element("f")) == []


def test_prose_carries_a_complete_claim_listing_under_rule_121c(m):
    """Friction 4: the prose printed only "claim 6 is cancelled". Now a reply that amends carries every claim with
    its status identifier, the changes marked, the canceled claims by number, and the changed dependencies; the
    listing is code's and no writer sees it."""
    use_judge(stub())
    no_hinge, lifts, purpose = facts(m)
    r = m.respond()
    r.attack(m.rejection("rej-102"), MissingElement(m.claims[1].element("hinge"), no_hinge))
    r.attack(m.rejection("rej-103"), DefeatsReference(purpose, lifts))
    r.amend(1, incorporate=3)
    r.cancel(3)
    r.depend(4, 1)
    r.amend(2, replace=("transparent", "opaque"))
    rows = {x["number"]: x for x in r.claim_listing()}
    assert [rows[n]["status"] for n in (1, 2, 3, 4)] == ["Currently Amended", "Currently Amended", "Canceled",
                                                         "Currently Amended"]
    assert rows[1]["text"].endswith("<u>; the hinge defines a pivot axis parallel to a rear edge of the base</u>.")
    assert "<s>transparent</s> <u>opaque</u>" in rows[2]["text"]
    assert rows[3]["text"] == "" and "claim [[3]] <u>1</u>" in rows[4]["text"]
    keep_writer.calls.clear()
    out = r.render(keep_writer, force=True)
    assert "AMENDMENTS TO THE CLAIMS" in out.text and "3. (Canceled)" in out.text
    assert "4. (Currently Amended) The container of claim [[3]] <u>1</u>" in out.text
    assert out.text.index("AMENDMENTS TO THE CLAIMS") < out.text.index("REMARKS")
    assert not any("(Canceled)" in p for c in keep_writer.calls for p in c[1])  # never sent to the writer
    plain = m.respond(lambda r: r.attack(m.rejection("rej-102"), MissingElement(m.claims[1].element("hinge"),
                                                                                 no_hinge)))
    assert not plain.amends_claims() and "AMENDMENTS TO THE CLAIMS" not in plain.render(force=True).text
    # lane FRICTION2: with nothing amended the complete listing is still printed, every claim "Original"
    assert "LISTING OF CLAIMS" in plain.render(force=True).text
    r2 = m.respond()
    r2.previously_presented = {2}
    r2.amend(1, add="wherein the lid is round")
    assert {x["number"]: x["status"] for x in r2.claim_listing()}[2] == "Previously Presented"


def test_no_empty_pinpoint_is_printed(m):
    """Friction 12: "discloses ... at ." where the examiner gave no pinpoint."""
    use_judge(stub())
    mp = m.rejection("rej-102").mapping(m.claims[1].element("hinge"))
    mp.where, mp.feature = "", ""
    for f in mp.features:
        f.where, f.feature = "", ""
    smith = m.references["smith"]
    fact = Teaches(smith.cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"))
    r = m.respond(lambda r: r.attack(m.rejection("rej-102"), lexpile.patentprosecution.officeaction.Mischaracterized(m.claims[1].element("hinge"),
                                                                                         fact)))
    text = r.render(force=True).text
    assert " at ." not in text and "at  " not in text


def test_a_dependent_does_not_ride_where_its_rejection_cites_something_new(m):
    """Friction 5: a dependent rides on an argument against its base claim made in the rejection it builds on, but
    not when its own rejection maps that element anew (a secondary reference cited for it must be answered)."""
    use_judge(stub())
    no_hinge = facts(m)[0]
    s = lambda r: r.attack(m.rejection("rej-102"), MissingElement(m.claims[1].element("hinge"), no_hinge))
    rep = m.respond(s).check()
    assert all(x.overcome and "(through claim 1)" in x.by for x in rep.standing if x.rejection == "rej-103")
    doc = m.respond(s).compile()
    rode = [x["text"] for x in doc["sentences"] if x["type"] == "conclusion" and "for at least the same reasons" in x["text"]]
    assert any(t.startswith("Claims 3") and "cites nothing further" in t for t in rode)
    import json
    d = json.loads(MATTER.read_text(encoding="utf-8"))
    d["rejections"][1]["mappings"].append({"element": "1.c", "reference": "jones", "where": "[0021]",
                                           "feature": "rod 40", "oa_page": "4"})
    m2 = Matter.from_dict(d, MATTER.parent)
    rep = m2.respond(lambda r: r.attack(m2.rejection("rej-102"), MissingElement(
        m2.claims[1].element("hinge"), Absent(m2.references["smith"], no_hinge.what, terms=("hinge", "pivot"))))).check()
    assert "rejection-unanswered" in rep.codes()


def test_a_quotation_at_the_cited_place_answers_that_reference_under_103(m):
    """Friction 6: the 103 form of "the reference does not show it as mapped": a quotation from Jones at the place
    the examiner cited for the limitation answers Jones; Smith still needs an absence or a concession."""
    use_judge(stub())
    jones = m.references["jones"]
    at_cited = Teaches(jones.cite("defines a pivot axis about which the cover 12 rotates", "[0021]"))
    e = m.claims[3].element("pivot axis")
    rep = m.respond(lambda r: r.attack(m.rejection("rej-103"), Argue("no-obviousness-missing-limitation", e,
                                                                      at_cited))).check()
    msg = next(i.message for i in rep.issues if i.code == "attacks-references-individually")
    assert msg.endswith("absent from Smith")
    elsewhere = Teaches(jones.cite("the cover 12 cannot be separated from the tray 8", "[0034]"))
    rep = m.respond(lambda r: r.attack(m.rejection("rej-103"), Argue("no-obviousness-missing-limitation", e,
                                                                      elsewhere))).check()
    msg = next(i.message for i in rep.issues if i.code == "attacks-references-individually")
    assert msg.endswith("absent from Smith and Jones")


def test_rejected_dependents_are_offered_as_pull_ups_that_need_an_argument():
    """Friction 8: with no allowable claim, pull_up_options() is empty; the rejected dependents are listed, each
    flagged needs_argument, with how the examiner mapped its own limitations; nothing is compiled."""
    real = Matter.from_json(ROOT / "examples" / "real_19082775" / "matter.json")
    assert real.allowable() == []
    opts = real.rejected_pull_up_options(40)
    assert opts and all(o["needs_argument"] and o["into"] == 1 for o in opts)
    assert opts == sorted(opts, key=lambda o: (-o["weak_share"], o["claim"]))
    six = next(o for o in opts if o["claim"] == 6)
    assert {x["mapping"] for x in six["elements"]} <= {"unmapped", "figure only", "mapped"}
    assert "needs an argument against the examiner's mapping" in six["note"]
