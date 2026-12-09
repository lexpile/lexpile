"""Lane FIGURE: the figure index, image questions, the figure judge (a panel of two reads), and the checks.
No model is called: a fake runner stands in for the CLI."""
import base64
import hashlib
import json

import pytest

import lexpile.patentprosecution.officeaction
from lexpile.patentprosecution.officeaction import Matter, Teaches, use_judge
from lexpile.patentprosecution.officeaction import adapters as ad
from lexpile.patentprosecution.officeaction import judge
from lexpile.patentprosecution.officeaction.adapters import RunResult
from lexpile.patentprosecution.officeaction.judge import Question, Verdict
from lexpile.patentprosecution.officeaction.load.figures import labels_in, read_index, read_numerals
from lexpile.patentprosecution.officeaction.model import figure_key


def _png(tmp_path, name="SHEET_5.png", data=b"\x89PNG sheet five"):
    p = tmp_path / name
    p.write_bytes(data)
    return p, hashlib.sha256(data).hexdigest()


def _matter(tmp_path, with_sheet=True):
    p, digest = _png(tmp_path)
    figs = {"FIG. 5": {"sheets": [{"sheet": 5, "file": p.name, "sha256": digest}], "map_by": "test INDEX",
                       "numerals": [{"numeral": "78", "name": "surface", "where": "[0011]"}]}} if with_sheet else {}
    d = {
        "application": "00/000,099 (fictional)", "spec": {"text": "x", "passages": {}},
        "claims": [{"number": 1, "text": "A rack comprising a rail.", "elements": {"a": "a rail"}}],
        "references": [{"id": "s", "citation": "Smith US 1", "short": "Smith",
                        "text": "[0010] FIG. 5 is a side view.\n\n[0011] The surface 78 is flat.",
                        "passages": {"[0010]": "FIG. 5 is a side view.", "[0011]": "The surface 78 is flat."},
                        "figures": figs}],
        "rejections": [{"id": "R1", "ground": "102", "claims": [1], "references": ["s"],
                        "mappings": [{"element": "1.a", "reference": "s", "where": "Figure 5", "feature": "rail 78"}]}],
    }
    m = Matter.from_dict(d, tmp_path)
    m.parse_confirmed_by = "x"
    return m


class Seeing:
    """A stub judge that can be shown images: records each question, passes unless told otherwise."""

    sees_images = True
    figure_identity = "stub-figure 0"

    def __init__(self, ok=True):
        self.qs, self.ok = [], ok

    def __call__(self, q):
        self.qs.append(q)
        ok = self.ok if q.kind == "figure" else True
        return Verdict(ok, "stub", by="stub", value=("shown" if ok else "not-shown") if q.kind == "figure" else "")


def _stream(ok, model="claude-sonnet-5-5", value=None):
    ans = json.dumps({"ok": ok, "value": value or ("shown" if ok else "not-shown"), "reason": "read"})
    return "\n".join([json.dumps({"type": "system", "subtype": "init"}),
                      json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": ans,
                                  "modelUsage": {model: {}}, "usage": {}})])


# ---------------------------------------------------------------- keys and the index
def test_figure_keys_resolve_to_one_key(tmp_path):
    assert {figure_key(x) for x in ("Figure 12", "Fig. 12", "FIG. 12", "fig 12", "12")} == {"Fig. 12"}
    assert figure_key("FIG. 4a") == "Fig. 4A"
    m = _matter(tmp_path)
    ref = m.references["s"]
    assert list(ref.figures) == ["Fig. 5"]  # "FIG. 5" in the file is folded on load
    for w in ("Figure 5", "Fig. 5", "FIG. 5"):
        assert ref.figure(w)["sheets"][0]["sheet"] == 5
    assert ref.figure("Fig. 6") is None
    imgs = ref.figure_images(["Figure 5"])
    assert imgs[0][0] == "Smith sheet 5 (FIG. 5)" and imgs[0][1].endswith("SHEET_5.png")
    assert ref.figure_images(["Fig. 5", "Fig. 6"]) is None  # any figure without a sheet: nothing is shown
    assert "Fig. 5" in ref.figure_names


def test_loader_reads_the_pack_index_and_figure_labels(tmp_path):
    (tmp_path / "INDEX.md").write_text('# Drawing sheets\n\n## Smith (2 sheets): sheet -> figures {"1": ["1A", "1B"], '
                                       '"2": []}\n', encoding="utf-8")
    assert read_index(tmp_path) == {"Smith": {1: ["1A", "1B"], 2: []}}
    assert labels_in("FIGS. 4A-4C and 5 show the rack; FIG. 12 is a side view") == [
        "Fig. 4A", "Fig. 4B", "Fig. 4C", "Fig. 5", "Fig. 12"]
    assert labels_in("FIGS. 11-13") == ["Fig. 11", "Fig. 12", "Fig. 13"]


def test_numeral_reader_is_held_to_the_passages_shown():
    shown = [("[0011]", "In FIG. 5, the surface 78 is flat and the latch 22 holds it.")]
    kept, dropped = read_numerals(lambda prompt: [
        {"numeral": "78", "name": "surface", "where": "[0011]"},
        {"numeral": "22", "name": "latch", "where": "0011"},
        {"numeral": "99", "name": "bolt", "where": "[0011]"},      # not in the passage
        {"numeral": "78", "name": "surface", "where": "[0012]"},   # passage not shown
        {"numeral": "22", "name": "spring", "where": "[0011]"}], "Fig. 5", shown)
    assert [k["numeral"] for k in kept] == ["78", "22"]
    assert len(dropped) == 3


# ---------------------------------------------------------------- the adapter
def test_the_image_reaches_the_runner_as_an_image_block(tmp_path):
    p, digest = _png(tmp_path)
    seen = []

    def runner(argv, stdin, timeout):
        seen.append((argv, stdin))
        return RunResult(0, _stream(True))

    j = ad.claude_figure_judge("claude-sonnet-5-5", runner=runner)
    q = Question("figure", "Fig. 5 shows surface 78", "TEXT", judge.FIGURE_RUBRIC, images=(("Smith sheet 5", str(p), digest),))
    v = j(q)
    assert v.ok and v.value == "shown"
    argv, stdin = seen[0]
    assert argv[argv.index("--input-format") + 1] == "stream-json" and argv[argv.index("--tools") + 1] == ""
    msg = json.loads(stdin)
    blocks = msg["message"]["content"]
    img = next(b for b in blocks if b["type"] == "image")
    assert base64.b64decode(img["source"]["data"]) == p.read_bytes()
    assert any(b.get("text") == "SHEET: Smith sheet 5" for b in blocks)
    assert "Fig. 5 shows surface 78" in blocks[-1]["text"]


def test_an_image_that_does_not_match_its_sha256_is_not_sent(tmp_path):
    p, _ = _png(tmp_path)
    j = ad.claude_figure_judge("claude-sonnet-5-5", runner=lambda *a: RunResult(0, _stream(True)))
    with pytest.raises(ad.ModelError):
        j(Question("figure", "s", "t", images=(("x", str(p), "0" * 64),)))


def test_a_figure_question_with_no_image_is_not_sent():
    calls = []
    j = ad.claude_figure_judge(runner=lambda *a: calls.append(a) or RunResult(0, _stream(True)))
    v = j(Question("figure", "s", "t"))
    assert not v.ok and not calls


def test_the_default_figure_judge_is_a_panel_of_two_and_reports_a_split(tmp_path):
    p, digest = _png(tmp_path)

    def runner(argv, stdin, timeout):
        model = argv[argv.index("--model") + 1]
        return RunResult(0, _stream(model == "claude-sonnet-5-5", model))

    j = ad.claude_figure_judge(runner=runner)
    assert [r.model for r in j.judges] == list(ad.FIGURE_MODELS)
    v = j(Question("figure", "s", "t", images=(("x", str(p), digest),)))
    assert not v.ok and "SPLIT 1/2" in v.reason


def test_the_router_keeps_the_text_judges_identity_and_routes_images(tmp_path):
    p, digest = _png(tmp_path)
    text = ad.claude_judge("claude-sonnet-5-5", runner=lambda *a: RunResult(0, json.dumps(
        {"result": '{"ok": true, "reason": "t"}', "subtype": "success", "modelUsage": {"claude-sonnet-5-5": {}}})))
    figs = []
    fj = Seeing()
    r = ad.with_figures(text, fj)
    assert judge.judge_identity(r) == judge.judge_identity(text) and r.sees_images
    r(Question("supports", "s", "t"))
    r(Question("relevant", "s", "t", images=(("x", str(p), digest),)))
    assert len(fj.qs) == 1 and not figs


def test_the_cache_key_changes_with_the_image(tmp_path):
    use_judge(Seeing())
    a = Question("figure", "s", "t", images=(("Smith sheet 5", "a.png", "1" * 64),))
    b = Question("figure", "s", "t", images=(("Smith sheet 5", "a.png", "2" * 64),))
    c = Question("figure", "s", "t", images=(("moved", "elsewhere/a.png", "1" * 64),))
    assert a.key() != b.key() and a.key() == c.key()  # by content, not by path
    assert Question("figure", "s", "t").key() != a.key()
    use_judge(None)


# ---------------------------------------------------------------- facts and checks
def test_depicts_is_shown_the_sheet_and_a_missing_figure_is_not_of_record(tmp_path):
    m = _matter(tmp_path)
    j = Seeing()
    use_judge(j, strict=False)
    ok = lexpile.patentprosecution.officeaction.Depicts(m.references["s"], "Figure 5", "Smith's Fig. 5 shows surface 78", numerals=("78",))
    assert ok.status == "hunch" and ok.sheets == ("Smith sheet 5 (FIG. 5)",)
    q = j.qs[-1]
    assert q.images[0][2] == m.references["s"].figure("Fig. 5")["sheets"][0]["sha256"]
    assert any("78" in r for r in q.rubric) and any("beyond-drawing" in r for r in q.rubric)
    missing = lexpile.patentprosecution.officeaction.Depicts(m.references["s"], "Fig. 9", "Smith's Fig. 9 shows a rail")
    assert missing.status == "unchecked" and len(j.qs) == 1
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], missing))
    assert "figure-not-of-record" in r.check("draft").codes()
    use_judge(None)


def test_a_figure_only_mapping_answered_from_text_asks_no_figure_judgment(tmp_path):
    """Lane FRICTION2: a quotation of the reference's text whose numeral the text ties to the cited figure answers a
    figure-only mapping by code; no figure judgment, and the report says in one line the figure was not read."""
    m = _matter(tmp_path)
    flat = Teaches(m.references["s"].cite("The surface 78 is flat", "[0011]"), "Smith's surface 78 is flat")
    j = Seeing()
    use_judge(j, strict=False)
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], flat))
    d, f = r.check("draft"), r.check("file")
    assert "figure-only-mapping" not in d.codes() and "figure-unchecked" not in f.codes()
    assert not [q for q in j.qs if q.kind == "figure"]
    nr = [i for i in d.issues if i.code == "figure-not-read"]
    assert len(nr) == 1 and "R1 1.a" in nr[0].message and nr[0].severity == "info"
    use_judge(None)


def test_a_figure_only_mapping_clears_when_the_figure_judgment_passes(tmp_path):
    m = _matter(tmp_path)
    j = Seeing()
    use_judge(j, strict=False)
    fig = lexpile.patentprosecution.officeaction.Depicts(m.references["s"], "Figure 5", "Smith's Fig. 5 draws surface 78 as a bar",
                          numerals=("78",))
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], fig))
    d, f = r.check("draft"), r.check("file")
    assert "figure-only-mapping" not in d.codes() and "figure-unchecked" not in f.codes()
    fq = [q for q in j.qs if q.kind == "figure"]
    assert fq and fq[0].images and "78" in " ".join(fq[0].rubric)
    suff = [q for q in j.qs if q.kind == "sufficient"]
    assert suff and "FIGURE JUDGMENT" in suff[-1].shown and "Smith sheet 5 (FIG. 5)" in suff[-1].shown
    cert = r.certificate("file")
    assert cert["figure_judgments"] and cert["figure_judgments"][0]["sheets_shown"][0]["sheet"].startswith("Smith sheet 5")
    assert cert["judge"]["kinds_used"]["figure"]["false_accept"] == judge.ASSUMED_BY_KIND["figure"][0]
    # a failed dispute reading is an error resting on kind `figure`, not a warning
    use_judge(Seeing(ok=False), strict=False)
    rep = r.check("draft")
    bad = [i for i in rep.errors if i.kind == "figure"]
    assert bad
    use_judge(None)


def test_without_a_sheet_the_figure_only_warning_stands(tmp_path):
    m = _matter(tmp_path, with_sheet=False)
    j = Seeing()
    use_judge(j, strict=False)
    # lane FRICTION2: only an argument that depends on the figure is flagged; a text-only one is not
    flat = Teaches(m.references["s"].cite("The surface 78 is flat", "[0011]"), "Smith's surface 78 is flat")
    r0 = m.respond()
    r0.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], flat))
    assert "figure-unchecked" not in r0.check("file").codes()
    fig = lexpile.patentprosecution.officeaction.Depicts(m.references["s"], "Figure 5", "Smith's Fig. 5 draws surface 78 as a bar")
    r = m.respond()
    r.attack(m.rejection("R1"), lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", m.claims[1].elements[0], fig))
    assert "figure-unchecked" in r.check("file").codes()
    assert not [q for q in j.qs if q.kind == "figure"]
    use_judge(None)


def test_survey_puts_a_figure_only_mapping_to_the_figure_judge(tmp_path):
    m = _matter(tmp_path)
    j = Seeing()
    use_judge(j, strict=False)
    res = m.survey()
    s = [x for x in res if x.kind == "mapping"]
    assert s and s[0].holds is True
    q = next(q for q in j.qs if q.kind == "figure")
    assert q.images and "rail" in q.statement and "THE TEXT TIES TO Fig. 5: surface 78 ([0011])" in q.shown
    use_judge(None)
