"""A response: a short list of moves against the examiner's rejections, and its checks.

Code decides structure: what exists and what points to what. Wherever the real
question is one of meaning, the check puts ONE narrow question to the judge (see
``judge.KINDS``): a statement, only the few lines it needs, a short rubric. With
no judge installed the structural part still runs; each unasked question is an
info ``not-judged`` at draft and an error at the file level.

Compiling is an estimate: every standing records which judgments it rests on,
and the report gives the chance that all of them are right.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from . import judge as _judge
from . import rules as _rules_mod  # lane DRAFTFIX: read rules.PACK at call time (use_pack rebinds it)
from .errors import DoesNotCompile, PatentsError
from .facts import (OWNERSHIP, Absent, AcknowledgeAllowable, AmendSpecification, Argue, Argument, Asserted, Authority,
                    ByAmendment, CorrectedDrawings, CureByAmendment, DefeatsReference, Depicts, FallsWith, Filed,
                    HoldInAbeyance, Mischaracterized,
                    MissingElement, MissingLimitation, NoRationale, Rebuts, Recites, Teaches, TeachesAway,
                    TerminalDisclaimer, Traverse, _OnItem)
from .facts import Definition  # lane FIXES: claim construction only by verbatim definition
from .facts import Inference, flat_facts  # lane INFER: the author's own reasoning, counted and judged
from .facts import NoPartDesignated, PrimaFacieNotMade, bare_figure_mapping  # lane FIG2: the designation argument
from .facts import term_in  # lane GATE: an absence term matches at the start of a word
from .model import figure_key  # lane FIG2
from .model import names_other_reference  # lane EXEG
from .model import item_numerals  # lane RECFIX
from .model import (covers, CLAIM_STATUSES, FEATURE_KINDS, GROUNDS, Claim, Element, ExaminerSays, Finding, Item, Matter,
                    Pincite, Rationale, Rejection, normalize, same_place)

NLJ = chr(10)


def r_of(mp, rej):
    """The rejection in rej's chain that holds mapping mp."""
    return next((r for r in rej.chain if mp in r.mappings), rej)


MAPPED_GROUNDS = ("102", "103", "odp")  # grounds whose claim elements the examiner maps
from .rules import ABEYANCE_ALLOWS  # lane FIXES
from .rules import OBJECTION_RULES, objection_rules_for, pinned_for_citation, rule_answers_cited  # lane OBJ
from .rules import (GROUND_RULE, PACK, RULES, SCHEME_RULE, SCHEMES, SOURCES, VERIFIED, VERIFY_NOTE, ground_rule, pack_grounds,
                    verified)

GUARD_RUBRIC = (
    "It characterizes the scope of a claim: what a claim covers, does not cover, requires, or means.",
    "It suggests or requests an interview with the examiner.",
    "It calls a claim element, or the claimed combination, conventional, routine or well known.",
    # lane CONF (operator ruling, 8 Dec 2026: we never "characterize our own specification"). Pointing is allowed:
    # the library's own sentences quote the specification or say where it describes something, at a pinpoint.
    # lane CONF, operator 8 Dec 2026 ("We should always be quoting"): no gloss on any document of record either.
    # lane INFER (drafter friction 2; operator ruling: paraphrase of prior art and of the action is allowed, our own
    # specification and claims are quotation only): the fault is narrowed to the applicant's own documents.
    "It states in its own words what the applicant's own specification, drawings or claims teach, mean, are directed "
    "to, or convey to a skilled person, instead of quoting them. Restating a prior-art reference or the Office Action "
    "in other words is NOT this fault, nor is quoting, naming the place where something is said (\"[0045] describes a "
    "hinge 12\"), or saying that a quoted passage does not disclose something (\"Smith, quoted above, does not "
    "disclose a hinge\"). When the TEXT lists the documents the sentence rests on, use that list to tell whose "
    "document a statement is about.",
)
# The guard's points to test are part of its prompt: pinned by version (judge.KIND_VERSION["guard"]), so a reworded
# point without a new version fails a test and no cached verdict answers a changed question.
GUARD_RUBRIC_SHA256: dict[str, str] = {
    "patents-judge/0.2+guard.3": "ce47ebc524f3ff8d957a05460835f8ec68a665d42e2287e927bddd6ec3786c88",
    "patents-judge/0.2+guard.4": "1b61b5dd2d4d618afedb9c0934e38016b5bee9c651657d5c48d8ba468fec9adc"}


def guard_rubric_sha() -> str:
    import hashlib
    import json
    return hashlib.sha256(json.dumps(list(GUARD_RUBRIC)).encode("utf-8")).hexdigest()
# Answers that are structural, not arguments: checked by code, never put to the sufficient judge.
STRUCTURAL_ANSWERS = ("acknowledged-allowable", "falls-with")
FILED_NOTE = "asserted by the applicant's own filing, not checked"
_INTERVIEW = re.compile(r"\binterview", re.I)
_MULTI_DEP = re.compile(r"\bclaims?\s+\d+\s*(?:,|\bor\b|\band\b|-|–|to)\s*(?:claim\s+)?\d+|\bany (?:one )?of (?:the )?"
                        r"(?:preceding |previous )?claims\b", re.I)


# ------------------------------------------------------------- wording
def claims_phrase(nums) -> str:
    nums = sorted(set(nums))
    if not nums:
        return "no claims"
    runs, start, prev = [], nums[0], nums[0]
    for n in nums[1:] + [None]:
        if n is not None and n == prev + 1:
            prev = n
            continue
        runs.append(str(start) if start == prev else f"{start}–{prev}")
        if n is not None:
            start = prev = n
    word = "claim" if len(nums) == 1 else "claims"
    body = runs[0] if len(runs) == 1 else ", ".join(runs[:-1]) + " and " + runs[-1]
    return f"{word} {body}"


def join_names(names) -> str:
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def _passage_window(f, limit: int = 1000) -> str:
    """The labelled passage a fact rests on, at most about ``limit`` characters, never cutting the quotation:
    a long passage is shown as a window around the quotation (pass 3: a plain cut at 1000 characters cut the
    quotation of an office-action page short, and the judge rightly could not read it)."""
    only = f"[{f.ref.short}, {f.cite.where}, the quotation only] {f.cite.quote}"
    text = f.cite.labelled
    if not text:
        return only
    if len(text) <= limit:
        return text
    label, _, body = text.partition("] ")
    i = body.find(f.cite.quote) if f.cite.quote else -1
    if i < 0:
        return only
    pad = max(0, (limit - len(f.cite.quote)) // 2)
    a, b = max(0, i - pad), min(len(body), i + len(f.cite.quote) + pad)
    return (f"{label}, an excerpt] " + ("..." if a else "") + body[a:b] + ("..." if b < len(body) else ""))


def _swap(text: str, old: str, new: str, count: int = 1) -> str:
    """Replace the first occurrence (``count=0``: every one) of ``old`` (case and spacing folded) with ``new``."""
    pat = r"\s+".join(re.escape(w) for w in old.split())
    out = re.sub(pat, lambda _: new, text, count=count, flags=re.I)
    return re.sub(r"\s+([,;.])", r"\1", re.sub(r"[ \t]{2,}", " ", out)).strip()


def _mark_del(words: str) -> str:
    """37 CFR 1.121(c)(2): deleted text struck through, or in double brackets when five characters or fewer."""
    return f"[[{words}]]" if len(words.strip()) <= 5 else f"<s>{words}</s>"


def _mark_swap(text: str, old: str, new: str, count: int = 1) -> str:
    """Like ``_swap``, with the change marked: deleted words struck (or [[ ]]), added words underlined (<u> </u>)."""
    pat = r"\s+".join(re.escape(w) for w in old.split())
    rep = lambda mt: (_mark_del(mt.group(0)) + (f" <u>{new}</u>" if new else ""))
    return re.sub(pat, rep, text, count=count, flags=re.I)


STATUS_IDENTIFIERS = ("Original", "Currently Amended", "Canceled", "Withdrawn", "Previously Presented", "New",
                      "Withdrawn - Currently Amended")


def refs_phrase(rej: Rejection) -> str:
    refs = [r.short for r in rej.all_references]
    if rej.ground == "103" and len(refs) > 1:
        return f"{refs[0]} in view of {join_names(refs[1:])}"
    return join_names(refs)


def ground_phrase(rej: Rejection) -> str:
    """How the ground is named in headings and messages."""
    if rej.ground in ("102", "103", "112a", "112b", "101"):
        return f"§{rej.statute}"
    return {"odp": "double patenting", "objection": "objection"}.get(rej.ground, rej.statute or rej.ground)


# ------------------------------------------------------------- the compile rule (lane CONF, operator 8 Dec 2026)
# "integrity must be high around 99% to compile": a response compiled when it had no structural error, no integrity
# refusal, and its integrity all-correct estimate was at or above the threshold. Persuasion is scored, not gated.
# Lane GATE, operator ruling 9 Dec 2026: "assume that compiling is not limited from the slight degradations to the
# compile score" until the measurement studies are designed. What blocks: structural errors, code-check failures, an
# integrity judgment the judge refused (or, at file level, left unjudged). The estimate is figured per rejection, for
# what no rejection holds ("other": amendments' support, new claims, formal statements) and for the whole paper; a
# figure under the threshold is the advisory integrity-estimate-low, never an error. check(enforce_estimate=True)
# (default ENFORCE_ESTIMATE) restores the old whole-paper gate (integrity-below-threshold) for when rates are measured.
INTEGRITY_THRESHOLD: float | None = 0.99  # default of check(integrity_threshold=); None turns the threshold off
ENFORCE_ESTIMATE = False  # default of check(enforce_estimate=): True makes the whole-paper threshold a compile gate
ESTIMATE_RULING = ("advisory under the operator's ruling of 2026-12-09: the integrity estimate is reported per "
                   "rejection, for matters tied to no rejection, and for the whole paper, but does not decide whether "
                   "the response compiles (rates are largely unmeasured); refused or unjudged integrity questions, "
                   "structural errors and code-check failures still block")
ESTIMATE_ENFORCED = "enforced: the whole-paper integrity estimate under the threshold is a compile error"
ESTIMATE_LOW = "integrity-estimate-low"  # the advisory's stable code
OTHER_BUCKET = "other"  # the estimate bucket for what no rejection holds
PERSUASION_MODE = "advice"  # default of check(persuasion=): "advice" (scored) or "gate" (a refusal is an error)
_MODE = {"persuasion": PERSUASION_MODE}  # the mode of the check() now running (read by Issue)
REQUIRE_MEASURED = False  # default of check(require_measured=): True refuses an integrity figure from assumed rates
OUTPUT_PASS = True  # lane OUTPUT: check() renders the template prose and checks the printed text (code only)


# ------------------------------------------------------------- records
@dataclass
class Issue:
    code: str
    severity: str  # error | warning | info
    message: str
    rejection: str | None = None
    kind: str | None = None  # the judge kind, when a judge's answer raised it
    rests_on: list[str] = field(default_factory=list)  # judgment keys it rests on

    def __post_init__(self):
        # operator ruling 8 Dec 2026 (lane CONF): a persuasion refusal does not stop compiling; it is scored advice.
        # check(persuasion="gate") restores the old rule. An unasked question (not-judged) keeps its severity.
        if (self.severity == "error" and self.kind and self.code != "not-judged" and _MODE["persuasion"] != "gate"
                and _judge.figure_of(self.kind) == _judge.PERSUASION):
            self.severity = "advice"

    @property
    def figure(self) -> str:
        """Which confidence figure this issue belongs to: the judge kind's figure when a judge raised it (or left
        it unasked), else the code's (``ISSUE_FIGURE``; any other code is integrity: the paper is not sound)."""
        if self.kind:
            return _judge.figure_of(self.kind)
        return ISSUE_FIGURE.get(self.code, (_judge.INTEGRITY,))[0]

    def __str__(self):
        where = f"{self.rejection}: " if self.rejection else ""
        return f"{self.severity:<7} {self.code}: {where}{self.message}"


@dataclass
class Standing:
    rejection: str
    claim: int
    overcome: bool
    by: str  # how it was overcome, or why it stands
    rests_on: list[str] = field(default_factory=list)  # judgment keys the result depends on
    deferred: bool = False  # held in abeyance: not overcome, not counted as still rejected


@dataclass(eq=False)
class Amendment:
    claim: int
    add: str | None = None
    incorporate: int | None = None
    support: Pincite | None = None
    new_elements: list[Element] = field(default_factory=list)
    delete: str | None = None
    removed: list[Element] = field(default_factory=list)
    replace: tuple | None = None  # (old words, new words)
    insert: tuple | None = None  # (new words, the words they follow)

    @property
    def words(self) -> str:
        """The words this amendment puts into the claim (added, replacing, or inserted)."""
        return self.add or (self.replace[1] if self.replace else "") or (self.insert[0] if self.insert else "")


# Issue codes raised by code (no judge kind) that belong to PERSUASION: the paper may be sound but the answer is
# incomplete, does not fit, or may not carry. Every other code raised by code is INTEGRITY (a citation, quotation,
# support, record or form fault: the paper is not sound). code -> (figure, reason). Lane CONF, 8 Dec 2026.
ISSUE_FIGURE: dict[str, tuple[str, str]] = {c: (_judge.PERSUASION, why) for c, why in (
    ("rejection-unanswered", "a ground or item has no answer"),
    ("claim-still-rejected", "no valid argument or amendment reaches the claim"),
    ("scheme-does-not-fit-ground", "the kind of argument does not answer this ground"),
    ("scheme-missing-premise", "the argument lacks a premise its scheme needs"),
    ("attacks-references-individually", "a combination is answered one reference at a time"),
    ("unclaimed-feature", "the argument relies on what the claims do not recite"),
    ("missing-fact", "the argument lacks the fact its kind needs"),
    ("already-answered", "the examiner already answered this argument"),
    ("rebuttal-off-target", "the rebuttal does not meet the examiner's reply"),
    ("by-reference-unmatched", "the argument does not reach a claim rejected by reference"),
    ("no-pack-scheme", "no pack scheme answers this ground"), ("unknown-scheme", "no such pack scheme"),
    ("traverse-needs-spec", "a written-description traversal cites nothing from the application"),
    ("td-ownership-not-stated", "a terminal disclaimer lacks the ownership the rule needs"),
    ("abeyance-not-allowed", "abeyance is not available for a rejection"),
    ("abeyance-requested", "a request, not an answer"), ("not-allowable", "no allowability to acknowledge"),
    ("not-final", "no finality to contest"), ("after-final-amendment", "entry is not of right after final"),
    ("finding-unaddressed", "a finding is left unanswered"), ("author-note", "advice for the author"),
    # lane OUTPUT: an answer with nothing under it beyond the examiner's own position (37 CFR 1.111(b))
    ("bare-traversal", "an answer that points to no fact, rule, amendment, filed paper or inference"),
    ("item-left", "an item left unanswered on purpose"),
    ("attorney-argument", "the argument rests on the applicant's reading alone"),
    ("basis-not-recorded", "which 112(a) family is not recorded"),
    ("no-mapping-to-attack", "nothing the examiner mapped to attack"),
    ("no-rationale-recorded", "no stated reason to attack"),
    ("examiner-did-not-answer", "a prior argument the examiner did not answer"),
    # lane INFER: the author's own reasoning (Inference)
    ("inference-no-premise", "an inference names no premise: attorney argument with nothing under it"),
    ("inference-unbacked", "an examiner can dismiss it as attorney argument without evidence"),
    ("inference-restates-premise", "the conclusion only repeats a premise: use the fact"),
    # lane FRICTION2
    ("premise-kind-not-accepted", "a named argument class was given a premise kind its scheme has no slot for"),
)}

UNBACKED_ADVICE = ("attorney argument without evidence: an examiner can dismiss it; a further quotation, or a "
                   "declaration under 37 CFR 1.132, would back it")

ESTIMATE_NOTE = ("Two figures, never multiplied together. INTEGRITY estimates P(no bad item | every integrity check "
                 "accepted): citations, quotations, absences, figure readings and amendment support good, the prose "
                 "saying what the program says, and no sentence characterizing our own specification or claims. "
                 "PERSUASION is the judge-only estimate that the persuasion points hold; whether the examiner agrees "
                 "is decided by the examiner's next action, which judge rates alone do not give. Neither covers "
                 "whether the office action was read into the record correctly.")
INTEGRITY_NOTE = ("Per accepted integrity judgment the residual defect rate is q = pi*a / (pi*a + (1-pi)*(1-b)), with "
                  "pi the share of built items that are bad before judging (prior_bad, per source), a the false-accept "
                  "rate (1-(1-a)^k after k worded attempts), b the false-reject rate (ET1, 8 Dec 2026). The figure is "
                  "the product of (1 - q) with each non-exact quotation match counted at its allowance class's rate; "
                  "the floor is 1 - the sum of the upper q's. Exact code checks (verbatim quotation at a resolved "
                  "pinpoint, claim-wording slices, a statement that is the quotation) count q = 0. The old product of "
                  "(1 - a) is kept only as the diagnostic catch_all_if_all_bad.")
PERSUASION_NOTE = ("Truth label: the examiner's next action on the claims (allowance, withdrawal of the ground, or "
                   "its repetition). Judge rates alone do not give it. The figure is the judge-only estimate that every "
                   "persuasion point holds (an accepted point counts 1 - false-accept rate, a refused one only its "
                   "false-reject rate) and is labelled so. A prior (the base-rate slot) is shown beside it, "
                   "uncombined, until the combination's coefficients are measured. Persuasion does not gate compiling; "
                   "a refusal is scored advice.")
NOT_MEASURED = "integrity NOT MEASURED: figure computed from assumed rates"

# pi, the share of built items that are bad before judging, per SOURCE of the response (ET1). Placeholders: assumed.
PRIOR_BAD: dict[str, float] = {"hand-program": 0.05, "generator": 0.05, "exegized attorney draft": 0.05}
PRIOR_BAD_STATUS: dict[str, str] = {k: "assumed" for k in PRIOR_BAD}
# A quotation matched with an allowance is not an exact check: each class carries a residual defect rate of its own.
# PLACEHOLDERS, labeled assumed, unmeasured (ET1, 8 Dec 2026). "exact" is the verbatim match at a resolved pinpoint.
ALLOWANCE_RATE: dict[str, float] = {
    "elided quotation": 0.01, "bracketed alteration": 0.005, "adjacent-passage span": 0.005,
    "window match, pinpoint not resolved": 0.05, "found elsewhere (not a pinpoint pass)": 0.05,
    "figure cite": 0.01, "office action page placed by OCR": 0.01, "checked against a translation": 0.01,
    "ocr-confusable": 0.01,  # lane MECH: a pinpoint label matched with O/0, l/1/I read alike (labels only)
    # lane FIG2: a numeral's presence in a figure looked up in the sheet inventory (two image reads, both list it).
    # ASSUMED, unmeasured: no better than one figure judgment, q = residual(0.05, 0.05, 0.10) = 0.0029. One per fact
    # whose presence rests on the lookup (EMPIRICS-NEEDED: inventory read accuracy).
    "sheet-inventory": round(0.05 * 0.05 / (0.05 * 0.05 + 0.95 * 0.90), 4),
}
# Lane MECH (8 Dec 2026): what counts as exact. Only a boundary-true verbatim match (whole tokens of the source, after
# the FOLDINGS of model.normalize, which are normalization only) at a resolved pinpoint (an index key, or a pinpoint
# Reference.resolve reads). A match by the spans allowance, the whole-document fallback ("found"), an elision, a
# bracket alteration or an OCR confusable counts in its class above; a quotation found only at another passage is the
# error wrong-pinpoint, and an elision whose source gap holds a word of model.ELISION_NEGATIONS the error
# elision-drops-negation.
# The persuasion prior's slot (ET1): every field but p_reject_next may be None.
BASE_RATE_FIELDS = ("p_reject_next", "unit", "posture", "n_examiner", "n_art_unit", "as_of", "source")
PERSUASION_COMBINATION = {"form": "logit(p) = c0 + c1*logit(prior) + c2*judge_score", "c0": None, "c1": None,
                          "c2": None, "status": "unmeasured: prior and judge score are reported side by side, uncombined"}


def estimate(keys, figure: str | None = None) -> dict:
    """Product of (1 - false-accept rate) and union-bound floor over a set of judgment keys; with ``figure``, over the
    keys whose kind counts toward that figure only. For integrity this is NOT the confidence (see ``integrity``): it is
    the chance the checks would catch every item if every item were bad (the diagnostic catch_all_if_all_bad)."""
    kinds = _kinds_by_key()
    keys = [k for k in dict.fromkeys(keys) if k in kinds and (figure is None or _judge.figure_of(kinds[k]) == figure)]
    oks = _oks_by_key() if figure == _judge.PERSUASION else {}
    by_kind: dict[str, int] = {}
    point, upper_sum, measured, assumed, refused = 1.0, 0.0, 0, 0, 0
    for k in keys:
        kind = kinds[k]
        by_kind[kind] = by_kind.get(kind, 0) + 1
        r = _judge.rates(kind, k)
        if oks.get(k) is False:  # a persuasion refusal: the point holds only if the refusal was the judge's mistake
            refused += 1
            point *= r["false_reject"]
            upper_sum += 1 - r["false_reject"]
        else:
            point *= 1 - r["false_accept"]
            upper_sum += r["false_accept_upper"]
        if r["basis"] == "measured":
            measured += 1
        else:
            assumed += 1
    return {"judgments": len(keys), "by_kind": by_kind, "measured": measured, "assumed": assumed,
            **({"refused": refused} if figure == _judge.PERSUASION else {}),
            "all_correct": round(point, 4), "floor": round(max(0.0, 1 - upper_sum), 4)}


def residual(pi: float, a: float, b: float) -> float:
    """q = P(bad | accepted) = pi*a / (pi*a + (1-pi)*(1-b))."""
    den = pi * a + (1 - pi) * (1 - b)
    return pi * a / den if den > 0 else 1.0


def integrity(keys, pi: float, pi_status: str = "assumed", attempts: dict | None = None,
              allowances: list | None = None, exclude: dict | None = None) -> dict:
    """The integrity figure: P(no bad item | all accepted) = product of (1 - q_i) over the accepted integrity
    judgments, times (1 - r) for each non-exact quotation match of allowance class rate r. ``attempts``: key -> k
    worded attempts judged before the pass (a becomes 1-(1-a)^k). Refused integrity judgments are not in the product
    (they are errors) and are counted. ``exclude`` (lane FIG2): key -> "undetermined" | "confirmed": a figure reading
    the panel could not settle, or one a person confirmed (exact), is left out of the product and counted."""
    kinds, oks = _kinds_by_key(), _oks_by_key()
    attempts = attempts or {}
    exclude = exclude or {}
    keys = [k for k in dict.fromkeys(keys) if k in kinds and _judge.figure_of(kinds[k]) == _judge.INTEGRITY]
    left_out = {"figure_undetermined": sum(1 for k in keys if exclude.get(k) == "undetermined"),
                "figure_confirmed": sum(1 for k in keys if exclude.get(k) == "confirmed")}
    keys = [k for k in keys if k not in exclude]
    by_kind: dict[str, dict] = {}
    point, q_sum, q_up_sum, catch, measured, assumed, refused = 1.0, 0.0, 0.0, 1.0, 0, 0, 0
    est = 1.0  # lane EXEG: the same product on point estimates, kept beside the figure
    for k in keys:
        kind = kinds[k]
        if oks.get(k) is False:
            refused += 1
            continue
        r = _judge.rates(kind, k)
        n = max(1, int(attempts.get(k, 1)))
        is_m = r["basis"] == "measured" and r["reject_basis"] == "measured"
        a, a_up = 1 - (1 - r["false_accept"]) ** n, 1 - (1 - r["false_accept_upper"]) ** n
        q_pt, q_up = residual(pi, a, r["false_reject"]), residual(pi, a_up, r["false_reject_upper"])
        # lane EXEG: a measured rate enters the figure at its one-sided 95% upper bound (exact Clopper-Pearson); an
        # assumed rate has no bound, so its point value is used (for it the two are the same number)
        q = q_up if (r["basis"] == "measured" or r["reject_basis"] == "measured") else q_pt
        point *= 1 - q
        est *= 1 - q_pt
        q_sum, q_up_sum, catch = q_sum + q, q_up_sum + q_up, catch * (1 - r["false_accept"])
        d = by_kind.setdefault(kind, {"n": 0, "q": 0.0, "q_upper": 0.0, "q_point": 0.0, "a": r["false_accept"],
                                      "b": r["false_reject"], "basis": r["basis"] if is_m or r["basis"] != "measured"
                                      else "partly measured",
                                      **({"a_upper": r["false_accept_upper"], "b_upper": r["false_reject_upper"],
                                          "n_bad": r.get("n_bad"), "n_sound": r.get("n_sound"),
                                          "record": r.get("record"), "source": r.get("source"),
                                          "bound": r.get("bound")} if r.get("bound") else {}),
                                      **({"panel": r["panel"], "joint": r["joint"]} if r.get("panel") else {})})
        d["n"] += 1
        if r.get("assumed_because"):  # lane OBJ: asked outside the measured configuration (e.g. several places)
            d["assumed_by_key"] = d.get("assumed_by_key", 0) + 1
            d["assumed_because"] = r["assumed_because"]
            if d["basis"] == "measured":
                d["basis"] = "partly measured"
        d["q"], d["q_upper"], d["q_point"] = max(d["q"], q), max(d["q_upper"], q_up), max(d["q_point"], q_pt)
        if n > 1:
            d["reworded_attempts"] = d.get("reworded_attempts", 0) + 1
        measured += is_m
        assumed += not is_m
    classes: dict[str, int] = {}
    for cls in allowances or []:
        rate = ALLOWANCE_RATE[cls]
        classes[cls] = classes.get(cls, 0) + 1
        point *= 1 - rate
        est *= 1 - rate
        q_sum, q_up_sum = q_sum + rate, q_up_sum + rate
    for d in by_kind.values():
        d["q"], d["q_upper"], d["q_point"] = round(d["q"], 6), round(d["q_upper"], 6), round(d["q_point"], 6)
    judged = sum(d["n"] for d in by_kind.values())
    is_measured = assumed == 0 and pi_status == "measured" and not classes
    kinds_status = {k: ({"status": "measured", "n_bad": d.get("n_bad"), "n_sound": d.get("n_sound"),
                         "record": d.get("record"), "source": d.get("source")} if d["basis"] == "measured"
                        else {"status": d["basis"],
                              **({"assumed_by_key": d["assumed_by_key"], "assumed_because": d["assumed_because"]}
                                 if d.get("assumed_by_key") else {})}) for k, d in by_kind.items()}
    return {"judgments": judged, "by_kind": {k: d["n"] for k, d in by_kind.items()}, "q_by_kind": by_kind,
            "measured": measured, "assumed": assumed, "refused": refused, "prior_bad": pi, "prior_bad_status": pi_status,
            "allowance_classes": classes, **left_out,
            "all_correct": round(point, 4), "all_correct_point": round(est, 4),
            "floor": round(max(0.0, 1 - q_up_sum), 4),
            "expected_undetected_defects": round(q_sum, 4), "catch_all_if_all_bad": round(catch, 4),
            "kinds_status": kinds_status,
            "measured_status": "measured" if is_measured else status_line(kinds_status, pi_status, classes)}


def status_line(kinds_status: dict, pi_status: str = "assumed", classes: dict | None = None) -> str:
    """The integrity status in words (lane EXEG): NOT MEASURED when no kind in the figure is measured; "integrity partly
    measured: <kinds> measured; N kinds assumed" when some are (with the prior and allowance classes named when they
    are assumed)."""
    meas = [k for k, s in kinds_status.items() if s.get("status") == "measured"]
    if not meas:
        return NOT_MEASURED
    rest = [k for k in kinds_status if k not in meas]
    return (f"integrity partly measured: {', '.join(meas)} measured; {len(rest)} kinds assumed"
            + (f" ({', '.join(rest)})" if rest else "")
            + (f"; allowance classes assumed ({', '.join(classes)})" if classes else "")
            + ("; prior pi assumed" if pi_status != "measured" else ""))


def _oks_by_key() -> dict[str, bool]:
    out = {j["key"]: j["ok"] for j in _judge.config.log}
    for k, v in _judge.config.cache.items():
        out.setdefault(k, v["ok"])
    return out


def persuasion(keys, base_rate: dict | None = None) -> dict:
    """The persuasion figure: the judge-only estimate, labelled so; a prior (the base-rate slot), when supplied, is
    shown beside it UNCOMBINED while PERSUASION_COMBINATION's coefficients are unmeasured."""
    e = estimate(keys, _judge.PERSUASION)
    e["judge_only"] = True
    e["base_rate"] = base_rate
    e["label"] = "judge only; no base rate set" if base_rate is None else "judge only; prior shown beside it, uncombined"
    if base_rate is not None:
        e["prior_p_reject_next"] = base_rate.get("p_reject_next")
        e["combined"] = None
        e["combination"] = dict(PERSUASION_COMBINATION)
    return e


def _not_measured_why(kind: str) -> str:
    """Lane OBJ: for a kind with a shipped study that does not apply to the judge in use, why (e.g. the recheck
    format is on); "" otherwise."""
    if not any(r.get("kind") == kind for r in _judge.MEASURED.get("records", [])) or _judge.config.judge is None:
        return ""
    why = _judge.measured_mismatch(kind)
    return f" [not the measured configuration: {why}]" if why else ""


def figures_line(conf: dict) -> list[str]:
    """The two confidence figures as report lines (never one number)."""
    whole = conf.get("response") or {}
    i, p = whole.get("integrity") or {}, whole.get("persuasion") or {}
    out = []
    if i:
        exact = conf.get("exact_checks") or {}
        out.append(f"  INTEGRITY: {i['all_correct']:.4f} (floor {i['floor']:.4f}) = P(no bad item | all accepted) over "
                   f"{i['judgments']} judgments, expected undetected defects {i['expected_undetected_defects']:.4f}; "
                   f"pi {i['prior_bad']} ({i['prior_bad_status']}); {i['measured_status']}; "
                   f"{exact.get('exact', 0)} exact code checks, allowance classes {json_compact(i['allowance_classes'])}; "
                   f"diagnostic catch_all_if_all_bad {i['catch_all_if_all_bad']:.4f}")
        if i.get("allowance_classes"):  # lane FRICTION2: per class, count, rate and its factor in the product
            cl = i["allowance_classes"]
            tot = 1.0
            for c, n in cl.items():
                tot *= (1 - ALLOWANCE_RATE[c]) ** n
            out.append("    allowance classes (each item a printed statement rests on, once): " + "; ".join(
                f"{c} {n} x q {ALLOWANCE_RATE[c]} -> x{(1 - ALLOWANCE_RATE[c]) ** n:.4f}" for c, n in cl.items())
                + f"; together x{tot:.4f}")
        fx = conf.get("facts") or {}
        if fx:
            out.append(f"    facts: {fx['quoted_only']} quoted only (exact), {fx['paraphrased_and_judged']} paraphrased "
                       f"and judged, {fx['own_document_paraphrase']} own-document paraphrase(s); integrity "
                       f"{fx['integrity_as_is']:.4f} as is, {fx['integrity_if_every_paraphrase_were_its_quotation']:.4f}"
                       f" if every paraphrase were its quotation")
        if i.get("q_by_kind"):
            out.append("    q upper by kind: " + ", ".join(f"{k} {d['n']} x {d['q_upper']:.5f}"
                                                         for k, d in i["q_by_kind"].items()))
            out.append("    rates by kind: " + "; ".join(
                (f"{k} MEASURED (a {d['a']:.4f}, upper {d['a_upper']:.4f} of {d['n_bad']} bad; b {d['b']:.4f}, upper "
                 f"{d['b_upper']:.4f} of {d['n_sound']} sound; {d['record']}; figure uses the upper bounds)"
                 if d.get("bound") else f"{k} {d['basis']} (a {d['a']:g}, b {d['b']:g})" + _not_measured_why(k))
                for k, d in i["q_by_kind"].items())
                + (f"; on point estimates the figure would be {i['all_correct_point']:.4f}"
                   if i.get("all_correct_point") is not None and i["all_correct_point"] != i["all_correct"] else ""))
    if p:
        prior = p.get("prior_p_reject_next")
        tail = (f"; prior p_reject_next {prior} ({(p.get('base_rate') or {}).get('unit')}), uncombined (coefficients "
                f"unmeasured)" if p.get("base_rate") is not None else "")
        out.append(f"  PERSUASION ({p['label']}; truth label: the examiner's next action): {p['judgments']} judgments "
                   f"({p['measured']} measured, {p['assumed']} on assumed rates); all-correct estimate "
                   f"{p['all_correct']:.2f}, floor {p['floor']:.2f}{tail}")
    return out


def bucket_counts(i: dict) -> dict:
    """Lane GATE: an integrity figure's accepted judgments by kind, each with its basis (measured / assumed / partly
    measured), and its allowance-class items."""
    return {"judgments": i.get("judgments", 0), "measured": i.get("measured", 0), "assumed": i.get("assumed", 0),
            "refused": i.get("refused", 0),
            "by_kind": {k: {"n": d["n"], "basis": d["basis"]} for k, d in (i.get("q_by_kind") or {}).items()},
            "allowance_classes": dict(i.get("allowance_classes") or {})}


def counts_phrase(c: dict) -> str:
    kinds = ", ".join(f"{k} {d['n']} {d['basis']}" for k, d in c["by_kind"].items()) or "none"
    cls = sum((c.get("allowance_classes") or {}).values())
    return (f"{c['judgments']} accepted judgment(s) ({c['measured']} measured, {c['assumed']} assumed: {kinds})"
            + (f", {cls} allowance-class item(s)" if cls else ""))


def estimate_lines(g: dict) -> list[str]:
    """Lane GATE: the integrity estimate per rejection, for other matters and for the whole paper, as report lines,
    labelled advisory (or enforced, under check(enforce_estimate=True))."""
    est = g.get("estimate") or {}
    whole = est.get("whole") or {}
    if whole.get("all_correct") is None or not (whole.get("judgments") or whole.get("allowance_classes")):
        return []  # nothing estimated (no judgment, no allowance-class match): the status line says so
    thr = g.get("threshold")
    role = ("ENFORCED: the whole-paper figure gates compiling" if g.get("enforced")
            else "advisory, not a compile condition; ruling 2026-12-09")
    st = "" if g.get("status") == "measured" else f" [{g.get('status', NOT_MEASURED)}]"

    def fig(x):
        if not (x.get("judgments") or x.get("allowance_classes")) or x.get("all_correct") is None:
            return "nothing estimated"
        low = thr is not None and x["all_correct"] < thr
        return f"{x['all_correct']:.4f}" + (" UNDER" if low else "")

    parts = [f"{rid} {fig(x)}" for rid, x in (est.get("rejections") or {}).items()]
    parts.append(f"other {fig(est.get(OTHER_BUCKET) or {})}")
    out = [f"  INTEGRITY ESTIMATE ({role}): whole paper {fig(whole)} (floor {whole['floor']:.4f})"
           + (f" against {thr:g}" if thr is not None else ", no threshold set") + st
           + "; by rejection: " + ", ".join(parts)]
    return out


def persuasion_view_lines(view: dict) -> list[str]:
    """The per-rejection persuasion view as report lines (lane INFER)."""
    if not view:
        return []
    c = view.get("counts") or {}
    w = view.get("weakest")
    out = [f"  PERSUASION BY REJECTION ({view.get('label')}): answered-and-carrying {len(c.get('answered-and-carrying', []))}"
           f", answered-doubtful {len(c.get('answered-doubtful', []))}, unanswered {len(c.get('unanswered', []))}"
           + (f", held in abeyance {len(c['held in abeyance'])}" if c.get("held in abeyance") else "")
           + (f"; weakest: {w['rejection']} {w['estimate']:.2f} ({w['status']})" if w else "; weakest: none answered")]
    for x in view.get("rejections") or []:
        est_ = f", estimate {x['estimate']:.2f}" if x.get("estimate") is not None else ""
        out.append(f"    {x['rejection']} ({x['ground']}): {x['status']}{est_} over {x['persuasion_judgments']} "
                   f"persuasion judgment(s)" + (f"; refused: {', '.join(x['refused'][:6])}" if x["refused"] else "")
                   + (f"; rests on {x['unbacked_inferences']} unbacked inference(s)" if x["unbacked_inferences"] else ""))
    return out


def composition_lines(comp: dict) -> list[str]:
    """What the response is made of (lane INFER): reconstruction from the record against the author's own reasoning."""
    w = comp.get("response")
    if not w:
        return []
    line = (f"  COMPOSITION: facts quoted only {w['facts_quoted_only']}, paraphrased {w['facts_paraphrased']}, absences "
            f"{w['absences']}, claim recitations {w['claim_recitations']}, figure readings {w['figure_readings']}, "
            f"authorities {w['authorities']}, filed {w['filed']}; arguments {w['arguments']} "
            f"({json_compact(w['arguments_by_scheme'])}); INFERENCES (the author's own sentences) {w['inferences']}: "
            f"backed {w['inferences_backed']}, unbacked {w['inferences_unbacked']}")
    out = [line]
    for rid, x in (comp.get("rejections") or {}).items():
        if x["arguments"]:
            out.append(f"    {rid}: quoted only {x['facts_quoted_only']}, paraphrased {x['facts_paraphrased']}, absences "
                       f"{x['absences']}, arguments {x['arguments']}, inferences {x['inferences']} (backed "
                       f"{x['inferences_backed']}, unbacked {x['inferences_unbacked']})")
    return out


def inference_lines(log: list) -> list[str]:
    if not log:
        return []
    out = ["  inferences (the author's own sentences; judged under persuasion by 'follows', guarded under integrity):"]
    for x in log:
        out.append(f"    [{x['rejection']} {x['scheme']}] “{x['conclusion'][:160]}”"
                   + (" (read from NoRationale)" if x.get("implicit") else ""))
        out += [f"      premise: {p[:160]}" for p in x["premises"]]
        out.append(f"      follows: {x['follows'] or 'not judged'}" + (f" ({x['follows_reason'][:160]})"
                                                                      if x.get("follows_reason") else "")
                   + f"; guard: {x['guard']}; " + (f"backed by {x['backing'][:100]}" if x["backed"] else
                                                   "UNBACKED: " + UNBACKED_ADVICE))
    return out


def json_compact(d) -> str:
    return ", ".join(f"{k} {v}" for k, v in (d or {}).items()) or "none"


def _kinds_by_key() -> dict[str, str]:
    out = {j["key"]: j["kind"] for j in _judge.config.log}
    for k, v in _judge.config.cache.items():
        out.setdefault(k, v["question"]["kind"])
    return out


@dataclass
class Report:
    name: str
    issues: list[Issue]
    standing: list[Standing]
    rejections: list[Rejection]
    level: str = "draft"
    confidence: dict = field(default_factory=dict)
    scores: dict = field(default_factory=dict)  # persuasiveness, robustness, assertiveness (lane CONF)
    persuasion_mode: str = "advice"
    integrity_threshold: float | None = None
    enforce_estimate: bool = False  # lane GATE: the whole-paper estimate gates compiling (off by the 9 Dec ruling)
    measured: bool = False  # the integrity figure rests on measured rates only
    read_from_prose: bool = False  # lane EXEG: a draft read by exegize: never "compiles", an estimate

    @property
    def advice(self):
        """Persuasion refusals scored as advice (they do not stop compiling unless persuasion="gate"), and the
        integrity estimate's advisories (``integrity-estimate-low``, lane GATE)."""
        return [i for i in self.issues if i.severity == "advice"]

    @property
    def estimate_advisories(self):
        """Lane GATE: the integrity estimate under the threshold, per rejection, other matters or the whole paper."""
        return [i for i in self.issues if i.code == ESTIMATE_LOW]

    @property
    def errors(self):
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self):
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def codes(self) -> set[str]:
        return {i.code for i in self.issues}

    def by_figure(self, figure: str) -> list[Issue]:
        return [i for i in self.issues if i.figure == figure]

    def errors_by_figure(self) -> dict[str, int]:
        return {f: sum(1 for i in self.errors if i.figure == f) for f in (_judge.INTEGRITY, _judge.PERSUASION)}

    def __str__(self):
        whole = self.confidence.get("response", {})
        n = sum(x.get("judgments", 0) for x in whole.values() if isinstance(x, dict))
        split = self.errors_by_figure()
        integ = whole.get(_judge.INTEGRITY) or {}
        assumed = (integ.get("judgments") or integ.get("allowance_classes")) and integ.get("measured_status") != "measured"
        if self.read_from_prose:  # lane EXEG: a draft read from prose never reads "compiles"
            from .exegize import DRAFT_LABEL, DRAFT_LABEL_UNJUDGED
            head = (f"DRAFT READ FROM PROSE: integrity {integ.get('all_correct', 1.0):.4f} ("
                    + (DRAFT_LABEL if _judge.config.judge is not None else DRAFT_LABEL_UNJUDGED)
                    + f"); integrity errors {split[_judge.INTEGRITY]}, other errors {split[_judge.PERSUASION]}")
        elif self.ok:
            # lane GATE (ruling 9 Dec 2026): say which rates the estimate used and that it did not decide compiling
            g0 = self.confidence.get("gate") or {}
            ms = integ.get("measured_status") or ""
            rates = ("measured" if not assumed else "partly measured" if ms.startswith("integrity partly measured")
                     else "assumed")
            if not n and not integ.get("allowance_classes"):
                head = "compiles (no model judgments were made)"
            elif self.enforce_estimate and g0.get("threshold") is not None:
                head = f"compiles (integrity estimate on {rates} rates, at or above the enforced {g0['threshold']:g})"
            else:
                head = f"compiles (integrity estimate on {rates} rates: advisory, not a compile condition)"
        else:
            why = ("unsound, refused or below the enforced threshold" if self.enforce_estimate
                   else "unsound, refused or unjudged")
            head = (f"DOES NOT COMPILE (integrity errors {split[_judge.INTEGRITY]}"
                    f"{': ' + why if split[_judge.INTEGRITY] else ': none'}; "
                    f"other errors {split[_judge.PERSUASION]})")
        n_est = len(self.estimate_advisories)
        lines = [f"{self.name} [{self.level}]: {head} ({len(self.errors)} errors, {len(self.warnings)} warnings, "
                 f"{len(self.advice) - n_est} persuasion advice"
                 + (f", {n_est} integrity estimate advisory note{'' if n_est == 1 else 's'}" if n_est else "") + ")"]
        lines += estimate_lines(self.confidence.get("gate") or {})
        lk = self.confidence.get("lookups")
        if lk and _judge.config.judge is not None:  # lane FRICTION2: the look-up bound and the look-ups used
            lines.append("  LOOK-UPS: " + ("off: no record installed" if not lk["record"] else
                                           "off: bound 0 (each question one call, no look-up index)" if lk["off"] else
                                           f"bound {lk['bound']} per question")
                         + f"; {lk['used']} look-up(s) used in {lk['judgments_with_lookups']} judgment(s)"
                         + (f", {lk['refused']} refused at the bound" if lk["refused"] else ""))
        if n:
            lines += figures_line(self.confidence)
        fr = self.confidence.get("figure_readings") or {}
        if fr.get("visual_readings") or fr.get("inventory_lookups"):  # lane FIG2
            lines.append(f"  FIGURES: {fr.get('inventory_lookups', 0)} presence lookup(s) in the sheet inventory; "
                         f"{fr.get('visual_readings', 0)} visual reading(s): {fr.get('shown', 0)} shown, "
                         f"{fr.get('not_shown', 0)} not shown, {fr.get('undetermined', 0)} undetermined (left out of "
                         f"integrity), {fr.get('confirmed', 0)} confirmed by a person")
        if fr.get("review_notice"):
            lines.append("  figure readings for human review:")
            for x in fr.get("for_human_review") or []:
                c = x.get("confirmed")
                lines.append(f"    - {x['label']}: “{x['statement'][:160]}” | sheets: "
                             f"{'; '.join(sh['file'] for sh in x['sheets']) or '-'} | reads: "
                             f"{'; '.join(r['by'] + ' ' + r['answer'] for r in x['reads'])} | "
                             + (f"CONFIRMED {c['answer']} by {c['by']} ({c['date']})" if c else "NOT CONFIRMED"))
        if self.scores:
            ps = self.scores.get("persuasiveness") or {}
            lines.append(f"  SCORES (estimates, never multiplied together): persuasiveness {ps['score']:.2f} = the "
                         f"weakest answered rejection, {ps.get('weakest_rejection')} ({ps.get('weakest_status')}; "
                         f"{ps.get('label')})" if ps.get("score") is not None
                         else "  SCORES (estimates, never multiplied together): persuasiveness not estimated (no "
                              "rejection is answered)")
            lines[-1] += "; robustness not estimated (deferred); assertiveness not estimated (deferred)"
        lines += persuasion_view_lines(self.confidence.get("persuasion_by_rejection") or {})
        lines += composition_lines(self.confidence.get("composition") or {})
        from .cost import amendment_lines  # lane COST: reported only, not a forecast
        lines += amendment_lines(self.confidence.get("amendment"))
        for r in self.rejections:
            mine = [s for s in self.standing if s.rejection == r.id]
            won = [s.claim for s in mine if s.overcome]
            lost = [s.claim for s in mine if not s.overcome and not s.deferred]
            held = [s.claim for s in mine if s.deferred]
            parts = []
            if won:
                parts.append(f"{claims_phrase(won)} overcome")
            if lost:
                parts.append(f"{claims_phrase(lost)} STAND")
            if held:
                parts.append(f"{claims_phrase(held)} held in abeyance")
            refs = refs_phrase(r)
            lines.append(f"  {r.id} ({ground_phrase(r)}{', ' + refs if refs else ''}): "
                         + "; ".join(parts or ["no live claims"]))
        order = {"error": 0, "advice": 1, "warning": 2, "info": 3}
        for fig, title in ((_judge.INTEGRITY, "integrity (citations, quotations, support, no characterization of "
                                              "our own specification or claims; its errors stop compiling, its "
                                              "estimate is advisory" + (" and enforced" if self.enforce_estimate
                                                                         else "") + ")"),
                           (_judge.PERSUASION, "persuasion (do the arguments carry; the examiner decides; a refusal "
                                               "is scored advice, an unanswered ground is still an error)")):
            mine = sorted(self.by_figure(fig), key=lambda i: order.get(i.severity, 4))
            if mine:
                lines.append(f"  {title}: {sum(i.severity == 'error' for i in mine)} error(s), "
                             f"{sum(i.severity == 'advice' for i in mine)} advice")
                lines += [f"    {i}" for i in mine]
        lines += inference_lines((self.confidence.get("composition") or {}).get("inferences") or [])
        if self.confidence.get("refusals"):
            lines.append("  refusals by the judge, most likely wrong first (false-reject rate):")
            lines += [f"    {x['false_reject']:.2f} [{x['figure']}] {x['code']} ({x['kind']}): {x['message'][:90]}"
                      for x in self.confidence["refusals"]]
        return "\n".join(lines)


# ------------------------------------------------------------ premises
_OA = frozenset({"office_action"})
RULE_FREE = ("claim-construction",)  # compiles as a claim_construction sentence: no rule premise


@dataclass(eq=False)
class Premise:
    tag: str  # rule | claim | mapping | rationale | item | finding | final | ack | amendment | change | procedural | fact
    obj: object
    type: str  # the Lexpile sentence type it compiles to
    kinds: frozenset  # the source kinds its support cites
    forced: bool = True  # False: only placed where a slot asks for its type


def _is_amend(x) -> bool:
    return isinstance(x, Amendment)


def _amend_premise(a) -> "Premise":
    return Premise("amendment", a, "amendment",
                   frozenset({a.support.ref.kind}) if a is not None and a.support is not None else frozenset(), True)


def _fact_premise(f) -> "Premise":
    if isinstance(f, Absent):
        return Premise("fact", f, "absence", frozenset({f.ref.kind}))
    if isinstance(f, (Teaches, Depicts, Definition)):
        return Premise("fact", f, "fact", frozenset({f.ref.kind}))
    if isinstance(f, Recites):
        return Premise("fact", f, "claim_language", frozenset({"claims"}))
    if isinstance(f, Rebuts):
        return Premise("fact", f, "examiner_position" if f.facts else "fact", _OA if f.facts else frozenset())
    if isinstance(f, ExaminerSays):
        return Premise("fact", f, "examiner_position", _OA)
    if isinstance(f, Filed):
        return Premise("fact", f, "procedural", frozenset())
    if isinstance(f, Inference):  # compiles as an argument sentence over its own premises (lane INFER)
        return Premise("fact", f, "argument", frozenset())
    if isinstance(f, Authority):
        return Premise("fact", f, "rule", frozenset({"mpep" if f.cite.upper().startswith("MPEP") else "case"}))
    return Premise("fact", f, "fact", frozenset())  # Asserted: a declared gap, cites nothing


FACT_KINDS = (Teaches, Absent, Depicts, Recites, Definition, Authority, Filed, ExaminerSays, Rebuts, Inference, Asserted)
# Lane FRICTION2: premise kinds a named argument class takes beyond its pack scheme's slots. Each is a rule the
# library's own check already applies to that scheme: for a 103 missing limitation, a quotation from a reference AT the
# place the examiner cited for the limitation covers that reference (lane INFER, drafter friction 6).
EXTRA_PREMISE_TYPES: dict[str, tuple[str, ...]] = {"no-obviousness-missing-limitation": ("fact",)}


def accepted_types(scheme: str) -> set[str]:
    """The Lexpile sentence types a named argument class of this scheme takes as premises: its pack scheme's premise
    and side-premise slot types, an Inference (usable as a premise of any argument; it compiles as an argument
    sentence), and EXTRA_PREMISE_TYPES."""
    sch = SCHEMES.get(scheme) or {}
    return ({t for sl in list(sch.get("premises") or []) + list(sch.get("side_premises") or []) for t in sl["types"]}
            | {"argument"} | set(EXTRA_PREMISE_TYPES.get(scheme, ())))


# ------------------------------------------------------------ response
class Response:
    def __init__(self, matter: Matter, name: str = "response"):
        self.matter = matter
        self.name = name
        self.attacks: list[tuple[Rejection, Argument]] = []
        self.amendments: list[Amendment] = []
        self.cancelled: set[int] = set()
        self.redepend: dict[int, int] = {}
        self.multi: dict[int, list[int]] = {}  # claims given more than one parent
        self.new_claims: dict[int, Claim] = {}
        self.compile_error: PatentsError | None = None
        self.extra_issues: list[Issue] = []  # problems found while reading a draft into this response
        self.stages: list = []  # model stages that built this response (e.g. a draft reader)
        self.addressed: dict[str, tuple[str, str]] = {}  # finding id -> ("address" | "leave" | "argue", text)
        self.others: list[tuple[str, Argument]] = []  # answers to findings (by id) and to "final"
        self._corr: dict = {}
        # lane CONF: the persuasion base rate, per response and per rejection id; None = "no base rate set"
        self.base_rate: dict | None = None  # the persuasion prior's slot (BASE_RATE_FIELDS)
        self.base_rates: dict[str, dict | None] = {}
        # lane CONF (ET1): where this response's items came from, pi for that source, and worded attempts per fact
        self.source = "hand-program"
        self.prior_bad: float | None = None
        self.prior_bad_status = "assumed"
        self.attempts: dict[str, int] = {}
        self._reworded: list = []
        self._implicit: dict[int, Inference] = {}  # lane INFER: NoRationale(missing=str) read as an Inference
        self._inference_log: list[dict] = []

    # ---- authoring ---------------------------------------------------
    def run(self, strategy) -> "Response":
        """Run a strategy function. A fact or argument that fails stops it, like a compile error."""
        try:
            strategy(self)
        except PatentsError as e:
            self.compile_error = e
        return self

    def attack(self, rejection: Rejection, argument: Argument) -> Argument:
        if not isinstance(rejection, Rejection):
            return self.answer(rejection, argument)
        if isinstance(argument, _OnItem):  # the pack scheme depends on the ground (and the item's basis)
            argument.scheme = argument.scheme_for(rejection.ground, self.basis(rejection, argument)[0])
        self.attacks.append((rejection, argument))
        return argument

    def answer(self, target, argument: Argument) -> Argument:
        """Answer a rejection or objection, a finding (``Finding`` or its id), or ``"final"`` (the finality)."""
        if isinstance(target, Rejection):
            return self.attack(target, argument)
        if isinstance(target, Finding):
            target = target.id
        if isinstance(target, str):  # "final", or a finding id (an unknown id is reported by check)
            self.others.append((target, argument))
            if target != "final":
                self.addressed[target] = ("argue", argument.text or getattr(argument, "scheme", ""))
            return argument
        raise TypeError("answer() takes a Rejection, a Finding or finding id, or \"final\"")

    def basis(self, rej: Rejection, arg=None) -> tuple[str, bool]:
        """The recorded pack sub-ground for an answer: the item's, the rationale's, else the rejection's.
        Second value: True when a 112(a) answer has no basis recorded."""
        it = self._item(rej, arg) if arg is not None and getattr(arg, "target", "") == "item" else None
        rat = self.target_rationale(rej, arg) if arg is not None and getattr(arg, "target", "") == "rationale" else None
        b = (it.basis if it else "") or (rat.basis if rat else "") or rej.basis
        _, missing = pack_grounds(rej.ground, b)
        from .rules import basis_name
        return basis_name(b), missing

    def amend(self, claim: int, *, add: str | None = None, incorporate: int | None = None,
              support: Pincite | None = None, delete: str | None = None, replace: tuple | None = None,
              insert: tuple | None = None) -> Amendment:
        """Add new words to a claim, delete words from it, replace words (``replace=(old, new)``), insert words
        after given words (``insert=(new, after)``), or pull a dependent claim up into it."""
        a = Amendment(claim, add, incorporate, support, delete=delete, replace=tuple(replace) if replace else None,
                      insert=tuple(insert) if insert else None)
        # a replacement is made wherever the words occur in the claim; an insertion at the first place only
        for old, new, n in ([(*a.replace, 0)] if a.replace else []) + (
                [(a.insert[1], a.insert[1] + " " + a.insert[0], 1)] if a.insert else []):
            if claim in self.all_claims:
                for e in self.all_claims[claim].elements:
                    if normalize(old) in normalize(e.text) and e not in a.removed:
                        a.removed.append(e)
                        a.new_elements.append(Element(claim, e.label + "'", _swap(e.text, old, new, n)))
                        if n == 1:
                            break
        if delete and claim in self.all_claims:
            for e in self.all_claims[claim].elements:
                if normalize(delete) in normalize(e.text):
                    a.removed.append(e)
                    rest = re.sub(r"\s+", " ", re.sub(re.escape(delete), " ", e.text, flags=re.I)).strip(" ,;")
                    if rest:
                        a.new_elements.append(Element(claim, e.label + "'", rest))
        if add:
            n = sum(1 for x in self.amendments if x.claim == claim and x.add) + 1
            a.new_elements.append(Element(claim, f"+{n}", add))
        if incorporate is not None and incorporate in self.matter.claims:
            a.new_elements = list(self.matter.claims[incorporate].elements)
            self.cancelled.add(incorporate)
            for c, cl in self.matter.claims.items():
                if cl.depends_on == incorporate:
                    self.redepend[c] = claim
        self.amendments.append(a)
        return a

    def cancel(self, claim: int) -> None:
        self.cancelled.add(claim)

    def claim_text(self, n: int) -> str:
        """Claim n in full as this response amends it (deletions, replacements and insertions applied, added
        words appended; an incorporated claim is named)."""
        c = self.all_claims.get(n)
        if c is None:
            return ""
        t = c.text
        extra = []
        for a in self.amendments:
            if a.claim != n or a.claim in self.new_claims and a.add == c.text:
                continue
            if a.delete:
                t = _swap(t, a.delete, "")
            if a.replace:
                t = _swap(t, a.replace[0], a.replace[1], 0)
            if a.insert:
                t = _swap(t, a.insert[1], a.insert[1] + " " + a.insert[0])
            if a.add:
                extra.append(a.add)
            if a.incorporate is not None and a.incorporate in self.all_claims:
                extra.append("the limitations of claim " + str(a.incorporate) + ": "
                             + "; ".join(e.text for e in self.all_claims[a.incorporate].elements))
        t = re.sub(r"\s+", " ", t).strip()
        # lane RECFIX: a dependency this response changes (``depend``, or a parent cancelled into another claim by
        # incorporation) is read as changed: real_18792139 printed "Claim 8 recites “… of claim 3”" after claim 8
        # was made to depend from claim 1
        new_parent = self.redepend.get(n)
        if new_parent is not None and c.depends_on is not None and new_parent != c.depends_on:
            ons = self.multi.get(n, [new_parent])
            ref = f"claim {ons[0]}" if len(ons) == 1 else "any one of claims " + ", ".join(map(str, ons))
            t = re.sub(rf"\bclaim\s+{c.depends_on}\b", lambda _m: ref, t, count=1)
        if extra:
            t = t.rstrip(".") + "; " + "; ".join(extra) + "."
        return t

    def host_claim(self, n: int) -> int:
        """Lane RECFIX: the claim that carries claim n's own limitations after this response: n itself, or, when n
        was cancelled into another claim by ``amend(…, incorporate=n)``, that claim (followed through a chain). A
        cancelled claim is never said to recite anything; its limitation is printed as the amended claim's."""
        seen: set[int] = set()
        while n in self.cancelled and n not in seen:
            seen.add(n)
            a = next((a for a in self.amendments if a.incorporate == n), None)
            if a is None:
                break
            n = a.claim
        return n

    def amends_claims(self) -> bool:
        return bool(self.amendments or self.cancelled or self.redepend or self.new_claims)

    def claim_listing(self) -> list[dict]:
        """Lane INFER (drafter friction 4): the complete claim listing a reply that amends must carry, 37 CFR
        1.121(c): every claim ever presented, in order, with its status identifier; a currently amended claim with
        its changes marked (added words <u>underlined</u>, deleted words <s>struck</s> or [[bracketed]] when five
        characters or fewer); a canceled claim by number and status only. Built by code from the response's own
        amendments, cancellations and changed dependencies; every line is a locked span (a writer never sees it).
        "Previously Presented" is used for a claim the record's claim versions show was amended or added by an earlier
        reply (``claims_presented_before``), and for claims named in ``self.previously_presented``; every other
        unchanged claim is "Original" (never guessed). Lane FRICTION2: prose prints this listing when nothing is
        amended too."""
        out = []
        prev = set(getattr(self, "previously_presented", ()) or ()) | set(self.claims_presented_before())
        for n in sorted(self.all_claims):
            c = self.all_claims[n]
            st = self.matter.claim_status(n) if n in self.matter.claims else "pending"
            if n in self.cancelled or st == "cancelled":
                out.append({"number": n, "status": "Canceled", "text": ""})
                continue
            if n in self.new_claims:
                out.append({"number": n, "status": "New", "text": f"<u>{self.claim_text(n)}</u>"})
                continue
            t, changed = c.text, False
            for a in self.amendments:
                if a.claim != n:
                    continue
                if a.delete:
                    t, changed = _mark_swap(t, a.delete, ""), True
                if a.replace:
                    t, changed = _mark_swap(t, a.replace[0], a.replace[1], 0), True
                if a.insert:
                    t, changed = _mark_swap(t, a.insert[1], a.insert[1] + " " + a.insert[0]), True
                extra = ([a.add] if a.add else []) + (
                    [e.text for e in self.all_claims[a.incorporate].elements]
                    if a.incorporate is not None and a.incorporate in self.all_claims else [])
                if extra:
                    t, changed = t.rstrip().rstrip(".") + " <u>; " + "; ".join(extra) + "</u>.", True
            new_parent = self.redepend.get(n)
            if new_parent is not None and new_parent != c.depends_on:
                ons = self.multi.get(n, [new_parent])
                new_ref = ("claim " + str(ons[0])) if len(ons) == 1 else ("any one of claims "
                                                                            + ", ".join(map(str, ons)))
                old = f"claim {c.depends_on}" if c.depends_on is not None else ""
                if old and old in t:
                    i = t.index(old)
                    t = t[:i] + "claim " + _mark_del(str(c.depends_on)) + " <u>" + new_ref[len("claim "):] + "</u>" \
                        + t[i + len(old):]
                    changed = True
            t = re.sub(r"[ \t]{2,}", " ", t).strip()
            if changed:
                status = "Withdrawn - Currently Amended" if st == "withdrawn" else "Currently Amended"
            else:
                status = "Withdrawn" if st == "withdrawn" else "Previously Presented" if n in prev else "Original"
            out.append({"number": n, "status": status, "text": t})
        return out

    _STATUS_MARK = re.compile(r"^\s*(?:\d+\s*\.\s*)?\(\s*(original|currently amended|previously presented|new|"
                              r"canceled|cancelled|withdrawn(?:\s*-\s*currently amended)?|not entered)\s*\)\s*", re.I)

    def claims_presented_before(self) -> dict[int, str]:
        """Lane FRICTION2: claims an earlier reply amended or added, read from the record's claim versions only
        (kind ``claims_version``, passages "claim N"), never guessed: claim number -> why. A claim counts when the
        version current at the action (the latest dated) marks it "(Currently amended)", "(Previously presented)" or
        "(New)" (37 CFR 1.121(c) identifiers, read as a fixed prefix), or when its words there differ from the earliest
        version's (markup and identifiers aside), or when the earliest version lacks it. With one version and no
        identifier, nothing is shown: the claim stays "Original"."""
        rec = getattr(self.matter, "record", None)
        vers = [d for d in (rec.list("claims_version") if rec is not None else [])
                if any(re.fullmatch(r"claim \d+", k) for k in d.passages)]
        if not vers:
            return {}
        vers.sort(key=lambda d: (d.date is not None, d.date or 0))
        first, last = vers[0], vers[-1]

        def claims(d):
            return {int(k.split()[1]): v for k, v in d.passages.items() if re.fullmatch(r"claim \d+", k)}

        def plain(t):
            t = re.sub(r"<s>.*?</s>|\[\[.*?\]\]", " ", t or "", flags=re.S)
            t = re.sub(r"</?u>", "", t)
            return normalize(self._STATUS_MARK.sub("", t))
        old, now = claims(first), claims(last)
        out: dict[int, str] = {}
        for n, t in now.items():
            mk = self._STATUS_MARK.match(t or "")
            if mk and mk.group(1).lower() in ("currently amended", "previously presented", "new"):
                out[n] = f"{last.id} marks claim {n} “({mk.group(1)})”"
            elif last is not first and n not in old:
                out[n] = f"claim {n} is not in {first.id}, the earliest claim version"
            elif last is not first and plain(t) != plain(old.get(n, "")):
                out[n] = f"claim {n} reads differently in {last.id} than in {first.id}"
        return out

    def address(self, finding: str, text: str) -> None:
        """Answer a finding the action makes outside any rejection (e.g. a 112(f) interpretation)."""
        self.addressed[finding] = ("address", text)

    def leave(self, finding: str, reason: str = "") -> None:
        """Expressly leave a finding, or an item of a non-art ground (lane OUTPUT), unanswered. A left item is
        reported (``item-left``, warning) and counted as left; it is never printed."""
        self.addressed[finding] = ("leave", reason)

    def target_rationale(self, rej: Rejection, arg) -> Rationale | None:
        """The stated reason a rationale argument attacks."""
        return getattr(arg, "rationale", None) or rej.the_rationale or (
            rej.rationales[0] if len(rej.rationales) == 1 else None)

    def depend(self, claim: int, on: int | list[int]) -> None:
        """Change what a claim depends from. A list of more than one is a multiple dependency."""
        ons = [on] if isinstance(on, int) else list(on)
        if len(ons) > 1:
            self.multi[claim] = ons
        self.redepend[claim] = ons[0]

    def add_claim(self, number: int, text: str, depends_on: int | None = None,
                  elements: dict[str, str] | None = None, support: Pincite | None = None) -> Claim:
        """Present a new claim. Elements must be verbatim slices of its text."""
        c = Claim.make(number, text, elements or {}, depends_on, status="pending")
        self.new_claims[number] = c
        if text:
            a = Amendment(number, text, None, support)
            a.new_elements = []  # the claim's own elements carry its limitations
            self.amendments.append(a)
        return c

    # ---- claims as they stand after this response -----------------------
    @property
    def all_claims(self) -> dict[int, Claim]:
        return {**self.matter.claims, **self.new_claims}

    def parent(self, n: int) -> int | None:
        return self.redepend.get(n, self.all_claims[n].depends_on if n in self.all_claims else None)

    def ancestors(self, n: int) -> list[int]:
        out, cur = [], self.parent(n)
        while cur is not None and cur not in out and cur != n and cur in self.all_claims:
            out.append(cur)
            cur = self.parent(cur)
        return out

    def elements(self, n: int) -> list[Element]:
        """Every limitation claim n carries after amendment, its own and inherited."""
        out: list[Element] = []
        claims = self.all_claims
        for m in [n] + self.ancestors(n):
            mine = [a for a in self.amendments if a.claim == m]
            gone = {id(e) for a in mine for e in a.removed}
            out += [e for e in (claims[m].elements if m in claims else []) if id(e) not in gone]
            for a in mine:
                out += [e for e in a.new_elements if e not in out]
        return out

    def live_claims(self, rej: Rejection) -> list[int]:
        """Claims this rejection reaches after amendment.

        A claim that takes in a rejected dependent claim becomes subject to the
        rejection that was applied to that dependent claim (not to an objection).
        """
        live = {c for c in rej.claims if c not in self.cancelled}
        if rej.ground != "objection":
            for a in self.amendments:
                if a.incorporate is not None and a.incorporate in rej.claims:
                    live.add(a.claim)
        return sorted(live)

    def mapping(self, rej: Rejection, e: Element):
        """The examiner's mapping for an element, reaching through a by-reference claim."""
        mp = rej.mapping(e)
        if mp is not None:
            return mp
        base = rej.by_reference.get(e.root.claim)
        if base is not None:
            corr, _ = self._correspondence(rej, e.root.claim, base)
            back = {id(v): k for k, v in corr.items()}
            if id(e.root) in back:
                return rej.mapping(back[id(e.root)])
        return None

    def positions(self, rej: Rejection, e: Element) -> list:
        """The mappings print names when it states the examiner's position on an element (lane PRINTFIX): the ones the
        examiner pointed to (``Rejection.positions``), reaching through a by-reference claim as ``mapping`` does."""
        mp = self.mapping(rej, e)
        if mp is None:
            return []
        return rej.positions(mp.element) or [mp]

    def position_unsupported(self, rej: Rejection, e: Element) -> list[str]:
        """Lane PRINTFIX: the references a statement of the examiner's position on ``e`` would name although the
        record ties nothing to them for it: no pinpoint, no feature, and examiner's words that do not name the
        reference. Code only (the reference's short name, folded, among the words)."""
        out = []
        for mp in self.positions(rej, e):
            if mp.pointed:
                continue
            words = normalize(mp.examiner_words or "")
            names = [normalize(x) for x in (mp.reference.short, mp.reference.citation) if x]
            if not words or not any(n and n in words for n in names):
                out.append(mp.reference.short)
        return out

    # ---- coverage of a 103 combination (lane FRICTION2) -------------------------
    def _action_quote(self, es: ExaminerSays) -> tuple[str, object, str]:
        """Is an ExaminerSays the action's own words? Code only (model.normalize; no reading): ("verified", the
        action, its page) when the words are verbatim at the page it names (or, with no page named, in the text);
        ("found", ...) when they are in the action's text but not at the page named; ("failed", ...) when they are not
        in it; ("unchecked", ...) when no action text is loaded."""
        acts = [r for r in self.matter.references.values() if getattr(r, "kind", "") == "office_action"]
        words = normalize(es.text or "")
        loaded = [a for a in acts if a.quoted_text]
        if not words or not loaded:
            return "unchecked", (acts[0] if acts else None), ""
        for a in loaded:
            if words not in normalize(a.quoted_text):
                continue
            page = es.oa_page if isinstance(es.oa_page, str) else getattr(es.oa_page, "where", "")  # a Pincite given
            page = (page or "").strip()
            if not page:
                return "verified", a, ""
            for where in dict.fromkeys([page, page if page.lower().startswith("p") else f"p. {page}"]):
                txt = a.passage(where)
                if txt and words in normalize(txt):
                    return "verified", a, where
            return "found", a, page
        return "failed", loaded[0], es.oa_page or ""

    # ---- every statement attributed to the examiner is the action's own words (lane SAYFIX) -------------------------
    @staticmethod
    def examiner_statements(arg) -> list:
        """Every ``ExaminerSays`` an argument carries, wherever it was given: among its premises (any argument form,
        inside an Inference or a Rebuts too: ``all_facts``), and as an acknowledgment held outside the premises
        (``ByAmendment.acknowledged``). Code only."""
        out = [f for f in arg.all_facts() if isinstance(f, ExaminerSays)]
        ack = getattr(arg, "acknowledged", None)
        if isinstance(ack, ExaminerSays) and not any(ack is x for x in out):
            out.append(ack)
        return out

    def examiner_said(self, es: ExaminerSays) -> tuple[str, str]:
        """Lane SAYFIX: is a statement attributed to the examiner in the action? Code only, no reading. Returns
        (status, note): "verified" (verbatim in the action's text, at the page it names when it names one; the
        typographic folding of ``model.normalize``, HTML entities read as their characters, and the pincite
        allowances of ``model.quote_in`` such as an elision); "found" (verbatim in the action but not at the page
        it names); "record" (a statement the library builds from the record, not the action's words, confirmed
        against the record by code: ``from_record``); "failed" (not in the action's text, or empty); "unchecked"
        (no action text is loaded, so nothing can be compared)."""
        import html
        from .model import quote_in
        rec = getattr(es, "from_record", None)
        if rec:  # e.g. pull_up_options: "claim N would be allowable if rewritten ...", from the claim's status
            kind, n = rec
            if kind == "objected-allowable" and self.matter.claim_status(n) == "objected-allowable":
                return "record", f"the record lists claim {n} as objected to but allowable"
            return "failed", f"the record does not list claim {n} as objected to but allowable"
        words = (es.text or "").strip()
        if not normalize(words):
            return "failed", "the statement is empty"
        status, act, where = self._action_quote(es)
        if status == "verified":
            return "verified", f"verbatim in {act.short}" + (f" at {where}" if where else "")
        if status == "found" and not self.action_has_pages():  # print cites a pageless action as a whole (passim)
            return "verified", f"verbatim in {act.short} (its text has no pages, so the page named was not checked)"
        at = self.action_page_of(words, where) if status == "found" else None
        if at:  # print quotes the words at the page they are on (compile `examiner`), not at the page named
            return "verified", f"verbatim in {act.short} at page {at} (page {where} named; print cites page {at})"
        if status == "found":
            return "found", f"verbatim in {act.short}, but not at page {where}"
        if status == "unchecked":
            return "unchecked", "no text of the office action is loaded"
        for a in [r for r in self.matter.references.values()
                  if getattr(r, "kind", "") == "office_action" and r.quoted_text]:
            body = html.unescape(a.quoted_text)
            if normalize(words) in normalize(body) or quote_in(words, body) is not None:
                return "verified", f"in {a.short} (HTML entities read as characters, or a quotation allowance)"
        return "failed", "the words are not in the text of the office action"

    def _examiner_issues(self, arg, err, warn, level: str) -> None:
        """Lane SAYFIX: every ExaminerSays an argument carries is checked by code against the action text, on every
        path (element, rationale, amendment, item, finding and finality answers alike). Not found: the integrity
        error ``examiner-statement-not-in-action`` at every level (print would attribute to the examiner words the
        action does not hold). Verbatim elsewhere than the page named: ``examiner-page-off`` (warning at draft,
        error at file). No action text loaded: ``examiner-statement-unchecked`` (warning at draft, error at file);
        print then gives the words as a summary ("takes the position that"), never in quotation marks."""
        for es in self.examiner_statements(arg):
            status, note = self.examiner_said(es)
            said = f"“{(es.text or '')[:100]}”"
            if status == "failed":
                err("examiner-statement-not-in-action",
                    f"the paper would attribute to the Office Action {said}, but {note}; quote the action's own "
                    f"words (ExaminerSays takes them verbatim)")
            elif status == "found":
                (warn if level == "draft" else err)(
                    "examiner-page-off", f"{said}: {note}; name the page the words are on (or none)")
            elif status == "unchecked":
                (warn if level == "draft" else err)(
                    "examiner-statement-unchecked", f"{said}: {note}, so the statement attributed to the examiner "
                                                    f"was not checked")

    # ---- the action's own terms in print (lane OUTPUT) --------------------------------------------------------------
    def action_page_of(self, words: str, page: str = "") -> str | None:
        """The page of the office action at which ``words`` stand verbatim (code: the exact matcher on token
        boundaries; a comma or period inside the closing mark aside), trying the pages ``page`` names first ("13-11"
        is read as pages 11 to 13), then every page. None when the words are not verbatim on any one page."""
        from .model import ALLOW_TRAILING, quote_in
        w = (words or "").strip()
        if not w:
            return None
        acts = [r for r in self.matter.references.values()
                if getattr(r, "kind", "") == "office_action" and r.quoted_text]
        nums = [int(x) for x in re.findall(r"\d+", page or "")]
        named = list(range(min(nums), max(nums) + 1)) if nums and max(nums) - min(nums) < 40 else []
        for a in acts:
            keys = [f"p. {n}" for n in named if f"p. {n}" in a.passages]
            keys += [k for k in a.passages if k not in keys and re.fullmatch(r"p\. \d+", k)]
            for k in keys:
                got = quote_in(w, a.passages[k])
                if got is not None and got in ("", ALLOW_TRAILING):
                    return k[3:]
        return None

    def in_action_text(self, words: str) -> bool:
        """Are ``words`` verbatim in the text of an office action of the record (any page, or a text with no pages)?
        The exact matcher print's quotation check uses (lane PRINTFIX)."""
        from .model import ALLOW_TRAILING, quote_in
        w = (words or "").strip().rstrip(".").strip()
        if not w:
            return False
        for a in self.matter.references.values():
            if getattr(a, "kind", "") == "office_action" and a.quoted_text:
                got = quote_in(w, a.quoted_text)
                if got is not None and got in ("", ALLOW_TRAILING):
                    return True
        return False

    def action_has_pages(self) -> bool:
        """Does an office action of the record carry page passages ("p. N")?"""
        return any(re.fullmatch(r"p\. \d+", k) for a in self.matter.references.values()
                   if getattr(a, "kind", "") == "office_action" for k in (a.passages or {}))

    @staticmethod
    def page_phrase(page: str) -> str:
        """"page 4", "pages 11-12"; "" for no page. A backwards range is printed as given (the output pass refuses it:
        ``bad-page-range``)."""
        p = (page or "").strip()
        if not p:
            return ""
        if re.fullmatch(r"\d+", p):
            return f"page {p}"
        if re.fullmatch(r"\d+\s*[-–]\s*\d+", p):
            return f"pages {p}"
        return p

    def item_page(self, rej: Rejection | None, item) -> str:
        """The page an item stands at in print: where its examiner's words are verbatim, else its recorded page."""
        if item is None:
            return getattr(rej, "oa_page", "") or ""
        words = getattr(item, "examiner_words", "") or ""
        return self.action_page_of(words, item.oa_page) or item.oa_page or (getattr(rej, "oa_page", "") or "")

    def printed_about(self, rej: Rejection | None, item) -> str:
        """What print calls an item: the position the action takes at its page, never the item's id (lane OUTPUT:
        ``internal-label``)."""
        if item is None:
            return f"the {ground_phrase(rej)} " + ("objection" if rej.ground == "objection" else "rejection")
        pp = self.page_phrase(self.item_page(rej, item))
        return f"the position the Office Action takes at {pp}" if pp else "the position stated above"

    def _concession_ref(self, rej: Rejection, es: ExaminerSays):
        """The applied reference an ExaminerSays is about: its ``reference`` id, else the one applied reference whose
        short name its words contain (code, by name); None if neither settles it."""
        applied = rej.all_references
        if es.reference:
            return next((r for r in applied if r.id == es.reference or r.short == es.reference), None)
        named = [r for r in applied if r.short and normalize(r.short) in normalize(es.text or "").split()]
        return named[0] if len(named) == 1 else None

    def _covered_refs(self, rej: Rejection, arg, e: Element) -> list:
        """The applied references a missing-limitation argument covers, by structure only (for its wording; the
        check confirms each one): an Absent, the examiner's recorded concession, an ExaminerSays about it, or a
        quotation at the place the examiner cited for the limitation. In the rejection's order, Absents first."""
        applied = rej.all_references
        facts = arg.facts()
        by_absent = [f.ref for f in facts if isinstance(f, Absent) and f.ref in applied]
        mapped = [mp for mp in rej.mappings_for(e) if not mp.acknowledged_missing]
        other = set(map(id, rej.conceded(e)))
        for f in facts:
            if isinstance(f, ExaminerSays):
                r = self._concession_ref(rej, f)
                if r is not None:
                    other.add(id(r))
            elif isinstance(f, Teaches) and f.cite.quote and any(
                    p and covers(p, f.cite.where) for mp in mapped if mp.reference is f.ref
                    for p in ([x.where for x in mp.features if x.where] or [mp.where])):
                other.add(id(f.ref))
        return list(dict.fromkeys(by_absent + [r for r in applied if id(r) in other]))

    def _concessions(self, rej: Rejection, arg, e: Element, deps: list[str], skip=frozenset()) -> tuple[dict, list[str]]:
        """Lane FRICTION2: the references the examiner's concessions cover for limitation ``e`` in this argument:
        {id(ref): entry}, and notes on concessions that do not cover. A concession covers reference X for L when the
        record ties it to L (the mapping of L to X records it: ``mapping.acknowledged_missing``), or when an
        ExaminerSays premise quotes the action's words verbatim (checked by code) about X and either the record ties
        those words to L (they are the acknowledged mapping's own words) or one ``supports`` judgment finds the
        quoted words concede that X lacks L. ``supports`` is the existing narrow kind that fits: the examiner's words
        are the TEXT and "<X> does not teach <L>" the STATEMENT; no kind was added."""
        out, notes = {}, []
        acked = {id(mp.reference): mp for mp in rej.mappings_for(e) if mp.acknowledged_missing}
        for mp in acked.values():
            if id(mp.reference) in skip:
                continue
            out[id(mp.reference)] = {"reference": mp.reference.short, "limitation": e.id, "rejection": rej.id,
                                     "status": "conceded by the examiner (recorded on the mapping)",
                                     "where": _oa(mp.oa_page or rej.oa_page), "words": mp.examiner_words or None,
                                     "decided_by": "structure: the record's mapping of this limitation"}
        for es in [f for f in arg.facts() if isinstance(f, ExaminerSays)]:
            ref = self._concession_ref(rej, es)
            if ref is None:
                notes.append(f"the examiner's statement “{(es.text or '')[:80]}” names no reference of this rejection "
                             f"(give ExaminerSays(..., reference=<id>))")
                continue
            if id(ref) in skip:  # already covered by an Absent or a quotation at the cited place: nothing to settle
                continue
            status, act, where = self._action_quote(es)
            if status != "verified":
                notes.append(f"the examiner's statement “{(es.text or '')[:80]}” is not checked verbatim in the action "
                             + {"found": f"at page {where} (the words are elsewhere in it)",
                                "failed": "(the words are not in its text)",
                                "unchecked": "(no action text is loaded)"}[status])
                continue
            entry = {"reference": ref.short, "limitation": e.id, "rejection": rej.id,
                     "status": "conceded by the examiner (quoted)", "where": f"{act.short} {where}".strip(),
                     "words": es.text, "quote_check": "verbatim in the action (code)"}
            mp = acked.get(id(ref))
            if mp is not None and mp.examiner_words and (normalize(es.text) in normalize(mp.examiner_words)
                                                         or normalize(mp.examiner_words) in normalize(es.text)):
                out[id(ref)] = dict(entry, decided_by="structure: the words are the record's acknowledged mapping of "
                                                      "this limitation")
                continue
            body = act.passage(where) if where else None
            if not body:
                i = normalize(act.quoted_text).find(normalize(es.text))
                body = es.text if i < 0 else None
            shown = (f"[{act.short}, {where or 'text'}, the examiner's words] {es.text}"
                     + (f"\n[{act.short}, {where}, the page] {body[:2500]}" if body and body != es.text else ""))
            v, key = self._ask("supports", f"{ref.short} does not teach “{e.text}”", shown, (),
                               f"{rej.id} {e.id} concession by the examiner ({ref.short})")
            if v is None:
                notes.append(f"whether “{(es.text or '')[:80]}” concedes {e.id} for {ref.short} was not judged")
            elif not v.ok:
                notes.append(f"the judge did not find that “{(es.text or '')[:80]}” concedes {ref.short} lacks "
                             f"{e.id}: {v.reason}")
            else:
                deps.append(key)
                out.setdefault(id(ref), dict(entry, decided_by=f"judgment supports {key}"))
        return out, notes

    # ---- wording ----------------------------------------------------------
    def argument_text(self, rej: Rejection | None, arg: Argument, holder: str | None = None,
                      printed: bool = False) -> str:
        """The argument's sentence. ``printed=True`` (compile, lane OUTPUT): the wording that goes into the document,
        which names items and findings by what the action calls them (its page and words), never by an id of the
        matter. Judge questions keep the unprinted wording, so no cached question changes."""
        if printed:
            return self._printed_text(rej, arg, holder)
        if arg.text:
            return arg.text
        defs = ([f for f in arg.all_facts() if isinstance(f, Definition)]
                if getattr(arg, "scheme", "") == "claim-construction" else [])
        if defs:  # the only sentence about what a claim term means: the specification's definition, quoted (lane FIXES)
            return "; ".join(d.text for d in defs)
        if rej is None:
            if holder == "final" or (holder is None and arg.target == "status"):
                return "The finality of the Office Action is premature"
            return f"Applicant traverses the Office Action's finding {holder or getattr(arg.on, 'id', arg.on)}"
        refs = [r.short for r in rej.all_references] or ["the cited art"]
        # lane FRICTION2: the named classes' fields may hold any premise kind; the wording reads them by type
        if isinstance(arg, MissingElement):
            ab = next((f for f in arg.facts() if isinstance(f, Absent)), None)
            r = ab.ref.short if ab is not None else refs[0]
            what = ab.what if ab is not None else f"“{arg.element.text}”"
            return (f"Because {r} does not disclose {what}, {r} does not describe every "
                    f"element of claim {arg.element.claim}")
        if isinstance(arg, Mischaracterized):
            sh = next((f for f in arg.facts() if isinstance(f, (Teaches, Depicts))), None)
            where = "figure" if isinstance(sh, Depicts) else "passage"
            src = sh.ref.short if sh is not None else refs[0]
            return (f"The cited {where} of {src} does not disclose "
                    f"“{arg.element.text}” as recited in claim {arg.element.claim}")
        if isinstance(arg, MissingLimitation):
            names = [r.short for r in self._covered_refs(rej, arg, arg.element)] or refs[:1]
            lead = (f"{names[0]} does not teach" if len(names) == 1 else
                    f"Neither {names[0]} nor {names[1]} teaches" if len(names) == 2 else
                    f"None of {join_names(names)} teaches")
            return (f"{lead} or suggests “{arg.element.text}”, so the proposed combination does not "
                    f"teach or suggest every limitation of claim {arg.element.claim}")
        if isinstance(arg, TeachesAway):
            src = join_names(dict.fromkeys(f.ref.short for f in arg.facts() if isinstance(f, Teaches))) or refs[0]
            return f"Read as a whole, {src} leads away from the modification the Office Action proposes"
        if isinstance(arg, DefeatsReference):
            src = next((f.ref.short for f in arg.facts() if isinstance(f, Teaches)), refs[0])
            return f"The proposed modification would render {src} unsatisfactory for its intended purpose"
        if isinstance(arg, NoRationale):
            return ("The Office Action does not articulate a reasoned basis for the proposed combination: "
                    f"{self._missing(arg)}")
        if isinstance(arg, ByAmendment):
            verb = "does" if len(refs) == 1 else "do"
            return (f"As amended, claim {arg.amendment.claim} recites a feature that {join_names(refs)} "
                    f"{verb} not disclose or suggest")
        item = self._item(rej, arg) if arg.target == "item" and rej is not None else None
        about = f"the {ground_phrase(rej)} issue {item.id}" if item else f"the {ground_phrase(rej)} " + (
            "objection" if rej.ground == "objection" else "rejection")
        if isinstance(arg, CureByAmendment):
            return f"Claim {arg.amendment.claim} is amended to address {about}"
        if isinstance(arg, Traverse):
            return f"Applicant traverses {about}"
        if isinstance(arg, TerminalDisclaimer):
            over = f" over {arg.over}" if arg.over else ""
            return f"A terminal disclaimer{over} is filed with this reply to obviate {about}"
        if isinstance(arg, AcknowledgeAllowable):
            cl = claims_phrase(item.claims) if item and item.claims else claims_phrase(rej.claims)
            return (f"Applicant acknowledges the indication that {cl} would be allowable if rewritten in independent "
                    f"form including all of the limitations of the base claim and any intervening claims, and keeps "
                    f"{cl} in dependent form while the rejection of the base claim is answered")
        if isinstance(arg, FallsWith):
            return f"{about[0].upper() + about[1:]} rests on {join_names(arg.with_)}, which are answered above"
        if isinstance(arg, HoldInAbeyance):
            return f"Applicant requests that {about} be held in abeyance until {arg.until}"
        if isinstance(arg, CorrectedDrawings):
            return f"Replacement drawing sheets are submitted to address {about}: {arg.change}"
        if isinstance(arg, AmendSpecification):
            return f"The specification is amended to address {about}: {arg.change}"
        if isinstance(arg, Argue):
            if arg.target == "element":
                return (f"The Office Action does not establish {about} as to “{arg.element.text}” "
                        f"in claim {arg.element.claim}")
            if arg.target == "rationale":
                return f"The stated reason does not support {about}"
            if arg.target == "amendment" and arg.amendment is not None:
                return f"Claim {arg.amendment.claim}, as amended, overcomes {about}"
            if arg.target == "finding":
                return f"Applicant traverses the Office Action's finding {getattr(arg.on, 'id', arg.on)}"
            if arg.target == "status":
                return "The finality of the Office Action is premature"
            # an item answered by a cure or a filing is not a traversal (REAL, 18411942: the judge read
            # "Applicant traverses" for a terminal disclaimer and a typo fix, and refused both)
            amd = next((p for p in arg.premises if isinstance(p, Amendment)), None)
            if arg.scheme.endswith("cured-by-amendment") and amd is not None:
                return f"Claim {amd.claim} is amended to address {about}"
            if arg.scheme == "terminal-disclaimer-filed":
                return f"A terminal disclaimer is filed with this reply to obviate {about}"
            if arg.scheme == "objection-defect-not-in-record" and item is not None:  # lane OBJ: template, no rule
                said = "; ".join(f"{q['place'] or 'the paper'} reads “{q['words']}”" for q in item.quoted)
                return (f"The Office Action states that {said or 'the paper contains the defect objected to'}; the "
                        f"paper of record at that place does not contain those words, and Applicant requests that "
                        f"{about} be withdrawn")
            if arg.scheme == "objection-traversed" and item is not None:  # lane OBJ: say whose choice the rule is
                keys = [k for k in self.rule_keys(rej, arg) if k in OBJECTION_RULES
                        and OBJECTION_RULES[k]["role"] == "requirement" and not rule_answers_cited(k, item.cited)]
                if keys:
                    auth = join_names([RULES[k].authority for k in keys])
                    lead = (f"The Office Action cites {join_names(item.cited)} for this objection. The requirement "
                            f"in point is {auth}. " if item.cited else
                            f"The Office Action cites no rule for this objection. The requirement is {auth}. ")
                    return f"{lead}Applicant traverses {about}"
            return f"Applicant traverses {about}"
        return arg.scheme

    def _finding_about(self, fid) -> str:
        f = next((x for x in self.matter.findings if x.id == fid), None)
        pp = self.page_phrase((self.action_page_of(f.text, f.oa_page) or f.oa_page) if f else "")
        return f"the finding the Office Action makes at {pp}" if pp else "the finding stated above"

    @staticmethod
    def td_over(rej: Rejection | None, arg) -> str:
        """What a terminal disclaimer is filed over, in print: the author's ``over``, else the rejection's reference(s)."""
        return getattr(arg, "over", "") or (refs_phrase(rej) if rej is not None else "") or "the reference"

    def td_ownership_statement(self, rej: Rejection | None, arg) -> str:
        """Lane SAYFIX: the ownership a terminal disclaimer rests on (37 CFR 1.321(c)), printed only as the applicant's
        own statement, when the program states it (``TerminalDisclaimer(ownership=...)``); "" otherwise."""
        own, over = getattr(arg, "ownership", ""), self.td_over(rej, arg)
        if own == "common":
            return f"Applicant states that this application and {over} are commonly owned"
        if own == "joint-research-agreement":
            return (f"Applicant states that the claimed invention and {over} are subject to a joint research "
                    f"agreement")
        return ""

    def _printed_text(self, rej: Rejection | None, arg: Argument, holder: str | None = None) -> str:
        """``argument_text`` in the action's own terms (lane OUTPUT): every id of an item or finding replaced by what
        the action calls it. Derivative items (FallsWith) print as one sentence per rejection (compile)."""
        if rej is not None and (isinstance(arg, TerminalDisclaimer) or (
                isinstance(arg, Argue) and arg.scheme == "terminal-disclaimer-filed" and arg.target == "item")):
            # lane SAYFIX: the result, for every rejected claim alike (a terminal disclaimer obviates the rejection; it
            # makes no claim patentable over the reference, and no claim rides on another); the filing itself is the
            # premise sentence, so it is not printed twice
            item = self._item(rej, arg)
            claims = (item.claims if item is not None and item.claims else rej.claims)
            return (f"The terminal disclaimer obviates the {ground_phrase(rej)} rejection of "
                    f"{claims_phrase([c for c in claims if c not in self.cancelled])}")
        text = self.argument_text(rej, arg, holder)
        if not arg.text and arg.target == "element" and arg.element is not None:
            # lane RECFIX: an element of a claim cancelled into another is the amended claim's limitation in print
            # ("Koga does not describe every element of claim 4" when claim 4 is cancelled into claim 1); the judge
            # statement (unprinted) is unchanged
            host = self.host_claim(arg.element.claim)
            if host != arg.element.claim:
                text = re.sub(rf"\bclaim {arg.element.claim}\b", f"claim {host} as amended", text)
        fid = holder or getattr(getattr(arg, "on", None), "id", getattr(arg, "on", None))
        lead = f"the Office Action's finding {fid}"
        if lead in text:
            return text.replace(lead, self._finding_about(fid))
        if rej is None or arg.target != "item":
            return text
        item = self._item(rej, arg)
        if item is None:
            return text
        about = self.printed_about(rej, item)
        if isinstance(arg, FallsWith):
            return f"{about[0].upper()}{about[1:]} rests on the positions answered above and falls with them"
        return text.replace(f"the {ground_phrase(rej)} issue {item.id}", about)

    def substance(self, arg: Argument) -> list[str]:
        """What an answer rests on beyond the examiner's position (lane OUTPUT; 37 CFR 1.111(b): a reply "distinctly
        and specifically points out the supposed errors"): its facts (quotations, absences, figure facts, claim
        recitations, definitions), authorities, filed papers, inferences, amendments, and rules the author named
        (``rules=``). A scheme's default rule alone, or the examiner's own words, is not substance. Code only."""
        out = []
        for f in arg.all_facts():
            if isinstance(f, ExaminerSays) or f is None:
                continue
            out.append(type(f).__name__)
        for a in list(getattr(arg, "premises", None) or []) + [getattr(arg, "on", None), getattr(arg, "amendment", None)]:
            if isinstance(a, Amendment):
                out.append("Amendment")
        if getattr(arg, "rules", None):
            out.append("rules=")
        if isinstance(arg, (TerminalDisclaimer, CorrectedDrawings, AmendSpecification)):
            out.append(type(arg).__name__)  # a paper filed with the reply, or a change made by it
        return out

    def answer_kind(self, rej: Rejection | None, arg: Argument) -> str | None:
        """For an answer to an item, a finding or a whole non-art ground: "derivative" (FallsWith), "request"
        (acknowledgment, abeyance), "substance" or "bare". None for element, rationale and amendment arguments (their
        schemes carry their own facts) and for finality."""
        if arg.target == "status" or (arg.target not in ("item", "finding") and rej is not None):
            return None
        if isinstance(arg, FallsWith):
            return "derivative"
        if isinstance(arg, (AcknowledgeAllowable, HoldInAbeyance)) or arg.scheme in ("held-in-abeyance",
                                                                                      "acknowledged-allowable"):
            return "request"
        return "substance" if self.substance(arg) else "bare"

    def rule_keys(self, rej: Rejection | None, arg: Argument) -> tuple:
        """The rule premise(s) an argument rests on (D.2): the argument's own choice (``rules=``), else the
        scheme's default, with the context rules; a scheme the table does not name falls back to the operative
        rule of its ground. Never a statute sentence kept for print only. () : no rule (ruling 4)."""
        if arg.scheme in RULE_FREE or arg.scheme in STRUCTURAL_ANSWERS:
            return ()
        own = tuple(getattr(arg, "rules", ()) or ())
        if own:
            keys = list(own)
        else:
            sch = SCHEMES.get(arg.scheme, {})
            keys = list(sch["rule"]) if sch.get("rule") is not None else list(
                ground_rule(rej.ground if rej else "", self.basis(rej, arg)[0] if rej else ""))
            if arg.scheme == "prima-facie-case-not-made" and rej is not None and rej.ground in ("102", "103"):
                keys.append("particular-part")
            if isinstance(arg, CorrectedDrawings):
                keys = ["drawing-corrections"]
        return tuple(k for k in dict.fromkeys(keys) if k in RULES and not RULES[k].print_only)

    def rule_key(self, rej: Rejection | None, arg: Argument) -> str | None:
        keys = self.rule_keys(rej, arg)
        return keys[0] if keys else None

    def purpose_fact(self, rej: Rejection, arg):
        """The premise stating the modified reference's intended purpose: ``purpose=``, else the
        first quoted Teaches about an applied reference. It must be a quoted pincite."""
        p = getattr(arg, "purpose", None)
        if p is not None:
            return p if isinstance(p, Teaches) and p.cite.quote and p.ref in rej.all_references else None
        return next((f for f in arg.facts() if isinstance(f, Teaches) and f.cite.quote
                     and f.ref in rej.all_references), None)

    def _item(self, rej: Rejection, arg) -> Item | None:
        it = getattr(arg, "item", None)
        if isinstance(it, Item):
            return it
        return rej.item(it) if it else None

    # ---- the premises an argument compiles to (shared by check and compile) ----
    def plan(self, rej: Rejection | None, arg: Argument, holder: str | None = None):
        """What the compiled inference for ``arg`` will rest on, typed as Lexpile sentences.

        Returns (conclusion type, premises, side premises): lists of ``Premise``.
        Placement follows the pack scheme's slots: a premise whose type a premise slot
        takes is a premise; else one a side slot takes is a side premise. The
        examiner's mapping of a disputed element is a premise only where a slot
        asks for the examiner's position (it is always the sentence challenged).
        """
        sch = SCHEMES.get(arg.scheme, {"premises": [], "side_premises": []})
        ctype = "claim_construction" if arg.scheme == "claim-construction" else "argument"
        cands: list[Premise] = []
        if ctype == "argument":
            for key in self.rule_keys(rej, arg):
                cands.append(Premise("rule", key, "rule", frozenset(SOURCES[x]["kind"] for x, _ in RULES[key][1]),
                                     True))
        m = self.matter
        if arg.target == "element" and arg.element is not None:
            amended = any(arg.element in a.new_elements and a.add for a in self.amendments)
            cands.append(Premise("claim", (arg.element, amended), "claim_language", frozenset({"claims"}), True))
            if rej is not None and self.mapping(rej, arg.element) is not None:
                cands.append(Premise("mapping", arg.element, "examiner_position", _OA, False))
        elif arg.target == "rationale" and rej is not None:
            cands.append(Premise("rationale", self.target_rationale(rej, arg), "examiner_position", _OA, True))
        elif arg.target == "item" and rej is not None:
            cands.append(Premise("item", self._item(rej, arg), "examiner_position", _OA, True))
            if isinstance(arg, CureByAmendment):
                cands.append(_amend_premise(arg.amendment))
            if isinstance(arg, (CorrectedDrawings, AmendSpecification)):
                cands.append(Premise("change", arg, "amendment",
                                     frozenset({arg.support.ref.kind}) if arg.support is not None else frozenset(),
                                     True))
            if isinstance(arg, TerminalDisclaimer):
                # lane SAYFIX: the filing, without conceding the rejection's merits; ownership only as the applicant's
                # own statement (the record does not show it; taken as given, listed as not checked), never a bare fact
                over = self.td_over(rej, arg)
                cands.append(Premise("procedural", "Without conceding the merits of the rejection, Applicant files with "
                                     f"this reply a terminal disclaimer over {over}", "procedural", frozenset(), True))
                own = self.td_ownership_statement(rej, arg)
                if own:
                    cands.append(Premise("procedural", own, "procedural", frozenset(), True))
        elif arg.target == "finding" or (rej is None and holder not in (None, "final")):
            f = next((x for x in m.findings if x.id == (holder or getattr(arg.on, "id", arg.on))), None)
            if f is not None:
                cands.append(Premise("finding", f, "examiner_position", _OA, True))
        if arg.target == "status" or holder == "final":
            cands.append(Premise("final", None, "examiner_position", _OA, True))
        if arg.target == "amendment" and arg.amendment is not None:
            cands.append(_amend_premise(arg.amendment))
            ack = getattr(arg, "acknowledged", None)
            if ack is not None and not isinstance(arg, Argue):
                cands.append(Premise("ack", ack, "examiner_position", _OA, True))
        for f in (arg.premises if isinstance(arg, Argue) else []):
            if _is_amend(f) and not any(c.tag == "amendment" and c.obj is f for c in cands):
                cands.append(_amend_premise(f))
        for f in arg.all_facts():
            cands.append(_fact_premise(f))
        ptypes = {t for sl in sch["premises"] for t in sl["types"]}
        stypes = {t for sl in sch["side_premises"] for t in sl["types"]}
        prem, side = [], []
        for c in cands:
            if c.type in ptypes:
                prem.append(c)
            elif c.type in stypes and c.forced:
                side.append(c)
            elif c.forced:
                prem.append(c)
        return ctype, prem, side

    # ---- objections (lane OBJ) ------------------------------------------
    def _objection_issues(self, rej: Rejection, arg: Argument, level: str) -> list[Issue]:
        """Code checks tying an objection answer to its basis (lane RULES' objection proposal, part 4; operator's
        rulings in the lane OBJ brief). Nothing here reads prose for meaning: citations are matched by form, quoted
        words by the library's normalizer, words a claim adds by set difference."""
        out: list[Issue] = []
        it = self._item(rej, arg)
        m = self.matter

        def add(code, sev, msg):
            out.append(Issue(code, sev, msg, rej.id))

        if it is None:
            return out
        words = it.examiner_words or it.text
        for c in it.cited:  # held at load (reading.hold); a hand-written matter is held here
            if normalize(c) not in normalize(words):
                add("objection-cited-not-in-action", "error",
                    f"item {it.id}: the citation “{c}” is not in the examiner's words for it")
        for q in it.quoted:
            if normalize(q["words"]) not in normalize(words):
                add("objection-quoted-not-in-action", "error",
                    f"item {it.id}: the quoted words “{q['words']}” are not in the examiner's words for it")
        unpinned = [c for c in it.cited if not pinned_for_citation(c)]
        if unpinned:
            add("objection-basis-unpinned", "info",
                f"item {it.id}: no pinned sentence answers {', '.join(unpinned)}; no traversal by that rule is "
                f"available: cure" + (", or record correction" if "objection-defect-not-in-record" in SCHEMES else ""))
        if arg.scheme == "objection-defect-not-in-record":
            out.extend(self._record_correction_issues(rej, arg, it))
            return out
        allowable = set(m.allowable())
        if it.claims and all(c in allowable for c in it.claims):
            add("objection-acknowledge-allowable", "error",
                f"item {it.id} objects to {claims_phrase(it.claims)}, which the action finds allowable if rewritten: "
                f"no requirement is in dispute; answer it with AcknowledgeAllowable")
        action = next((r for r in m.references.values() if getattr(r, "kind", "") == "office_action"), None)
        for k in self.rule_keys(rej, arg):
            info = OBJECTION_RULES.get(k)
            if info is None:
                continue
            role, auth = info["role"], RULES[k].authority
            if it.target and it.target not in info["targets"]:
                add("objection-rule-wrong-target", "error",
                    f"item {it.id} objects to the {it.target}; {k} ({auth}) is a rule about the "
                    f"{' or '.join(info['targets'])}")
                continue
            if role in ("limit", "burden"):
                add("objection-rule-role", "info",
                    f"item {it.id}: {k} ({auth}) is a {role} rule, allowed whatever the action cites; its role is "
                    f"listed on the certificate" + ("; the cure is usually cheaper" if role == "limit" else ""))
            elif it.cited:
                if not rule_answers_cited(k, it.cited):
                    note = (getattr(arg, "basis_note", "") or "").strip()
                    held = bool(note) and action is not None and normalize(note) in normalize(action.text or "")
                    if held:
                        add("objection-rule-not-cited", "info",
                            f"item {it.id}: the action cites {', '.join(it.cited)}; the author names {k} ({auth}), "
                            f"with a basis note quoted from the action")
                    else:
                        add("objection-rule-not-cited", "error" if level == "file" else "warning",
                            f"item {it.id}: the action cites {', '.join(it.cited)}, and {k} ({auth}) is not that "
                            f"authority or its counterpart; name the cited rule, or give basis_note= an exact "
                            f"quotation from the action showing why {k} is the rule the objection rests on"
                            + (" (the basis note is not in the action)" if note else ""))
            else:
                add("objection-basis-author", "info",
                    f"item {it.id}: the action cites no rule; the author chose {k} ({auth})"
                    + ("" if it.target else ", and the item's target is not recorded") +
                    "; the choice is listed on the certificate")
            if k == "duplicate-after-allowance":
                allowed = [c for c in it.claims if m.claim_status(c) == "allowed"]
                if allowed:
                    add("objection-duplicate-claim-allowed", "error",
                        f"item {it.id}: {claims_phrase(allowed)} {'is' if len(allowed) == 1 else 'are'} allowed in "
                        f"the action; the limit rule duplicate-after-allowance does not apply; cure (cancel or "
                        f"amend one claim)")
                if not any(isinstance(f, ExaminerSays) or getattr(getattr(f, "ref", None), "kind", "") ==
                           "office_action" for f in arg.all_facts()):
                    add("objection-duplicate-no-disposition", "error",
                        f"item {it.id}: duplicate-after-allowance needs the action's own disposition of both claims, "
                        f"quoted (an ExaminerSays, or a Teaches from the Office Action)")
            if k == "dependent-form":
                out.extend(self._dependent_adds(rej, arg, it))
            if k == "title-descriptive":
                out.extend(self._title_shares(rej, arg, it))
        return out

    _OBJ_STOP = frozenset("a an the said of to and or in on at by for with from which that is are be its each one "
                          "wherein whereby comprising including having claim claims according as recited "
                          "further".split())

    @classmethod
    def _content_words(cls, text: str) -> list[str]:
        return [w for w in re.findall(r"[a-z0-9][a-z0-9-]*", normalize(text or "").lower()) if w not in cls._OBJ_STOP]

    def _dependent_adds(self, rej, arg, it) -> list[Issue]:
        """dependent-form (lane OBJ): two quotations, the dependent claim and its base claim; code computes the words
        the dependent claim adds. None added: the traversal does not stand."""
        out, m = [], self.matter
        quoted = {f.element.claim for f in arg.all_facts() if isinstance(f, Recites)}
        deps = [c for c in it.claims if c in m.claims and m.claims[c].depends_on in m.claims]
        if not deps:
            return [Issue("objection-dependent-form-quotations", "error",
                          f"item {it.id}: dependent-form needs a dependent claim among the item's claims", rej.id)]
        for c in deps:
            b = m.claims[c].depends_on
            if not {c, b} <= quoted:
                out.append(Issue("objection-dependent-form-quotations", "error",
                                 f"item {it.id}: dependent-form needs two quotations (Recites), claim {c} and its "
                                 f"base claim {b}; quoted: {sorted(quoted) or 'none'}", rej.id))
                continue
            base = set(self._content_words(m.claims[b].text))
            added = list(dict.fromkeys(w for w in self._content_words(m.claims[c].text)
                                       if w not in base and not w.isdigit()))
            if added:
                out.append(Issue("objection-dependent-adds", "info",
                                 f"item {it.id}: words claim {c} adds to claim {b} (computed): {', '.join(added[:20])}",
                                 rej.id))
            else:
                out.append(Issue("objection-dependent-adds-nothing", "error",
                                 f"item {it.id}: claim {c} adds no word to claim {b} (computed); the record shows it "
                                 f"does not further limit its base claim", rej.id))
        return out

    def _title_shares(self, rej, arg, it) -> list[Issue]:
        """title-descriptive (lane OBJ): the title, the preamble words of a quoted independent claim, and the words
        they share, all computed by code. Nothing shared: the traversal does not stand. The guard stays on."""
        m = self.matter
        title = getattr(m, "title", "") or ""
        if not title:
            return [Issue("objection-title-not-recorded", "error",
                          f"item {it.id}: title-descriptive needs the title of record (matter title)", rej.id)]
        pre = [f for f in arg.all_facts() if isinstance(f, Recites) and f.element.claim in m.claims
               and m.claims[f.element.claim].depends_on is None]
        if not pre:
            return [Issue("objection-title-quotations", "error",
                          f"item {it.id}: title-descriptive needs a quotation (Recites) of an independent claim's "
                          f"preamble", rej.id)]
        out = []
        tw = set(self._content_words(title))
        for f in pre:
            pw = self._content_words(re.split(r"\b(?:comprising|consisting|including|wherein)\b|:",
                                              m.claims[f.element.claim].text, maxsplit=1)[0])
            shared = list(dict.fromkeys(w for w in pw if w in tw))
            out.append(Issue("objection-title-shares" if shared else "objection-title-shares-nothing",
                             "info" if shared else "error",
                             f"item {it.id}: the title “{title}” and the preamble of claim {f.element.claim} share "
                             + (f"(computed): {', '.join(shared)}" if shared else "no word (computed)"), rej.id))
        return out

    def _record_correction_issues(self, rej, arg, it) -> list[Issue]:
        """objection-defect-on-record (lane OBJ): a record correction does not compile when the words the action
        quotes are in the paper of record at the place it names (a claim's text as of record, else the
        specification). Code only."""
        out, m = [], self.matter
        if not it.quoted:
            return [Issue("objection-correction-nothing-quoted", "error",
                          f"item {it.id}: a record correction answers words the action quotes; the item records none "
                          f"(quoted)", rej.id)]
        for q in it.quoted:
            mc = re.search(r"\bclaim\s+(\d+)", q["place"] or "", re.I)
            if mc and int(mc[1]) in m.claims:
                where, text = f"claim {mc[1]}", m.claims[int(mc[1])].text
            elif mc:
                out.append(Issue("objection-correction-place-unknown", "error",
                                 f"item {it.id}: the place named ({q['place']}) is not a claim of record", rej.id))
                continue
            else:
                where, text = "the specification", m.spec.text or ""
            if normalize(q["words"]) in normalize(text):
                out.append(Issue("objection-defect-on-record", "error",
                                 f"item {it.id}: “{q['words']}” is in {where} of record, at the place the action "
                                 f"names ({q['place'] or where}); the record correction does not stand: cure it "
                                 f"(ObjectionCured)", rej.id))
        return out

    def _slots(self, arg: Argument, prem, side, skip_rule: bool = False) -> list[str]:
        """What the pack scheme demands that the premises do not supply (the validator's count). ``skip_rule``: the
        rule slot is reported by a check of its own (objection-no-rule)."""
        sch = SCHEMES.get(arg.scheme)
        if sch is None or sch.get("pack") is None:
            return []
        out = []
        for field_, have_, label in (("premises", prem, "premise"), ("side_premises", side, "side premise")):
            for sl in sch[field_]:
                if skip_rule and "rule" in sl["types"]:
                    continue
                n = sum(1 for c in have_ if c.type in sl["types"] and (not sl["kinds"] or c.kinds & set(sl["kinds"])))
                if n < sl["min"]:
                    what = sl["description"] or "of type " + "/".join(sl["types"])
                    if sl["kinds"]:
                        what += f" (citing a source of kind {'/'.join(sl['kinds'])})"
                    msg = f"scheme {arg.scheme!r} needs at least {sl['min']} {label}(s) {what}; it has {n}"
                    out.append(msg)
        return out

    # ---- judging ---------------------------------------------------------
    def _ask(self, kind: str, statement: str, shown: str, rubric=(), label: str = "", images=()):
        q = _judge.Question(kind, statement, shown, tuple(rubric), label, images=tuple(images or ()))
        if kind == "figure" and _judge.config.judge is not None:  # lane FIG2: a person's confirmation stands
            c = self._confirms().get(q.key())
            if c:
                self._used.append(q.key())
                return _judge.Verdict(c["answer"] == "shown", f"confirmed by {c['by']} ({c['date']})",
                                      by=f"person: {c['by']}", value=c["answer"]), q.key()
        v = _judge.ask(q)
        if v is None:
            why = _judge.config.last_not_judged  # lane OBJ: an escalation that settled nothing says why
            self._unjudged.append((kind, label + (f"; {why}" if why else "")))
            return None, None
        key = _judge.config.last_key  # the key ask() stored it under (with the look-up index, if any)
        self._used.append(key)
        return v, key

    @staticmethod
    def _whose(p) -> str:
        """Whose document a premise cites, for the guard (lane INFER): only our own may not be restated."""
        if isinstance(p, Inference):
            return "an inference stated above"
        if isinstance(p, Recites):
            return f"claim {p.element.claim}: the applicant's own claims (quotation only)"
        if isinstance(p, ExaminerSays):
            return "the Office Action (restating it is allowed)"
        if isinstance(p, Filed):
            return "the applicant's own paper filed with this reply"
        if isinstance(p, Authority):
            return f"{p.cite}: authority"
        ref = getattr(p, "ref", None)
        if ref is None:
            return type(p).__name__
        where = getattr(getattr(p, "cite", None), "where", "") or getattr(p, "figure", "") or "whole text"
        if getattr(ref, "kind", "") in ("application", "specification", "claims", "drawings"):
            return f"{ref.short} {where}: the applicant's own specification (quotation only)"
        if getattr(ref, "kind", "") == "office_action":
            return f"{ref.short} {where}: the Office Action (restating it is allowed)"
        return f"{ref.short} {where}: a prior-art reference (restating it is allowed)"

    def _guard(self, sentence: str, label: str, rej: Rejection | None, out: list[Issue], deps: list[str],
               premises=()):
        """Author-written sentences: no claim-scope characterization, no interview suggestion. ``premises``: what
        the sentence rests on; the guard is told whose document each is (lane INFER)."""
        if not sentence:
            return
        if _INTERVIEW.search(sentence):
            out.append(Issue("forbidden-statement", "error",
                             f"“{sentence[:80]}” mentions an interview; responses here never suggest one",
                             rej.id if rej else None))
            return
        shown = sentence + ("\n\nTHE DOCUMENTS IT RESTS ON:\n" + NLJ.join(f"- {self._whose(p)}" for p in premises)
                            if premises else "")
        v, key = self._ask("guard", "", shown, GUARD_RUBRIC, label)  # the sentence is the TEXT, sent once
        if v is not None and not v.ok:
            out.append(Issue("forbidden-statement", "error", f"“{sentence[:80]}”: {v.reason}",
                             rej.id if rej else None, "guard", [key]))
        elif key:
            deps.append(key)

    def _construction(self, arg: Argument, err, deps: list[str]) -> bool:
        """Claim construction only by verbatim definition (operator ruling, 8 December 2026). A claim-construction
        answer prints nothing of the author's about meaning: it needs a ``Definition`` (the specification's own
        definition of a term the claims recite, quoted at its pinpoint), and its sentence is generated from it.
        True when it is a claim-construction answer (then the author's ``text=`` has already been refused)."""
        if getattr(arg, "scheme", "") != "claim-construction":
            return False
        if arg.text:
            err("forbidden-statement", "a claim-construction answer prints only a definition the specification itself "
                                       "gives, quoted word for word (Definition); an author's sentence about what a "
                                       "claim term means or covers is not allowed (remove text=)")
        defs = [f for f in arg.all_facts() if isinstance(f, Definition)]
        if not defs:
            err("missing-definition", "a claim-construction answer needs a Definition: the specification's own "
                                      "definition of the term, quoted word for word at its pinpoint")
        recited = [f.element.text for f in arg.all_facts() if isinstance(f, Recites)]
        for d in defs:
            where = f"{d.ref.short} {d.cite.where}"
            if d.ref is not self.matter.spec:
                err("definition-not-from-specification", f"{where}: a definition must come from this application's "
                                                         f"specification")
            if d.status == "failed":
                pass  # lane SAYFIX: reported by _fact_issues, on every path (not only claim construction)
            elif d.fault:
                err("definition-term-not-quoted", f"{where}: {d.fault}")
            elif d.status == "rejected":
                err("not-a-definition", f"“{d.cite.quote[:80]}” ({where}) does not define “{d.term}”: {d.reason}",
                    "defines", [d.judgment] if d.judgment else [])
            elif d.judgment is None:
                self._unjudged.append(("defines", f"{where} “{d.term}”"))
            else:
                deps.append(d.judgment)
            if recited and not any(normalize(d.term) in normalize(t) for t in recited):
                err("definition-term-not-in-claim", f"“{d.term}” is not in the claim words this answer recites")
        return True

    # ---- the author's own reasoning (lane INFER) ------------------------------
    @staticmethod
    def _missing(arg) -> str:
        """NoRationale's ``missing``: the conclusion sentence when it is an Inference, else the string."""
        m = arg.missing
        return m.conclusion if isinstance(m, Inference) else (m if isinstance(m, str) else "")

    @staticmethod
    def _direct(arg) -> list:
        """The facts an argument rests on directly: those reached only through an Inference are the inference's
        premises (judged by ``follows``), not premises the argument itself puts to ``relevant``."""
        out, seen = [], set()
        for f in arg.facts() + ([arg.rebuts] if getattr(arg, "rebuts", None) is not None else []):
            for x in flat_facts([f]) if isinstance(f, Rebuts) else [f]:
                if id(x) not in seen and not isinstance(x, Inference):
                    seen.add(id(x))
                    out.append(x)
        return out

    def _inferences(self, rej: Rejection | None, arg) -> list:
        """Every Inference an argument rests on (nested ones too), and NoRationale's ``missing`` read as one: a plain
        string there becomes an Inference whose one premise is the examiner's stated reason, in the action's words."""
        out = [f for f in arg.all_facts() if isinstance(f, Inference)]
        if isinstance(arg, NoRationale):
            if isinstance(arg.missing, Inference):
                out.insert(0, arg.missing)
                out += [f for f in flat_facts(arg.missing.premises) if isinstance(f, Inference)]
            elif isinstance(arg.missing, str) and arg.missing and rej is not None:
                inf = self._implicit.get(id(arg))
                if inf is None:
                    rat = self.target_rationale(rej, arg)
                    prem = [ExaminerSays(rat.text, rat.oa_page or rej.oa_page)] if rat is not None else []
                    inf = Inference(arg.missing, *prem)
                    inf.implicit = True  # read from NoRationale(missing=...), not written as an Inference
                    self._implicit[id(arg)] = inf
                out.insert(0, inf)
        return list(dict.fromkeys(out))

    @staticmethod
    def _premise_sentence(p) -> str:
        """A premise as the ``follows`` judge sees it: its sentence, and where it is from. Nothing else."""
        if isinstance(p, Inference):
            return f"(an inference stated above) {p.conclusion}"
        if isinstance(p, Teaches):
            return f"{p.text} [{p.ref.short}, {p.cite.where}]"
        if isinstance(p, Definition):
            return f"{p.text} [{p.ref.short}, {p.cite.where}]"
        if isinstance(p, Depicts):
            return f"{p.text} [{p.ref.short}, {p.figure}, as read from the drawing]"
        if isinstance(p, Authority):
            return f"[{p.cite}]" + (f" “{p.quote}”" if p.quote else "") + f" (cited for: {p.proposition})"
        if isinstance(p, Filed):
            return f"(the applicant's own paper, taken as given) {p.text}"
        if isinstance(p, ExaminerSays):
            return f"The Office Action states: {p.text}" + (f" [{_oa(p.oa_page)}]" if p.oa_page else "")
        return getattr(p, "text", "") or type(p).__name__

    def _inference_checks(self, rej: Rejection | None, arg, label: str, err, out: list, deps: list,
                          holder: str | None = None) -> None:
        """Each Inference: at least one premise (code); the guard on its conclusion (integrity); restating a premise
        (code when word for word, else the judge's value); one ``follows`` question (persuasion) shown only the
        premises' sentences and the conclusion; ``inference-unbacked`` advice when nothing backs it."""
        rid = rej.id if rej is not None else holder
        for inf in self._inferences(rej, arg):
            lines = [self._premise_sentence(p) for p in inf.premises]
            rec = {"rejection": rid, "scheme": getattr(arg, "scheme", ""), "argument": type(arg).__name__,
                   "conclusion": inf.conclusion, "premises": lines,
                   "backing": self._premise_sentence(inf.backing) if inf.backing is not None else None,
                   "backed": inf.backed, "implicit": bool(getattr(inf, "implicit", False)),
                   "follows": None, "follows_reason": "", "follows_key": None, "guard": None}
            self._inference_log.append(rec)
            n0 = len(out)
            self._guard(inf.conclusion, f"{label} inference", rej, out, deps,
                        inf.premises + ([inf.backing] if inf.backing is not None else []))
            g = [i for i in out[n0:] if i.code == "forbidden-statement"]
            rec["guard"] = ("refused: " + g[0].message) if g else ("passed" if _judge.config.judge is not None
                                                                    else "not judged")
            other = self._names_other(inf)
            if other:  # lane EXEG
                out.append(Issue("names-other-reference", "error", other, rid))
            if not inf.premises:
                err("inference-no-premise", f"“{inf.conclusion[:80]}”: an inference needs at least one premise (a "
                                            f"quoted fact, or another inference)")
                rec["follows"] = "no premise"
                continue
            folded = normalize(inf.conclusion).strip(" .;:“”\"")
            same = [p for p in inf.premises if folded and folded in {
                normalize(getattr(p, "text", "") or "").strip(" .;:“”\""),
                normalize(getattr(getattr(p, "cite", None), "quote", "") or "").strip(" .;:“”\"")}]
            if getattr(inf, "implicit", False):
                # lane FIG2 (PACK note 9): NoRationale's reason is a REASON the examiner's rationale lacks, not an
                # inference drawn from the examiner's words; it is never put to `follows`. Its guard stands; whether
                # the rationale has the gap is the rationale-gap judgment of the argument itself.
                rec["follows"], rec["follows_reason"] = "not asked", ("a NoRationale reason, judged by rationale-gap "
                                                                      "(PACK note 9)")
                continue
            if same:  # word for word: code says so; nothing to ask
                rec["follows"], rec["follows_reason"] = "restates", "word for word a premise (code)"
                out.append(Issue("inference-restates-premise", "info",
                                 f"“{inf.conclusion[:80]}” repeats a premise word for word: use the fact itself", rid))
            else:
                shown = "PREMISES:\n" + NLJ.join(f"- {x}" for x in lines) + (
                    f"\nBACKING:\n- {rec['backing']}" if inf.backing is not None else "")
                v, key = self._ask("follows", inf.conclusion, shown, (), f"{label} inference")
                if v is None:
                    rec["follows"] = "not judged"
                else:
                    value = getattr(v, "value", "") or ("follows" if v.ok else "does-not-follow")
                    rec.update(follows=value if v.ok or value == "does-not-follow" else "does-not-follow",
                               follows_reason=v.reason, follows_key=key)
                    if not v.ok:
                        err("inference-does-not-follow", f"“{inf.conclusion[:80]}” does not follow from its premises "
                                                         f"as quoted: {v.reason}", "follows", [key])
                    else:
                        deps.append(key)
                        if value == "restates":
                            out.append(Issue("inference-restates-premise", "info",
                                             f"“{inf.conclusion[:80]}” only restates a premise: use the fact itself "
                                             f"({v.reason})", rid, "follows", [key]))
            if not inf.backed:
                out.append(Issue("inference-unbacked", "advice", f"“{inf.conclusion[:80]}”: {UNBACKED_ADVICE}", rid))

    def _names_other(self, f) -> str:
        """Lane EXEG: the message for a fact (a paraphrase's author sentence, a visual reading's statement) or an
        Inference (its conclusion) that names a reference of the matter other than the one(s) it cites, and not the
        cited one; "" when it does not. Code only: the names are the record's own (Reference.name_forms)."""
        refs = list(self.matter.references.values())
        if isinstance(f, Teaches) and f.paraphrase and f.text:
            text, cited = f.text, [f.ref]
        elif isinstance(f, Depicts) and isinstance(getattr(f, "text", None), str) and not getattr(f, "text_first", False):
            text, cited = f.text, [f.ref]
        elif isinstance(f, Inference):
            text = f.conclusion
            cited = [getattr(p, "ref", None) for p in f.premises] + (
                [getattr(f.backing, "ref", None)] if f.backing is not None else [])
        else:
            return ""
        other = names_other_reference(text, cited, refs)
        if not other:
            return ""
        own = sorted({c.short for c in cited if c is not None and getattr(c, "kind", "") == "prior_art"})
        return (f"“{text[:100]}” names {', '.join(r.short for r in other)}, but its citation resolves to "
                f"{', '.join(own)}, which it does not name")

    # ---- checks -----------------------------------------------------------
    def _fact_issues(self, rej: Rejection, facts, err, warn, level: str):
        record = set(map(id, self.matter.references.values())) | {id(self.matter.spec)}
        for f in facts:
            if isinstance(f, Depicts) and f.judgment and f.judgment in self._confirms():  # lane FIG2: a person read it
                c = self._confirms()[f.judgment]
                f.value, f.status = c["answer"], ("hunch" if c["answer"] == "shown" else "rejected")
                f.reason = f"confirmed by {c['by']} ({c['date']}): {c['answer']}"
            if isinstance(f, (Teaches, Absent, Depicts)) and id(f.ref) not in record:
                err("reference-not-of-record", f"{f.ref.short} is not part of this matter's record")
            if isinstance(f, Teaches) and f.status == "failed":  # lane MECH: wrong-pinpoint, elision-drops-negation
                err(getattr(f.cite, "code", "") or "quote-not-found", f"{f.cite.ref.short} {f.cite.where}: {f.reason}")
            if isinstance(f, Definition) and f.status == "failed":  # lane SAYFIX: as a premise of any argument
                err(getattr(f.cite, "code", "") or "quote-not-found", f"{f.ref.short} {f.cite.where}: {f.reason}")
            if isinstance(f, Teaches) and f.own_document:  # operator: our own documents are quoted, never glossed
                if f.paraphrase or not f.cite.quote:
                    err("own-document-paraphrase",
                        f"{f.ref.short} {f.cite.where}: a fact about the applicant's own specification or claims is "
                        f"its quotation (Teaches(ref.cite(quote, where)), no author sentence)"
                        + (f"; the paraphrase was “{f.text[:80]}”" if f.paraphrase else ""))
                elif any(a.startswith(("an elision", "a bracketed")) for a in f.cite.allowances):
                    err("altered-quotation", f"{f.ref.short} {f.cite.where}: the quotation of our own document is "
                                             f"elided or altered ({'; '.join(f.cite.allowances)}); quote the exact "
                                             f"span, or two spans")
            other = "" if isinstance(f, Inference) else self._names_other(f)  # inferences: _inference_checks
            if other:  # lane EXEG: the sentence names another reference than the one its cite resolves to
                err("names-other-reference", other)
            if isinstance(f, (Teaches, Definition)) and getattr(f.cite, "code", "") == "pinpoint-form-unresolvable":
                # lane OUTPUT (ET1 mech_faults2 h2): the pinpoint's form cannot name a passage of this reference
                err("pinpoint-form-unresolvable", f"{f.ref.short} {f.cite.where}: {f.cite.note.split('; pinpoint-form-unresolvable: ', 1)[-1]}")
            elif isinstance(f, Teaches) and f.cite.status == "found" and level == "draft":
                warn("pinpoint-unchecked", self._unchecked_pinpoint(f))
            if isinstance(f, Teaches) and f.status == "elsewhere":
                (warn if level == "draft" else err)(
                    "wrong-pinpoint", f"{f.ref.short} {f.cite.where}: the judge found support only at "
                                      f"{f.elsewhere}, by looking it up; cite {f.elsewhere}")
            if isinstance(f, (Teaches, Absent, Depicts)) and f.status == "rejected":
                err("not-supported", f"\"{f.text}\": {f.reason}", "figure" if isinstance(f, Depicts) and f.judgment
                    else None, [f.judgment] if isinstance(f, Depicts) and f.judgment else [])
            if isinstance(f, NoPartDesignated) and f.status == "failed":  # lane FIG2
                err(f.code or "quote-not-found", f"{f.text}: {f.reason}")
            if isinstance(f, Depicts):  # lane FIG2: text-first facts, visual readings, our own drawings
                if f.own_document and not f.text_first:
                    err("own-document-paraphrase",
                        f"{f.ref.short} {f.figure}: a visual reading of the applicant's own drawings; point to the "
                        f"figure and numeral and quote the specification (Depicts(spec.figure(...), numerals=..., "
                        f"text=spec.cite(...)))")
                elif f.status == "failed":
                    err(f.code or "not-supported", f"{f.ref.short} {f.figure}: {f.reason}",
                        "figure" if f.judgment else None, [f.judgment] if f.judgment else [])
                elif f.text_first and f.own_document and any(
                        a.startswith(("an elision", "a bracketed")) for a in f.quote.allowances):
                    err("altered-quotation", f"{f.ref.short} {f.quote.where}: the quotation of our own document is "
                                             f"elided or altered; quote the exact span")
                if f.judgment:  # every visual reading is registered (review notice, undetermined accounting)
                    self._visual_reading(f.judgment, f"{f.ref.short} {f.figure}", f.text, rej)
            if isinstance(f, Depicts) and f.status == "unchecked" and not (f.own_document and not f.text_first):
                self._unjudged.append(("figure", f"{f.ref.short} {f.figure}"))
            if isinstance(f, Depicts) and f.ref.figures and (
                    f.ref.figure(f.figure) is None if isinstance(f.ref.figures, dict) else f.figure not in f.ref.figures):
                err("figure-not-of-record", f"{f.ref.short} has no figure “{f.figure}” in the record")
            if isinstance(f, Asserted):
                warn("unsupported-assertion", f"\"{f.text}\" has no source; an examiner may discount it")
            if isinstance(f, Authority) and f.status == "not-found":
                err("authority-quote-not-found", f"{f.cite}: the quoted words are not in any pinned copy of the "
                                                 f"authority (nor the local MPEP cache, if named)")
            elif isinstance(f, Authority) and f.status == "unchecked" and level == "draft":
                warn("authority-unchecked", f"{f.cite}: no exact words are quoted, so the citation was not checked")

    def _attack(self, rej: Rejection, arg: Argument, level: str) -> tuple[list[Issue], list[str]]:
        """Structural checks, then the narrow judge questions. Returns (issues, judgment keys used)."""
        out: list[Issue] = []
        deps: list[str] = []
        m = self.matter

        def err(code, msg, kind=None, keys=()):
            out.append(Issue(code, "error", msg, rej.id, kind, list(keys)))

        def warn(code, msg):
            out.append(Issue(code, "warning", msg, rej.id))

        def errs():
            return any(i.severity == "error" for i in out)

        applied = rej.all_references
        basis, unrecorded = self.basis(rej, arg)
        grounds, _ = pack_grounds(rej.ground, basis)
        if not arg.scheme:
            err("no-pack-scheme", f"the Lexpile pack has no scheme for a {type(arg).__name__} against a "
                                  f"{ground_phrase(rej)} {'objection' if rej.ground == 'objection' else 'rejection'}"
                + ("; name the step with EligibleNoException, EligiblePracticalApplication or "
                   "EligibleSignificantlyMore" if rej.ground == "101" else "; use Argue with a scheme the pack "
                   f"lists for {', '.join(g for g in grounds if g != 'any') or 'this ground'}"))
        elif arg.scheme not in SCHEMES:
            err("unknown-scheme", f"the pack declares no scheme {arg.scheme!r}")
        elif isinstance(arg, HoldInAbeyance) and rej.ground != "objection":  # lane FIXES, operator ruling 8 Dec 2026
            err("abeyance-not-allowed",
                ("a double patenting rejection cannot be held in abeyance: a terminal disclaimer, or a showing that the "
                 "claims are patentably distinct, \"is necessary for further consideration of the rejection of the "
                 "claims, such a filing should not be held in abeyance\" (MPEP 804, subsection I.B.1); answer it "
                 "with TerminalDisclaimer or by argument" if rej.ground == "odp" else
                 f"a {ground_phrase(rej)} rejection cannot be held in abeyance") +
                "; 37 CFR 1.111(b) allows abeyance only for objections or requirements as to form not necessary to "
                "further consideration of the claims")
        elif not set(SCHEMES[arg.scheme]["grounds"]) & set(grounds):
            err("scheme-does-not-fit-ground",
                f"{arg.scheme} answers {', '.join(SCHEMES[arg.scheme]['grounds'])} in the pack, "
                f"not {ground_phrase(rej)}" + (f" ({basis})" if basis else ""))
        if rej.ground == "112a" and unrecorded and arg.scheme in SCHEMES:
            out.append(Issue("basis-not-recorded", "info",
                             "the record does not say whether this 112(a) point is written description or "
                             "enablement; either scheme family is accepted", rej.id))
        if arg.scheme in SCHEMES and not isinstance(arg, Argue):
            # lane FRICTION2: a named class takes the premise kinds its scheme's slots take; any other kind is a check
            # message, never a crash (Argue keeps placing every premise, as the pack's open inference allows)
            ok = accepted_types(arg.scheme)
            for f in arg.facts():
                if isinstance(f, Rebuts):
                    continue
                kind = _fact_premise(f).type if isinstance(f, FACT_KINDS) else None
                if kind not in ok:
                    err("premise-kind-not-accepted",
                        f"{type(arg).__name__} ({arg.scheme}) takes premises of kind {', '.join(sorted(ok))}; "
                        + (f"a {type(f).__name__} compiles as {kind}" if kind else f"{type(f).__name__} is not a fact")
                        + "; use Argue for an open inference, or the named class's own premise kinds")
        if arg.scheme in SCHEMES:
            _, prem, side = self.plan(rej, arg)
            no_rule = arg.scheme == "objection-traversed" and not self.rule_keys(rej, arg)
            for msg in self._slots(arg, prem, side, skip_rule=no_rule):
                err("scheme-missing-premise", msg)
            if no_rule:  # lane OBJ
                it = self._item(rej, arg)
                err("objection-no-rule", "a traversal of an objection rests on the pinned authority the objection "
                    "rests on: name it with rules= (" + ", ".join(objection_rules_for(getattr(it, "target", "")))
                    + "); where no rule states the requirement, answer with a cure (ObjectionCured, CureByAmendment)"
                    + (", or, when the paper of record does not hold the words the action quotes, a record "
                       "correction (ObjectionNotInRecord)" if "objection-defect-not-in-record" in SCHEMES else ""))
        if rej.ground == "objection" and arg.scheme in ("objection-traversed", "objection-defect-not-in-record"):
            out.extend(self._objection_issues(rej, arg, level))
        facts = arg.all_facts()
        self._fact_issues(rej, facts, err, warn, level)
        self._examiner_issues(arg, err, warn, level)  # lane SAYFIX: every ExaminerSays, every argument form
        text = self.argument_text(rej, arg)

        # -------- element arguments
        if arg.target == "element":
            e = arg.element
            in_reach = any(e.root in self.elements(c) for c in self.live_claims(rej))
            if not in_reach:
                err("unclaimed-feature",
                    f"the argument relies on “{e.text}”, which is not a limitation of any claim under this rejection")
            mapping = self.mapping(rej, e)
            bare = self.position_unsupported(rej, e) if mapping is not None else []
            if bare:  # lane PRINTFIX: print would say "<reference> discloses" with nothing in the record behind it
                err("position-not-in-record",
                    f"the paper would state that the Office Action relies on {join_names(bare)} for “{e.text}”, but "
                    f"the record's mapping cites no place or feature there and the examiner's words for it do not "
                    f"name {join_names(bare)}; correct the record (which reference the examiner cited for this "
                    f"limitation) before printing")
            # by scheme, not class: an Argue under one of these schemes gets the same checks (fixed 8 Dec 2026, REAL)
            if arg.scheme == "no-anticipation-missing-element":
                for ab in [f for f in arg.facts() if isinstance(f, Absent)]:
                    if ab.ref not in applied:
                        err("wrong-reference", f"the rejection rests on {refs_phrase(rej)}, not {ab.ref.short}")
            if arg.scheme == "no-anticipation-mischaracterized":
                shows = [f for f in arg.facts() if isinstance(f, (Teaches, Depicts))]
                if mapping is None:
                    err("no-mapping-to-attack",
                        f"the examiner did not map “{e.text}”; there is no cited passage to dispute")
                for sh in shows:
                    if mapping is None or errs():
                        break
                    if sh.ref is not mapping.reference:
                        err("wrong-reference", f"the examiner mapped this element to {mapping.reference.short}, "
                                               f"but the fact is about {sh.ref.short}")
                        break
                    fact_where = sh.figure if isinstance(sh, Depicts) else sh.cite.where
                    fws = [fact_where] + ([sh.quote.where] if isinstance(sh, Depicts) and sh.text_first else [])
                    places = [f.where for f in mapping.features if f.where] or ([mapping.where] if mapping.where else [])
                    keys = [k for f in mapping.features for k in (f.keys or [])]
                    fig_only = bool(keys) and all(k.startswith("Fig. ") for k in keys) and not any(
                        f.unresolved for f in mapping.features)
                    imgs = (mapping.reference.figure_images(keys) if fig_only and getattr(
                        _judge.config.judge, "sees_images", False) else None)
                    off = bool(places) and not any(covers(p, w) for p in places for w in fws)
                    if off and fig_only and not isinstance(sh, Depicts):
                        # lane FRICTION2: a quotation of the reference's text answers a figure-only mapping without
                        # reading the figure: code settles it where it can, else the text question below decides
                        why = self._text_settles_figure(rej, e, mapping, sh, keys)
                        self._not_read(rej, e, ", ".join(keys), "answered from the reference's text"
                                       + (f" ({why})" if why else ""))
                        if why:
                            self._passage_ok.add(id(sh))
                        # else not a same-passage question (the judge would compare text with a drawing it is not
                        # shown, ET1 #2): the text relevance question below decides whether it bears on the limitation
                        continue
                    if off and fig_only and imgs:
                        # the examiner cited only a drawing and the judge is shown its sheets (lane FIGURE)
                        v, key = self._figure_read(rej, e, mapping, sh, keys, imgs, self._other_texts(arg, sh))
                        if v is not None and not v.ok and getattr(v, "value", "") == "beyond-drawing":
                            warn("figure-beyond-drawing", f"{mapping.reference.short} {', '.join(places)}: whether "
                                                          f"the fact's part is drawn there is beyond the drawing: "
                                                          f"{v.reason}")
                        elif v is not None and _judge.figure_value(v) == "cannot-tell":
                            self._passage_ok.add(id(sh))  # lane FIG2: undetermined, listed; not a refusal
                        elif v is not None and not v.ok:
                            err("different-passage", f"the examiner cited only {mapping.reference.short} "
                                                     f"{', '.join(places)}; the "
                                                     f"{'figure judgment' if key else 'sheet inventory'} found the fact "
                                                     f"names no part drawn there: {v.reason}",
                                "figure" if key else None, [key] if key else [])
                        elif v is not None:
                            if key:
                                deps.append(key)
                            self._passage_ok.add(id(sh))
                    elif places and fig_only and not any(covers(p, w) for p in places for w in fws):
                        # the examiner cited only a drawing: no judge here can be shown it (not asked, ET1 #2)
                        why = ("the record holds no sheet image for it" if getattr(_judge.config.judge, "sees_images",
                                                                                   False) else
                               "the judge cannot be shown the drawing")
                        warn("different-passage", f"the examiner cited only {mapping.reference.short} "
                                                  f"{', '.join(places)}; the fact reads {fact_where}; not judged: {why}")
                        self._unjudged.append(("same-passage", f"{rej.id} {e.id} (figure)"))
                    elif places and not any(covers(p, w) for p in places for w in fws):
                        ref = mapping.reference
                        feats = "; ".join(f.feature for f in mapping.features if f.feature) or mapping.feature
                        cited = []
                        for p in places:
                            txt = ref.passage(p)
                            parts = [] if txt else ref.cited(p)
                            if not txt and not parts and item_numerals(p):
                                # lane RECFIX D2: an item numeral names a part, not a passage: the paragraphs that name
                                # it are shown as candidates for what the examiner meant (code), never as the place
                                parts = [(f"{k}, naming numeral {', '.join(item_numerals(p))}", v)
                                         for k, v in ref.item_passages(p)]
                            cited.append(f"EXAMINER CITED {ref.short} {p}: " + (
                                txt or ("\n".join(f"[{ref.short}, {k}] {v}" for k, v in parts) if parts
                                        else "(text not loaded)")))
                        shown = "\n".join(
                            ([f"THE EXAMINER'S FEATURE: {feats}"] if feats else [])
                            + ([f"THE EXAMINER'S WORDS: {mapping.examiner_words}"] if mapping.examiner_words else [])
                            + cited
                            + [f"THE FACT READS {fact_where}: "
                               + (sh.cite.shown or "(text not loaded)" if isinstance(sh, Teaches) else "(a figure)")])
                        v, key = self._ask("same-passage", sh.text, shown, (), f"{rej.id} {e.id}")
                        if v is None:
                            warn("different-passage", f"the examiner cited {ref.short} "
                                                      f"{', '.join(places)}; the fact reads {fact_where}")
                        elif not v.ok:
                            err("different-passage", f"the fact reads {fact_where}, which does not address the "
                                                     f"passage the examiner cited ({', '.join(places)}): {v.reason}",
                                "same-passage", [key])
                        else:
                            deps.append(key)
                            self._passage_ok.add(id(sh))  # it answers the cited passage: relevance is shown
                if mapping is not None and mapping.has_figure and not errs():
                    if self._figure_facts(arg, mapping.reference):
                        self._figure_dispute(rej, e, mapping, err, warn, deps)  # lane FIGURE
                    else:  # lane FRICTION2: the dispute rests on text only; the figure is not read
                        self._not_read(rej, e, mapping.reference.short + " figure(s) cited",
                                       "the dispute rests on the reference's text")
            if arg.scheme in ("no-obviousness-missing-limitation", "no-anticipation-missing-element"):
                for mp in rej.mappings_for(e):
                    if mp.scope_unclear and (mp.unmapped_part or e.parent is not None):
                        warn("pinpoint-may-cover", f"the examiner gave one pinpoint for several clauses around "
                                                   f"“{e.text}”; that pinpoint may cover it")
                        break
            if arg.scheme == "no-obviousness-missing-limitation":
                covered = {id(x.ref) for x in arg.facts() if isinstance(x, Absent)}
                # lane INFER (drafter friction 6): the 103 form of "the reference does not show it as mapped": a
                # quotation from the reference AT the place the examiner cited for this limitation answers that
                # reference (the quotation is checked by code; whether it bears on the limitation is judged). Every
                # other reference still needs an Absent or the examiner's concession: it may teach the limitation.
                mapped = [mp for mp in rej.mappings_for(e) if not mp.acknowledged_missing]
                for x in arg.facts():
                    if isinstance(x, Teaches) and x.cite.quote:
                        places = [p for mp in mapped if mp.reference is x.ref
                                  for p in ([f.where for f in mp.features if f.where] or [mp.where])]
                        if any(p and covers(p, x.cite.where) for p in places):
                            covered.add(id(x.ref))
                # lane FRICTION2: the examiner's concession covers a reference for this limitation (recorded on the
                # mapping, or an ExaminerSays quoting the action verbatim, tied to the limitation by the record or by
                # one `supports` judgment); the author need not prove that absence again
                conc, conc_notes = self._concessions(rej, arg, e, deps, skip=covered)
                for k, x in conc.items():
                    covered.add(k)
                    self._coverage_log.append(x)
                missing = [r.short for r in applied if id(r) not in covered]
                if missing:
                    err("attacks-references-individually",
                        f"the rejection combines {join_names(r.short for r in applied)}; "
                        f"nothing shows the limitation is absent from {join_names(missing)}"
                        + "".join(f"; {n}" for n in conc_notes))
                elif conc_notes:
                    out.append(Issue("concession-not-used", "info", "; ".join(conc_notes), rej.id))
                elif len(applied) > 1 and not errs():
                    self._combination(rej, arg, e, text, err, deps)
            if in_reach and not errs():
                inherited = [x.text for c in [e.root.claim] for a in self.ancestors(c) for x in self.elements(a)
                             if x.claim == a]
                shown = (f"LIMITATION (claim {e.claim}, element {e.label}): {e.text}\n"
                         + (f"INHERITED LIMITATIONS: {'; '.join(inherited)}\n" if inherited else "")
                         + "".join(x + "\n" for x in self._mapping_lines(rej, e))
                         + "".join(x + "\n" for x in self._neighbour_lines(rej, e))
                         + f"ARGUMENT: {text}\nFACTS:\n" + "\n".join(f"- {f.text}" for f in facts if hasattr(f, "text")))
                v, key = self._ask("claimed", text, shown, (), f"{rej.id} {e.id}")
                if v is not None and not v.ok:
                    err("unclaimed-feature", f"the argument relies on something “{e.text}” does not recite: {v.reason}",
                        "claimed", [key])
                elif key:
                    deps.append(key)
                fig = self._figure_only(rej, e)
                rest = [f for f in facts if id(f) not in self._passage_ok]
                if fig:
                    # lane FRICTION2: text facts answer a figure-only mapping without reading the figure: code settles
                    # relevance where it can; the rest go to the text relevance judge. Only Depicts facts (the
                    # argument's own assertions about the figure) are read against the sheets or flagged unread.
                    for f in list(rest):
                        if isinstance(f, Depicts):
                            continue
                        mp = next((x for x in rej.mappings_for(e) if isinstance(f, Teaches) and x.reference is f.ref),
                                  None)
                        keys = [k for x in (mp.features if mp else []) for k in (x.keys or [])]
                        if mp is not None and keys and self._text_settles_figure(rej, e, mp, f, keys):
                            rest.remove(f)
                    text_rest = [f for f in rest if not isinstance(f, Depicts)]
                    rest = [f for f in rest if isinstance(f, Depicts)]
                    if not self._figure_facts(arg):
                        self._not_read(rej, e, fig, "answered by the designation argument (37 CFR 1.104(c)(2))"
                                       if any(isinstance(f, NoPartDesignated) for f in facts) else
                                       "answered from the reference's text" if any(
                                           isinstance(f, Teaches) for f in facts) else "answered without a figure fact")
                    if text_rest:
                        self._relevance(rej, text_rest, NLJ.join(
                            [f"CLAIM LIMITATION (claim {e.claim}, element {e.label}): {e.text}"]
                            + self._mapping_lines(rej, e, cited=True) + self._inherited_lines(rej, e)
                            + [f"THE ARGUMENT: {text}"]), err, deps)
                if fig and not rest:
                    pass
                elif fig and getattr(_judge.config.judge, "sees_images", False):
                    # lane FIGURE: a fact about the reference whose drawing the examiner cited is read against the
                    # sheets (a figure judgment); if any cited figure has no sheet, the old warning stands
                    for f in list(rest):
                        mp = next((x for x in rej.mappings_for(e) if isinstance(f, (Teaches, Depicts))
                                   and x.reference is f.ref), None)
                        keys = [k for x in (mp.features if mp else []) for k in (x.keys or [])]
                        imgs = mp.reference.figure_images(keys) if mp and keys else None
                        if imgs is None:
                            continue
                        rest.remove(f)
                        v, key = self._figure_read(rej, e, mp, f, keys, imgs, self._other_texts(arg, f))
                        if v is not None and not v.ok and getattr(v, "value", "") == "beyond-drawing":
                            warn("figure-beyond-drawing", f"\"{f.text[:80]}\": whether its part is drawn in "
                                                          f"{mp.reference.short} {', '.join(keys)} is beyond the "
                                                          f"drawing: {v.reason}")
                        elif v is not None and _judge.figure_value(v) == "cannot-tell":
                            pass  # lane FIG2: undetermined, listed; not a refusal
                        elif v is not None and not v.ok:
                            err("irrelevant-fact", f"\"{f.text}\": the "
                                                   f"{'figure judgment' if key else 'sheet inventory'} found it names "
                                                   f"no part {mp.reference.short} {', '.join(keys)} draws where the "
                                                   f"examiner pointed: {v.reason}",
                                "figure" if key else None, [key] if key else [])
                        elif key:
                            deps.append(key)
                    if any(isinstance(f, Depicts) for f in rest):  # lane FRICTION2: a figure fact left unread
                        warn("figure-only-mapping", f"the examiner mapped “{e.text}” (claim {e.claim}) to {fig} alone; "
                                                    f"the record holds no sheet image for it, so relevance of the facts "
                                                    f"to that figure was not judged: look at {fig}")
                        self._figure_flags.append(f"{rej.id}: “{e.text}” is mapped to {fig} alone; no one has read the "
                                                  f"figure against the facts (no sheet image in the record)")
                    elif rest:
                        self._relevance(rej, rest, NLJ.join([f"CLAIM LIMITATION (claim {e.claim}, element {e.label}): "
                                                             f"{e.text}"] + self._mapping_lines(rej, e, cited=True)
                                                            + self._inherited_lines(rej, e) + [f"THE ARGUMENT: {text}"]),
                                        err, deps)
                elif fig:
                    # the examiner cited a drawing only and no judge here can be shown it: whether a fact bears on
                    # that figure is for a person (or an image-reading judge) to say; a warning at draft, an error
                    # at file (figure-unchecked), never a judge's "no" it could not have given (lane APPLY, pass 2)
                    warn("figure-only-mapping", f"the examiner mapped “{e.text}” (claim {e.claim}) to {fig} alone; "
                                                f"relevance of the facts to that figure was not judged: look at {fig}")
                    self._figure_flags.append(f"{rej.id}: “{e.text}” is mapped to {fig} alone; no one has read the "
                                              f"figure against the facts")
                else:
                    self._relevance(rej, [f for f in facts if id(f) not in self._passage_ok],
                                    NLJ.join([f"CLAIM LIMITATION (claim {e.claim}, element {e.label}): {e.text}"]
                                             + self._mapping_lines(rej, e, cited=True)
                                             + self._inherited_lines(rej, e) + [f"THE ARGUMENT: {text}"]),
                                    err, deps)

        # -------- rationale arguments
        if arg.target == "rationale":
            rat = self.target_rationale(rej, arg)
            if getattr(arg, "rationale", None) is not None and not any(
                    arg.rationale is x for r in rej.chain for x in r.all_rationales):
                err("unknown-rationale", "the reason attacked is not one the examiner stated for this rejection")
            if isinstance(arg, (TeachesAway, DefeatsReference)):
                teach = [f for f in arg.facts() if isinstance(f, Teaches)]
                if not teach:
                    err("missing-fact", f"{type(arg).__name__} needs at least one passage from a reference")
                for f in teach:
                    if f.ref not in applied:
                        err("wrong-reference", f"{f.ref.short} is not one of the references applied")
                if isinstance(arg, DefeatsReference) and teach:
                    purpose = self.purpose_fact(rej, arg)
                    if purpose is None:
                        err("missing-fact", "no premise states the intended purpose of the reference being "
                                            "modified, with a quoted pincite")
            if isinstance(arg, NoRationale):
                out.append(Issue("attorney-argument", "info",
                                 "this argument rests on the applicant's reading of the action alone", rej.id))
                if rat is not None and not errs():
                    findings = self._findings_for(rej, rat, deps)
                    v, key = self._ask("rationale-gap", self._missing(arg),
                                       f"THE EXAMINER'S REASON ({_oa(rat.oa_page or rej.oa_page)}, reason to combine): "
                                       f"{rat.text}\n" + (f"THE FINDINGS MPEP 2143 REQUIRES FOR THIS RATIONALE "
                                                          f"({findings[0]}):\n" + NLJ.join(f"- {x}" for x in findings[1])
                                                          + NLJ if findings else "")
                                       + f"THE ARGUMENT: {text}", (), f"{rej.id} rationale")
                    if v is not None and not v.ok:
                        err("no-gap-shown", f"the stated reason is not missing what the argument says: {v.reason}",
                            "rationale-gap", [key])
                    elif key:
                        deps.append(key)
            if not errs() and rat is not None:
                roots = [mp for r in rej.chain for mp in r.mappings
                         if mp.element.claim in m.claims and m.claims[mp.element.claim].depends_on is None][:15]
                self._relevance(rej, [f for f in self._direct(arg) if not isinstance(f, Rebuts)],
                                f"THE EXAMINER'S REASON ({_oa(rat.oa_page or rej.oa_page)}, reason to combine): "
                                f"{rat.text}" + "".join(NLJ + x for mp in roots for x in self._mapping_lines(r_of(mp, rej), mp.element)[:1])
                                + f"{NLJ}THE ARGUMENT: {text}", err, deps)

        # -------- amendment arguments
        if arg.target == "amendment":
            a = arg.amendment
            if a not in self.amendments:
                err("unknown-amendment", "the amendment argued is not part of this response")
            elif not any(a.claim in [c] + self.ancestors(c) for c in self.live_claims(rej)):
                err("unclaimed-feature", f"claim {a.claim} is not under this rejection")
            if arg.acknowledged is None and arg.scheme == "distinguished-by-amendment" and rej.art:
                covered = {id(x.ref) for x in arg.facts() if isinstance(x, Absent)}
                missing = [r.short for r in applied if id(r) not in covered]
                if missing:
                    err("attacks-references-individually",
                        f"nothing shows the added feature is absent from {join_names(missing)}")
            if not errs() and a.add:
                mapped = [f"- {mp.element.text}: {mp.reference.short} {', '.join(f.feature or f.where for f in mp.features)}"
                          + (" (examiner concedes it is missing)" if mp.acknowledged_missing else "")
                          for r in rej.chain for mp in r.mappings
                          if mp.element.claim in [a.claim] + self.ancestors(a.claim)]
                if arg.acknowledged is not None:
                    mapped.append(f"- the Office Action acknowledges that {arg.acknowledged.text}")
                v, key = self._ask("differs", a.add, f"ADDED WORDS (claim {a.claim}): {a.add}\nWHAT THE EXAMINER "
                                   f"FOUND ({_oa(rej.oa_page)}):\n"
                                   + ("\n".join(mapped) or "(nothing recorded)"), (), f"{rej.id} claim {a.claim}")
                if v is not None and not v.ok:
                    err("amendment-not-different", f"“{a.add}” does not differ in substance from what the examiner "
                                                   f"already found: {v.reason}", "differs", [key])
                elif key:
                    deps.append(key)
                if not errs() and len(applied) > 1 and arg.acknowledged is None:
                    self._combination(rej, arg, None, text, err, deps)

        # -------- answers to non-art grounds
        if arg.target == "item":
            item = self._item(rej, arg)
            raw = getattr(arg, "item", None)
            if rej.items and item is None:
                err("unknown-item", f"name which of the examiner's items this answers: "
                                    f"{', '.join(i.id for i in rej.items)}" if raw is None else
                    f"the rejection has no item {raw!r}")
            if not rej.items and raw is not None and not isinstance(raw, Item):
                err("unknown-item", f"the rejection has no items, so there is no item {raw!r}")
            target_claims = (item.claims if item and item.claims else rej.claims)
            about = (f"THE EXAMINER'S {ground_phrase(rej).upper()} ({_oa((item.oa_page if item else '') or rej.oa_page)}"
                     f"{', item ' + item.id if item else ''}): " + (item.text if item else f"claims {target_claims}"
                     # the whole ground: what the examiner says, not only its claim list (REAL, 18411942)
                     + "".join(f"; {x}" for x in dict.fromkeys(
                         [getattr(rej, "statement", "") or "", rej.rationale.text if rej.rationale else ""]) if x)))
            if arg.scheme == "terminal-disclaimer-filed":  # structural (the CQ tag file): ownership is stated
                own = getattr(arg, "ownership", "") or next(
                    (f.ownership for f in arg.premises if isinstance(f, Filed) and f.ownership), "") if isinstance(
                    arg, Argue) else getattr(arg, "ownership", "")
                if own not in OWNERSHIP:
                    err("td-ownership-not-stated", "a terminal disclaimer under 37 CFR 1.321(c) needs the application "
                                                   "and the reference commonly owned (or a joint research agreement); "
                                                   "state it: Filed(..., ownership=\"common\")")
                else:  # lane SAYFIX: said in the report, as the certificate's "filed" list says it
                    out.append(Issue("ownership-taken-as-given", "info",
                                     f"ownership ({own}) of the application and {self.td_over(rej, arg)} is the "
                                     f"applicant's own statement: taken as given, not checked against the record"
                                     + ("; the paper prints it as Applicant's statement"
                                        if self.td_ownership_statement(rej, arg) else ""), rej.id))
            if isinstance(arg, AcknowledgeAllowable):
                bad = [c for c in target_claims if m.claim_status(c) not in ("allowed", "objected-allowable")]
                if bad:
                    err("not-allowable", f"the record does not list {claims_phrase(bad)} as allowable; there is no "
                                         f"indication to acknowledge")
            if isinstance(arg, FallsWith):
                known = {i.id for r in m.rejections for i in r.items}
                unknown = [x for x in arg.with_ if x not in known]
                if not arg.with_ or unknown:
                    err("unknown-item", "name the items this one follows" if not arg.with_ else
                        f"there is no item {', '.join(unknown)} in the record")
            if isinstance(arg, CureByAmendment):
                a = arg.amendment
                if a not in self.amendments:
                    err("unknown-amendment", "the amendment relied on is not part of this response")
                elif target_claims and not any(a.claim in [c] + self.ancestors(c) for c in target_claims):
                    err("amendment-off-target", f"claim {a.claim} is not one of the claims this item concerns "
                                                f"({claims_phrase(target_claims)}) or a claim they depend from")
                if not errs():
                    change = "; ".join(x for x in (f"adds “{a.add}”" if a.add else "",
                                                   f"deletes “{a.delete}”" if a.delete else "",
                                                   f"replaces “{a.replace[0]}” with “{a.replace[1]}”" if a.replace else "",
                                                   f"inserts “{a.insert[0]}” after “{a.insert[1]}”" if a.insert else "",
                                                   f"incorporates claim {a.incorporate}" if a.incorporate else "") if x)
                    self._cures(rej, about, f"Claim {a.claim} is amended: {change}", err, deps, a.claim)
            if isinstance(arg, (CorrectedDrawings, AmendSpecification)):
                if arg.support is None:
                    warn("change-unsupported", "no place in the application as filed is cited for the change; "
                                               "check it adds no new matter")
                elif arg.support.ref is not m.spec:
                    err("amendment-unsupported", "support must come from the application as filed")
                elif arg.support.status == "failed":
                    err("quote-not-found", f"support: {arg.support.note}")
                self._guard(arg.change, f"{rej.id} change", rej, out, deps)
                if not errs():
                    self._cures(rej, about, text, err, deps)
            if isinstance(arg, Traverse):
                if not [f for f in facts if not isinstance(f, Inference)]:
                    err("missing-fact", "a traversal needs at least one fact from the specification or the claims")
                if rej.ground == "112a" and not any(
                        isinstance(f, Recites) or (isinstance(f, (Teaches, Depicts)) and f.ref is m.spec)
                        for f in facts):
                    err("traverse-needs-spec", "a written-description traversal must cite the application as filed")
                if not errs():
                    self._relevance(rej, [f for f in self._direct(arg) if not isinstance(f, (Rebuts, Recites))], about,
                                    err, deps)
            if isinstance(arg, Argue) and not errs():
                self._relevance(rej, [f for f in self._direct(arg) if not isinstance(f, (Rebuts, Recites))], about,
                                err, deps)
            if isinstance(arg, HoldInAbeyance) and rej.ground == "objection":  # rare by operator ruling: say so
                held = self._item(rej, arg) if arg.target == "item" else None
                out.append(Issue("abeyance-requested", "info",
                                 f"{'item ' + held.id if held else 'the objection'} is held in abeyance, a move that "
                                 f"should be rare: {ABEYANCE_ALLOWS}", rej.id))

        # -------- the author's own sentences (Inference: lane INFER), prior rounds
        self._construction(arg, err, deps)  # a claim construction prints the specification's definition only
        self._inference_checks(rej, arg, f"{rej.id} {arg.scheme}", err, out, deps)
        for f in facts:
            if isinstance(f, Asserted) or (isinstance(f, Rebuts) and f.authored) or (
                    isinstance(f, Traverse) and f.text):
                self._guard(f.text, f"{rej.id} {type(f).__name__}", rej, out, deps)
            if isinstance(f, Authority):  # our proposition is guarded; the quoted words never are
                self._guard(f.proposition, f"{rej.id} authority", rej, out, deps)
                if f.quote and f.status == "found":
                    v, key = self._ask("supports", f.proposition, f"[{f.cite}] {f.quote}", (), f"{rej.id} authority")
                    if v is not None and not v.ok:
                        err("not-supported", f"{f.cite} does not support “{f.proposition[:80]}”: {v.reason}",
                            "supports", [key])
                    elif key:
                        deps.append(key)
        out += self._prior_round(rej, arg, text, facts, level, deps)
        return out, deps

    @staticmethod
    def _unchecked_pinpoint(f) -> str:
        """The pinpoint-unchecked message (lane RECFIX D1/D2: an item numeral is said to be one, in one sentence)."""
        nums = item_numerals(f.cite.where)
        if nums:
            cands = [k for k, _ in f.ref.item_passages(f.cite.where)]
            return (f"{f.ref.short} {f.cite.where}: “{f.cite.where}” names a reference numeral, not a passage; the "
                    f"words are in {f.ref.short}, but a numeral is not a place, so the quotation is not verified at it "
                    f"(cite the paragraph"
                    + (f"; the paragraphs naming {', '.join(nums)} are {', '.join(cands)}, candidates only" if cands
                       else "") + ")")
        return (f"{f.ref.short} {f.cite.where}: the words are in the reference, but no passage is loaded for the "
                f"pinpoint, so the pinpoint was not checked")

    def _combination(self, rej, arg, e, text, err, deps):
        """Ask whether the argument answers the combination the examiner actually proposed."""
        lines = []
        for r in rej.chain:
            for mp in r.mappings:
                if e is None or mp.element is e.root:
                    lines.append(f"- {mp.element.text}: {mp.reference.short} "
                                 + ", ".join(f"{f.feature} ({f.where})" if f.feature else f.where for f in mp.features)
                                 + (" [the examiner concedes this reference lacks it]" if mp.acknowledged_missing else "")
                                 + (f" [examiner's words: {mp.examiner_words}]" if mp.examiner_words else ""))
        for r in rej.chain:
            lines += [f"- the Office Action acknowledges: {a.text}" for a in r.acknowledged]
        rat = (rej.rationale_for(e.root.claim, self.ancestors(e.root.claim)) if e is not None
               else rej.the_rationale)
        shown = (f"THE EXAMINER'S MAPPINGS ({_oa(rej.oa_page)}):\n" + ("\n".join(lines) or "(none recorded)")
                 + f"\nTHE EXAMINER'S REASON TO COMBINE ({_oa(rat.oa_page if rat else rej.oa_page)}): "
                 + f"{rat.text if rat else '(none recorded)'}"
                 + f"\nTHE ARGUMENT: {text}\nITS PREMISES:\n"
                 + "\n".join(f"- {f.text}" for f in arg.all_facts() if getattr(f, "text", "")))
        v, key = self._ask("combination", text, shown, (), f"{rej.id} {arg.scheme}")
        if v is not None and not v.ok:
            err("attacks-references-individually", f"the argument does not answer the combination as proposed: "
                                                   f"{v.reason}", "combination", [key])
        elif key:
            deps.append(key)

    def _mapping_lines(self, rej, e, cited: bool = False) -> list:
        """The examiner's mapping(s) of an element, as one labelled line each (input for narrow questions).

        ``cited``: also what the reference itself says at a cited figure (its description of the figure) and
        where it names a cited numeral, so a judge can tie a fact's numerals to a figure-only mapping
        (REAL 19082775: the examiner cited "Fig. 5" alone and the fact named surface 78)."""
        out = []
        for mp in rej.mappings_for(e):
            feats = "; ".join((f"{f.feature} ({f.where})" if f.where else f.feature) if f.feature else f.where
                              for f in mp.features) or mp.feature or "-"
            out.append(f"THE EXAMINER'S MAPPING ({_oa(mp.oa_page or rej.oa_page)}): {mp.reference.short}, {feats}"
                       + (" [the examiner concedes this reference lacks it]" if mp.acknowledged_missing else "")
                       + (f"; the examiner's words: {mp.examiner_words}" if mp.examiner_words else ""))
            if not cited:
                continue
            ref, seen = mp.reference, set()
            for f in mp.features:
                parts = list(ref.cited(f.where, limit=2)) if f.where and hasattr(ref, "cited") else []
                for k in (f.keys or []):
                    num = k.split()[-1] if k and not k.startswith("Fig") else ""
                    if num and hasattr(ref, "mentions"):
                        parts += ref.mentions(num, limit=1)
                for k, v in parts:
                    if k in seen or len(seen) >= 4:
                        continue
                    seen.add(k)
                    out.append(f"  [{ref.short}, {k}] {v[:600]}")
        return out

    @staticmethod
    def _other_texts(arg, fact) -> list:
        """The argument's premises other than ``fact`` (lane INFER: premises the author adds, an ExaminerSays above
        all, reach the figure question too)."""
        return [getattr(f, "text", "") or getattr(f, "conclusion", "") for f in arg.facts()
                if f is not fact and (getattr(f, "text", "") or getattr(f, "conclusion", ""))][:6]

    def _figure_facts(self, arg, ref=None) -> list:
        """Lane FRICTION2: the argument's own assertions about a figure (Depicts facts: a visual reading or a
        text-first figure fact), of ``ref`` if given. Only these make an argument depend on the figure: a figure
        judgment is asked, and an unread figure flagged, only for them."""
        return [f for f in self._direct(arg) if isinstance(f, Depicts) and (ref is None or f.ref is ref)]

    def _text_settles_figure(self, rej, e, mp, fact, keys) -> str:
        """Lane FRICTION2: does a text fact (a quotation of the reference) bear on the figure(s) the examiner cited,
        by code alone? Its verbatim quotation names a cited figure; or quotes a numeral the reference's own text ties
        to a cited figure (``Reference.figure(k)["numerals"]``); or a numeral the sheet inventory lists there (a
        lookup, counted in the FIGURES line; relevance, so no integrity cost). Returns why, or "" (then the text
        relevance judge decides; the figure itself is not read)."""
        from .load.figures import labels_in
        from .model import quoted_numerals
        if not isinstance(fact, Teaches) or not fact.cite.quote or fact.cite.status != "verified":
            return ""
        ref, quote = mp.reference, fact.cite.quote
        named = sorted(set(labels_in(quote)) & set(keys))
        if named:
            why = f"the quotation names {join_names(named)}"
        else:
            nums = quoted_numerals(quote)
            tied = [n for n in nums for k in keys
                    if any(str(x.get("numeral")) == str(n) for x in ((ref.figure(k) or {}).get("numerals") or []))]
            present = [n for n in nums if any(ref.presence(k, n) == "present" for k in keys)]
            if tied:
                why = (f"numeral(s) {', '.join(dict.fromkeys(tied))} quoted by the fact are tied by "
                       f"{ref.short}'s text to {', '.join(keys)}")
            elif present:
                rec = {"figures": f"{ref.short} {', '.join(keys)}", "sheets": [],
                       "question": f"whether the fact “{fact.text[:300]}” names a part drawn where the examiner pointed"}
                return self._inventory_pass(rej, e, rec, f"numeral(s) {', '.join(present)} quoted by the fact are "
                                                         f"listed in {', '.join(keys)} by both inventory reads").reason
            else:
                return ""
        self._fig_reads.setdefault((rej.id, e.id), []).append(
            {"figures": f"{ref.short} {', '.join(keys)}", "sheets": [], "ok": True, "value": "shown", "reason": why,
             "key": None, "lookup": True, "question": f"whether the fact “{fact.text[:300]}” bears on the figure"})
        return why

    def _not_read(self, rej, e, figs: str, how: str) -> None:
        line = f"{rej.id} {e.id} ({figs}): {how}"
        if line not in self._figure_not_read:
            self._figure_not_read.append(line)

    def _figure_only(self, rej, e) -> str:
        """The figure(s), when every place the examiner cited for this element is a drawing; else ""."""
        figs = []
        for mp in rej.mappings_for(e):
            keys = [k for f in mp.features for k in (f.keys or [])]
            if not keys or any(f.unresolved for f in mp.features) or not all(k.startswith("Fig. ") for k in keys):
                return ""
            figs += keys
        return join_names(dict.fromkeys(figs))

    def _figure_read(self, rej, e, mp, fact, keys, images, others=()):
        """Lane FIGURE / FIG2: is the part the fact names drawn where the examiner pointed for ``e``? Settled by code
        first: a text-first Depicts of a cited figure (presence looked up); a quotation that names the cited figure
        (exact); a numeral the fact quotes that the sheet inventory lists in a cited figure (a lookup, class
        sheet-inventory). Otherwise the figure judge is shown the upright sheets (a visual reading), told which quoted
        numerals neither read found (a part may be drawn unlabelled, so that is never a refusal by itself). Recorded per element, so the argument's own question is
        told what was found. Returns (verdict, key); key is None when code settled it."""
        from .load.figures import labels_in
        from .model import quoted_numerals
        ref = mp.reference
        figs = ", ".join(keys)
        rec = {"figures": f"{ref.short} {figs}", "sheets": [x[0] for x in images],
               "question": f"whether the fact “{fact.text[:300]}” names a part drawn where the examiner pointed"}
        if isinstance(fact, Depicts) and fact.text_first and fact.figure in keys and fact.status == "verified":
            why = (f"the text-first figure fact points to {fact.figure} numeral(s) {', '.join(fact.numerals)}, listed "
                   f"there by both inventory reads")
            return self._inventory_pass(rej, e, rec, why, count=False), None  # the fact's own lookup counts once
        quote = fact.cite.quote if isinstance(fact, Teaches) else (fact.quote.quote if isinstance(fact, Depicts)
                                                                    and fact.text_first else "")
        if quote and set(labels_in(quote)) & set(keys) and getattr(fact.cite, "status", "") == "verified":
            v = _judge.Verdict(True, f"the quotation names {join_names(sorted(set(labels_in(quote)) & set(keys)))}",
                               by="code: figure label in the quotation", value="shown")
            self._fig_reads.setdefault((rej.id, e.id), []).append(dict(rec, ok=True, value="shown", reason=v.reason,
                                                                       key=None, lookup=True))
            return v, None
        nums = list(fact.numerals) if isinstance(fact, Depicts) else quoted_numerals(quote or "")
        states = {}
        for n in nums:
            got = [ref.presence(k, n) for k in keys]
            states[n] = ("present" if "present" in got else "uncertain" if "uncertain" in got or None in got
                         else "absent")
        present = [n for n, st in states.items() if st == "present"]
        if present:
            why = (f"numeral(s) {', '.join(present)} quoted by the fact are listed in {figs} by both inventory reads")
            return self._inventory_pass(rej, e, rec, why), None
        # a numeral both reads miss is not printed there, but the part may still be drawn unlabelled (a side, a face):
        # never a code refusal; the figure judge is told and reads the sheets
        inv_note = ([f"SHEET INVENTORY (two reads): numeral(s) {', '.join(n for n, st in states.items() if st == 'absent')}"
                     f" are not printed in {ref.short} {figs}; a part may be drawn without its numeral"]
                    if any(st == "absent" for st in states.values()) else [])
        feats = "; ".join(f.feature for f in mp.features if f.feature) or mp.feature or "-"
        enums = list(dict.fromkeys(n for f in mp.features
                                   for n in re.findall(r"(?<![\w.])(\d{1,4}[a-z]?)(?![\w.]|\.\d)", f.feature or "")))
        tied = []
        for k in keys:
            ent = ref.figure(k) or {}
            if ent.get("numerals"):
                tied.append(f"THE TEXT TIES TO {k}: " + "; ".join(
                    f"{x['name']} {x['numeral']} ({x['where']})" for x in ent["numerals"][:20]))
        src = (f"[{fact.ref.short}, {fact.figure}]" if isinstance(fact, Depicts) else
               f"[{fact.ref.short}, {fact.cite.where}]")
        shown = NLJ.join([f"CLAIM LIMITATION (claim {e.claim}, element {e.label}): {e.text}"]
                         + self._mapping_lines(rej, e, cited=True) + self._neighbour_lines(rej, e) + tied + inv_note
                         + [f"THE FACT {src}: {fact.text}"]
                         + [f"ANOTHER PREMISE OF THE ARGUMENT: {t}" for t in others]
                         + ([f"THE PASSAGE IT CITES: {fact.cite.shown}"] if isinstance(fact, Teaches) and fact.cite.shown
                            else []))
        # lane INFER (drafter friction 1): the response DISPUTES the examiner's mapping, so the question is only
        # whether the fact is about the part drawn where the examiner pointed, never whether the examiner read it
        # rightly.
        statement = (f"{ref.short} {figs} draws the part THE FACT names, at the place the examiner relied on for this "
                     f"limitation" + (f" ({feats})" if feats != "-" else "") + ".")
        rubric = _judge.FIGURE_RUBRIC[:2] + (
            "The response disputes the examiner's mapping. Do not judge whether the examiner's mapping is right. Value "
            "\"shown\" if the part THE FACT names is drawn there, even if the figure draws it otherwise than the "
            "examiner says; \"not-shown\" only if THE FACT names a part the figure(s) do not draw at all; "
            "\"cannot-tell\" if the sheet(s) do not settle which part is drawn there.",
            "What THE FACT says about the part beyond that is checked against the text separately.") + (
            (f"The examiner's feature relies on numeral(s) {', '.join(enums)}.",) if enums else ())
        v, key = self._ask("figure", statement, shown, rubric, f"{rej.id} {e.id} {ref.short} {figs}", images=images)
        if v is not None:
            value = _judge.figure_value(v)
            self._fig_reads.setdefault((rej.id, e.id), []).append(
                dict(rec, statement=statement, ok=v.ok, value=value, reason=v.reason, key=key))
            self._visual_reading(key, f"{rej.id} {e.id} {ref.short} {figs}", statement, rej, v, images)
        return v, key

    def _inventory_pass(self, rej, e, rec, why, count=True):
        self._fig_reads.setdefault((rej.id, e.id), []).append(dict(rec, ok=True, value="shown", reason=why, key=None,
                                                                   lookup=True))
        if count:
            self._inventory_lookups.append((rej.id, f"{e.id} {rec['figures']}"))
        return _judge.Verdict(True, why, by="code: sheet inventory lookup", value="shown")

    def _antecedent_figures(self, rej, e, ref) -> list[tuple[str, str]]:
        """Lane FIG2 (PACK 8(b)): the figures the limitation's wording depends on: for "the X" / "the X Y" in ``e``,
        the element of the same claim (or a parent) reciting "a X" / "a X Y", and the figures the examiner mapped it
        to in ``ref``. Claim wording is a structured field, matched word by word. -> [(figure key, why)]."""
        from .load.figures import labels_in

        def toks(t):
            return [w.strip(".,;:()") for w in t.lower().split()]
        words = toks(e.text)
        phrases = set()
        for i, w in enumerate(words[:-1]):
            if w in ("the", "said"):
                if words[i + 1] not in self._NEIGH_STOP:
                    phrases.add((words[i + 1],))
                if i + 2 < len(words):
                    phrases.add((words[i + 1], words[i + 2]))
        out = []
        cands = [x for c in [e.root.claim] + list(self.ancestors(e.root.claim)) for x in self.elements(c)
                 if x.id != e.id and x.root.id != e.root.id]
        for x in cands:
            xt = toks(x.text)
            hit = next((p for p in sorted(phrases, key=len, reverse=True)
                        for i in range(len(xt) - len(p)) if xt[i] in ("a", "an") and tuple(xt[i + 1:i + 1 + len(p)]) == p),
                       None)
            if not hit:
                continue
            for mp in rej.mappings_for(x):
                if mp.reference is not ref:
                    continue
                ks = [k for f in mp.features for k in (f.keys or []) if k.startswith("Fig. ")]
                ks += [k for f in mp.features for k in labels_in(f.where or "")]
                for k in dict.fromkeys(ks):
                    out.append((k, f"the examiner's mapping of {x.id} (“{' '.join(hit)}”)"))
        return out

    @staticmethod
    def _capped_images(ref, keyed: list[tuple[str, str]], cap: int = 4):
        """Sheets for (figure key, why) in order, each figure whole or not at all, at most ``cap`` sheets."""
        out, seen = [], set()
        for k, why in keyed:
            imgs = ref.figure_images([k], {figure_key(k): why} if why else None)
            if not imgs:
                continue
            new = [x for x in imgs if x[2] not in seen]
            if len(out) + len(new) > cap:
                continue
            for x in new:
                seen.add(x[2])
                out.append(x)
        return tuple(out)

    def _figure_dispute(self, rej, e, mp, err, warn, deps):
        """Lane FIGURE / FIG2: a dispute of a mapping that cites a figure is put to the figure judge, shown the upright
        sheets of the figures cited for the element and of the figures its wording depends on (the examiner's
        mappings of its antecedents; at most 4 sheets), in the response's own terms: the figure does not show the
        limitation as the examiner mapped it. shown: clears the figure flag; not-shown: figure-shows-mapping, an
        error resting on kind `figure`; cannot-tell: figure-undetermined (not an integrity error, left out of the
        product); beyond-drawing: a warning."""
        if not getattr(_judge.config.judge, "sees_images", False):
            return
        from .load.figures import labels_in  # "Fig. 4A, 5-6" -> Fig. 4A, 5, 6 (resolve() leaves "5-6" unresolved)
        keys = list(dict.fromkeys([k for f in mp.features if f.kind == "figure" for k in (f.keys or [])
                                   if k.startswith("Fig. ")]
                                  + [k for f in mp.features if f.kind == "figure" for k in labels_in(f.where or "")]))
        own = mp.reference.figure_images(keys) if keys else None  # every cited figure shown, or none asked
        if not own:
            return
        ref, figs = mp.reference, ", ".join(keys)
        extra = [(k, w) for k, w in self._antecedent_figures(rej, e, ref) if k not in keys]
        imgs = self._capped_images(ref, [(k, f"cited for {e.id}") for k in keys] + extra)
        if len({x[2] for x in own}) > len(imgs) or not imgs:
            imgs = own  # the element's own figures always go in whole, even past the cap
        feats = "; ".join(f.feature for f in mp.features if f.feature) or mp.feature or "-"
        nums = list(dict.fromkeys(n for f in mp.features
                                  for n in re.findall(r"(?<![\w.])(\d{1,4}[a-z]?)(?![\w.]|\.\d)", f.feature or "")))
        tied = [f"THE TEXT TIES TO {k}: " + "; ".join(f"{x['name']} {x['numeral']} ({x['where']})"
                                                     for x in (ref.figure(k) or {}).get("numerals", [])[:20])
                for k in keys if (ref.figure(k) or {}).get("numerals")]
        statement = f"{ref.short} {figs} does not show “{e.text}” as the examiner mapped it ({feats})."
        shown = NLJ.join([f"CLAIM LIMITATION (claim {e.claim}, element {e.label}): {e.text}"]
                         + self._mapping_lines(rej, e, cited=True) + self._neighbour_lines(rej, e) + tied)
        rubric = _judge.FIGURE_RUBRIC + (
            "\"shown\" only if the figure, read as the examiner read it, visibly lacks what the limitation recites; "
            "\"not-shown\" if it shows it; \"cannot-tell\" if the sheet(s) do not settle it (for example, a direction "
            "or part the limitation depends on is not identified on them).",) + (
            (f"The examiner's feature relies on numeral(s) {', '.join(nums)}.",) if nums else ())
        v, key = self._ask("figure", statement, shown, rubric, f"{rej.id} {e.id} {ref.short} {figs} (dispute)",
                           images=imgs)
        if v is None:
            return
        value = _judge.figure_value(v)
        self._fig_reads.setdefault((rej.id, e.id), []).append(
            {"figures": f"{ref.short} {figs}", "sheets": [x[0] for x in imgs], "statement": statement,
             "question": f"whether {figs} lacks the limitation as the examiner mapped it", "dispute": True,
             "ok": v.ok, "value": value, "reason": v.reason, "key": key})
        self._visual_reading(key, f"{rej.id} {e.id} {ref.short} {figs} (dispute)", statement, rej, v, imgs)
        if value == "shown":
            deps.append(key)
        elif value == "cannot-tell":
            pass  # figure-undetermined, issued once per reading at the end of the check
        elif value == "beyond-drawing":
            warn("figure-beyond-drawing", f"{ref.short} {figs}: whether it shows “{e.text}” is beyond what a drawing "
                                          f"can show, the figure judge said: {v.reason}")
        else:
            err("figure-shows-mapping", f"the figure judgment did not find that {ref.short} {figs} lacks “{e.text}” "
                                        f"as the examiner mapped it (sheets shown: {'; '.join(x[0] for x in imgs)}): "
                                        f"{v.reason}", "figure", [key])

    # ---------------------------------------------------------------- lane FIG2: visual readings and the review notice
    def _confirms(self) -> dict:
        if not hasattr(self, "figure_confirmations"):
            self.figure_confirmations = {}
        return self.figure_confirmations

    def _visual_reading(self, key, label, statement, rej, v=None, images=None, value=None, reason=None):
        """Register a visual reading (a figure judgment): for the undetermined accounting and the review notice."""
        if not key:
            return
        if v is not None:
            value, reason = _judge.figure_value(v), v.reason
        if value is None:
            j = _judge.config.cache.get(key) or {}
            value = j.get("value") or ("shown" if j.get("ok") else "not-shown")
            reason = j.get("reason", "")
        reads = re.findall(r"\[([^\]]+)\] (shown|not-shown|cannot-tell|beyond-drawing):", reason or "")
        self._visual[key] = {"key": key, "label": label, "statement": statement,
                             "rejection": getattr(rej, "id", None), "value": value, "reason": reason or "",
                             "reads": [{"by": b, "answer": a} for b, a in reads] or [{"by": "judge", "answer": value}],
                             "sheets": [{"sheet": x[0], "file": x[1]} for x in (images or ())]}

    def figure_readings(self) -> list[dict]:
        """Lane FIG2: every visual reading of the last check: statement, sheets shown (files), the reads' answers,
        the panel's value, and a person's confirmation if one is recorded (``confirm_figure``)."""
        conf = self._confirms()
        return [dict(x, confirmed=conf.get(k)) for k, x in getattr(self, "_visual", {}).items()]

    def confirm_figure(self, item, *, by: str, answer: str) -> dict:
        """Lane FIG2: record a person's reading of a figure item (a key, or an entry of ``figure_readings``).
        ``answer``: "shown" or "not-shown" (of the item's statement). The item then counts as confirmed (exact),
        with the confirmer named; the check follows the person's answer."""
        key = item["key"] if isinstance(item, dict) else str(item)
        if answer not in ("shown", "not-shown"):
            raise ValueError('answer must be "shown" or "not-shown"')
        if not by or not str(by).strip():
            raise ValueError("by= names the person who looked at the sheets")
        import datetime as _dt
        rec = {"by": str(by), "answer": answer, "date": _dt.date.today().isoformat()}
        self._confirms()[key] = rec
        return rec

    def _figure_excluded(self) -> dict:
        conf = self._confirms()
        out = {k: "confirmed" for k in conf}
        for k, x in getattr(self, "_visual", {}).items():
            if k not in conf and x["value"] in _judge.FIGURE_VALUES_UNDETERMINED:
                out[k] = "undetermined"
        return out

    def _figure_summary(self) -> dict:
        rd = self.figure_readings()
        und = [x for x in rd if x["value"] in _judge.FIGURE_VALUES_UNDETERMINED and not x["confirmed"]]
        return {"visual_readings": len(rd), "shown": sum(1 for x in rd if x["value"] == "shown"),
                "not_shown": sum(1 for x in rd if x["value"] == "not-shown"),
                "undetermined": len(und), "beyond_drawing": sum(1 for x in rd if x["value"] == "beyond-drawing"),
                "confirmed": sum(1 for x in rd if x["confirmed"]),
                "undetermined_list": [{"label": x["label"], "statement": x["statement"]} for x in und],
                "inventory_lookups": len(dict.fromkeys(getattr(self, "_inventory_lookups", []))),
                "review_notice": bool(getattr(self, "_figure_review", False)),
                **({"for_human_review": rd} if getattr(self, "_figure_review", False) else {})}

    def _figure_issues(self, level: str) -> list[Issue]:
        out, conf, review = [], self._confirms(), getattr(self, "_figure_review", False)
        for k, x in getattr(self, "_visual", {}).items():
            if k in conf:
                continue
            if x["value"] in _judge.FIGURE_VALUES_UNDETERMINED:
                sev = "error" if (level == "file" and review) else "warning"
                out.append(Issue("figure-undetermined", sev,
                                 f"{x['label']}: the figure panel could not tell from the sheets whether "
                                 f"“{x['statement'][:200]}” ({'; '.join(r['by'] + ' ' + r['answer'] for r in x['reads'])}); "
                                 f"left out of the integrity figure"
                                 + ("; confirm_figure(...) records a person's reading" if review else ""),
                                 x["rejection"]))
            elif review and level == "file":
                out.append(Issue("figure-unconfirmed", "error",
                                 f"{x['label']}: a visual reading no person has confirmed (figure readings for human "
                                 f"review): “{x['statement'][:200]}”", x["rejection"], None, [k]))
        return out

    _NEIGH_STOP = frozenset("the said a an of to and or in on at by for with from which that is are be its each one "
                            "first second third portion part member side end surface".split())

    def _neighbour_lines(self, rej, e, limit: int = 8) -> list:
        """Lane INFER (drafter friction 3; juror: "the TEXT does not say which parts the examiner treats as the
        'connector'"): the examiner's mappings of the OTHER elements of the same claim (and its parents) that this
        element's wording refers back to ("the connector", "said body"), or of all of them when there are at most
        three. Claim wording is matched word by word against the other elements' words: claim text is a structured
        field, not open prose. Labelled as the examiner's; empty when nothing is mapped."""
        if rej is None or e is None:
            return []
        words = e.text.lower().replace(",", " ").replace(";", " ").split()
        refs = {words[i + 1].strip(".:") for i, w in enumerate(words[:-1]) if w in ("the", "said")}
        refs |= {words[i + 2].strip(".:") for i, w in enumerate(words[:-2]) if w in ("the", "said")}
        refs -= self._NEIGH_STOP
        others = [x for x in self.elements(e.claim) if x.id != e.id and x.root.id != e.root.id
                  and rej.mappings_for(x)]
        if len(others) > 3:
            others = [x for x in others if refs & set(x.text.lower().replace(",", " ").replace(";", " ").split())]
        out = []
        for x in others[:limit]:
            for line in self._mapping_lines(rej, x):
                out.append(f"THE EXAMINER'S MAPPING OF ANOTHER ELEMENT (claim {x.claim}, element {x.label}, "
                           f"“{x.text[:120]}”): " + line.split(": ", 1)[-1])
        return out

    def _inherited_lines(self, rej, e, limit: int = 40) -> list:
        """How the examiner mapped the limitations a dependent claim inherits (its antecedents are mapped in
        the parent claim; REAL 19082775 claim 2: "the connecting rail" was mapped under claim 1). Every inherited
        mapping is shown (pass 2: a cap of 8 cut claim 20's parent mappings of the rail); 40 is a guard only."""
        out = []
        for a in self.ancestors(e.root.claim):
            for x in self.elements(a):
                if x.claim != a:
                    continue
                for line in self._mapping_lines(rej, x):
                    out.append(f"INHERITED (claim {a}, “{x.text[:120]}”): " + line.split(": ", 1)[-1])
        return out[:limit]

    def _findings_for(self, rej, rat, deps: list | None = None):
        """The MPEP 2143 findings for the rationale the examiner's reason relies on: (letter and name, findings),
        or None. The rationale is told apart by the rationale-kind judge."""
        from .rules import RATIONALE_FINDINGS
        if not RATIONALE_FINDINGS:
            return None
        v, key = self._ask("rationale-kind", "", f"THE EXAMINER'S REASON ({_oa(rat.oa_page or rej.oa_page)}): "
                           f"{rat.text}\nTHE MPEP 2143 RATIONALES:\n"
                           + NLJ.join(f"{k}. {x['name']}" for k, x in RATIONALE_FINDINGS.items()), (),
                           f"{rej.id} rationale kind")
        if key and deps is not None:
            deps.append(key)
        if v is None or not v.ok or getattr(v, "value", "") not in RATIONALE_FINDINGS:
            return None
        x = RATIONALE_FINDINGS[v.value]
        return f"{v.value}. {x['name']}", x["findings"]

    def _relevance(self, rej, facts, target: str, err, deps):
        for f in facts:
            if not isinstance(f, (Teaches, Absent, Depicts)):
                continue
            src = (f"[{f.ref.short}, full text]" if isinstance(f, Absent) else
                   f"[{f.ref.short}, {f.figure}]" if isinstance(f, Depicts) else f"[{f.ref.short}, {f.cite.where}]")
            if rej.ground == "odp" and f.ref.citation and f.ref.citation != f.ref.short:
                src += f" ({f.ref.short} is {f.ref.citation})"  # which patent's claims (REAL, 18411942)
            v, key = self._ask("relevant", f.text, f"{target}\nTHE FACT IS FROM: {src}", (), f"{rej.id} relevance")
            if v is not None and not v.ok:
                err("irrelevant-fact", f"\"{f.text}\" does not bear on what it is used against: {v.reason}",
                    "relevant", [key])
            elif key:
                deps.append(key)

    def _cures(self, rej, about, change, err, deps, claim: int | None = None):
        whole = f"\nTHE CLAIM AS AMENDED (claim {claim}): {self.claim_text(claim)}" if claim is not None else ""
        v, key = self._ask("cures", change, f"{about}\nTHE CHANGE: {change}{whole}", (), f"{rej.id} cure")
        if v is not None and not v.ok:
            err("not-cured", f"the change does not answer the examiner's point: {v.reason}", "cures", [key])
        elif key:
            deps.append(key)

    def _prior_round(self, rej, arg, text, facts, level, deps) -> list[Issue]:
        """An argument the examiner already answered must engage that answer."""
        m = self.matter
        if arg.target not in ("element", "rationale") or not m.prior_rounds:
            return []
        el = normalize(arg.element.text) if arg.target == "element" else ""
        same = [p for _, p in m.prior_arguments() if p.scheme == arg.scheme
                and (not p.rejection_ground or p.rejection_ground == rej.ground)
                and normalize(p.element_text) == el]
        replies = [(p, x) for p in same for x in m.replies(p.id)]
        if not replies:
            return []
        sev = "error" if level == "file" else "warning"
        reb = arg.rebuttal()
        earlier = "; ".join(f"round {x.round}: {x.text}" for _, x in replies)
        if reb is None:
            return [Issue("already-answered", sev, f"the examiner already answered this argument ({earlier}); "
                                                   f"engage the reply with Rebuts(reply, facts...)", rej.id)]
        if not any(reb.reply is x for _, x in replies):
            return [Issue("rebuttal-off-target", "error", "the reply rebutted is not the examiner's answer to this "
                                                          "argument", rej.id)]
        if not any(isinstance(f, (Teaches, Absent, Depicts)) for f in flat_rebuttal(reb)):
            return [Issue("already-answered", sev, "the rebuttal adds no fact from the record, so the argument "
                                                   "repeats what the examiner answered", rej.id)]
        p = next(p for p, x in replies if x is reb.reply)
        shown = (f"EARLIER ARGUMENT (round {reb.reply.round}, {p.id}): {p.summary}\nTHE EXAMINER'S REPLY "
                 f"({_oa(reb.reply.oa_page)}, round {reb.reply.round}): {reb.reply.text}\nNEW ARGUMENT: {text}\n"
                 f"NEW PREMISES:\n" + "\n".join(f"- {f.text}" for f in facts if getattr(f, "text", "")))
        v, key = self._ask("engages", text, shown, (), f"{rej.id} {p.id}")
        if v is not None and not v.ok:
            return [Issue("already-answered", sev, f"the argument repeats what the examiner answered: {v.reason}",
                          rej.id, "engages", [key])]
        if key:
            deps.append(key)
        return []

    def _statement(self, rej: Rejection | None, arg: Argument, holder: str | None = None) -> str:
        """What the sufficient judge tests: the author's own sentence, else the conclusion the pack scheme
        draws (its description), labelled with what it answers. A template such as "Applicant traverses the
        §101 issue 101-1" gives no conclusion to test (REAL 19658292). There is no author sentence here (lane
        INFER): the author's own reasoning is an Inference premise, shown among the premises."""
        desc = SCHEMES.get(arg.scheme, {}).get("description", "").rstrip(".")
        if not desc:
            return self.argument_text(rej, arg, holder)
        if arg.target == "element" and arg.element is not None:
            tgt = f"claim {arg.element.claim}, “{arg.element.text}”"
        elif arg.target == "item" and rej is not None:
            item = self._item(rej, arg)
            tgt = f"the Office Action's {ground_phrase(rej)} " + (f"item {item.id}" if item else (
                "objection" if rej.ground == "objection" else "rejection"))
        elif arg.target == "rationale":
            tgt = "the examiner's stated reason to combine"
        elif arg.target == "amendment" and arg.amendment is not None:
            tgt = f"claim {arg.amendment.claim} as amended"
        elif holder == "final" or arg.target == "status":
            tgt = "the finality of the Office Action"
        else:
            tgt = f"the Office Action's finding {holder or getattr(arg.on, 'id', arg.on)}"
        return f"{desc} (as to {tgt})"

    def _rubric(self, scheme: str) -> tuple:
        """The pack's critical questions tagged "test", each with the answer that defeats the argument. The
        "advice" questions go back to the author as notes; "other-kind" ones are judged elsewhere; "structural"
        ones are checked by code (lane RULES D.5; the tag file in lexpile/patentprosecution/officeaction/data)."""
        out = []
        for q in SCHEMES.get(scheme, {}).get("cq", ()):
            if q["tag"] == "test":
                out.append(q["question"] + (f" (The argument fails if the answer is: {q['fails_if']}.)"
                                            if q["fails_if"] else " (This weighs; it does not by itself decide.)"))
            elif q["tag"] == "advice":
                self._notes.setdefault(scheme, [])
                if q["question"] not in self._notes[scheme]:
                    self._notes[scheme].append(q["question"])
        return tuple(out)

    def _premise_lines(self, rej: Rejection | None, arg: Argument) -> list[str]:
        premises: list[str] = []
        if rej is not None and arg.target == "rationale" and self.target_rationale(rej, arg):
            premises.append(f"The Office Action asserts that {self.target_rationale(rej, arg).text}")
            primary = rej.all_references[0] if rej.all_references else None
            for r in rej.chain:
                for mp in r.mappings:
                    if mp.reference is not primary or mp.acknowledged_missing:
                        premises.append(f"The Office Action maps “{mp.element.text}” to {mp.reference.short} "
                                        + ", ".join(f.feature or f.where for f in mp.features)
                                        + (" and concedes it is missing" if mp.acknowledged_missing else ""))
        if rej is not None and arg.target == "element":
            premises.append(f"Claim {arg.element.claim} recites “{arg.element.text}”")
            premises += self._mapping_lines(rej, arg.element, cited=True)  # with the text of what was cited
        if rej is not None and arg.target == "item":
            item = self._item(rej, arg)
            if item is not None:
                premises.append(f"The Office Action states: {item.text}")
            else:  # the whole ground: what the examiner says (REAL, 18411942: "nonstatutory" was not shown)
                premises += [f"The Office Action states: {x}" for x in dict.fromkeys(
                    [getattr(rej, "statement", "") or "", rej.rationale.text if rej.rationale else ""]) if x]
        if isinstance(arg, TerminalDisclaimer):
            premises.append("(the applicant's own paper, taken as given) A terminal disclaimer"
                            + (f" over {arg.over}" if arg.over else "") + " is filed with this reply")
        purpose = self.purpose_fact(rej, arg) if isinstance(arg, DefeatsReference) and rej is not None else None
        for f in arg.all_facts():
            if isinstance(f, Inference):  # lane INFER: the author's own sentence, labelled as such
                premises.append(f"(the applicant's own inference, attorney argument"
                                + (", backed by the premise after its own" if f.backed else ", unbacked")
                                + f"; it rests on the {len(f.premises)} line(s) that follow) {f.conclusion}")
            elif isinstance(f, Filed):
                premises.append(f"(the applicant's own paper, taken as given) {f.text}")
            elif isinstance(f, Authority):
                premises.append(f"(authority) {f.cite}" + (f": “{f.quote}”" if f.quote else "")
                                + f"; cited for: {f.proposition}")
            elif getattr(f, "text", ""):
                premises.append((f"(the intended purpose of {f.ref.short}) " if f is purpose else "") + f.text)
                if isinstance(f, Teaches) and (f.cite.shown or f.cite.quote):
                    # the passage the premise rests on, labelled, not only our statement of it (lane APPLY, pass 2)
                    premises.append("  PASSAGE " + _passage_window(f))
        for a in list(getattr(arg, "premises", None) or []) + [getattr(arg, "on", None)]:
            if isinstance(a, Amendment):  # the amendment the argument rests on is shown (REAL: it was not)
                premises.append(" ".join(x for x in (
                    f"Claim {a.claim} is amended:",
                    f"the words “{a.delete}” are deleted" if a.delete else "",
                    f"the words “{a.add}” are added" if a.add else "",
                    f"“{a.replace[0]}” is replaced with “{a.replace[1]}”" if a.replace else "",
                    f"“{a.insert[0]}” is inserted after “{a.insert[1]}”" if a.insert else "",
                    f"claim {a.incorporate} is incorporated" if a.incorporate is not None else "",
                    f"so that it reads “{self.claim_text(a.claim)}”" if a.claim in self.all_claims else "",
                    f"(support: {a.support.text if hasattr(a.support, 'text') else a.support})" if a.support else "")
                    if x))
        return premises

    def _sufficient(self, rej: Rejection | None, arg: Argument, label: str, extra: list[str] = (),
                    holder: str | None = None, more_rubric: tuple = ()):
        rules = [f"{RULES[k].text} ({RULES[k].authority})" for k in self.rule_keys(rej, arg)]
        premises = list(extra) + self._premise_lines(rej, arg)
        fig = self._figure_target(rej, arg)
        if fig:
            premises.append(f"FIGURE NOT SHOWN: the examiner relied on {fig} alone for this limitation, and no image "
                            f"can be shown here; judge the argument on the text above, and say so if it turns on "
                            f"the figure")
        e = getattr(arg, "element", None)
        if rej is not None and e is not None and getattr(arg, "target", "") == "element":
            premises += self._neighbour_lines(rej, e)
        for x in (getattr(self, "_fig_reads", {}).get((rej.id, e.id), []) if rej is not None and e is not None
                  else []):
            # lane FIGURE: what a figure judgment (shown the sheets) found, as a premise of the argument's question
            if x.get("lookup"):  # lane FIG2: a lookup in the sheet inventory, not a judgment
                premises.append(f"SHEET INVENTORY ({x['figures']}): {x['question']}: yes ({x['reason'][:300]})")
                continue
            ans = {"shown": "yes", "cannot-tell": "cannot tell from the sheets"}.get(x.get("value"), "no")
            premises.append(f"FIGURE JUDGMENT ({x['figures']}, sheets shown: {'; '.join(x['sheets'])}): "
                            f"{x['question']}: {ans} ({x['reason'][:400]})")
        if rules:
            head = "RULE:\n" + NLJ.join(f"- {r}" for r in rules) + NLJ
        elif arg.scheme in RULE_FREE or SCHEME_RULE.get(arg.scheme) == ():
            # ruling 4: the pack scheme has no rule slot, so no rule is shown, and the judge is told why
            head = "RULE: none is shown, because the pack's scheme for this answer has no rule slot\n"
        else:
            head = ""
        shown = head + "PREMISES:\n" + (NLJ.join(f"- {p}" for p in premises) or "- (none)")
        return self._ask("sufficient", self._statement(rej, arg, holder), shown,
                         self._rubric(arg.scheme) + tuple(more_rubric), label)

    def _judge_attack(self, rej: Rejection, arg: Argument) -> tuple[Issue | None, str | None]:
        if arg.scheme in STRUCTURAL_ANSWERS:
            return None, None
        more = ("Does a premise state the intended purpose of the reference being modified? (The argument fails "
                "if the answer is: no.)",) if isinstance(arg, DefeatsReference) else ()
        v, key = self._sufficient(rej, arg, f"{rej.id} {arg.scheme}", more_rubric=more)
        if v is None:
            return None, None
        if not v.ok:
            # lane FRICTION2: softened to the figure warning only when the argument asserts something about the figure
            fig = self._figure_target(rej, arg) if self._figure_facts(arg) else ""
            if fig:
                # the same as `relevant` on a figure-only mapping: a person must look; error at file (figure-unchecked)
                self._figure_flags.append(f"{rej.id}: {type(arg).__name__} on “{arg.element.text}” rests on {fig}, "
                                          f"which no one has read; the judge could not decide it without the figure")
                return Issue("figure-only-mapping", "warning",
                             f"{type(arg).__name__} on “{arg.element.text}” (claim {arg.element.claim}): the examiner "
                             f"relied on {fig} alone and the judge could not see it; look at {fig}. The judge said: "
                             f"{v.reason}", rej.id, "sufficient", [key]), key
            return Issue("insufficient-argument", "error", f"{type(arg).__name__}: {v.reason}", rej.id,
                         "sufficient", [key]), key
        return None, key

    def _figure_target(self, rej, arg) -> str:
        """The figure(s), when the argument targets an element the examiner mapped to drawings alone and no figure
        judgment (shown the sheets) was made for it; else "" (lane FIGURE: a judge that sees images and a record
        that holds no sheet still leaves the figure unread)."""
        e = getattr(arg, "element", None)
        if rej is None or e is None or getattr(self, "_fig_reads", {}).get((rej.id, e.id)):
            return ""
        return self._figure_only(rej, e)

    def _legality(self) -> list[Issue]:
        """Amendment legality: dependency order, multiple dependency, pull-ups, gaps."""
        out: list[Issue] = []
        m = self.matter
        claims = self.all_claims
        live = [c for c in claims if c not in self.cancelled and m.claims.get(c, None) is None
                or (c in m.claims and c not in self.cancelled and m.claim_status(c) != "cancelled")]
        changed = set(self.redepend) | set(self.new_claims)
        for c in sorted(set(live)):
            p = self.parent(c)
            if p is None:
                continue
            if p == c:
                out.append(Issue("bad-dependency-order", "error", f"claim {c} depends from itself"))
            elif p > c and c in changed:
                out.append(Issue("bad-dependency-order", "error",
                                 f"claim {c} depends from a later claim ({p}); a dependent claim must refer to a "
                                 f"claim before it"))
            if p not in claims:
                out.append(Issue("depends-on-missing", "error", f"claim {c} depends from claim {p}, which does not exist"))
        for c, ons in self.multi.items():
            out.append(Issue("multiple-dependency", "error",
                             f"claim {c} would depend from {claims_phrase(ons)}; no multiple dependency is introduced"))
        for a in self.amendments:
            words = a.words or ""
            if words and _MULTI_DEP.search(words):
                out.append(Issue("multiple-dependency", "error",
                                 f"the words added to claim {a.claim} refer to more than one claim: “{words[:80]}”"))
        for a in self.amendments:
            if a.incorporate is None or a.incorporate not in m.claims or a.claim not in m.ancestors(a.incorporate):
                continue
            chain = m.ancestors(a.incorporate)
            between = chain[:chain.index(a.claim)]
            missing = [x for x in between if not any(b.claim == a.claim and b.incorporate == x for b in self.amendments)]
            if missing:
                out.append(Issue("intervening-limitations-missing", "error",
                                 f"claim {a.incorporate} depends from claim {a.claim} through "
                                 f"{claims_phrase(missing)}; pulling it up must carry those claims' limitations too"))
        top = max(m.claims) if m.claims else 0
        expect = top + 1  # lane FIG2 (37 CFR 1.126): new claims take the next numbers in line, none skipped
        for n in sorted(self.new_claims):
            if n in m.claims:
                out.append(Issue("new-claim-number", "error", f"new claim {n} reuses the number of an existing claim"))
            elif n < top:
                out.append(Issue("new-claim-number", "error",
                                 f"new claim {n} is numbered below claim {top}, the highest claim loaded; new claims "
                                 f"are numbered after the highest numbered claim previously presented (37 CFR 1.126)"))
            elif n != expect:
                out.append(Issue("new-claim-number", "error",
                                 f"new claim {n} skips claim number(s) {expect}"
                                 f"{'-' + str(n - 1) if n - 1 > expect else ''}; new claims are numbered "
                                 f"consecutively after the highest numbered claim previously presented (37 CFR 1.126)"))
                expect = n + 1
            else:
                expect = n + 1
            if _MULTI_DEP.search(self.new_claims[n].text):
                out.append(Issue("multiple-dependency", "error", f"new claim {n} refers to more than one claim"))
        rec = m.record
        if self.new_claims and not rec.list("claims_version"):
            out.append(Issue("confirm-highest-claim", "info",
                             f"new claim(s) {claims_phrase(sorted(self.new_claims))} follow claim {top}, the highest "
                             f"claim loaded; the record holds no earlier claims version, so confirm that no higher "
                             f"number was ever presented (37 CFR 1.126: numbering continues from the highest claim "
                             f"previously presented, cancelled claims included)"))
        if rec.list("interview_summary"):
            from .rules import pinned
            pin = pinned("interview-statement")
            said = (f" The rule, quoted from {pin['source']}: “{pin['text'].split(chr(10), 1)[-1].strip()}”"
                    if pin and pin.get("sha256") == pin.get("body_sha256") else "")
            out.append(Issue("interview-substance-needed", "info",
                             "the record holds an interview summary: a reply needs the applicant's statement of the "
                             "substance of that interview, which this library does not write; add it by hand."
                             + said))
        return out

    def check(self, level: str = "draft", *, integrity_threshold: float | None | str = "default",
              persuasion: str | None = None, require_measured: bool | None = None,
              figure_review: bool = False, lookup_bound: int | None = None,
              enforce_estimate: bool | None = None) -> Report:
        """Check the response.

        ``draft``  structure and whatever facts could be checked.
        ``file``   also refuses anything that was not checked at all: a quotation
                   with no text loaded or no passage at its pinpoint, a question
                   no judge answered, a rule whose wording nobody verified, an
                   office action nobody confirmed was read correctly, an
                   assertion with no source.

        What blocks compiling (operator rulings of 8 and 9 Dec 2026): a structural error, a code-check failure, an
        integrity judgment the judge refused (and, at file level, a question left unjudged). The integrity estimate
        is figured per rejection, for what no rejection holds ("other") and for the whole paper; a figure under
        ``integrity_threshold`` (default ``INTEGRITY_THRESHOLD`` = 0.99; None: no threshold, no advisory) is the
        advisory ``integrity-estimate-low``, not an error. ``enforce_estimate=True`` (default ``ENFORCE_ESTIMATE`` =
        False) restores the 8 Dec gate: the whole-paper figure under the threshold is ``integrity-below-threshold``,
        an error. ``persuasion="advice"`` (default) makes a persuasion refusal scored advice; ``"gate"`` makes it an
        error, as before the 8 Dec ruling.

        ``figure_review=True`` (lane FIG2, operator 8 Dec 2026: "It should be possible to add a human review notice"):
        every visual reading of a figure is listed under "figure readings for human review" in the report and the
        certificate, with its statement, sheet file(s) and the two reads' answers; at file level an unconfirmed one is
        ``figure-unconfirmed`` and an undetermined one ``figure-undetermined``, both errors. ``confirm_figure``
        records a person's reading.

        ``lookup_bound`` (lane FRICTION2): the record look-ups a judge may make per question during this check (as
        ``use_record(bound=)``; 0 turns them off, so each question is one call with no look-up index). None keeps the
        installed bound. Facts are judged when they are built, under the bound installed then. The report header
        shows the bound and the look-ups used.
        """
        self._figure_review = bool(figure_review)
        if level not in ("draft", "file"):
            raise ValueError("level must be 'draft' or 'file'")
        if lookup_bound is not None and (not isinstance(lookup_bound, int) or lookup_bound < 0):
            raise ValueError("lookup_bound is a whole number of look-ups per question (0 turns look-ups off)")
        threshold = INTEGRITY_THRESHOLD if integrity_threshold == "default" else integrity_threshold
        mode = persuasion or PERSUASION_MODE
        if mode not in ("advice", "gate"):
            raise ValueError("persuasion must be 'advice' or 'gate'")
        old, _MODE["persuasion"] = _MODE["persuasion"], mode
        old_bound = _judge.config.bound
        if lookup_bound is not None:
            _judge.config.bound = lookup_bound
        try:
            report = self._check(level)
            report.confidence["lookups"] = _judge.lookup_summary(self.judgment_keys())
            self._answer_issues(report)  # lane OUTPUT: bare-traversal; answers with substance / left / derivative
            if OUTPUT_PASS:
                report.issues += self._output_issues(report)  # lane OUTPUT: the printed text, by code
        finally:
            _MODE["persuasion"] = old
            _judge.config.bound = old_bound
        report.persuasion_mode, report.integrity_threshold = mode, threshold
        report.enforce_estimate = bool(ENFORCE_ESTIMATE if enforce_estimate is None else enforce_estimate)
        report.read_from_prose = self.source == "exegized attorney draft"
        for key, label, n in self._reworded:
            report.issues.append(Issue("reworded-after-refusal", "info",
                                       f"{label}: passed after {n} earlier refusal(s) of a differently worded statement "
                                       f"on the same passage; the sound fix is a new pinpoint or quotation, not new "
                                       f"wording (a counted as 1-(1-a)^k)", kind=None, rests_on=[key]))
        self._gate(report, threshold, REQUIRE_MEASURED if require_measured is None else require_measured,
                   report.enforce_estimate)
        report.scores = self._scores(report)
        # lane COST: amendment cost and allowable claims taken in full, computed by code; reported only (no issue,
        # no judge question, not a persuasion score)
        try:
            report.confidence["amendment"] = self.amendment_cost()
        except Exception as e:  # reported, never silent: the report line says it was not computed and why
            report.confidence["amendment"] = {"error": f"{type(e).__name__}: {e}"}
        return report

    def amendment_cost(self) -> dict:
        """Lane COST: what the amendment costs and whether an allowable claim was taken in full, by code from this
        response and the record (``cost.amendment_cost``). Per independent claim amended or added: words as examined
        and as amended, words added and deleted, elements added/changed/removed, and where the added text came from
        (none; formal only; a dependent claim in full or in part, with what the action said about it; the
        description; or undetermined, with the reason). Per rejection and whole response: totals, claims cancelled,
        added and re-pointed. ``["allowable"]``: per rejected independent claim, taken in full / in part (missing
        ...) / not taken / no allowable claim indicated. Reported only: it gates nothing and is not a forecast."""
        from .cost import amendment_cost

        return amendment_cost(self)

    def _answer_issues(self, report: Report) -> None:
        """Lane OUTPUT: what counts as an answer. Every answer to an item, a finding or a whole non-art ground is
        sorted by code: substance (it rests on something beyond the examiner's position: ``substance``), derivative
        (FallsWith), request (acknowledgment, abeyance) or bare. A bare one is not an answer: ``bare-traversal``
        (error), citing 37 CFR 1.111(b) (the pinned sentence ``complete-reply``). Items and findings left with
        ``leave`` are counted as left."""
        counts = {"substance": 0, "derivative": 0, "request": 0, "bare": 0, "left": 0}
        bare = []
        for rej, arg in list(self.attacks) + [(None, a) for _, a in self.others]:
            k = self.answer_kind(rej, arg)
            if k is None:
                continue
            counts[k] += 1
            if k == "bare":
                item = self._item(rej, arg) if rej is not None and arg.target == "item" else None
                what = (f"item {item.id}" if item is not None else
                        f"the {ground_phrase(rej)} ground" if rej is not None else
                        f"finding {getattr(getattr(arg, 'on', None), 'id', getattr(arg, 'on', ''))}")
                bare.append(what)
                report.issues.append(Issue(
                    "bare-traversal", "error",
                    f"{what}: the answer ({arg.scheme or type(arg).__name__}) rests on nothing beyond the examiner's "
                    f"position (no fact, no rule named, no amendment, no filed paper, no inference), so it is not an "
                    f"answer. 37 CFR 1.111(b): “{RULES['complete-reply'].text}” (pinned, complete-reply). Give it a premise, or leave it with "
                    f"r.leave(id, reason)", rej.id if rej is not None else None))
        counts["left"] = sum(1 for how, _ in self.addressed.values() if how == "leave")
        report.confidence["answers"] = dict(counts, bare_items=bare)

    def _output_issues(self, report: Report) -> list:
        """Lane OUTPUT: render the template prose from the compiled document (code only, no writer) and check the
        PRINTED text: printed-quotation-altered, empty-slot, internal-label, bad-page-range (prose.output_issues)."""
        from .compile import compile_response
        from .prose import output_issues, render_doc
        try:
            doc = compile_response(self, report)
            out = render_doc(self, doc, None)
        except Exception as e:  # the output pass never hides a crash: it is reported, as a warning
            return [Issue("output-pass-failed", "warning", f"{type(e).__name__}: {e}")]
        self.last_output = out
        found = output_issues(self, doc, out)
        report.confidence["output"] = {"checked": True, "errors": len(found),
                                       "codes": sorted({i.code for i in found})}
        return found

    def _gate(self, report: Report, threshold: float | None, require_measured: bool = False,
              enforce: bool = False) -> None:
        """Lane GATE (operator ruling, 9 Dec 2026): the integrity estimate per rejection, for other matters and for
        the whole paper is recorded under ``confidence["gate"]["estimate"]``; each figure under the threshold is the
        advisory integrity-estimate-low (severity advice; it does not stop compiling). With ``enforce`` (the 8 Dec
        rule) integrity-below-threshold: no integrity refusal, yet the whole-paper P(no bad item | all accepted) is
        under the threshold, an error whose message names the kinds whose residual q costs the most.
        integrity-not-measured: the operator's switch that refuses a figure computed from assumed rates."""
        conf = report.confidence
        integ = (conf.get("response") or {}).get(_judge.INTEGRITY) or {}
        status = integ.get("measured_status", NOT_MEASURED)
        report.measured = status == "measured"

        def row(i):
            return {"all_correct": i.get("all_correct"), "floor": i.get("floor"),
                    "expected_undetected_defects": i.get("expected_undetected_defects"),
                    "measured_status": i.get("measured_status"), **bucket_counts(i)}
        buckets = {rid: row(x.get(_judge.INTEGRITY) or {}) for rid, x in (conf.get("rejections") or {}).items()}
        other = row((conf.get(OTHER_BUCKET) or {}).get(_judge.INTEGRITY) or {})
        whole = row(integ) if integ else {}
        advisories = []
        if threshold is not None and not enforce:
            named = [(rid, f"rejection {rid}", rid, x) for rid, x in buckets.items()]
            named += [(OTHER_BUCKET, "other matters (tied to no rejection)", None, other),
                      ("whole", "the whole paper", None, whole)]
            for bucket, label, rid, x in named:
                if x.get("all_correct") is None or not (x.get("judgments") or x.get("allowance_classes")):
                    continue
                if x["all_correct"] >= threshold:
                    continue
                advisories.append({"code": ESTIMATE_LOW, "bucket": bucket, "all_correct": x["all_correct"],
                                   "floor": x["floor"], "threshold": threshold, "counts": {
                                       k: x[k] for k in ("judgments", "measured", "assumed", "refused", "by_kind",
                                                         "allowance_classes")},
                                   "measured_status": x.get("measured_status")})
                report.issues.append(Issue(
                    ESTIMATE_LOW, "advice",
                    f"integrity estimate for {label} {x['all_correct']:.4f} (floor {x['floor']:.4f}) is under "
                    f"{threshold:g}; advisory, not a compile condition (ruling 2026-12-09): "
                    f"{counts_phrase(x)}; {x.get('measured_status') or NOT_MEASURED}", rid))
        conf["gate"] = {"compared": "integrity P(no bad item | all accepted)", "threshold": threshold,
                        "all_correct": integ.get("all_correct"), "floor": integ.get("floor"),
                        "expected_undetected_defects": integ.get("expected_undetected_defects"),
                        "status": status, "require_measured": require_measured,
                        # lane GATE: what the threshold is for, so a reader cannot take the estimate for a gate
                        "enforced": bool(enforce), "estimate_role": "gate" if enforce else "advisory",
                        "ruling": ESTIMATE_ENFORCED if enforce else ESTIMATE_RULING,
                        "estimate": {"rejections": buckets, OTHER_BUCKET: other, "whole": whole,
                                     "threshold_for": ("compile gate (whole paper)" if enforce
                                                       else "advisory only") if threshold is not None else None},
                        "advisories": advisories}
        if require_measured and integ.get("judgments", 0) and status != "measured":
            report.issues.append(Issue("integrity-not-measured", "error",
                                       f"{status}; this check requires measured rates (require_measured=True)"))
        if enforce and threshold is not None and integ and integ["all_correct"] < threshold and not any(
                i.figure == _judge.INTEGRITY and i.kind for i in report.errors):
            qk = integ.get("q_by_kind") or {}
            cost = sorted(((d["n"] * d["q"], k, d) for k, d in qk.items()), reverse=True)
            worst = ", ".join(f"{k} {d['n']} x q {d['q']:.5f} (a {d['a']:g}, b {d['b']:g}"
                              + (f", panel of {d['panel']}" if d.get("panel") else "") + ")" for _, k, d in cost[:4])
            cls = integ.get("allowance_classes") or {}
            report.issues.append(Issue(
                "integrity-below-threshold", "error",
                f"integrity {integ['all_correct']:.4f} (floor {integ['floor']:.4f}; {status}) is below {threshold:g}: "
                f"expected undetected defects {integ['expected_undetected_defects']:.4f} over {integ['judgments']} "
                f"judgments at pi {integ['prior_bad']} ({integ['prior_bad_status']}); costliest: {worst or 'none'}"
                + (f"; allowance classes: {json_compact(cls)}" if cls else "")))
        report.confidence["errors"] = report.errors_by_figure()

    def judgment_keys(self) -> set:
        """Lane REVIEW: the keys of the judgments THIS response rests on or asked (its facts' own judgments, what its
        last check asked, what an exegesis asked while reading it). The certificate lists only these: the judge's log
        is global and holds every other response's judgments of the same run."""
        keys = set(getattr(self, "_used", None) or ())
        for d in ("_attack_keys", "_other_keys", "_amend_keys", "_fact_keys"):
            for v in (getattr(self, d, None) or {}).values():
                keys.update(v)
        for _, a in list(self.attacks) + list(self.others):
            for f in a.all_facts():
                if getattr(f, "judgment", None):
                    keys.add(f.judgment)
        for i in list(getattr(self, "extra_issues", None) or ()):
            keys.update(i.rests_on or ())
        keys.update(getattr(self, "extra_keys", None) or ())
        keys.discard(None)
        return keys

    def _check(self, level: str) -> Report:
        self._unjudged: list[tuple[str, str]] = list(getattr(self, "extra_unjudged", None) or ())
        self._used: list[str] = []
        self._figure_flags: list[str] = []
        self._fig_reads: dict[tuple, list[dict]] = {}  # (rejection id, element id) -> figure judgments (FIGURE)
        self._visual: dict[str, dict] = {}  # lane FIG2: judgment key -> visual reading (review notice, undetermined)
        self._inventory_lookups: list[tuple] = []  # lane FIG2: (rejection id, what) settled by the sheet inventory
        self._coverage_log: list[dict] = []  # lane FRICTION2: concessions that cover a reference in a 103 combination
        self._figure_not_read: list[str] = []  # lane FRICTION2: figure-cited mappings answered without reading them
        # judgment keys by what they judged, for the compiled judgment log
        self._attack_keys: dict[int, list[str]] = {}
        self._other_keys: dict[int, list[str]] = {}
        self._amend_keys: dict[int, list[str]] = {}
        self._fact_keys: dict[int, list[str]] = {}
        self._passage_ok: set[int] = set()
        self._notes: dict[str, list[str]] = {}  # scheme -> advice questions returned to the author
        self._inference_log = []  # lane INFER: each inference, its premises and its verdicts
        m = self.matter
        issues: list[Issue] = []
        issues += self.extra_issues
        if self.compile_error is not None:
            issues.append(Issue("does-not-compile", "error",
                                f"{type(self.compile_error).__name__}: {self.compile_error}"))
        # lane LOADFIX item 3: an art rejection loaded with no reference would print "unpatentable over ." (a record
        # fault: the reading lost the references; the heading of the action names them)
        for rej in m.rejections:
            if rej.art and not rej.all_references:
                issues.append(Issue("art-rejection-no-references", "error",
                                    f"the §{rej.statute} rejection of {claims_phrase(rej.claims)} has no reference in "
                                    f"the matter, so its heading would print with none; correct the record (the "
                                    f"action's statement of rejection names them)", rej.id))

        # amendments
        base_deps: list[str] = []
        for a in self.amendments:
            if a.incorporate is not None:
                if a.incorporate not in m.claims or a.claim not in m.ancestors(a.incorporate):
                    issues.append(Issue("bad-incorporation", "error",
                                        f"claim {a.incorporate} does not depend from claim {a.claim}"))
            if a.delete and a.claim in self.all_claims and normalize(a.delete) not in normalize(self.all_claims[a.claim].text):
                issues.append(Issue("delete-not-in-claim", "error",
                                    f"“{a.delete}” is not in the wording of claim {a.claim}"))
            # new words need support, unless they are already in the claim (a replace that only moves words)
            have = {w for n in [a.claim] + self.ancestors(a.claim) if n in self.all_claims  # its words and its antecedents
                    for w in normalize(self.all_claims[n].text).split()}
            fresh = [w for w in normalize(a.words).split() if w not in have and w not in ("a", "an", "the", "said")]
            new_words = a.words if not (a.replace or a.insert) or fresh else ""
            needs_support = bool(new_words) and a.claim not in self.new_claims or (a.claim in self.new_claims)
            if a.support is None:
                if needs_support:
                    issues.append(Issue("amendment-unsupported", "error",
                                        f"the amendment to claim {a.claim} cites no support in the application as filed"))
            elif a.support.status == "failed":
                issues.append(Issue(a.support.code or "quote-not-found", "error", f"amendment support: {a.support.note}"))
            elif a.support.ref is not m.spec:
                issues.append(Issue("amendment-unsupported", "error",
                                    "amendment support must come from the application as filed"))
            else:
                if a.support.code == "pinpoint-form-unresolvable":  # lane OUTPUT: draft and file
                    issues.append(Issue("pinpoint-form-unresolvable", "error", f"amendment support: {a.support.note}"))
                elif a.support.status == "found" and level == "draft":
                    issues.append(Issue("pinpoint-unchecked", "warning",
                                        f"amendment support at {a.support.where}: the words are in the application, "
                                        f"but the pinpoint was not checked"))
                if a.words and a.support.shown:
                    v, key = self._ask("described", a.words, f"ADDED WORDS (claim {a.claim}): {a.words}\n"
                                       f"{a.support.labelled}", (), f"claim {a.claim} support")
                    alt = _judge.elsewhere(v, a.support.ref.id, a.support.where, a.support.shown or "") if v else None
                    if alt:
                        issues.append(Issue("wrong-pinpoint", "warning" if level == "draft" else "error",
                                            f"amendment support: the judge found “{a.words}” described only at {alt}, "
                                            f"by looking it up; cite {alt}", None, "described", [key]))
                    elif v is not None and not v.ok:
                        issues.append(Issue("amendment-unsupported", "error",
                                            f"{a.support.where} does not describe “{a.words}”: {v.reason}", None,
                                            "described", [key]))
                    elif key:
                        base_deps.append(key)
                    if key:
                        self._amend_keys.setdefault(id(a), []).append(key)
        if self.amendments and m.final:
            issues.append(Issue("after-final-amendment", "warning",
                                "the action is final; an amendment is not entered as of right (37 CFR 1.116)"))
        for c in self.all_claims:
            p = self.parent(c)
            if c not in self.cancelled and p is not None and p in self.cancelled:
                issues.append(Issue("depends-on-cancelled", "error", f"claim {c} depends from cancelled claim {p}"))
        issues += self._legality()

        # a fact that says something is absent, against the response's own quotations
        all_facts = [f for _, a in self.attacks for f in a.all_facts()]
        absents = [f for f in all_facts if isinstance(f, Absent)]
        teaches = [f for f in all_facts if isinstance(f, Teaches)]
        for ab in dict.fromkeys(absents):
            for t in dict.fromkeys(teaches):
                if t.ref is ab.ref and t.cite.quote and any(term_in(term, t.cite.quote) for term in ab.terms):
                    issues.append(self._hit("absence-contradicted", ab, t.cite.labelled or t.cite.quote,
                                            f"\"{ab.text}\", yet the response quotes {t.ref.short} "
                                            f"{t.cite.where}: \"{t.cite.quote}\"", base_deps))
        for ab in dict.fromkeys(absents):
            if ab.term_hits:
                if not ab.hit_windows:
                    issues.append(Issue("absence-term-found", "warning",
                                        f"\"{ab.text}\", but {ab.ref.short}'s text contains: {', '.join(ab.term_hits)}"))
                    continue
                worst = None
                for term, win in ab.hit_windows:
                    i = self._hit("absence-term-found", ab, f"[{ab.ref.short}, text around “{term}”] {win}",
                                  f"\"{ab.text}\", but {ab.ref.short}'s text contains: {', '.join(ab.term_hits)}",
                                  base_deps)
                    if worst is None or (i.severity == "error") or (i.severity == "warning" and worst.severity == "info"):
                        worst = i
                issues.append(worst)

        item_ids = {it.id for r in m.rejections for it in r.items}
        for fid, (how, text) in self.addressed.items():
            if not any(f.id == fid for f in m.findings) and not (how == "leave" and fid in item_ids):
                issues.append(Issue("unknown-finding", "error", f"there is no finding {fid!r} in the record"))
            if how == "address":
                self._guard(text, f"finding {fid}", None, issues, base_deps)

        # attacks
        valid: list[tuple[Rejection, Argument, list[str]]] = []
        for rej, arg in self.attacks:
            found, deps = self._attack(rej, arg, level)
            if not any(i.severity == "error" for i in found):
                verdict, key = self._judge_attack(rej, arg)
                if verdict:
                    found.append(verdict)
                elif key:
                    deps.append(key)
            issues += found
            self._attack_keys[id(arg)] = list(dict.fromkeys(deps + [k for i in found for k in i.rests_on]))
            if arg.scheme == "no-anticipation-mischaracterized" and arg.target == "element":
                mp = self.mapping(rej, arg.element)
                # lane FRICTION2: only an argument that asserts something about the figure depends on it
                if mp is not None and mp.has_figure and self._figure_facts(arg, mp.reference) and not any(
                        isinstance(f, Depicts) and f.status == "hunch" and f.visual for f in arg.facts()) and not any(
                        x.get("dispute") and (x["value"] in ("shown", "cannot-tell") or x.get("key") in self._confirms())
                        # lane FIGURE: the dispute itself was read on the sheets (FIG2: cannot-tell is undetermined)
                        for x in self._fig_reads.get((rej.id, arg.element.id), [])):
                    self._figure_flags.append(f"{rej.id}: the examiner mapped “{arg.element.text}” to a figure; no "
                                              f"figure judgment (Depicts) checked the dispute")
            if not any(i.severity == "error" for i in found):
                fk = [f.judgment for f in arg.all_facts() if getattr(f, "judgment", None)]
                # a persuasion refusal (advice) stays on what the result rests on, so it lowers that score
                adv = [k for i in found if i.severity == "advice" for k in i.rests_on]
                valid.append((rej, arg, deps + fk + adv))

        if self._figure_not_read:  # lane FRICTION2: one line; the figure itself was not read for these
            issues.append(Issue("figure-not-read", "info",
                                "the figure itself was not read (no figure judgment; the argument asserts nothing about "
                                "it): " + "; ".join(self._figure_not_read)))
        for holder, arg in self.others:
            issues += self._other(holder, arg, level, base_deps)
        for scheme, qs in self._notes.items():  # advice questions of the pack: for the author, never judged
            issues.append(Issue("author-note", "info", f"{scheme}: for the author to weigh (not a test): "
                                + " | ".join(qs)))

        issues += self._figure_issues(level)  # lane FIG2
        standing = self._standing(issues, valid)
        if level == "file":
            issues += self._unchecked()
        for kind, label in dict.fromkeys(self._unjudged):
            issues.append(Issue("not-judged", "error" if level == "file" else "info",
                                f"no judge answered the '{kind}' question ({label})", kind=kind))
        report = Report(self.name, issues, standing, list(m.rejections), level)
        report.confidence = self._confidence(report, base_deps, valid)
        return report

    def _other(self, holder: str, arg: Argument, level: str, base: list[str]) -> list[Issue]:
        """An answer to a finding (by id) or to the finality of the action ("final")."""
        out: list[Issue] = []
        deps: list[str] = []
        m = self.matter
        label = "finality" if holder == "final" else f"finding {holder}"

        def err(code, msg, kind=None, keys=()):
            out.append(Issue(code, "error", msg, label, kind, list(keys)))

        def warn(code, msg):
            out.append(Issue(code, "warning", msg, label))

        if holder == "final":
            grounds = ["final", "any"]
            about = "THE OFFICE ACTION IS MADE FINAL"
            if not m.final:
                err("not-final", "the office action is not final, so there is no finality to contest")
        else:
            f = next((x for x in m.findings if x.id == holder), None)
            grounds = ["claim-interpretation", "any"] + (
                ["112b"] if f is not None and "112f" in re.sub(r"[^0-9a-z]", "", f.kind.lower()) else [])
            about = (f"THE OFFICE ACTION'S FINDING {holder} ({_oa(f.oa_page)}, {f.kind}): {f.text}" if f else "")
            if f is None:
                err("unknown-finding", f"there is no finding {holder!r} in the record")
        if arg.scheme not in SCHEMES or not set(SCHEMES[arg.scheme]["grounds"]) & set(grounds):
            err("scheme-does-not-fit-ground", f"{arg.scheme or type(arg).__name__} does not answer "
                                              f"{'the finality of an action' if holder == 'final' else 'a finding of this kind'}"
                                              f" in the pack (it fits: {', '.join(g for g in grounds if g != 'any')})")
        else:
            _, prem, side = self.plan(None, arg, holder)
            for msg in self._slots(arg, prem, side):
                err("scheme-missing-premise", msg)
        facts = arg.all_facts()
        self._fact_issues(None, facts, err, warn, level)
        self._examiner_issues(arg, err, warn, level)  # lane SAYFIX
        text = self.argument_text(None, arg, holder)
        self._construction(arg, err, deps)  # the specification's definition only (lane FIXES)
        self._inference_checks(None, arg, f"{label} {arg.scheme}", err, out, deps, holder=label)
        if any(i.severity == "error" for i in out):
            return out
        base += [x.judgment for x in facts if getattr(x, "judgment", None)]
        rel = [x for x in self._direct(arg) if isinstance(x, (Teaches, Absent, Depicts))]
        if about:
            for x in rel:
                v, key = self._ask("relevant", x.text, f"{about}\nTHE FACT IS FROM: [{x.ref.short}]", (),
                                   f"{label} relevance")
                if v is not None and not v.ok:
                    err("irrelevant-fact", f"\"{x.text}\" does not bear on {label}: {v.reason}", "relevant", [key])
                elif key:
                    deps.append(key)
        v, key = self._sufficient(None, arg, f"{label} {arg.scheme}", [about] if about else [], holder)
        if v is not None and not v.ok:
            err("insufficient-argument", f"{type(arg).__name__}: {v.reason}", "sufficient", [key])
        elif key:
            deps.append(key)
        self._other_keys[id(arg)] = list(dict.fromkeys(deps + [k for i in out for k in i.rests_on]))
        base += deps + [k for i in out if i.severity == "advice" for k in i.rests_on]
        return out

    def _hit(self, code, ab: Absent, shown: str, msg: str, deps: list[str]) -> Issue:
        v, key = self._ask("absence-hit", ab.text, shown, (), f"{ab.ref.short} {code}")
        if key:
            self._fact_keys.setdefault(id(ab), []).append(key)
        if v is None:
            return Issue(code, "warning", msg)
        if not v.ok:
            return Issue(code, "error", f"{msg}; the judge found the text discloses it: {v.reason}", None,
                         "absence-hit", [key])
        deps.append(key)
        return Issue(code + "-cleared", "info", f"{msg}; the judge found the text does not disclose it: {v.reason}",
                     None, "absence-hit", [key])

    # ---- what still stands --------------------------------------------------
    def _standing(self, issues: list[Issue], valid) -> list[Standing]:
        m = self.matter
        standing: list[Standing] = []
        art_result: dict[tuple[str, int], bool] = {}
        order = [r for r in m.rejections if r.ground != "objection"] + [r for r in m.rejections if r.ground == "objection"]
        rows: dict[str, list[Standing]] = {}
        for rej in order:
            if rej.art:
                rows[rej.id] = self._standing_art(rej, issues, valid)
            else:
                rows[rej.id] = self._standing_items(rej, issues, valid, art_result)
            for s in rows[rej.id]:
                art_result[(rej.id, s.claim)] = s.overcome
        for rej in m.rejections:
            standing += rows[rej.id]
            still = [s for s in rows[rej.id] if not s.overcome and not s.deferred]
            if still:
                why = "; ".join(dict.fromkeys(s.by for s in still))
                issues.append(Issue("claim-still-rejected", "error",
                                    f"{claims_phrase(s.claim for s in still)}: {why}", rej.id))
        return standing

    def _standing_art(self, rej: Rejection, issues, valid) -> list[Standing]:
        out = []
        # a rationale defeated in a rejection this one builds on reaches it too
        mine = [(a, d, None) for r, a, d in valid if r is rej]
        leaned = rej.chain[1:] + [r for r, _ in rej.relies_on.values() if r not in rej.chain]
        for anc in leaned:
            if anc.ground == "103" and anc.all_rationales:
                mine += [(a, d, anc) for r, a, d in valid if r is anc and a.target == "rationale"]
            # lane INFER (drafter friction 5): a dependent rejected in a rejection that leans on another (builds_on /
            # relies_on) rides on a valid argument against the base claim's element made there, when this rejection
            # supplies no mapping of its own for that element (a secondary reference cited for it must be answered)
            mine += [(a, d, anc) for r, a, d in valid if r is anc and a.target == "element"
                     and not any(mp.element is a.element.root for mp in rej.mappings)]
        for c in self.live_claims(rej):
            reach = [(a, d, via) for a, d, via in mine
                     if (a.target == "rationale" and self._rationale_reaches(rej, a, via, c))
                     or (a.target == "element" and (via is None or self._element_rides(rej, a, via, c)))
                     or a.target not in ("rationale", "element")]
            ok, how, deps = self._overcome(rej, c, reach, issues)
            out.append(Standing(rej.id, c, ok, how, deps))
        # answered: something is filed against it, or a defeated reason it builds on reaches every live claim
        if not any(r is rej for r, _ in self.attacks) and self.live_claims(rej) and not all(s.overcome for s in out):
            still = [s.claim for s in out if not s.overcome]
            hint = (f"; it leans on {join_names(r.id for r in leaned)}: a valid argument there against an element of "
                    f"the base claim reaches {claims_phrase(still)} only if this rejection cites nothing new for that "
                    f"element; otherwise each claim needs its own argument against this rejection's mapping"
                    if leaned else f"; {claims_phrase(still)} each need an argument or amendment")
            issues.append(Issue("rejection-unanswered", "error", "no argument or amendment answers it" + hint, rej.id))
        return out

    def _element_rides(self, rej: Rejection, arg, via: Rejection, c: int) -> bool:
        """Whether a valid argument against an element, made in ``via``, reaches claim ``c`` of ``rej``: the element
        belongs to a claim in c's line, and ``rej`` builds on ``via`` or relies on it for a claim in that line."""
        line = [c] + self.ancestors(c)
        if arg.element.claim not in line and not any(arg.element.root is e.root for e in self.elements(c)):
            return False
        if via in rej.chain[1:]:
            return True
        return any(r is via and k in line for k, (r, n) in rej.relies_on.items())

    def _rationale_reaches(self, rej: Rejection, arg, via: Rejection | None, c: int) -> bool:
        """A defeated reason reaches the claims that rest on it, and their dependents."""
        line = [c] + self.ancestors(c)
        if via is None:
            rat = self.target_rationale(rej, arg)
            if rat is None or not rat.claims:
                return True
            return any(x in rat.claims for x in line)
        rat = self.target_rationale(via, arg)
        if via in rej.chain[1:]:  # builds_on: the whole of this rejection rests on via's combination
            return rat is None or not rat.claims or any(x in rat.claims for x in line) or not any(
                x in via.claims for x in line)
        targets = [n for k, (r, n) in rej.relies_on.items() if r is via and k in line]
        if not targets:
            return False
        return rat is None or not rat.claims or any(n in rat.claims or any(a in rat.claims for a in self.ancestors(n))
                                                   for n in targets)

    def _overcome(self, rej: Rejection, claim: int, valid, issues) -> tuple[bool, str, list[str]]:
        elems = self.elements(claim)
        roots = {id(e.root) for e in elems}
        line = [claim] + self.ancestors(claim)
        why = "no valid argument reaches it"
        base = rej.by_reference.get(claim)
        for arg, deps, via in valid:
            if arg.target == "rationale":
                return True, arg.scheme + (f" (the rationale of {via.id}, which this rejection builds on)" if via else ""), deps
            if arg.target == "element" and id(arg.element.root) in roots:
                own = arg.element.claim == claim or any(
                    arg.element.root in a.new_elements and a.claim == claim for a in self.amendments)
                return True, arg.scheme if own else f"{arg.scheme} (through claim {arg.element.claim})", deps
        if base is not None and base in self.all_claims:
            corr, cdeps = self._correspondence(rej, claim, base)
            base_roots = {id(e.root) for e in self.elements(base)}
            for arg, deps, via in valid:
                if arg.target == "element" and id(arg.element.root) in base_roots:
                    mate = corr.get(arg.element.root)
                    if mate is not None and id(mate) in roots:
                        return True, (f"{arg.scheme} (claim {claim} is rejected on the same grounds as claim {base}; "
                                      f"its “{mate.text}” matches {arg.element.id})"), deps + cdeps
                    why = (f"claim {claim} is rejected on the same grounds as claim {base}, but its limitations "
                           f"cannot be matched to claim {base}'s, so the reach of the argument on "
                           f"{arg.element.id} is not shown")
                    msg = f"claim {claim}: no limitation matched to {arg.element.id} “{arg.element.text}”"
                    if not any(i.code == "by-reference-unmatched" and i.message == msg for i in issues):
                        issues.append(Issue("by-reference-unmatched", "warning", msg, rej.id))
        for arg, deps, via in valid:
            if arg.target == "amendment" and arg.amendment.claim in line:
                a = arg.amendment
                mapped = a.incorporate is not None and (
                    a.incorporate in rej.claims or any(rej.mapping(e) for e in a.new_elements))
                if not mapped:
                    return True, arg.scheme, deps
                why = (f"the examiner already applied {refs_phrase(rej)} to the limitations of claim "
                       f"{a.incorporate}; the amendment alone does not answer that")
        if any(a.claim in line for a in self.amendments) and why.startswith("no valid"):
            why = "the claim is amended, but nothing shows how the amendment avoids the references"
        return False, why, []

    def _correspondence(self, rej: Rejection, claim: int, base: int):
        """Match claim's limitations to base's: by the record's map, identical words, or the judge."""
        ck = (rej.id, claim, base)
        if ck in self._corr:
            return self._corr[ck]
        mine, theirs = self.elements(claim), self.elements(base)
        by_id = {e.id: e for e in mine + theirs}
        corr: dict = {}
        for a, b in rej.corresponds.items():
            ea, eb = by_id.get(a), by_id.get(b)
            if ea is not None and eb is not None:
                if ea.claim == base:
                    ea, eb = eb, ea
                corr[eb] = ea
        for eb in theirs:
            if eb not in corr:
                twin = [e for e in mine if normalize(e.text) == normalize(eb.text)]
                if len(twin) == 1:
                    corr[eb] = twin[0]
        deps: list[str] = []
        if len(corr) < len(theirs) and len(mine) == len(theirs) and mine:
            shown = (f"CLAIM {base}:\n" + "\n".join(f"{i + 1}. {e.text}" for i, e in enumerate(theirs))
                     + f"\nCLAIM {claim}:\n" + "\n".join(f"{i + 1}. {e.text}" for i, e in enumerate(mine)))
            v, key = self._ask("corresponds", f"Claim {claim}'s limitations correspond one to one with claim {base}'s",
                               shown, ("Each limitation corresponds to the one at the same position in the other list.",),
                               f"{rej.id} claims {claim}/{base}")
            if v is not None and v.ok:
                corr = dict(zip(theirs, mine))
                deps.append(key)
        self._corr[ck] = (corr, deps)
        return corr, deps

    def _standing_items(self, rej: Rejection, issues, valid, art_result) -> list[Standing]:
        """Non-art grounds: each item needs an answer; a claim is clear when every item on it is."""
        out: list[Standing] = []
        items = rej.items or [None]
        live = set(self.live_claims(rej))
        answered: dict = {}
        left = {k for k, (how, _) in self.addressed.items() if how == "leave"}
        for it in items:
            iid = it.id if it else None
            if iid is not None and iid in left:  # lane OUTPUT: left on purpose, reported as left, never printed
                why_left = self.addressed[iid][1] or "no reason given"
                issues.append(Issue("item-left", "warning", f"item {iid} is left ({why_left}): 37 CFR 1.111(b) asks for a "
                                    f"reply to every ground", rej.id))
                answered[iid] = "left"
                continue
            tried = [a for r, a in self.attacks if r is rej and a.target == "item"
                     and (self._item(rej, a) is it or (it is None and getattr(a, "item", None) is None))]
            good = [(a, d) for r, a, d in valid if r is rej and a.target == "item"
                    and (self._item(rej, a) is it or (it is None and getattr(a, "item", None) is None))]
            claims = (it.claims if it and it.claims else rej.claims)
            needs = [c for c in claims if c in live] or (not claims)
            auto = rej.ground == "objection" and claims and all(self._base_clear(c, art_result) for c in claims if c in live)
            if needs and not tried and not auto and not any(r is rej for r, _ in self.attacks if not rej.items):
                issues.append(Issue("rejection-unanswered", "error",
                                    f"item {iid}: nothing answers it" if iid else "no answer to it", rej.id))
            answered[iid] = good
        for c in sorted(live):
            ok, by, deps, held = True, [], [], False
            for it in items:
                claims = (it.claims if it and it.claims else rej.claims)
                if c not in claims and not (it is None):
                    continue
                if c not in claims and it is None and c not in live:
                    continue
                good = answered[it.id if it else None]
                if good == "left":  # lane OUTPUT: a left item does not hold the claim (reported as item-left)
                    by.append(f"item {it.id} left")
                    continue
                ack = [(a, d) for a, d in good if isinstance(a, AcknowledgeAllowable)]
                falls = [(a, d) for a, d in good if isinstance(a, FallsWith)]
                good = [(a, d) for a, d in good if (a, d) not in ack and (a, d) not in falls]
                full = [(a, d) for a, d in good if not (isinstance(a, HoldInAbeyance) and rej.ground == "odp")]
                if not full and ack:
                    if self._base_clear(c, art_result):
                        full = ack
                    else:
                        ok = False
                        by.append(f"nothing answers {'item ' + it.id if it else 'it'}: allowable-if-rewritten is "
                                  f"acknowledged, but a claim it depends from still stands")
                        continue
                if not full and falls:
                    a, d = falls[0]
                    clear = self._items_clear(a.with_, valid)
                    if clear:
                        full = [(a, d)]
                    else:
                        ok = False
                        by.append(f"nothing answers {'item ' + it.id if it else 'it'}: it falls with "
                                  f"{join_names(a.with_)}, and not all of them are answered")
                        continue
                if full:
                    a, d = full[0]
                    by.append(a.scheme + (f" ({it.id})" if it else ""))
                    deps += d
                elif good:
                    held = True
                    by.append("held in abeyance" + (f" ({it.id})" if it else ""))
                elif rej.ground == "objection" and self._base_clear(c, art_result):
                    by.append("its base claim is no longer rejected")
                else:
                    ok = False
                    by.append(f"nothing answers {'item ' + it.id if it else 'it'}")
            if held and ok:
                out.append(Standing(rej.id, c, False, "; ".join(by), deps, deferred=True))
            else:
                out.append(Standing(rej.id, c, ok, "; ".join(by) if not ok else "; ".join(by),
                                    deps if ok else []))
            if not ok:
                out[-1].by = "; ".join(b for b in by if b.startswith("nothing")) or out[-1].by
        return out

    def _items_clear(self, ids, valid) -> bool:
        """Every named item has a valid answer that is not itself derivative."""
        for iid in ids:
            if not any(a.target == "item" and not isinstance(a, FallsWith) and (
                    getattr(self._item(r, a), "id", None) == iid) for r, a, _ in valid):
                return False
        return True

    def _base_clear(self, c: int, art_result) -> bool:
        """An allowable dependent claim's objection falls away once its base claims are no longer rejected."""
        if c in self.cancelled:
            return True
        anc = self.ancestors(c)
        if not anc:
            return False
        rows = [v for (rid, n), v in art_result.items() if n in anc]
        return bool(rows) and all(rows)

    # ---- the estimate -----------------------------------------------------
    def set_base_rate(self, slot: dict | None, rejection: str | None = None) -> "Response":
        """The persuasion prior (the empirics seat supplies it; nothing here invents one), as the slot
        ``{p_reject_next, unit: "independent claim rejected in next action", posture: {action_type, reply_kind,
        after_final}, n_examiner, n_art_unit, as_of, source}``. ``rejection=None`` sets it for the whole response; a
        rejection id for that rejection only. None clears it. It is shown beside the judge score, uncombined."""
        if slot is not None:
            if not isinstance(slot, dict) or set(slot) - set(BASE_RATE_FIELDS):
                raise ValueError(f"a base rate is a dict with fields {', '.join(BASE_RATE_FIELDS)}")
            p = slot.get("p_reject_next")
            if not isinstance(p, (int, float)) or not 0.0 <= p <= 1.0:
                raise ValueError("p_reject_next is a probability between 0 and 1")
            slot = {**{k: None for k in BASE_RATE_FIELDS}, "unit": "independent claim rejected in next action", **slot}
        if rejection is None:
            self.base_rate = slot
        else:
            self.base_rates = {**self.base_rates, rejection: slot}
        return self

    def _base_rate(self, rejection: str | None = None) -> dict | None:
        if rejection is not None and self.base_rates.get(rejection) is not None:
            return self.base_rates[rejection]
        return self.base_rate

    def set_prior_bad(self, pi: float, source: str | None = None, status: str = "assumed") -> "Response":
        """pi: the share of built items that are bad before judging, for this response's source (ET1). ``status``
        is "assumed" unless a study measured it."""
        if not 0.0 <= pi <= 1.0:
            raise ValueError("prior_bad is a probability between 0 and 1")
        if source:
            self.source = source
        self.prior_bad, self.prior_bad_status = pi, status
        return self

    def _prior(self) -> tuple[float, str]:
        if self.prior_bad is not None:
            return self.prior_bad, self.prior_bad_status
        src = self.source if self.source in PRIOR_BAD else "hand-program"
        return PRIOR_BAD[src], PRIOR_BAD_STATUS[src]

    def set_attempts(self, fact, k: int) -> "Response":
        """How many differently worded attempts at this fact were judged before it passed (author or generator)."""
        if getattr(fact, "judgment", None):
            self.attempts[fact.judgment] = max(1, int(k))
        return self

    def _attempts(self, keys) -> tuple[dict, list]:
        """key -> k for accepted pinpoint-bound integrity judgments: the manual count, or 1 + the cached refusals of
        a different statement on the same shown passage (the same pinpoint and quotation). Also the keys that passed
        after such a refusal (reworded-after-refusal)."""
        cache, kinds = _judge.config.cache, _kinds_by_key()
        refused: dict[tuple, set] = {}
        for v in cache.values():
            q = v.get("question") or {}
            if not v.get("ok") and q.get("kind") in ("supports", "described", "defines"):
                refused.setdefault((q["kind"], q.get("shown", "")), set()).add(q.get("statement", ""))
        out, reworded = {}, []
        for k in dict.fromkeys(keys):
            v = cache.get(k)
            if v is None or not v.get("ok") or kinds.get(k) not in ("supports", "described", "defines"):
                continue
            q = v["question"]
            prior = refused.get((q["kind"], q.get("shown", "")), set()) - {q.get("statement", "")}
            n = max(self.attempts.get(k, 1), 1 + len(prior))
            if n > 1:
                out[k] = n
            if prior:
                reworded.append((k, q.get("label", ""), len(prior)))
        return out, reworded

    def _match_classes(self, rej: Rejection | None = None, other: bool = False) -> tuple[int, list[str]]:
        """Each quotation-bearing item counted once: exact (q = 0) or its allowance class (ALLOWANCE_RATE). With
        ``rej``, only the items of that rejection's answers; with ``other`` (lane GATE), only what no rejection's
        answer holds: the answers to findings and finality, and the amendments' support."""
        pairs = [(r, a) for r, a in self.attacks] + ([] if rej is not None else [(None, a) for _, a in self.others])
        in_attacks = {id(f) for _, a in self.attacks for f in a.all_facts()} if other else set()
        items, exact, classes = {}, 0, []
        for r, arg in pairs:
            if rej is not None and r is not rej:
                continue
            if other and r is not None:
                continue
            for f in arg.all_facts():
                if id(f) not in in_attacks:
                    items[id(f)] = f
        # lane FRICTION2: an allowance-class item costs integrity only when a printed statement rests on it, and once:
        # a sheet-inventory presence (ref, figure, numeral) that two printed facts rest on is one lookup, not two
        entries: set = set()
        for f in items.values():
            if isinstance(f, Recites) or (isinstance(f, Authority) and f.status == "found"):
                exact += 1
                continue
            if isinstance(f, Depicts):
                if f.text_first:  # lane FIG2: the quotation in its class, presence by lookup in its own class
                    cls = self._cite_class(f.quote, "")
                    exact += cls == "exact"
                    if cls and cls != "exact":
                        classes.append(cls)
                    if f.lookup:
                        for n, st in (getattr(f, "presence", None) or {}).items():
                            ent = (id(f.ref), figure_key(f.figure), str(n))
                            if st == "present" and ent not in entries:
                                entries.add(ent)
                                classes.append("sheet-inventory")
                else:
                    classes.append("figure cite")
                continue
            if not isinstance(f, (Teaches, Definition)) or not f.cite.quote:
                continue
            cls = self._cite_class(f.cite, getattr(f, "status", ""))
            if cls == "exact":
                exact += 1
            elif cls:
                classes.append(cls)
        # lane FIG2 counted a figure-only mapping cleared by the sheet inventory here too. Lane FRICTION2: that lookup
        # settles only whether a fact bears on where the examiner pointed (relevance, a persuasion question); no
        # printed statement rests on it, so it costs no integrity. It is still counted in the FIGURES line.
        if rej is None:
            for a in self.amendments:
                if a.support is not None and a.support.quote:
                    cls = self._cite_class(a.support, "")
                    exact += cls == "exact"
                    if cls and cls != "exact":
                        classes.append(cls)
        return exact, classes

    @staticmethod
    def _cite_class(c, status: str) -> str | None:
        if status == "elsewhere":
            return "found elsewhere (not a pinpoint pass)"
        if c.status == "found":
            return "window match, pinpoint not resolved"
        if c.status != "verified":
            return None  # failed or unchecked: an error or a file-level gap, not a match
        al = c.allowances
        if any(x.startswith("an elision") for x in al):
            return "elided quotation"
        if any(x.startswith("a bracketed") for x in al):
            return "bracketed alteration"
        if any(x.startswith("spans ") for x in al):
            return "adjacent-passage span"
        if any(x.startswith("ocr-confusable") for x in al):
            return "ocr-confusable"
        if [x for x in al if not x.startswith("a trailing")]:  # an allowance no class names is never exact
            return "elided quotation"
        if getattr(c.ref, "kind", "") == "office_action":
            return "office action page placed by OCR"
        if c.ref.translation is not None and c.ref.translation.text is not None:
            return "checked against a translation"
        return "exact"

    def _extraction(self) -> dict:
        read = [s for s in self.stages if getattr(s, "stage", "") == "draft-reading"]
        if read or self.source == "exegized attorney draft":
            return {"recall": None, "status": "citation recall not measured: the integrity figure covers the code "
                                              "read from the draft, not the prose it came from"}
        return {"recall": 1.0, "status": "program-built: every citation is in the program (recall 1 by construction)"}

    def _scores(self, report: Report) -> dict:
        """The scores weighed against each other once a response compiles (operator, 8 Dec 2026), each an estimate,
        never multiplied with integrity or with each other. Robustness and assertiveness are deferred by the
        operator (8 Dec 2026): named slots only, no estimator."""
        c = report.confidence
        p = (c.get("response") or {}).get(_judge.PERSUASION) or {}
        deferred = {"score": None, "status": "not estimated (deferred)",
                    "note": "deferred by the operator, 8 Dec 2026: another major undertaking"}
        view = c.get("persuasion_by_rejection") or {}
        weakest = view.get("weakest") or {}
        return {
            "gate": "passed" if report.ok else "failed",
            # lane INFER: the score is the weakest answered rejection's line (judge only, per rejection); the old
            # all-correct product over every persuasion judgment of the response is kept as a diagnostic only
            "persuasiveness": {"score": weakest.get("estimate"), "weakest_rejection": weakest.get("rejection"),
                               "weakest_status": weakest.get("status"), "label": view.get("label", p.get("label")),
                               "counts": {k: len(v) for k, v in (view.get("counts") or {}).items()},
                               "by_rejection": view.get("rejections", []),
                               "rests_on": f"{p.get('judgments', 0)} persuasion judgments "
                                           f"({p.get('refused', 0)} refused, scored as advice)",
                               "all_correct_product_diagnostic": p.get("all_correct"), "floor": p.get("floor"),
                               "truth_label": "the examiner's next action", "estimate": True, "measured": False,
                               "prior": p.get("base_rate"), "combined": None,
                               "per_claim": [{"rejection": x["rejection"], "claim": x["claim"],
                                              "score": x[_judge.PERSUASION]["all_correct"]} for x in c.get("claims", [])]},
            "robustness": dict(deferred),
            "assertiveness": dict(deferred),
        }

    # ---- composition and the per-rejection persuasion view (lane INFER) -----------
    def composition(self, rejection: Rejection | str | None = None) -> dict:
        """What the response is made of, per response or per rejection: facts quoted only, facts paraphrased,
        absences, claim recitations, figure readings, authorities, filed papers, arguments by scheme, and the
        author's own inferences (backed / unbacked). How much is reconstruction from the record and the legal
        standard, and how much is the attorney's own reasoning (operator, 8 Dec 2026)."""
        rid = rejection.id if isinstance(rejection, Rejection) else rejection
        pairs = [(r, a) for r, a in self.attacks if rid is None or r.id == rid]
        if rid is None:
            pairs += [(None, a) for _, a in self.others]
        facts: dict[int, object] = {}
        for _, a in pairs:
            for f in a.all_facts():
                facts.setdefault(id(f), f)
        fs = list(facts.values())
        teach = [f for f in fs if isinstance(f, Teaches)]
        infs = list(dict.fromkeys(i for r, a in pairs for i in self._inferences(r, a)))
        schemes: dict[str, int] = {}
        for _, a in pairs:
            schemes[a.scheme or type(a).__name__] = schemes.get(a.scheme or type(a).__name__, 0) + 1
        return {
            "facts_quoted_only": sum(1 for f in teach if not f.paraphrase) + sum(isinstance(f, Definition) for f in fs),
            "facts_paraphrased": sum(1 for f in teach if f.paraphrase),
            "own_document_paraphrases": sum(1 for f in teach if f.paraphrase and f.own_document),
            "absences": sum(isinstance(f, Absent) for f in fs),
            "claim_recitations": len({f.element.id for f in fs if isinstance(f, Recites)}),  # distinct limitations
            "figure_readings": sum(isinstance(f, Depicts) for f in fs),
            "authorities": sum(isinstance(f, Authority) for f in fs),
            "filed": sum(isinstance(f, Filed) for f in fs),
            "examiner_statements": sum(isinstance(f, ExaminerSays) for f in fs),
            "unsourced_assertions": sum(isinstance(f, Asserted) for f in fs),
            "arguments": sum(schemes.values()),
            "arguments_by_scheme": dict(sorted(schemes.items())),
            "inferences": len(infs),
            "inferences_backed": sum(1 for i in infs if i.backed),
            "inferences_unbacked": sum(1 for i in infs if not i.backed),
            "inferences_implicit": sum(1 for i in infs if getattr(i, "implicit", False)),
        }

    def _persuasion_view(self, report: Report, valid) -> dict:
        """Per rejection (lane INFER, replacing the all-correct product as the score): is there at least one line of
        attack whose persuasion judgments ALL passed, and with what judge-only estimate? A line is the set of valid
        arguments that overcomes every live claim of the rejection. The standing is recomputed from the arguments
        whose persuasion judgments all passed: if every live claim is still overcome, the rejection is answered and
        carrying; if only the full set overcomes it, answered but doubtful; if a claim stands, unanswered. The
        estimate of a line is the product over its persuasion judgments of (1 - false accept) (a refused one counts its
        false-reject rate); the rejection's estimate is its weakest claim's line. Judge only, unmeasured, never
        combined with a base rate."""
        kinds, oks = _kinds_by_key(), _oks_by_key()

        def pkeys(keys):
            return [k for k in dict.fromkeys(keys) if k in kinds and _judge.figure_of(kinds[k]) == _judge.PERSUASION]

        def est(keys):
            p = 1.0
            for k in pkeys(keys):
                r = _judge.rates(kinds[k])
                p *= r["false_reject"] if oks.get(k) is False else 1 - r["false_accept"]
            return round(p, 4)

        passing = [(r, a, d) for r, a, d in valid if all(oks.get(k) is not False for k in pkeys(d))]
        clean = self._standing([], passing) if len(passing) < len(valid) else list(report.standing)
        unbacked = {}
        for r, a in self.attacks:
            unbacked[r.id] = unbacked.get(r.id, 0) + sum(1 for i in self._inferences(r, a) if not i.backed)
        rows = []
        for rej in self.matter.rejections:
            full = [s for s in report.standing if s.rejection == rej.id]
            live = [s for s in full if not s.deferred]
            refused = [(kinds[k], k) for s in live for k in pkeys(s.rests_on) if oks.get(k) is False]
            if not full:
                status, estimate, line = "no live claims", None, []
            elif not live:
                status, estimate, line = "held in abeyance", None, []
            elif any(not s.overcome for s in live):
                status, estimate, line = "unanswered", None, [f"claim {s.claim}: {s.by}" for s in live if not s.overcome]
            else:
                mine = [s for s in clean if s.rejection == rej.id and not s.deferred]
                if mine and all(s.overcome for s in mine):
                    status, src = "answered-and-carrying", mine
                else:
                    status, src = "answered-doubtful", live
                estimate = min(est(s.rests_on) for s in src)
                line = list(dict.fromkeys(s.by for s in src))
            rows.append({"rejection": rej.id, "ground": ground_phrase(rej), "status": status, "estimate": estimate,
                         "line": line, "persuasion_judgments": len({k for s in live for k in pkeys(s.rests_on)}),
                         "refused": [f"{kd} ({k})" for kd, k in dict.fromkeys(refused)],
                         "unbacked_inferences": unbacked.get(rej.id, 0)})
        answered = [x for x in rows if x["status"].startswith("answered")]
        weakest = min(answered, key=lambda x: x["estimate"]) if answered else None
        counts = {k: [x["rejection"] for x in rows if x["status"] == k]
                  for k in ("answered-and-carrying", "answered-doubtful", "unanswered", "held in abeyance",
                            "no live claims")}
        return {"label": "judge only, per rejection; unmeasured (assumed rates); not combined with any base rate",
                "truth_label": "the examiner's next action", "rejections": rows, "counts": counts,
                "weakest": ({"rejection": weakest["rejection"], "status": weakest["status"],
                             "estimate": weakest["estimate"]} if weakest else None)}

    def _exact_checks(self) -> dict:
        exact, classes = self._match_classes()
        counts: dict[str, int] = {}
        for x in classes:
            counts[x] = counts.get(x, 0) + 1
        return {"exact": exact, "allowance_classes": counts,
                "what": "exact (q = 0): verbatim quotation at a resolved pinpoint after normalization only, claim "
                        "wording, authority words in a pinned copy; every other match is counted in its allowance class"}

    def _confidence(self, report: Report, base_deps, valid) -> dict:
        I, P = _judge.INTEGRITY, _judge.PERSUASION
        pi, pi_status = self._prior()
        fact_keys = [getattr(f, "judgment", None) for _, a in self.attacks for f in a.all_facts()]
        all_keys = (list(base_deps) + [k for _, _, d in valid for k in d] + [k for k in fact_keys if k]
                    + [k for s in report.standing for k in s.rests_on])
        tries, self._reworded = self._attempts(all_keys)

        excl = self._figure_excluded()

        def both(keys, rejection=None, allowances=()):
            return {I: integrity(keys, pi, pi_status, tries, list(allowances), excl),
                    P: persuasion(keys, self._base_rate(rejection))}
        per_claim = [{"rejection": s.rejection, "claim": s.claim, "overcome": s.overcome,
                      **both(s.rests_on, s.rejection)} for s in report.standing if s.overcome]
        # lane GATE (ruling 9 Dec 2026): integrity per rejection holds every judgment of the paper's answer to that
        # rejection (its arguments, their facts and absence-hit rechecks, what its standing rests on) except an
        # amendment's support, which is tied to no rejection; "other" holds the rest of the paper's judgments
        # (amendments' support, new claims, answers to findings and finality, guarded statements of no rejection).
        # Persuasion per rejection keeps the standing-based keys (unchanged).
        in_paper = set(all_keys)
        amend = {k for ks in self._amend_keys.values() for k in ks}
        per_rej, held = {}, set()
        for rej in self.matter.rejections:
            keys = [k for s in report.standing if s.rejection == rej.id and s.overcome for k in s.rests_on]
            keys += [f.judgment for r, a in self.attacks if r is rej for f in a.all_facts() if getattr(f, "judgment", None)]
            ikeys = list(keys) + [k for r, a in self.attacks if r is rej
                                  for k in self._attack_keys.get(id(a), [])
                                  + [k2 for f in a.all_facts() for k2 in self._fact_keys.get(id(f), [])]]
            ikeys = [k for k in dict.fromkeys(ikeys) if k in in_paper and k not in amend]
            held.update(ikeys)
            per_rej[rej.id] = both(keys, rej.id, self._match_classes(rej)[1])
            per_rej[rej.id][I] = integrity(ikeys, pi, pi_status, tries, list(self._match_classes(rej)[1]), excl)
        other_keys = [k for k in dict.fromkeys(all_keys) if k not in held]
        other = {I: integrity(other_keys, pi, pi_status, tries, self._match_classes(other=True)[1], excl)}
        whole = both(all_keys, None, self._match_classes()[1])
        # lane CONF (operator: paraphrase is an advocate's choice, at the price of its q): quoted-only vs paraphrased
        teach = {id(f): f for _, a in list(self.attacks) + list(self.others) for f in a.all_facts()
                 if isinstance(f, Teaches)}.values()
        para = [f for f in teach if f.paraphrase and not f.own_document]
        para_keys = {f.judgment for f in para if f.judgment}
        if_quoted = integrity([k for k in all_keys if k not in para_keys], pi, pi_status, tries,
                              self._match_classes()[1], excl)
        kinds_ = _kinds_by_key()
        paraphrases = {
            "quoted_only": sum(1 for f in teach if not f.paraphrase),
            "paraphrased_and_judged": len(para),
            "own_document_paraphrase": sum(1 for f in teach if f.paraphrase and f.own_document),
            "integrity_as_is": whole[I]["all_correct"],
            "integrity_if_every_paraphrase_were_its_quotation": if_quoted["all_correct"],
            "price": [{"fact": f"{f.ref.short} {f.cite.where}", "statement": f.text[:120],
                       "q": round(residual(pi, 1 - (1 - _judge.rates("supports")["false_accept"]) ** tries.get(f.judgment, 1),
                                           _judge.rates("supports")["false_reject"]), 6)}
                      for f in para if f.judgment and kinds_.get(f.judgment) == "supports"],
        }
        refusals = []
        for i in report.errors + report.advice:
            if i.kind:
                r = _judge.rates(i.kind)
                refusals.append({"code": i.code, "kind": i.kind, "figure": i.figure, "severity": i.severity,
                                 "message": i.message,
                                 "false_reject": r["false_reject"], "basis": r["reject_basis"]})
        refusals.sort(key=lambda x: (x["figure"] != I, -x["false_reject"]))
        comp = {"response": self.composition(),
                "rejections": {rej.id: self.composition(rej) for rej in self.matter.rejections},
                "inferences": list(self._inference_log)}
        return {"note": ESTIMATE_NOTE, "integrity_note": INTEGRITY_NOTE, "persuasion_note": PERSUASION_NOTE,
                "composition": comp, "persuasion_by_rejection": self._persuasion_view(report, valid),
                "source": self.source, "prior_bad": {"pi": pi, "status": pi_status},
                "base_rate": {"response": self.base_rate, "rejections": dict(self.base_rates),
                              "combination": dict(PERSUASION_COMBINATION),
                              "note": "None = no base rate set; the empirics seat supplies it"},
                "extraction": self._extraction(), "allowance_rates": dict(ALLOWANCE_RATE), "facts": paraphrases,
                "response": whole, "rejections": per_rej, OTHER_BUCKET: other, "claims": per_claim,
                "exact_checks": self._exact_checks(), "errors": report.errors_by_figure(), "refusals": refusals,
                "figure_readings": self._figure_summary()}

    def _unchecked(self) -> list[Issue]:
        """Everything the response relies on that nothing has checked."""
        out: list[Issue] = []

        def err(code, msg):
            if not any(i.code == code and i.message == msg for i in out):
                out.append(Issue(code, "error", msg))

        if _judge.config.judge is None:
            err("no-judge", "no judge is installed, so no passage was read against its statement "
                            "and no argument was tested")
        if _judge.config.judge is not None and _judge.config.require is not None:
            used = {j["kind"] for j in _judge.config.log}
            for kind in sorted(used):
                rec = _judge.config.records.get(kind)
                if rec is None:
                    err("judge-unproven", f"the judge has no measured record for '{kind}' questions")
                elif rec.upper > _judge.config.require:
                    err("judge-unproven",
                        f"'{kind}' questions: {rec.false_accepts} false accepts in {rec.accepted} checked, so the "
                        f"rate could be as high as {rec.upper:.2%}; {_judge.config.require:.2%} is required")
        if not self.matter.parse_confirmed_by:
            err("action-parse-unconfirmed", "nobody has confirmed that the office action was read into "
                                            "rejections and mappings correctly")
        for msg in self._figure_flags:
            err("figure-unchecked", msg)
        for f in self.matter.findings:
            if f.id not in self.addressed:
                out.append(Issue("finding-unaddressed", "warning",
                                 f"finding {f.id} ({f.kind}, {claims_phrase(f.claims)}) is neither answered nor "
                                 f"expressly left: use r.address() or r.leave()"))
        used_rules = []
        for rej, arg in list(self.attacks) + [(None, a) for _, a in self.others]:
            for key in self.rule_keys(rej, arg):
                used_rules.append(key)
                if verified(key) is None:
                    err("rule-unchecked", f"the wording of rule '{key}' has not been checked against its authority"
                        + (" (it was edited after its check)" if key in VERIFIED else ""))
            for f in arg.all_facts():
                if isinstance(f, Authority) and f.status != "found":
                    err("authority-unchecked", f"{f.cite}: the authority's words were not found in a pinned copy, "
                                               f"so the premise is not verified")
                if isinstance(f, Asserted):
                    err("unsupported-assertion", f"\"{f.text}\" has no source")
                elif isinstance(f, (Teaches, Definition)) and f.cite.status == "unchecked":
                    err("unchecked-quote", f"{f.ref.short} {f.cite.where}: no text is loaded, or no words are "
                                           f"quoted, so the citation was not checked")
                elif (isinstance(f, (Teaches, Definition)) and f.cite.status == "found"
                      and getattr(f.cite, "code", "") != "pinpoint-form-unresolvable"):  # that one: _fact_issues
                    err("pinpoint-unchecked", self._unchecked_pinpoint(f))
                elif isinstance(f, Absent) and f.ref.quoted_text is None:
                    err("unchecked-absence", f"\"{f.text}\": the text of {f.ref.short} is not loaded")
                elif isinstance(f, Depicts) and f.status == "unchecked" and not (f.own_document and not f.text_first):
                    # lane FIG2: a text-first fact settled by lookup ("verified"), an undetermined or refused reading
                    # are reported elsewhere; only a fact nothing checked is unchecked here
                    err("figure-unchecked", f"{f.ref.short} {f.figure}: " + (
                        "presence of its numerals was not looked up (no sheet inventory)" if f.text_first
                        else "no judge read the figure"))
            for s in (getattr(arg, "support", None),):
                if isinstance(s, Pincite) and s.status in ("unchecked", "found"):
                    err("unchecked-quote" if s.status == "unchecked" else "pinpoint-unchecked",
                        f"support at {s.where} was not checked against the application as filed")
        if any(verified(k) for k in used_rules):  # accepted risk (operator, 8 Dec 2026), stated, not hidden
            out.append(Issue("rules-checked-by-model", "info", VERIFY_NOTE))
        for a in self.amendments:
            if a.support is not None and a.support.status == "unchecked":
                err("unchecked-quote", f"amendment support at {a.support.where} was not checked against the "
                                       f"application as filed")
            elif a.support is not None and a.support.status == "found" and a.support.code != "pinpoint-form-unresolvable":
                err("pinpoint-unchecked", f"amendment support at {a.support.where}: the words are in the "
                                          f"application, but the pinpoint was not checked")
        return out

    def certificate(self, level: str = "file", program: str | None = None, **gate) -> dict:
        """A record of what was checked, by what, and what was not checked.

        ``program`` is the path of the script that built this response; its hash
        is recorded so the certificate can be tied to the exact source.
        """
        import hashlib
        from datetime import datetime, timezone
        from pathlib import Path

        from . import __version__

        report = self.check(level, **gate)  # gate: integrity_threshold=, persuasion= (as check)
        failed = report.codes()
        pincites, seen = [], set()
        for _, arg in self.attacks:
            for f in arg.all_facts():
                if id(f) in seen:
                    continue
                seen.add(id(f))
                if isinstance(f, Teaches):
                    pincites.append({"reference": f.ref.short, "where": f.cite.where, "quote": f.cite.quote,
                                     "statement": f.text, "quote_check": f.cite.status,
                                     "checked_against": f.cite.against or None, "judge_saw": f.judge_saw,
                                     "allowances": f.cite.allowances,
                                     "status": f.status, "note": f.reason})
                elif isinstance(f, Absent):
                    pincites.append({"reference": f.ref.short, "where": "whole reference", "statement": f.text,
                                     "terms_searched": list(f.terms), "terms_found": f.term_hits,
                                     "searched": "translation and original text" if f.ref.translation else "text",
                                     "status": f.status, "note": f.reason})
                elif isinstance(f, Depicts):
                    pincites.append({"reference": f.ref.short, "where": f.figure, "statement": f.text,
                                     "status": f.status, "note": f.reason, "judge_saw": "figure (judgment kind 'figure')",
                                     "sheets_shown": list(f.sheets)})
        # lane FRICTION2: a reference the examiner's concession covers in a 103 combination
        for x in {(c["rejection"], c["limitation"], c["reference"]): c
                  for c in getattr(self, "_coverage_log", [])}.values():
            pincites.append({"reference": x["reference"], "where": x["where"],
                             "statement": f"{x['reference']} does not teach {x['limitation']} ({x['rejection']})",
                             "quote": x.get("words"), "quote_check": x.get("quote_check"),
                             "status": x["status"], "note": x["decided_by"]})
        mine = self.judgment_keys()  # lane REVIEW: this response's judgments only, never the whole run's log
        log = list({j["key"]: j for j in _judge.config.log if j["key"] in mine}.values())
        used_kinds = sorted({j["kind"] for j in log})
        cert = {
            "package": f"lexpile {__version__}",
            "built": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "strategy": self.name,
            "level": level,
            "compiles": report.ok,
            "record_sha256": self.matter.fingerprint(),
            "structural_checks": [{"check": code, "what": what, "result": "fail" if code in failed else "pass"}
                                  for code, what in STRUCTURAL_CHECKS],
            "facts": pincites,
            "judgments": log,
            # lane FIGURE: every judgment that was shown drawing sheets, with the sheets (label and sha256)
            "figure_judgments": [{"key": j["key"], "label": j["label"], "statement": j["statement"], "ok": j["ok"],
                                  "value": j.get("value", ""), "split": "SPLIT" in (j.get("reason") or ""),
                                  "sheets_shown": j["sheets"], "reason": j["reason"], "by": j["by"]}
                                 for j in log if j.get("sheets")],
            # lane FIG2: the human review notice (check(..., figure_review=True))
            **({"figure_readings_for_human_review": self.figure_readings()} if getattr(self, "_figure_review", False)
               else {}),
            "figure_summary": self._figure_summary(),
            "judge_installed": _judge.config.judge is not None,
            "judge": {
                "name": _judge.config.name or None,
                "required_false_accept_bound": _judge.config.require,
                "track_record": {kind: (_judge.config.records[kind].as_dict() if kind in _judge.config.records
                                        else "unmeasured")
                                 for kind in ("supports", "absent", "sufficient", "matches")},
                "kinds_used": {k: (_judge.config.records[k].as_dict() if k in _judge.config.records else
                                   {"measured": True, "shipped_record": _judge.measured_record(k),
                                    **_judge.rates(k)} if _judge.measured_record(k) is not None else
                                   {"unmeasured": True, "why_no_measured_record": _judge.measured_mismatch(k),
                                    **_judge.rates(k)}) for k in used_kinds},
                "unmeasured_kinds": [k for k in used_kinds if k not in _judge.config.records
                                     and _judge.measured_record(k) is None],
                # lane EXEG: per kind, measured (with n and source) or assumed
                "status_by_kind": ((report.confidence.get("response") or {}).get(_judge.INTEGRITY) or {}).get(
                    "kinds_status", {}),
                "not_judged": sorted({i.kind for i in report.issues if i.code == "not-judged"}),
                # lane OBJ: the label-first recheck switch: escalations per kind (each question once)
                "recheck": ({"on": True, "format": next(iter({r.get("format") for r in _judge.config.recheck_log})),
                             "escalation_model": next((r["escalation"]["model"] for r in _judge.config.recheck_log
                                                       if r.get("escalation")), None),
                             "by_kind": _judge.recheck_summary(mine),
                             "note": "measured rates were measured without this format: supports and absent use "
                                     "assumed rates under it"}
                            if _judge.config.recheck_log else {"on": bool(getattr(_judge.config.judge, "recheck",
                                                                                  False))}),
            },
            "confidence": {**report.confidence,
                           "stages": [s.as_dict() for s in list(self.matter.stages) + list(self.stages)]
                           or "no model stage recorded (the record was written by hand or its reader is not logged)"},
            "rules": [{"rule": k, "form": RULES[k].form, "authority": RULES[k].authority,
                       "checked_by": (verified(k) or {}).get("checked_by"), "verified": verified(k)} for k in
                      dict.fromkeys(k for r, a in list(self.attacks) + [(None, a) for _, a in self.others]
                                    for k in self.rule_keys(r, a))],
            "rules_note": VERIFY_NOTE + "; the rules were checked by a model, not a person",
            # lane OBJ: each objection answered by a rule: the rule, its role, what the action cites, who chose it
            "objection_bases": [
                {"rejection": r.id, "item": getattr(self._item(r, a), "id", None), "rule": k,
                 "role": OBJECTION_RULES[k]["role"], "authority": RULES[k].authority,
                 "cited": list(getattr(self._item(r, a), "cited", []) or []),
                 "target": getattr(self._item(r, a), "target", "") or None,
                 "chosen_by": ("role: " + OBJECTION_RULES[k]["role"] if OBJECTION_RULES[k]["role"] != "requirement"
                               else "the action's citation" if rule_answers_cited(k, getattr(self._item(r, a), "cited",
                                                                                           []) or [])
                               else "the author, with a basis note quoted from the action" if getattr(a, "basis_note", "")
                               else "the author (the action cites no rule)" if not getattr(self._item(r, a), "cited", [])
                               else "the author, not the cited rule"),
                 "basis_note": getattr(a, "basis_note", "") or None}
                for r, a in self.attacks if r is not None and r.ground == "objection"
                for k in self.rule_keys(r, a) if k in OBJECTION_RULES],
            "filed": [{"text": t, "ownership": o or None, "status": FILED_NOTE} for t, o in dict.fromkeys(
                [(f.text, f.ownership) for _, a in list(self.attacks) + list(self.others) for f in a.all_facts()
                 if isinstance(f, Filed)]
                + [(self.argument_text(r, a), a.ownership) for r, a in self.attacks if isinstance(a, TerminalDisclaimer)])],
            "authorities": [{"cite": f.cite, "proposition": f.proposition, "quote": f.quote or None,
                             "status": f.status, "found_in": f.found_in or None}
                            for _, a in list(self.attacks) + list(self.others) for f in a.all_facts()
                            if isinstance(f, Authority)],
            # lane DRAFTFIX: the pack loaded now (rules.use_pack rebinds rules.PACK; the PACK imported at the top of
            # this module is the one loaded first), as compile._loaded_pack reads it
            # (the certificate's pack field followed the import-time pack before)
            "pack": (lambda pk: {"id": pk["id"], "version": pk["version"], "sha256": pk["sha256"],
                                 "moves_dropped_at_load": pk.get("dropped_moves", [])})(_rules_mod.PACK),
            "office_action_parse_confirmed_by": self.matter.parse_confirmed_by,
            "standing": [{"rejection": s.rejection, "claim": s.claim, "overcome": s.overcome, "by": s.by,
                          "rests_on": s.rests_on, **({"held_in_abeyance": True} if s.deferred else {})}
                         for s in report.standing],
            "issues": [{"code": i.code, "severity": i.severity, "figure": i.figure, "rejection": i.rejection,
                        "message": i.message, **({"judge_kind": i.kind, "rests_on": i.rests_on} if i.kind else {})}
                       for i in report.issues],
            "errors_by_figure": report.errors_by_figure(),
            "gate": {**(report.confidence.get("gate") or {}), "persuasion_mode": report.persuasion_mode,
                     "rule": ("compiles = no structural error + no integrity refusal + whole-paper integrity "
                              "estimate >= threshold (enforced)" if report.enforce_estimate else
                              "compiles = no structural error + no code-check failure + no refused (or, at file "
                              "level, unjudged) integrity judgment; the integrity estimate is advisory "
                              "(ruling 2026-12-09)")},
            "scores": report.scores,
            # lane COST: amendment cost and allowable claims taken in full (code only; reported, gates nothing)
            "amendment": report.confidence.get("amendment"),
            # lane INFER: what the response is made of, and every sentence of the author's own reasoning
            "composition": {k: v for k, v in (report.confidence.get("composition") or {}).items() if k != "inferences"},
            "inferences": (report.confidence.get("composition") or {}).get("inferences", []),
            "persuasion_by_rejection": report.confidence.get("persuasion_by_rejection"),
            "kind_figures": {k: {"figure": f, "reason": why, **({"open": True} if k in _judge.OPEN_FIGURE_ROWS else {})}
                             for k, (f, why) in _judge.KIND_FIGURE.items()},
        }
        if program:
            cert["program"] = {"file": Path(program).name,
                               "sha256": hashlib.sha256(Path(program).read_bytes()).hexdigest()}
        return cert

    # ---- output -----------------------------------------------------------
    def compile(self, *, level: str = "draft", force: bool = False, **gate) -> dict:
        """Produce the Lexpile document. Refuses if the response has errors at this level (``gate``:
        ``integrity_threshold=``, ``persuasion=``, ``enforce_estimate=``, as ``check``)."""
        from .compile import compile_response

        report = self.check(level, **gate)
        if not report.ok and not force:
            raise DoesNotCompile(report)
        return compile_response(self, report)

    def prose(self, writer=None, *, style: str | None = None, level: str = "draft", force: bool = False) -> str:
        """The response as text (``lexpile.patentprosecution.officeaction.prose``). With ``writer`` and ``style`` (a short guide or a sample text) a
        model rewrites the advocate's layer of each paragraph; code checks every locked span afterwards and keeps the
        template paragraph where one was altered (``render-altered-locked``). The rendering, with its findings, is
        kept as ``self.last_rendering`` (lane INFER)."""
        from .prose import prose as _prose
        return _prose(self, writer, style=style, level=level, force=force)

    def render(self, writer=None, *, style: str | None = None, level: str = "draft", force: bool = False):
        """Like ``prose``, returning the ``Rendering`` (paragraphs, locked spans, findings)."""
        from .prose import render as _render
        out = _render(self, writer, style=style, level=level, force=force)
        self.last_rendering = out
        return out

    def listing(self) -> str:
        """The strategy as a few readable lines."""
        lines = [f"strategy {self.name}"]
        for a in self.amendments:
            what = (f"+= claim {a.incorporate}" if a.incorporate is not None else
                    f"+= “{a.add}”" if a.add else "") + (f" -= “{a.delete}”" if a.delete else "")
            sup = f"   support {a.support.where}" if a.support else ""
            lines.append(f"  amend claim {a.claim} {what.strip()}{sup}")
        for rej in self.matter.rejections:
            mine = [a for r, a in self.attacks if r is rej]
            lines.append(f"  answer {rej.id} ({ground_phrase(rej)}, {refs_phrase(rej) or 'no references'}, "
                         f"{claims_phrase(rej.claims)})")
            for arg in mine:
                tgt = (f"map({arg.element.id})" if arg.target == "element" else
                       "rationale" if arg.target == "rationale" else
                       f"via amendment of claim {arg.amendment.claim}" if arg.target == "amendment" else
                       f"item {getattr(arg, 'item_id', None) or '(whole)'}")
                lines.append(f"    attack {tgt} by {type(arg).__name__}  [{len(arg.facts())} facts]")
            if not mine:
                lines.append("    (nothing)")
        return "\n".join(lines)


def _oa(page: str) -> str:
    return f"Office Action p. {page}" if page else "Office Action"


def flat_rebuttal(reb: Rebuts) -> list:
    from .facts import flat_facts

    return flat_facts(reb.facts)


STRUCTURAL_CHECKS = [
    ("rejection-unanswered", "every rejection, objection and item has an answer"),
    ("claim-still-rejected", "every rejected claim is reached by a valid argument or amendment"),
    ("scheme-does-not-fit-ground", "each argument is of a kind that answers its ground of rejection"),
    ("unclaimed-feature", "each argument relies only on limitations that are in the claims as they now read"),
    ("attacks-references-individually", "a combination is answered as a combination, not one reference alone"),
    ("wrong-reference", "each fact is about a reference the rejection applies"),
    ("no-mapping-to-attack", "a disputed mapping is one the examiner actually made"),
    ("reference-not-of-record", "nothing is cited from outside the record"),
    ("quote-not-found", "every quotation appears where it is cited"),
    ("not-supported", "no fact was rejected by the judge"),
    ("insufficient-argument", "no argument was found insufficient by the judge"),
    ("irrelevant-fact", "every fact bears on what it is used against"),
    ("already-answered", "an argument the examiner already answered engages the examiner's reply"),
    ("amendment-unsupported", "every amendment cites support in the application as filed"),
    ("bad-incorporation", "a claim pulled up depends from the claim it is pulled into"),
    ("intervening-limitations-missing", "a claim pulled up carries every intervening claim's limitations"),
    ("bad-dependency-order", "no claim depends from itself or from a later claim"),
    ("multiple-dependency", "no multiple dependency is introduced"),
    ("depends-on-cancelled", "no claim depends from a cancelled claim"),
    ("depends-on-missing", "no claim depends from a claim that does not exist"),
    ("unknown-item", "each answer to a non-art ground names an item the examiner raised"),
    ("forbidden-statement", "no sentence characterizes claim scope or suggests an interview"),
    ("does-not-compile", "the strategy ran without a fact or argument failing"),
]


# ----------------------------------------------------- checks on the action
def audit_matter(m: Matter) -> list[Issue]:
    """Checks on the record and the office action themselves, before any response."""
    out: list[Issue] = []
    for n, c in m.claims.items():
        if c.depends_on is not None and c.depends_on not in m.claims:
            out.append(Issue("bad-dependency", "error", f"claim {n} depends from missing claim {c.depends_on}"))
        if c.status is not None and c.status not in CLAIM_STATUSES:
            out.append(Issue("bad-claim-status", "error", f"claim {n} has status {c.status!r}; expected one of "
                                                          f"{', '.join(CLAIM_STATUSES)}"))
        if c.status in ("allowed", "objected-allowable", "cancelled", "withdrawn") and any(
                n in r.claims for r in m.rejections if r.ground not in ("objection",)):
            out.append(Issue("claim-status-conflict", "warning",
                             f"claim {n} is recorded as {c.status} but is listed in a rejection"))
        for e in c.elements:
            if e.text.lower() not in c.text.lower():
                out.append(Issue("element-not-in-claim", "error",
                                 f"element {e.id} “{e.text}” is not the wording of claim {n}"))
    for ref in m.references.values():
        if ref.language and ref.language.lower() not in ("en", "eng", "english") and ref.translation is None:
            out.append(Issue("no-translation", "info", f"{ref.short} is in {ref.language} and no translation is "
                                                       f"loaded; quotations will be checked against the original"))
    known_args = {a.id for _, a in m.prior_arguments()}
    for x in m.replies():
        if x.answers not in known_args:
            out.append(Issue("reply-to-unknown-argument", "error",
                             f"an examiner reply answers argument {x.answers!r}, which is not in prior_rounds"))
    for rnd, a in m.prior_arguments():
        if not m.replies(a.id):
            out.append(Issue("examiner-did-not-answer", "info",
                             f"round {rnd}: no examiner reply is recorded for argument {a.id} ({a.summary[:60]})"))
    for rej in m.rejections:
        if rej.ground not in GROUNDS:
            out.append(Issue("unknown-ground", "error", f"ground {rej.ground!r}; expected one of {', '.join(GROUNDS)}",
                             rej.id))
        for c, b in rej.by_reference.items():
            if b not in m.claims or c not in m.claims:
                out.append(Issue("bad-by-reference", "error", f"claim {c} is said to be rejected as claim {b}, "
                                                              f"which is not in the claim set", rej.id))
        for it in rej.items:
            stray = [c for c in it.claims if rej.claims and c not in rej.claims]
            if stray:
                out.append(Issue("item-outside-rejection", "warning",
                                 f"item {it.id} names {claims_phrase(stray)}, which the rejection does not list", rej.id))
        for mp in rej.mappings:
            if mp.reference not in rej.all_references and mp.reference.kind not in ("office_action", "application"):
                out.append(Issue("mapping-outside-rejection", "warning",
                                 f"element {mp.element.id} is mapped to {mp.reference.short}, "
                                 f"which the rejection does not apply", rej.id))
            for f in mp.features:
                if f.kind not in FEATURE_KINDS:
                    out.append(Issue("bad-feature-kind", "error", f"element {mp.element.id}: feature kind {f.kind!r}",
                                     rej.id))
                figs = [k for k in (f.keys or []) if k.startswith("Fig. ")]
                if f.kind == "figure" and figs and mp.reference.figure_names and not set(figs) <= set(mp.reference.figure_names):
                    out.append(Issue("figure-not-of-record", "warning",
                                     f"element {mp.element.id} is mapped to {f.where}, which is not among "
                                     f"{mp.reference.short}'s figures", rej.id))
            if mp.unmapped_part:
                if normalize(mp.unmapped_part) not in normalize(mp.element.text):
                    out.append(Issue("unmapped-part-not-in-element", "error",
                                     f"“{mp.unmapped_part}” is not a slice of element {mp.element.id}", rej.id))
                elif mp.scope_unclear:
                    out.append(Issue("partly-mapped", "info",
                                     f"“{mp.unmapped_part}” in element {mp.element.id} is not mapped on its own; the "
                                     f"examiner's pinpoint for several clauses may cover it", rej.id))
                else:
                    out.append(Issue("partly-mapped", "info",
                                     f"the action maps nothing to “{mp.unmapped_part}” in element {mp.element.id}",
                                     rej.id))
        need: dict = {}
        for c in rej.claims:
            if c not in m.claims:
                out.append(Issue("unknown-claim", "error", f"claim {c} is not in the claim set", rej.id))
                continue
            if rej.ground not in MAPPED_GROUNDS:
                continue
            if c in rej.by_reference:
                out.append(Issue("mapped-by-reference", "info", f"claim {c} is rejected on the same grounds as "
                                                                f"claim {rej.by_reference[c]}", rej.id))
                continue
            for n in [c] + m.ancestors(c):
                for e in m.claims[n].elements:
                    if rej.mapping(e) is None:
                        need.setdefault(e, []).append(c)
        for e, cs in need.items():
            if rej.mappings_for(e):
                if rej.ground == "103" and rej.rationale_for(e.claim, m.ancestors(e.claim)) is not None:
                    out.append(Issue("conceded-supplied-by-rationale", "info",
                                     f"the examiner concedes the references lack element {e.id} “{e.text}” and relies "
                                     f"on the stated reason to supply it ({claims_phrase(cs)})", rej.id))
                else:
                    out.append(Issue("conceded-unmapped", "warning",
                                     f"the examiner concedes the references lack element {e.id} “{e.text}” and maps "
                                     f"no other reference to it ({claims_phrase(cs)})", rej.id))
            else:
                out.append(Issue("unmapped-element", "info",
                                 f"the action maps nothing to element {e.id} “{e.text}” ({claims_phrase(cs)})", rej.id))
        if rej.ground == "103" and len(rej.all_references) > 1 and rej.the_rationale is None:
            out.append(Issue("no-rationale-recorded", "info",
                             "no reason to combine is recorded for this rejection", rej.id))
        if rej.stated_claims and sorted(rej.stated_claims) != sorted(rej.claims):
            out.append(Issue("stated-claims-differ", "info",
                             f"the heading names {claims_phrase(rej.stated_claims)}; the body treats "
                             f"{claims_phrase(rej.claims)}", rej.id))
        if m.effective_filing_date:
            for r in rej.all_references:
                if r.kind in ("office_action", "application", "patent_claims", "claims"):
                    continue
                if r.date and r.date >= m.effective_filing_date:
                    out.append(Issue("reference-date", "warning",
                                     f"{r.short} is dated {r.date}, not before the effective filing date "
                                     f"{m.effective_filing_date}; check whether it qualifies as prior art", rej.id))
    return out


# ----------------------------------------------------- survey of the action
@dataclass(eq=False)
class SurveyResult:
    """One examiner position put to the judge by ``Matter.survey()``."""

    rejection: Rejection
    kind: str  # "mapping" | "rationale-findings"
    holds: bool | None  # True: the examiner's position holds; None: not judged
    reason: str
    mapping: object = None
    key: str | None = None
    code: str = ""  # lane FIG2: "bare-figure-mapping" (code-found, no judgment)
    severity: str = ""
    action: object = None  # the office action Reference, for the designation argument

    def candidate(self):
        """A ready-built argument for r.attack(), when the judge disputes a mapping, or (lane FIG2) the designation
        argument for a bare figure mapping. Built on demand."""
        if self.kind == "bare-figure-mapping":
            if self.action is None:
                return None
            e = self.mapping.element
            # the pack scheme prima-facie-case-not-made, its side premise an absence over the office action, its rules
            # 37 CFR 1.104(c)(2) in two sentences (particular-part, pertinence-explained), quoted, never paraphrased
            return PrimaFacieNotMade(e, Recites(e), NoPartDesignated(self.action, self.rejection, e),
                                     rules=("particular-part", "pertinence-explained"))
        if self.kind != "mapping" or self.holds is not False:
            return None
        mp, rej = self.mapping, self.rejection
        e, ref = mp.element, mp.reference
        with _judge.lenient():
            if rej.ground == "102":
                passage = ref.passage(mp.where)
                cite = ref.cite(passage, mp.where) if passage else ref.at(mp.where)
                return Mischaracterized(e, Teaches(cite, f"{ref.short} at {mp.where} describes {mp.feature or 'what it says'}, "
                                                         f"not “{e.text}” ({self.reason})"))
            if rej.ground == "103":
                return MissingLimitation(e, [Absent(r, f"“{e.text}”") for r in rej.all_references
                                             if r not in rej.conceded(e)])
        return None


def survey_matter(m: Matter) -> list[SurveyResult]:
    out: list[SurveyResult] = []
    action = next((r for r in m.references.values() if getattr(r, "kind", "") == "office_action"), None)
    for rej in m.rejections:
        bare_seen = set()
        for mp in rej.mappings:
            if mp.acknowledged_missing:
                continue
            if mp.element.id not in bare_seen and rej.ground in ("102", "103"):  # lane FIG2: code only, no judgment
                bare_seen.add(mp.element.id)
                got = bare_figure_mapping(rej, mp.element)
                if got:
                    out.append(SurveyResult(
                        rej, "bare-figure-mapping", None,
                        f"{rej.id} {mp.element.id}: the examiner mapped “{mp.element.text[:120]}” to "
                        f"{join_names(got[0])} and named no reference numeral (“{got[1][:160]}”); candidate: the "
                        f"designation argument (37 CFR 1.104(c)(2), scheme prima-facie-case-not-made)",
                        mp, None, "bare-figure-mapping", "info", action))
            for f in mp.features or [None]:
                where = f.where if f else mp.where
                text_keys = [k for k in (f.keys if f else []) if not k.startswith("Fig. ")]
                if text_keys:  # the record's keys the loader resolved (ET1 #1)
                    passage = mp.reference.passage(text_keys)
                elif f is not None and f.keys:  # a figure only: the passages naming the numeral, below
                    passage = None
                else:
                    passage = mp.reference.passage(where) if where else None
                if passage is None and where and not (f is not None and f.keys and not text_keys):
                    parts = mp.reference.cited(where)
                    passage = "\n".join(f"[{mp.reference.short}, {k}] {v}" for k, v in parts) or None
                feature = (f.feature if f else mp.feature) or ""
                if passage is None:  # no text at the pinpoint: the passages that name the examiner's numeral
                    nums = re.findall(r"(?<![\w.])(\d{1,4}[a-z]?)(?![\w.]|\.\d)", feature)
                    hits = [h for n in nums[:2] for h in mp.reference.mentions(n, 2)]
                    hits = list(dict.fromkeys(hits))[:3]
                    if hits:
                        fig = mp.reference.figure_description(where) if where else None
                        passage = "\n".join(f"[{mp.reference.short}, {k}] {v}" for k, v in ([fig] if fig else []) + hits)
                        where = (f"{where}; " if where else "") + "no text pinpoint given: passages naming " + ", ".join(nums[:2])
                fig_keys = [k for k in (f.keys if f else []) if k.startswith("Fig. ")]
                imgs = (mp.reference.figure_images(fig_keys) if f is not None and fig_keys and not text_keys
                        and not f.unresolved and getattr(_judge.config.judge, "sees_images", False) else None)
                if imgs:  # lane FIGURE: a figure-only mapping is put to the figure judge with the sheets
                    nums = re.findall(r"(?<![\w.])(\d{1,4}[a-z]?)(?![\w.]|\.\d)", feature)
                    tied = [f"THE TEXT TIES TO {k}: " + "; ".join(f"{x['name']} {x['numeral']} ({x['where']})"
                                                                 for x in (mp.reference.figure(k) or {}).get("numerals", [])[:20])
                            for k in fig_keys if (mp.reference.figure(k) or {}).get("numerals")]
                    q = _judge.Question(
                        "figure", f"{mp.reference.short} {', '.join(fig_keys)} shows “{mp.element.text}” as the examiner's "
                                  f"feature ({feature or '-'})",
                        NLJ.join([f"LIMITATION: {mp.element.text}", f"EXAMINER'S FEATURE: {feature or '-'}"]
                                 + ([f"EXAMINER'S WORDS: {mp.examiner_words}"] if mp.examiner_words else []) + tied
                                 + ([f"PASSAGES [{mp.reference.short}, {where}]: {passage}"] if passage else [])),
                        _judge.FIGURE_RUBRIC + ((f"The examiner's feature relies on numeral(s) {', '.join(nums)}.",)
                                                if nums else ()),
                        f"survey {rej.id} {mp.element.id} {', '.join(fig_keys)}", images=imgs)
                    v = _judge.ask(q)
                    undet = v is not None and _judge.figure_value(v) in _judge.FIGURE_VALUES_UNDETERMINED
                    out.append(SurveyResult(rej, "mapping", None if v is None or undet else v.ok,
                                            "not judged" if v is None else ("cannot tell from the sheets: " + v.reason
                                                                            if undet else v.reason),
                                            mp, _judge.config.last_key if v else None))
                    continue
                if passage is None:
                    out.append(SurveyResult(rej, "mapping", None, f"no passage loaded for {mp.reference.short} {where}"
                                       + (" (a figure; needs a figure judgment)" if f and f.kind == "figure" else ""), mp))
                    continue
                q = _judge.Question("mapping", f"{mp.reference.short}'s {(f.feature if f else mp.feature) or 'passage'} "
                                               f"discloses “{mp.element.text}”",
                                    f"LIMITATION: {mp.element.text}\nEXAMINER'S FEATURE: {(f.feature if f else mp.feature) or '-'}"
                                    + (f"\nEXAMINER'S WORDS: {mp.examiner_words}" if mp.examiner_words else "")
                                    + f"\nPASSAGE [{mp.reference.short}, {where}]: {passage}", (),
                                    f"survey {rej.id} {mp.element.id}")
                v = _judge.ask(q)
                out.append(SurveyResult(rej, "mapping", None if v is None else v.ok,
                                   "not judged" if v is None else v.reason, mp, _judge.config.last_key if v else None))
        from .rules import RATIONALE_FINDINGS
        for rat in rej.all_rationales:
            # two questions (D.3): which MPEP 2143 rationale the reason relies on, then whether it states that
            # rationale's findings, listed as the points to test
            reason = f"[{_oa(rat.oa_page or rej.oa_page)}, examiner's reason to combine] {rat.text}"
            kq = _judge.Question("rationale-kind", "", reason + NLJ + "THE MPEP 2143 RATIONALES:" + NLJ + NLJ.join(
                f"{k}. {x['name']}" for k, x in RATIONALE_FINDINGS.items()), (), f"survey {rej.id} rationale kind")
            kv = _judge.ask(kq)
            kkey = _judge.config.last_key
            letter = getattr(kv, "value", "") if kv is not None and kv.ok else ""
            if letter not in RATIONALE_FINDINGS:  # judged "none": the reason follows no 2143 rationale (holds False);
                # an answer of true with no letter is malformed: not judged
                holds = None if kv is None or kv.ok else False
                out.append(SurveyResult(rej, "rationale-findings", holds,
                                        "not judged" if kv is None else f"no MPEP 2143 rationale identified: {kv.reason}"
                                        if not kv.ok else "the rationale-kind answer named no rationale letter",
                                        None, kkey if kv else None))
                continue
            q = _judge.Question("rationale-findings", "", reason, tuple(RATIONALE_FINDINGS[letter]["findings"]),
                                f"survey {rej.id} rationale {letter}")
            v = _judge.ask(q)
            out.append(SurveyResult(rej, "rationale-findings", None if v is None else v.ok,
                               "not judged" if v is None else v.reason, None, _judge.config.last_key if v else None))
    return out


# ------------------------------------------------- allowable claims, pull-ups
def rejected_pull_up_options(m: Matter, limit: int = 12) -> list[dict]:
    """Lane INFER (drafter friction 8): the pull-up candidates a first action with no allowable claim leaves: each
    REJECTED dependent claim of a rejected independent claim, with how the examiner mapped its own limitations
    (unmapped, mapped to a figure alone, or mapped). These are not compiled options: each needs its own argument
    against the examiner's mapping of that dependent (``needs_argument`` is always True). Ordered by the share of
    its own limitations the examiner left unmapped or mapped to a figure alone, the weakest mapping first."""
    art = [r for r in m.rejections if r.art]
    out = []
    for n in sorted(m.claims):
        c = m.claims[n]
        if c.depends_on is None or m.claim_status(n) != "rejected":
            continue
        rejs = [r for r in art if n in r.claims]
        ancestors = m.ancestors(n)
        root = ancestors[-1] if ancestors else None
        if not rejs or root is None or not any(root in r.claims for r in art):
            continue
        rows = []
        for e in c.elements:
            mps = [mp for r in rejs for mp in r.mappings_for(e) if not mp.acknowledged_missing]
            keys = [k for mp in mps for f in mp.features for k in (f.keys or [])]
            how = ("unmapped" if not mps else
                   "figure only" if keys and all(k.startswith("Fig. ") for k in keys) else "mapped")
            rows.append({"element": e.id, "text": e.text, "mapping": how,
                         "where": "; ".join(dict.fromkeys(mp.where for mp in mps if mp.where))})
        weak = sum(1 for x in rows if x["mapping"] != "mapped")
        out.append({"claim": n, "into": root, "intervening": [x for x in reversed(ancestors[:-1])],
                    "rejections": [r.id for r in rejs], "elements": rows,
                    "weak_share": round(weak / len(rows), 2) if rows else 0.0, "needs_argument": True,
                    "note": f"claim {n} is rejected: pulling it into claim {root} needs an argument against the "
                            f"examiner's mapping of its own limitations in {', '.join(r.id for r in rejs)}"})
    out.sort(key=lambda x: (-x["weak_share"], x["claim"]))
    return out[:limit]


def pull_up_options(m: Matter, limit: int = 12, only_compiling: bool = True) -> list[Response]:
    """Every way of pulling the allowable dependent claims up into their rejected base claims.

    For each rejected independent claim, one objected-allowable descendant is
    taken in (with every intervening claim); an independent claim with none is
    left as it is. Each option is a Response, answered by ByAmendment on the
    examiner's own indication of allowability. Only options that compile at the
    draft level are returned, unless ``only_compiling=False`` (an option leaves
    other grounds, such as a 112 rejection, for the author to answer).
    """
    import itertools

    allowable = [n for n in m.allowable() if m.claim_status(n) == "objected-allowable" and m.claims[n].depends_on]
    art = [r for r in m.rejections if r.art]
    rejected_roots = sorted({c for r in art for c in r.claims if c in m.claims and m.claims[c].depends_on is None})
    choices = []
    for root in rejected_roots:
        mine = [n for n in allowable if root in m.ancestors(n)]
        choices.append([(root, n) for n in mine] + [(root, None)])
    out: list[Response] = []
    for combo in itertools.product(*choices):
        picks = [(root, n) for root, n in combo if n is not None]
        if not picks:
            continue
        name = "pull_up_" + "_".join(f"{n}_into_{root}" for root, n in picks)
        resp = Response(m, name)
        for root, n in picks:
            chain = list(reversed(m.ancestors(n)))  # root first
            between = chain[chain.index(root) + 1:]
            ack = ExaminerSays(f"claim {n} would be allowable if rewritten in independent form including all of the "
                               f"limitations of the base claim and any intervening claims", m.claims[n].oa_page)
            ack.from_record = ("objected-allowable", n)  # lane SAYFIX: the record's words, checked by examiner_said
            last = None
            for x in between + [n]:
                last = resp.amend(root, incorporate=x)
            for rej in art:
                if root in rej.claims or any(x in rej.claims for x in between + [n]):
                    resp.attack(rej, ByAmendment(last, acknowledged=ack))
        if only_compiling and not resp.check().ok:
            continue
        out.append(resp)
        if len(out) >= limit:
            break
    return out
