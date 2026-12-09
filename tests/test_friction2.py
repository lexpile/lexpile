"""Lane FRICTION2: the frictions the second drafter (19658292) met.

1. A named argument class takes the premise kinds its pack scheme's slots take; any other kind is a check message,
   never a crash.
2. The examiner's concession, quoted verbatim from the action, covers a reference in a 103 combination.
3. A figure judgment only for an argument that asserts something about the figure (tests in test_fig2/test_figure).
4. The complete claim listing under 37 CFR 1.121(c) when nothing is amended, statuses from the record.
5. A look-up bound on use_record / check; 0 turns look-ups off.
6. Integrity: an allowance-class item costs once, and only when a printed statement rests on it.
No model is called: stub judges stand in."""
import pytest

import lexpile.patentprosecution.officeaction
from lexpile.patentprosecution.officeaction import (Absent, ByAmendment, DefeatsReference, ExaminerSays, Matter, Mischaracterized, MissingElement,
                     MissingLimitation, NoRationale, Teaches, TeachesAway, Verdict, lenient, use_judge)
from lexpile.patentprosecution.officeaction import judge
from lexpile.patentprosecution.officeaction import response as _response
from lexpile.patentprosecution.officeaction.judge import Question, use_record
from lexpile.patentprosecution.officeaction.facts import Authority, Filed, Inference, Recites
from lexpile.patentprosecution.officeaction.response import accepted_types

ACTION = ("Claims 1 and 2 are rejected under 35 U.S.C. 103 as obvious over Smith in view of Jones. Smith teaches a "
          "base and a lid. Smith does not teach a spring biasing the lid. Jones teaches a spring 30 biasing a cover.")


def _dict(record=None):
    d = {
        "application": "00/000,201 (fictional)", "spec": {"text": "[0005] The spring 7 biases the lid.",
                                                           "passages": {"[0005]": "The spring 7 biases the lid."}},
        "claims": [{"number": 1, "text": "A box comprising a base, a lid, and a spring biasing the lid.",
                    "elements": {"a": "a base", "b": "a lid", "c": "a spring biasing the lid"}},
                   {"number": 2, "text": "The box of claim 1, wherein the lid is round.", "depends_on": 1,
                    "elements": {"a": "wherein the lid is round"}}],
        "references": [
            {"id": "smith", "citation": "Smith US 1", "short": "Smith",
             "text": "[0010] The base 10 holds a lid 12.\n\n[0011] The lid 12 is square.",
             "passages": {"[0010]": "The base 10 holds a lid 12.", "[0011]": "The lid 12 is square."}},
            {"id": "jones", "citation": "Jones US 2", "short": "Jones",
             "text": "[0020] A spring 30 biases a cover 32.", "passages": {"[0020]": "A spring 30 biases a cover 32."}},
            {"id": "oa", "citation": "Office Action", "short": "Action", "kind": "office_action",
             "text": ACTION, "passages": {"p. 2": ACTION}}],
        "rejections": [{"id": "R1", "ground": "103", "claims": [1, 2], "references": ["smith", "jones"],
                        "rationales": [{"text": "to bias the lid closed", "oa_page": "2"}],
                        "mappings": [{"element": "1.a", "reference": "smith", "where": "[0010]"},
                                     {"element": "1.b", "reference": "smith", "where": "[0010]"},
                                     {"element": "1.c", "reference": "jones", "where": "[0020]"},
                                     {"element": "2.a", "reference": "smith", "where": "[0011]"}]}],
    }
    if record:
        d["record"] = record
    return d


def _m(record=None):
    m = Matter.from_dict(_dict(record))
    m.parse_confirmed_by = "x"
    return m


class Stub:
    """ok for every kind except those in ``no``; records the questions."""

    def __init__(self, no=()):
        self.qs, self.no = [], set(no)

    def __call__(self, q):
        self.qs.append(q)
        return Verdict(q.kind not in self.no, "stub", by="stub")


@pytest.fixture(autouse=True)
def _clean():
    use_judge(None)
    yield
    use_judge(None)
    use_record(None)


def _no_spring(m):
    with lenient():
        return Absent(m.references["jones"], "a spring that biases a lid", terms=("lid",))


CONCEDED = ExaminerSays("Smith does not teach a spring biasing the lid", "2", reference="smith")


# ---------------------------------------------------------------- 1. premise kinds, never a crash
def test_missing_limitation_takes_an_examiner_says_premise():
    m = _m()
    use_judge(Stub())
    e = m.claims[1].element("c")
    r = m.respond(lambda r: r.attack(m.rejection("R1"), MissingLimitation(e, [_no_spring(m), CONCEDED])))
    rep = r.check("draft")
    assert "premise-kind-not-accepted" not in rep.codes()
    assert "attacks-references-individually" not in rep.codes()
    assert "Neither Jones nor Smith teaches" in r.argument_text(m.rejection("R1"), r.attacks[0][1])
    # a single premise, not in a list, is accepted too
    assert MissingLimitation(e, CONCEDED).facts() == [CONCEDED]


_ARGS = {
    "MissingElement": lambda e, f: MissingElement(e, f),
    "Mischaracterized": lambda e, f: Mischaracterized(e, f),
    "MissingLimitation": lambda e, f: MissingLimitation(e, [f]),
    "TeachesAway": lambda e, f: TeachesAway(f),
    "DefeatsReference": lambda e, f: DefeatsReference(f),
    "NoRationale": lambda e, f: NoRationale(f),
}


@pytest.mark.parametrize("cls", sorted(_ARGS))
@pytest.mark.parametrize("kind", ["Teaches", "Absent", "Recites", "ExaminerSays", "Authority", "Filed", "Inference"])
def test_every_named_class_takes_any_premise_kind_without_a_crash(cls, kind):
    """The sweep: each named argument class with each premise kind runs through check, compile and prose; a kind
    its scheme has no slot for is a check message (premise-kind-not-accepted), never an exception."""
    m = _m()
    use_judge(Stub())
    e = m.claims[1].element("c")
    smith = m.references["smith"]
    fact = {"Teaches": lambda: Teaches(smith.cite("The lid 12 is square", "[0011]"), "Smith's lid 12 is square"),
            "Absent": lambda: _no_spring(m),
            "Recites": lambda: Recites(e),
            "ExaminerSays": lambda: CONCEDED,
            "Authority": lambda: Authority("MPEP 2143.01", "a reason to combine is needed"),
            "Filed": lambda: Filed("a declaration under 37 CFR 1.132"),
            "Inference": lambda: Inference("the lid stays closed", CONCEDED)}[kind]()
    arg = _ARGS[cls](e, fact)
    r = m.respond(lambda r: r.attack(m.rejection("R1"), arg))
    rep = r.check("draft")
    typ = _response._fact_premise(fact).type
    if typ not in accepted_types(arg.scheme):
        assert "premise-kind-not-accepted" in rep.codes()
    else:
        assert "premise-kind-not-accepted" not in rep.codes()
    r.argument_text(m.rejection("R1"), arg)
    r.render(force=True)
    r.compile(force=True) if hasattr(r, "compile") else None


def test_by_amendment_reads_an_examiner_says_among_its_absences_as_the_acknowledgment():
    m = _m()
    a = ByAmendment(object(), [CONCEDED])
    assert a.acknowledged is CONCEDED and a.facts() == []


# ---------------------------------------------------------------- 2. the examiner's concession, quoted
def test_a_quoted_concession_covers_the_reference_and_is_certified():
    m = _m()
    st = Stub()
    use_judge(st)
    e = m.claims[1].element("c")
    r = m.respond(lambda r: r.attack(m.rejection("R1"), MissingLimitation(e, [_no_spring(m), CONCEDED])))
    rep = r.check("draft")
    assert "attacks-references-individually" not in rep.codes()
    q = [q for q in st.qs if q.kind == "supports" and "concession" in q.label]
    assert q and q[0].statement == "Smith does not teach “a spring biasing the lid”"
    assert "Smith does not teach a spring biasing the lid" in q[0].shown
    cert = r.certificate("draft")
    c = [f for f in cert["facts"] if f.get("status") == "conceded by the examiner (quoted)"]
    assert c and c[0]["reference"] == "Smith" and c[0]["quote_check"] == "verbatim in the action (code)"


def test_a_concession_must_be_verbatim_about_that_reference_and_that_limitation():
    m = _m()
    e = m.claims[1].element("c")
    rej = m.rejection("R1")

    def codes(*facts, judge_=None):
        use_judge(judge_ or Stub())
        r = m.respond(lambda r: r.attack(rej, MissingLimitation(e, [_no_spring(m), *facts])))
        return r.check("draft")
    # words not in the action: no cover (code)
    rep = codes(ExaminerSays("Smith lacks any spring at all", "2", reference="smith"))
    err = [i for i in rep.errors if i.code == "attacks-references-individually"]
    assert err and "not checked verbatim in the action" in err[0].message
    # at a page where the words are not: no cover
    assert "attacks-references-individually" in codes(ExaminerSays(CONCEDED.text, "7", reference="smith")).codes()
    # about another reference: Jones is covered already, Smith is not
    assert "attacks-references-individually" in codes(ExaminerSays(CONCEDED.text, "2", reference="jones")).codes()
    # the judge does not find it concedes this limitation: no cover, and the refusal is said
    rep = codes(CONCEDED, judge_=Stub(no=("supports",)))
    err = [i for i in rep.errors if i.code == "attacks-references-individually"]
    assert err and "did not find" in err[0].message
    # no reference named and none settled by name in the words: told to name it
    rep = codes(ExaminerSays("The art does not teach a spring biasing the lid", "2"))
    assert "names no reference" in [i for i in rep.errors if i.code == "attacks-references-individually"][0].message
    # the reference named in the words is enough
    assert "attacks-references-individually" not in codes(ExaminerSays(CONCEDED.text, "2")).codes()


def test_a_concession_recorded_on_the_mapping_is_decided_by_structure():
    d = _dict()
    d["rejections"][0]["mappings"].append({"element": "1.c", "reference": "smith", "acknowledged_missing": True,
                                           "examiner_words": "Smith does not teach a spring biasing the lid",
                                           "oa_page": "2"})
    m = Matter.from_dict(d)
    m.parse_confirmed_by = "x"
    st = Stub()
    use_judge(st)
    e = m.claims[1].element("c")
    r = m.respond(lambda r: r.attack(m.rejection("R1"), MissingLimitation(e, [_no_spring(m), CONCEDED])))
    assert "attacks-references-individually" not in r.check("draft").codes()
    assert not [q for q in st.qs if "concession" in q.label]  # the record ties it: no judgment
    c = [f for f in r.certificate("draft")["facts"] if str(f.get("status", "")).startswith("conceded")]
    assert c and "structure" in c[0]["note"]


# ---------------------------------------------------------------- 4. the claim listing with nothing amended
def test_listing_is_printed_when_nothing_is_amended_with_statuses_from_the_record():
    m = _m()
    use_judge(Stub())
    r = m.respond(lambda r: r.attack(m.rejection("R1"), MissingLimitation(m.claims[1].element("c"),
                                                                          [_no_spring(m), CONCEDED])))
    assert not r.amends_claims()
    out = r.render(force=True)
    assert "LISTING OF CLAIMS" in out.text and "1. (Original) A box comprising" in out.text
    assert out.text.index("LISTING OF CLAIMS") < out.text.index("REMARKS")
    locked = [p for p in out.paragraphs if p.get("listing")]
    assert locked and all(p["locked"] == [p["template"]] for p in locked)
    # the record's claim versions: claim 2 was amended by an earlier reply -> Previously Presented
    rec = [{"id": "claims-2025", "kind": "claims_version", "date": "2025-01-01",
            "passages": {"claim 1": "A box comprising a base, a lid, and a spring biasing the lid.",
                         "claim 2": "The box of claim 1, wherein the lid is square."}},
           {"id": "claims-2026", "kind": "claims_version", "date": "2026-01-01",
            "passages": {"claim 1": "1. (Original) A box comprising a base, a lid, and a spring biasing the lid.",
                         "claim 2": "2. (Currently amended) The box of claim 1, wherein the lid is round."}}]
    m2 = _m(rec)
    r2 = m2.respond()
    st = {x["number"]: x["status"] for x in r2.claim_listing()}
    assert st == {1: "Original", 2: "Previously Presented"}
    assert set(r2.claims_presented_before()) == {2}
    # one version, no identifier: nothing is guessed
    m3 = _m(rec[:1])
    assert {x["status"] for x in m3.respond().claim_listing()} == {"Original"}


# ---------------------------------------------------------------- 5. the look-up bound
def test_lookup_bound_zero_turns_lookups_off_and_measured_records_match():
    m = _m()

    def two(q, lookup=None):
        return Verdict(True, "ok", by="stub")
    use_judge(two, name=f"stub {judge.config.name}")
    use_record(m.record, bound=0)
    assert not judge.lookups_offered("supports")
    q = Question("supports", "s", "t")
    use_record(None)
    k_none = q.key()
    use_record(m.record, bound=0)
    assert q.key() == k_none  # no look-up index: the same key as with no record
    assert judge.judge_config("supports")["lookups"] is False
    use_record(m.record, bound=2)
    assert judge.lookups_offered("relevant") or not judge.LOOKUPS.get("relevant")
    with pytest.raises(ValueError):
        use_record(m.record, bound=-1)
    # bound 0 wins even where look-ups are asked for on measured kinds: the configuration is "no look-ups"
    use_record(m.record, bound=0, lookups_for_measured=True)
    assert judge.judge_config("supports")["lookups"] is False
    use_record(None)


def test_check_takes_a_lookup_bound_and_the_header_shows_it():
    m = _m()
    use_judge(Stub())
    r = m.respond(lambda r: r.attack(m.rejection("R1"), MissingLimitation(m.claims[1].element("c"),
                                                                          [_no_spring(m), CONCEDED])))
    use_record(m.record, bound=3)
    rep = r.check("draft", lookup_bound=0)
    assert rep.confidence["lookups"]["off"] and rep.confidence["lookups"]["bound"] == 0
    assert "LOOK-UPS: off: bound 0" in str(rep)
    assert judge.config.bound == 3  # restored after the check
    rep = r.check("draft")
    assert "LOOK-UPS: bound 3 per question; 0 look-up(s) used" in str(rep)
    with pytest.raises(ValueError):
        r.check("draft", lookup_bound=-2)


# ---------------------------------------------------------------- 6. integrity: once, and only what is printed
def test_one_inventory_entry_two_facts_cost_once_and_the_classes_line(tmp_path):
    from test_fig2 import Seeing, _matter
    m = _matter(tmp_path)
    s = m.references["s"]
    use_judge(Seeing(), strict=False)
    d1 = lexpile.patentprosecution.officeaction.Depicts(s.figure("FIG. 5"), numerals=(78,), text=s.cite("The surface 78 is flat", "[0011]"))
    d2 = lexpile.patentprosecution.officeaction.Depicts(s.figure("FIG. 5"), numerals=(78,), text=s.cite("surface 78 is flat and", "[0011]"))
    assert d1.lookup and d2.lookup
    r = m.respond()
    rej, e = m.rejection("R1"), m.claims[1].elements[1]
    r.attack(rej, lexpile.patentprosecution.officeaction.Argue("no-anticipation-mischaracterized", e, d1, d2))
    rep = r.check("draft")
    integ = rep.confidence["response"][judge.INTEGRITY]
    assert integ["allowance_classes"].get("sheet-inventory") == 1  # one entry (Smith, Fig. 5, 78), two facts
    assert "allowance classes (each item a printed statement rests on, once): sheet-inventory 1 x q" in str(rep)
    # no rate was lowered
    assert _response.ALLOWANCE_RATE["sheet-inventory"] == pytest.approx(0.0029, abs=1e-4)
    assert _response.ALLOWANCE_RATE["office action page placed by OCR"] == 0.01
