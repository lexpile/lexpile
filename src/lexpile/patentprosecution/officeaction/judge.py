"""The judge: a model that decides the questions code cannot.

Three kinds of question are put to it:

- ``supports``   does this passage support this statement?
- ``absent``     is it right that this reference does not disclose this?
- ``sufficient`` do these premises make out this kind of argument?

A judge is any callable that takes a ``Question`` and returns a ``Verdict``.
None is installed by default, so nothing is judged until you call ``use_judge``.
Verdicts are cached by the content of the question, so a strategy that reuses a
fact does not pay for it twice, and re-running a script gives the same answer.

A passing verdict never means more than "a model thought so": compiled
documents record it as ``hunch``.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable

PROMPT_VERSION = "patents-judge/0.2"

# Every kind of question the library puts to a judge. The names are an interface:
# adapters, caches and track records are keyed on them. For every kind, ok=True
# means "the response's position holds" (for the survey kinds: "the examiner's
# position holds"), so a false accept is always a pass that should not have passed.
# kind -> the instruction line that opens the prompt. A line names only the blocks the prompt has
# (STATEMENT, TEXT, POINTS TO TEST); lane RULES proposal D.3, applied 8 Dec 2026 (0.2).
KINDS: dict[str, str] = {
    # lane CONF (operator 8 Dec 2026: "if it is pretty close, then it should still compile. The attorney is an
    # advocate"): reworded under its own version (KIND_VERSION); the 0.2 line is kept in KINDS_0_2 for the old hash
    "supports": "Does the TEXT support the STATEMENT? The author is an advocate: a fair restatement close to the TEXT "
                "passes. Answer false only if the STATEMENT says something the TEXT does not say, or contradicts it.",
    "absent": "Is the STATEMENT right that the TEXT does not disclose this? A synonym or a description in other "
              "words counts as disclosure.",
    "sufficient": "Given the RULE and the PREMISES in the TEXT, does the STATEMENT follow? Answer false if any point "
                  "listed shows that it does not.",
    "matches": "Does the STATEMENT say only what the TEXT supports? Answer false if it adds to it or drops a "
               "qualification.",
    "restates": "Does the STATEMENT say what the TEXT says, no more and no less? Answer false if it adds, drops or "
                "changes a point.",
    # lane FIG2: three answers kept apart (operator, 8 Dec 2026: "keep it AI judged"); reworded under its own version
    "figure": "Do the attached sheet(s) show what the STATEMENT says? Value \"shown\", \"not-shown\", or "
              "\"cannot-tell\" if the sheet(s) do not settle it. If no image is attached, answer false.",
    "relevant": "Does the fact in the STATEMENT bear on the limitation or reasoning in the TEXT? Answer false if it is "
                "about something else.",
    "combination": "Does the argument in the TEXT answer the combination the examiner proposed, and not each reference "
                   "taken alone?",
    "absence-hit": "Given the TEXT, is the STATEMENT still right that this is not disclosed? Answer false if the TEXT "
                   "discloses it in these or other words.",
    "claimed": "Does the argument in the TEXT rely only on what the limitation recites, with the limitations it "
               "inherits? Answer false if it needs a feature they do not recite.",
    "same-passage": "Do the two passages in the TEXT concern the same disclosure, so that the second answers what the "
                    "examiner cited?",
    "rationale-gap": "Is the examiner's reason in the TEXT missing the finding the STATEMENT says is missing? Answer "
                     "false if the reason states it in any words.",
    "described": "Does the TEXT, from the application as filed, describe everything the added claim words recite? "
                 "Answer false if any added word has no basis in it.",
    "differs": "Do the added claim words differ in substance from what the examiner already found, as listed in the "
               "TEXT? Answer false if they restate a mapped feature.",
    "engages": "Does the new argument in the TEXT answer the examiner's reply? Answer false if it repeats the earlier "
               "argument.",
    "corresponds": "Do the limitations of the two claims in the TEXT correspond one to one, in order? Answer false if "
                   "either claim has a limitation the other lacks.",
    "cures": "Does the change in the TEXT remove what the examiner's item objects to? Answer false if any part of the "
             "item is left.",
    "mapping": "Does the passage in the TEXT disclose the limitation as the examiner mapped it?",
    "rationale-kind": "Which MPEP 2143 rationale (A to G) does the examiner's reason in the TEXT rely on? Give its "
                      "letter as value, or none; answer true if one is identified.",
    "rationale-findings": "Does the examiner's reason in the TEXT state every finding listed?",
    "guard": "Is the sentence in the TEXT free of every fault listed? Answer false if it has any.",
    # lane FIXES (operator ruling, 8 Dec 2026: claim construction only by verbatim definition)
    "defines": "Do the QUOTED words in the TEXT state what the term in the STATEMENT means? Answer false if they "
               "give an example, an embodiment, or what the term may include or may be.",
    # lane INFER (operator, 8 Dec 2026: the Inference node is the only place an author writes a sentence of argument)
    "follows": "Do the PREMISES in the TEXT, as quoted, support the STATEMENT as a reasonable inference? Value "
               "\"restates\" if the STATEMENT only repeats a premise, \"follows\" if it is a reasonable inference from "
               "them, \"does-not-follow\" otherwise. Answer false only for \"does-not-follow\".",
    # lane EXEG (grounding a draft's unquoted statement): the words it rests on, copied; code checks them verbatim
    "anchor": "Which words of the TEXT carry the STATEMENT? Copy one continuous span exactly, character for character, "
              "as value, as short as carries it; a span from a passage you looked up counts. Value \"none\", ok false, "
              "if none carry it.",
}
# Kinds added after their prompt version was pinned, each with its own version tag: a new kind rewords no existing
# question, so the cached verdicts of every other kind keep their keys (lane FIXES). Each added line is pinned by
# its own sha256 (KIND_SHA256); KINDS_SHA256 covers the other kinds.
KIND_VERSION: dict[str, str] = {"defines": "patents-judge/0.2+defines.1",
                                "follows": "patents-judge/0.2+follows.1",  # lane INFER
                                # lane CONF: the guard's line is unchanged; its points to test (response.GUARD_RUBRIC)
                                # gained the fault of characterizing the applicant's own specification
                                # guard.3: the same point widened to every document of record (operator: "We
                                # should always be quoting"); guard.2 was asked once live (18411942), now stale
                                "guard": "patents-judge/0.2+guard.4",  # lane INFER: own-document point narrowed; owners shown
                                "supports": "patents-judge/0.2+supports.2",  # lane CONF: the advocate standard
                                "figure": "patents-judge/0.2+figure.2",  # lane FIG2: shown / not-shown / cannot-tell
                                "anchor": "patents-judge/0.2+anchor.1"}  # lane EXEG: the words a statement rests on
KIND_SHA256: dict[str, str] = {"defines": "b8ef66212ebd3f2d2ca7feaa1ebf890a6e7c4303f55fe68a027d21145943ceee",
                               "follows": "afcdba369600bcad91d7a98425d6911c49801a189b98e490362bbe4187211e80",
                               "guard": "57339ab12013fb5d8abe841743374518e7b1a7a60fd01d19efdd1b71879d9aca",
                               "supports": "c70fe818b525fa6e69187857af624a81706f9f563a2f487c99f017ab8df2605d",
                               "figure": "de6147c66e19cf725bd73042b262d4add6e483ced7984bd14e2e247b962bc1e3",
                               "anchor": "32b1119b32bd0a61252a14329ceb5a422785ebe6cf6b45998e103bb1aebedd56"}
# Kinds ADDED after PROMPT_VERSION was pinned (their lines are outside KINDS_SHA256). A kind in KIND_VERSION but not
# here (the guard) keeps its unchanged line inside the 0.2 hash; only its version tag, and so its keys, moved.
ADDED_KINDS: tuple[str, ...] = ("defines", "follows", "anchor")
# Kinds whose value is free text, not one of a fixed set (lane EXEG: the anchor's copied words, or "none").
FREE_VALUE_KINDS: dict[str, str] = {"anchor": "the exact words copied from the TEXT, or none"}
# Kinds REWORDED after 0.2 was pinned, under their own version: their 0.2 line stays here so the 0.2 hash still
# covers what 0.2 asked, and the new line is pinned in KIND_SHA256.
KINDS_0_2: dict[str, str] = {
    "supports": "Does the TEXT support the STATEMENT? Answer false if the STATEMENT says more than the TEXT does.",
    "figure": "Does the figure show what the STATEMENT says? If no image is attached, answer false."}

# Which of the two confidence figures each kind counts toward (operator ruling, 8 Dec 2026: "a confidence that all
# citations are good and that we did not characterize our own specification or claims", and "the confidence that the
# arguments will actually carry the day"; never multiplied together). kind -> (figure, one-line reason). Rows the
# operator may want to overrule are in OPEN_FIGURE_ROWS and lanes/CONF/NOTES-CONF.md.
INTEGRITY, PERSUASION = "integrity", "persuasion"
KIND_FIGURE: dict[str, tuple[str, str]] = {
    "supports": (INTEGRITY, "checks our statement against the passage cited for it"),
    "absent": (INTEGRITY, "checks our statement that a reference lacks something against the reference's text"),
    "absence-hit": (INTEGRITY, "rechecks an absence against the text where a search term was found"),
    "figure": (INTEGRITY, "checks what we say a drawing shows against the sheet"),
    "matches": (INTEGRITY, "checks that the author's sentence says no more than its premises: prose says what the program says"),
    "restates": (INTEGRITY, "checks that the code read from a draft says what the draft says"),
    "described": (INTEGRITY, "checks amendment support in the application as filed (no new matter)"),
    "guard": (INTEGRITY, "no sentence characterizes our claims or specification, suggests an interview, or calls a claim element conventional"),
    "defines": (INTEGRITY, "checks that quoted words of our specification are a definition, so no construction is ours"),
    "same-passage": (INTEGRITY, "checks a fact about the record: our passage is the one the examiner cited (open row)"),
    "sufficient": (PERSUASION, "whether the premises make out the argument: what the examiner must be persuaded of"),
    "follows": (PERSUASION, "whether the quoted premises support the author's one conclusion sentence: where attorney argument concentrates"),
    "combination": (PERSUASION, "whether the argument meets the combination as proposed, a legal sufficiency question"),
    "rationale-gap": (PERSUASION, "whether a gap in the examiner's reason is shown; reads the action, but the point is argument (open row)"),
    "claimed": (PERSUASION, "whether the argument rests only on recited features, a sufficiency test the examiner applies (open row)"),
    "differs": (PERSUASION, "whether added words differ in substance from what was found: the amendment's force"),
    "engages": (PERSUASION, "whether a new argument answers the examiner's reply"),
    "cures": (PERSUASION, "whether a change removes what the item objects to: the examiner decides"),
    "relevant": (PERSUASION, "whether a true fact bears on the point it is used against"),
    "corresponds": (PERSUASION, "whether an argument reaches a parallel claim; reads two claims, but decides reach (open row)"),
    "mapping": (PERSUASION, "survey: whether the examiner's mapping holds, the very question an argument puts (open row)"),
    "rationale-kind": (PERSUASION, "survey: classifies the examiner's reason, feeding rationale-gap"),
    "rationale-findings": (PERSUASION, "survey: whether the examiner's reason states its findings, a note toward argument"),
    "anchor": (INTEGRITY, "grounds a draft's unquoted statement in the words of the cited passage (verified by code; the statement is then judged by supports)"),
}
OPEN_FIGURE_ROWS: tuple[str, ...] = ("same-passage", "rationale-gap", "claimed", "corresponds", "mapping")


def figure_of(kind: str | None) -> str:
    """The confidence figure a judge kind counts toward (integrity or persuasion)."""
    return KIND_FIGURE[kind][0] if kind in KIND_FIGURE else INTEGRITY
# The kinds whose answer carries a value as well as ok (a classification), and the values allowed.
VALUE_KINDS: dict[str, tuple[str, ...]] = {"rationale-kind": ("A", "B", "C", "D", "E", "F", "G", "none"),
                                           # lane FIGURE: ok is true only for "shown"; "beyond-drawing" is a
                                           # statement no drawing can bear out (material, function, motion, size)
                                           # lane FIG2: "cannot-tell" (the sheets do not settle it) is neither a
                                           # pass nor a refusal: the reading is undetermined, never an integrity error
                                           "figure": ("shown", "not-shown", "cannot-tell", "beyond-drawing"),
                                           # lane INFER: ok is false only for "does-not-follow"; "restates" is a pass
                                           # the report flags (inference-restates-premise: use the fact itself)
                                           "follows": ("follows", "restates", "does-not-follow")}
# The points every figure question tests, as structure (lane FIGURE; lessons of the composite pipeline's figure
# check: name the numerals, refuse what a drawing cannot show, count only what is on a sheet shown).
FIGURE_RUBRIC = (
    "Use only the sheet image(s) attached and the TEXT; read numerals and figure labels as printed. Each sheet is "
    "shown upright (its FIG. label reads normally) when its orientation is known.",
    "Answer false if a reference numeral the STATEMENT relies on cannot be found on the sheet(s) shown.",
    'Value "beyond-drawing" (ok false) if the STATEMENT asserts what a drawing cannot show: a material, a function '
    "or purpose, motion, or a dimension not drawn.",
    # lane FIG2: the value is about the STATEMENT as a whole (EMPIRICS row 6: "does not show X" read as about X)
    'The value is about the STATEMENT as a whole: "shown" (ok true) if the sheet(s) show the STATEMENT is right (for '
    'a statement that a figure lacks something, "shown" means the figure visibly lacks it); "not-shown" (ok false) if '
    'they show it is wrong; "cannot-tell" (ok false) if the sheet(s) and the TEXT do not settle it, for example '
    "because a part, a direction or the figure the STATEMENT depends on is not identified on the sheets shown.",
)
FIGURE_VALUES_UNDETERMINED = ("cannot-tell",)

# Lane OBJ (operator: "the checker has to write a reason (very brief, and the reason starts with "approve:" or
# "disapprove:" Then if this does not match with the indication, it is rechecked with an Opus."). The answer line of a
# question asked under the adapter's recheck switch; the kind lines are unchanged. "approve" means the answer is true.
LABELS = ("approve", "disapprove")
LABEL_FIRST_NOTE = ('\nWrite "reason" first: very brief, beginning "approve:" if your answer is true or "disapprove:" '
                    'if it is false; then give "ok".')


def label_of(reason) -> str | None:
    """The label a label-first reason begins with ("approve" or "disapprove"), read as a fixed prefix (code, no
    reading of meaning); None when it begins with neither."""
    if not isinstance(reason, str):
        return None
    head = reason.lstrip().lower()
    for lab in LABELS:
        if head.startswith(lab + ":"):
            return lab
    return None


def figure_value(v) -> str:
    """The value of a figure verdict, read so that ok and value never disagree: a model's "ok" with no value is
    "shown"; a refusal with no value "not-shown" (lane FIG2)."""
    val = (getattr(v, "value", "") or "").strip()
    if val in VALUE_KINDS["figure"]:
        return val
    return "shown" if getattr(v, "ok", False) else "not-shown"
# sha256 of KINDS for each prompt version: changing a line without a new PROMPT_VERSION fails a test, so a cached
# verdict never answers a reworded question.
KINDS_SHA256: dict[str, str] = {
    "patents-judge/0.2": "ca6c84d61c4243aa5efe9fc5451671630bda70af588a911a107c1a0dbccf4a39",
}


def kinds_sha() -> str:
    """sha256 of the kind lines under PROMPT_VERSION (the kinds added with their own version are left out)."""
    base = {k: KINDS_0_2.get(k, v) for k, v in KINDS.items() if k not in ADDED_KINDS}
    return hashlib.sha256(json.dumps(base, sort_keys=True).encode("utf-8")).hexdigest()


def kind_sha(kind: str) -> str:
    """sha256 of one kind's line (for the kinds in KIND_VERSION)."""
    return hashlib.sha256(KINDS[kind].encode("utf-8")).hexdigest()


def kind_version(kind: str) -> str:
    """The prompt version a question of this kind is keyed on."""
    return KIND_VERSION.get(kind, PROMPT_VERSION)


# What each kind may LOOK UP in the file history (Matter.record), beyond what it is
# shown. The shown text alone must already hold what a competent reader needs; a
# look-up is for the unusual case, and the judge is never required to ask.
# kind -> record kinds it may look up ("*": any document of the record).
LOOKUPS: dict[str, tuple[str, ...]] = {
    "supports": ("reference", "specification", "office_action"),   # the cited document
    "absent": ("reference", "drawings"), "absence-hit": ("reference",),  # the whole reference
    "figure": ("reference", "drawings", "specification"),
    "same-passage": ("reference",), "mapping": ("reference", "office_action"),
    "described": ("specification", "drawings", "claims_version"),    # the application as filed
    "differs": ("reference", "office_action"), "combination": ("office_action",),
    "engages": ("office_action", "response", "amendment", "claims_version"),
    "corresponds": ("claims_version",),
    "cures": ("office_action", "specification", "claims_version", "drawings"),
    "relevant": ("office_action",),
    "claimed": ("claims_version",), "rationale-gap": ("office_action",),
    "rationale-kind": ("office_action",), "rationale-findings": ("office_action",), "sufficient": ("*",),
    "matches": (), "restates": (), "guard": (),
    "defines": (),  # the term and the passage, nothing else
    "follows": (),  # the premises' sentences and the conclusion, nothing else (lane INFER)
    "anchor": ("reference", "office_action"),  # lane EXEG: given an index of the NAMED document only (exegize)
}
# Kinds bound to a pinpoint: a pass that needed a look-up of ANOTHER passage of the same
# document is "supported elsewhere" (cite the right place), not a pass.
PINPOINT_BOUND = ("supports", "same-passage", "described", "mapping")
LOOKUP_BOUND = 3  # look-ups a judge may make per question

# Whether a study has measured each kind. None has been measured yet (8 Dec 2026);
# see lanes/CORE/EMPIRICS-NEEDED.md. A record passed to use_judge(records=...) is
# what the numbers use; this table only says whether any study exists.
KINDS_MEASURED: dict[str, bool] = {k: False for k in KINDS}

# Placeholder error rates used for every kind with no measured record. These are
# ASSUMPTIONS with no evidence behind them, chosen only to be plain round numbers.
ASSUMED_FALSE_ACCEPT = 0.02
ASSUMED_FALSE_REJECT = 0.05
# Per-kind placeholders where a kind is thought harder than the rest. ASSUMPTIONS, not measurements: reading a
# drawing (kind "figure") is assumed to err more often than reading text (lane FIGURE, 8 Dec 2026).
ASSUMED_BY_KIND: dict[str, tuple[float, float]] = {"figure": (0.05, 0.10)}  # kind -> (false accept, false reject)


@dataclass(frozen=True)
class Question:
    kind: str  # one of KINDS
    statement: str  # what is being claimed
    shown: str  # the text the judge may rely on
    rubric: tuple[str, ...] = ()  # points to test, e.g. a scheme's critical questions
    label: str = ""  # where it came from, for the log
    lookups: tuple = ()  # index of what may be looked up (id, kind, date, title, pinpoints), not the text
    images: tuple = ()  # drawing sheets shown with the question: ((label, path, sha256), ...) (lane FIGURE)

    def key(self) -> str:
        """Content key, salted with the installed judge's name so two judges sharing a cache do not
        answer for each other (an unnamed judge keeps the old keys). Covers the look-up index."""
        parts = [kind_version(self.kind), self.kind, self.statement, self.shown, list(self.rubric)]
        if config.name:
            parts.append(config.name)
        routed = _routed(config.judge, self.kind)
        if routed is not None:  # lane EXEG: this kind goes to its own judge (adapters.with_measured); keyed on it
            parts.append("route " + (judge_identity(routed) or getattr(routed, "__name__", "judge")))
        else:
            jid = judge_identity(config.judge)
            if jid and jid not in config.name:  # the judge's own model and prompt version, always (REAL, ET1 #1)
                parts.append(jid)
        if self.lookups:
            parts.append([list(x) if isinstance(x, (list, tuple)) else x for x in self.lookups])
        if self.images:  # the images by content (not path), and the figure judge that reads them (lane FIGURE)
            parts.append(["images", [x[2] for x in self.images], getattr(config.judge, "figure_identity", "")])
        blob = json.dumps(parts)
        return hashlib.sha256(blob.encode()).hexdigest()[:16]

    def prompt(self, label_first: bool = False) -> str:
        """A plain prompt for a model. Adapters may build their own instead. A question whose statement is
        empty (the guard: the sentence is the TEXT) sends the text once.

        ``label_first`` (lane OBJ, the adapter's recheck switch): the same question line and blocks, but the answer
        is a very brief reason that begins "approve:" or "disapprove:", written BEFORE the verdict (JSON field
        order reason, then value if the kind has one, then ok). Only the answer line differs."""
        ask = KINDS[self.kind]
        rubric = "".join(f"\n- {r}" for r in self.rubric)
        values = VALUE_KINDS.get(self.kind)
        value = ('"value": "one of ' + ", ".join(values) + '"' if values else
                 '"value": "' + FREE_VALUE_KINDS[self.kind] + '"' if self.kind in FREE_VALUE_KINDS else "")
        if label_first:
            answer = ('{"reason": "approve: ... or disapprove: ... (very brief)", ' + (value + ", " if value else "")
                      + '"ok": true or false}' + LABEL_FIRST_NOTE)
        else:
            answer = ('{"ok": true or false, ' + (value + ", " if value else "") + '"reason": "one sentence"}')
        return (
            f"{ask}\n\n" + (f"STATEMENT:\n{self.statement}\n\n" if self.statement else "") + f"TEXT:\n{self.shown}\n"
            + (f"\nPOINTS TO TEST:{rubric}\n" if rubric else "")
            + f"\nAnswer with JSON: {answer}"
        )


@dataclass(frozen=True)
class Verdict:
    ok: bool
    reason: str = ""
    by: str = "judge"
    lookups: tuple = ()  # look-ups served while answering: ({"doc", "where", "returned"}, ...)
    value: str = ""  # the class chosen, for a classification kind (VALUE_KINDS)
    # lane OBJ: under the adapter's recheck switch, per read (model, raw label, ok, reason), whether label and ok
    # mismatched, whether it escalated and why, the escalation read, the final ok, and "judged" (False: not judged)
    recheck: object = field(default=None, compare=False, hash=False)


Judge =Callable[[Question], Verdict]


def upper_bound(failures: int, n: int, confidence: float = 0.95) -> float:
    """Exact (Clopper-Pearson) one-sided upper bound on a failure rate."""
    if n <= 0:
        return 1.0
    if failures >= n:
        return 1.0
    alpha = 1 - confidence

    def cdf(p):  # P(X <= failures) for X ~ Binomial(n, p)
        return sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(failures + 1))

    lo, hi = failures / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) > alpha else (lo, mid)
    return hi


@dataclass(frozen=True)
class TrackRecord:
    """How one kind of judgment has performed against human labels.

    ``accepted`` is how many verdicts of "ok" were labelled; ``false_accepts``
    is how many of those a person found wrong. A false accept is the error that
    matters: the judge passed something that should not have passed.
    """

    accepted: int
    false_accepts: int
    source: str = ""  # the study or label set, so it can be found again
    period: str = ""
    notes: str = ""  # how cases were chosen, known limits
    rejected: int = 0  # verdicts of "not ok" that were labelled
    false_rejects: int = 0  # of those, how many a person found were in fact correct

    @property
    def rate(self) -> float | None:
        return self.false_accepts / self.accepted if self.accepted else None

    @property
    def upper(self) -> float:
        """The false-accept rate could be this high (95% confidence)."""
        return upper_bound(self.false_accepts, self.accepted)

    @property
    def reject_rate(self) -> float | None:
        return self.false_rejects / self.rejected if self.rejected else None

    @property
    def reject_upper(self) -> float:
        """The false-reject rate could be this high (95% confidence)."""
        return upper_bound(self.false_rejects, self.rejected)

    def as_dict(self) -> dict:
        return {"accepted_and_labelled": self.accepted, "false_accepts": self.false_accepts,
                "false_accept_rate": self.rate, "upper_95": round(self.upper, 5),
                "rejected_and_labelled": self.rejected, "false_rejects": self.false_rejects,
                "false_reject_rate": self.reject_rate, "reject_upper_95": round(self.reject_upper, 5),
                "source": self.source, "period": self.period, "notes": self.notes}


@dataclass
class Config:
    judge: Judge | None = None
    strict: bool = True  # raise on a failed check; otherwise record it and carry on
    cache: dict[str, dict] = field(default_factory=dict)
    cache_path: Path | None = None
    log: list[dict] = field(default_factory=list)  # every verdict given this run
    name: str = ""  # which model and prompt the judge is
    records: dict[str, TrackRecord] = field(default_factory=dict)  # question kind -> its record
    require: float | None = None  # at the file level, the false-accept bound each kind must meet
    assume: dict[str, float] = field(default_factory=dict)  # kind -> assumed false-accept rate
    assume_reject: dict[str, float] = field(default_factory=dict)  # kind -> assumed false-reject rate
    joint_false_accept: dict[str, float] = field(default_factory=dict)  # kind -> a panel's joint miss rate (CONF)
    record: object = None  # a model.Record the judge may look things up in (None: no look-ups)
    bound: int = LOOKUP_BOUND
    last_key: str | None = None  # the key of the question ask() answered last (with its look-up index, if any)
    malformed: list = field(default_factory=list)  # questions whose judge returned no verdict (lane INFER): not judged
    use_measured: bool = True  # lane EXEG: apply the shipped measured records where the judge matches them
    no_lookup_kinds: frozenset = frozenset()  # kinds never offered look-ups
    lookups_for_measured: bool = False  # False: a kind whose measured record matches is asked as measured (no look-ups)
    only: frozenset | None = None  # lane EXEG: ask only these kinds; any other question is not judged
    recheck_log: list = field(default_factory=list)  # lane OBJ: one record per recheck-format verdict used this run
    last_not_judged: str = ""  # lane OBJ: why the question ask() answered last was not judged ("" if it was)
    # lane OBJ (part C): judgment key -> why it is taken at ASSUMED rates whatever record matches its kind (a question
    # asked outside the measured configuration, e.g. a statement judged against several cited places shown together)
    assumed_keys: dict = field(default_factory=dict)


config = Config()


def judge_identity(j) -> str:
    """"<model> <prompt version>" from a judge callable that carries them (adapters set .model and
    .prompt_version; a panel, .judges). Empty for a stub judge, which keeps a stable key."""
    if j is None:
        return ""
    subs = getattr(j, "judges", None)
    if subs:
        ids = [judge_identity(x) for x in subs]
        if all(ids):
            models = " + ".join(i.rsplit(" ", 1)[0] for i in ids)
            versions = sorted({i.rsplit(" ", 1)[1] for i in ids if " " in i})
            return f"{models} {'/'.join(versions)}".strip()
        return ""
    model, version = getattr(j, "model", None), getattr(j, "prompt_version", None)
    return f"{model} {version}" if isinstance(model, str) and isinstance(version, str) else ""


def _routed(j, kind: str | None):
    """The judge a router sends this kind to (``adapters.with_measured``: ``.routes``), or None."""
    routes = getattr(j, "routes", None)
    return routes.get(kind) if isinstance(routes, dict) and kind in routes else None


def judge_for(kind: str | None, j=None):
    """The judge that answers a question of this kind: the routed one, else the installed judge itself."""
    j = config.judge if j is None else j
    return _routed(j, kind) or j


# ------------------------------------------------------------------ measured rates (lane EXEG, Part 1)
# The empirics seat's planted-fault study (ET1 judge_expand, 2026-12-08), shipped as data. A record is used ONLY when
# the judge in use matches its configuration in every field: model, adapter prompt tag and system line, the kind's
# prompt version and line, one read (no panel), no look-ups offered, default effort. Anything else: assumed rates.
MEASURED_FILE = Path(__file__).parent / "data" / "measured-rates.json"


def load_measured(path: str | Path | None = None) -> dict:
    """The measured-rates file as a dict (``records``: one per model and kind)."""
    p = Path(path) if path else MEASURED_FILE
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"records": []}


MEASURED: dict = load_measured()


def judge_config(kind: str, j=None, *, lookups: bool | None = None) -> dict:
    """The configuration a question of this kind is asked under, in the fields a measured record names."""
    j = judge_for(kind, j)
    model = (getattr(j, "models", None) or {}).get(kind) or getattr(j, "model", None)
    subs = getattr(j, "judges", None)
    return {"model": model if isinstance(model, str) else None,
            "adapter_prompt": getattr(j, "prompt_version", None),
            "system_sha256": getattr(j, "system_sha256", None),
            "kind_version": kind_version(kind), "kind_sha256": kind_sha(kind) if kind in KINDS else None,
            "reads": len(subs) if subs else 1, "lookups": lookups_offered(kind) if lookups is None else lookups,
            "effort": getattr(j, "effort", None)}


def measured_record(kind: str, j=None, *, ignore_lookups: bool = False) -> dict | None:
    """The shipped measured record that applies to the judge in use for this kind, or None."""
    if not config.use_measured and j is None:
        return None
    j0 = config.judge if j is None else j
    if j0 is None:
        return None
    have = judge_config(kind, j0, lookups=False if ignore_lookups else None)
    for rec in MEASURED.get("records", []):
        want = rec.get("configuration") or {}
        if rec.get("kind") == kind and all(have.get(k) == v for k, v in want.items()):
            return rec
    return None


def measured_mismatch(kind: str, j=None) -> str:
    """Why no shipped record applies (for the report), or "" when one does."""
    j0 = config.judge if j is None else j
    if j0 is None:
        return "no judge installed"
    have = judge_config(kind, j0)
    recs = [r for r in MEASURED.get("records", []) if r.get("kind") == kind]
    if not recs:
        return f"no study of '{kind}'"
    best = min(recs, key=lambda r: sum(have.get(k) != v for k, v in (r.get("configuration") or {}).items()))
    off = [f"{k} {have.get(k)!r} (measured: {v!r})" for k, v in (best.get("configuration") or {}).items()
           if have.get(k) != v]
    if off and getattr(judge_for(kind, j0), "recheck", False):  # lane OBJ: say it in words, not only as a version tag
        # lane DRAFTFIX: a record measured with the switch on exists for supports/absent on single Sonnet; this line
        # is said only when no record matches
        off.insert(0, "the label-first recheck format is on (no record measured with it matches this judge)")
    return "; ".join(off)


def track_record(rec: dict) -> "TrackRecord":
    """A shipped record as a TrackRecord: accepted = the bad items put to it, false_accepts = those it passed;
    rejected = the sound items, false_rejects = those it refused (so ``rate`` is P(pass | bad))."""
    return TrackRecord(rec["bad"], rec["false_accepts"], source=rec.get("source") or MEASURED.get("source", ""),
                       period=MEASURED.get("date", ""),
                       notes=f"{rec['model']} {rec['run']}; planted faults (bad = items with a planted fault, sound = "
                             f"items without); {rec.get('notes', '')}",
                       rejected=rec["sound"], false_rejects=rec["false_rejects"])


def lookups_offered(kind: str) -> bool:
    """Would a question of this kind be offered look-ups in the record as things are installed?"""
    rec, allowed = config.record, LOOKUPS.get(kind, ())
    if rec is None or not allowed or config.judge is None or not _takes_lookup(config.judge):
        return False
    if config.bound <= 0:  # lane FRICTION2: a bound of 0 turns look-ups off (the question carries no look-up index)
        return False
    if kind in config.no_lookup_kinds:
        return False
    if config.lookups_for_measured is False and measured_record(kind, ignore_lookups=True) is not None:
        return False  # lane EXEG: the measured configuration had no look-ups; keep it, so the record applies
    return True


def use_judge(judge: Judge | None, *, strict: bool = True, cache: str | Path | None = None,
              name: str = "", records: dict[str, TrackRecord] | None = None,
              require: float | None = None, assume: dict[str, float] | None = None,
              assume_reject: dict[str, float] | None = None,
              joint_false_accept: dict[str, float] | None = None, measured: bool = True,
              only=None) -> None:
    """Install (or remove) the judge.

    ``cache``    a JSON file to keep verdicts and their human labels in.
    ``records``  the measured record for each kind of question ("supports",
                 "absent", "sufficient"), from a study you have run.
    ``require``  if set, a response compiles at the file level only when every
                 kind of judgment it used has a record whose 95% upper bound on
                 false accepts is at or below this (0.005 for 99.5%). Left
                 unset, an unmeasured judge is allowed and the certificate says
                 it is unmeasured.
    ``assume``   kind -> an assumed false-accept rate for kinds with no record
                 (default ASSUMED_FALSE_ACCEPT); ``assume_reject`` likewise for
                 false rejects. Assumed rates are labeled as assumptions.
    ``measured`` use the shipped measured records (``data/measured-rates.json``) for a kind whose judge matches
                 a record's configuration exactly (default True); a ``records`` entry for the kind wins over it.
    ``only``     ask only these kinds; every other question is left not judged (lane EXEG: an integrity-only run).
    """
    config.use_measured = bool(measured)
    config.only = frozenset(only) if only is not None else None
    config.judge = judge
    config.strict = strict
    config.name = name
    config.records = dict(records or {})
    config.require = require
    config.assume = dict(assume or {})
    config.assume_reject = dict(assume_reject or {})
    config.joint_false_accept = dict(joint_false_accept or {})
    config.cache_path = Path(cache) if cache else None
    config.cache = {}
    config.log = []
    config.malformed = []
    config.recheck_log = []
    config.last_not_judged = ""
    config.assumed_keys = {}
    if config.cache_path and config.cache_path.exists():
        config.cache = json.loads(config.cache_path.read_text(encoding="utf-8"))


@contextmanager
def lenient():
    """Inside this block failed checks are recorded on the object, not raised."""
    old = config.strict
    config.strict = False
    try:
        yield
    finally:
        config.strict = old


def use_record(record, bound: int = LOOKUP_BOUND, *, no_lookup_kinds=(), lookups_for_measured: bool = False) -> None:
    """Let the judge look things up in a file history (``Matter.record``); None turns look-ups off.
    ``bound``: the look-ups a judge may make per question (default ``LOOKUP_BOUND``); 0 turns look-ups off while the
    record stays installed, so every question is asked with no look-up index (one call per question; the measured
    records, which were measured with no look-ups, then match). ``Response.check(lookup_bound=)`` sets it for one
    check. The report header shows the bound and the look-ups used.
    ``no_lookup_kinds``: kinds never offered look-ups. ``lookups_for_measured`` (default False): a kind whose shipped
    measured record matches the judge is asked as it was measured, with no look-ups, so the record applies (lane
    EXEG); True offers look-ups anyway, and that kind then falls back to assumed rates."""
    if not isinstance(bound, int) or bound < 0:
        raise ValueError("bound is a whole number of look-ups per question (0 turns look-ups off)")
    config.record = record
    config.bound = bound
    config.no_lookup_kinds = frozenset(no_lookup_kinds)
    config.lookups_for_measured = bool(lookups_for_measured)


def _takes_lookup(fn) -> bool:
    import inspect
    try:
        ps = [p for p in inspect.signature(fn).parameters.values()
              if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD, p.VAR_POSITIONAL)]
    except (TypeError, ValueError):
        return False
    return len(ps) >= 2 or any(p.kind == p.VAR_POSITIONAL for p in ps)


def ask(question: Question) -> Verdict | None:
    """Put a question to the judge. Returns None when no judge is installed.

    With a record installed (``use_record``) and a judge that takes two arguments,
    the judge also gets ``lookup(doc_id, where_or_words)``: at most ``config.bound``
    calls, each logged with the verdict (asked, returned). A one-argument judge
    gets no look-ups.
    """
    if question.kind not in KINDS:
        raise ValueError(f"unknown judge kind {question.kind!r}")
    config.last_key = None
    if config.judge is None:
        return None
    if config.only is not None and question.kind not in config.only:
        return None  # lane EXEG: this run asks only the listed kinds; the question is reported not judged
    rec, allowed = config.record, LOOKUPS.get(question.kind, ())
    if not question.lookups and lookups_offered(question.kind):
        idx = rec.index(None if "*" in allowed else allowed)
        question = Question(question.kind, question.statement, question.shown, question.rubric, question.label,
                            tuple((d["id"], d["kind"], d["date"], d["title"], tuple(d["pinpoints"])) for d in idx),
                            question.images)
    key = question.key()
    # lane CONF: the key the verdict is stored under. With a record installed the question gains the look-up index
    # here, so the caller's own q.key() differs; callers read this instead (before, their keys missed the cache and
    # the confidence figures silently left those judgments out).
    config.last_key = key
    config.last_not_judged = ""
    hit = config.cache.get(key)
    if hit is not None and hit.get("not_judged"):  # lane OBJ: an escalation that settled nothing, kept so reruns are free
        return _not_judged(key, question, hit["not_judged"], hit.get("recheck"))
    if hit is None:
        served: list[dict] = []
        if question.lookups and rec is not None:
            ids = {x[0] for x in question.lookups}

            def lookup(doc_id: str, where_or_words: str = "") -> str | None:
                if len([x for x in served if not x.get("refused")]) >= config.bound:
                    served.append({"doc": doc_id, "where": where_or_words, "returned": None, "refused": True})
                    return f"LOOK-UP REFUSED: the bound of {config.bound} look-ups is reached"
                got = rec.lookup(doc_id, where_or_words) if doc_id in ids else None
                served.append({"doc": doc_id, "where": where_or_words, "returned": got})
                return got
            lookup.bound = config.bound
            lookup.index = question.lookups
            verdict = config.judge(question, lookup)
        else:
            verdict = config.judge(question)
        if verdict is None or not hasattr(verdict, "ok") or not isinstance(getattr(verdict, "ok"), bool):
            # lane INFER (the crash CONF noted): a judge that returns None, or anything without a boolean ok, gave a
            # malformed answer. The question is NOT judged (never a pass, never a refusal) and nothing is cached.
            config.malformed.append({"key": key, "kind": question.kind, "label": question.label,
                                     "returned": repr(verdict)[:200]})
            config.last_key = None
            return None
        looks = served or [dict(x) for x in (getattr(verdict, "lookups", ()) or ())]
        hit = {"question": asdict(question), "ok": verdict.ok, "reason": verdict.reason, "by": verdict.by}
        if getattr(verdict, "value", ""):
            hit["value"] = verdict.value
        if looks:
            hit["lookups"] = looks
        rc = getattr(verdict, "recheck", None)
        if rc:
            hit["recheck"] = rc
            if rc.get("judged") is False:
                hit["not_judged"] = rc.get("not_judged") or "the escalation read's label and ok disagree"
        config.cache[key] = hit
        if config.cache_path:
            config.cache_path.write_text(json.dumps(config.cache, indent=2), encoding="utf-8")
        if hit.get("not_judged"):
            return _not_judged(key, question, hit["not_judged"], rc)
    verdict = Verdict(hit["ok"], hit["reason"], hit["by"], tuple(hit.get("lookups", ())), hit.get("value", ""),
                      hit.get("recheck"))
    if verdict.recheck:
        config.recheck_log.append({"key": key, "kind": question.kind, "label": question.label, **verdict.recheck})
        if verdict.recheck.get("escalated"):
            # lane DRAFTFIX: the switch-on measured record saw 0 escalations in 1,160 reads, so the escalation path is
            # unmeasured: a verdict that DID escalate is taken at assumed rates, stated (judge.rates(kind, key))
            config.assumed_keys[key] = ("the recheck escalated this verdict to a second model; the escalation path "
                                        "is unmeasured (0 escalations in the measured re-read), so no measured record "
                                        "applies to it")
    config.log.append({"key": key, "label": question.label, "kind": question.kind,
                       "statement": question.statement, "shown": question.shown,
                       "ok": verdict.ok, "reason": verdict.reason, "by": verdict.by,
                       **({"value": verdict.value} if verdict.value else {}),
                       **({"recheck": verdict.recheck} if verdict.recheck else {}),
                       **({"lookups": list(verdict.lookups)} if verdict.lookups else {}),
                       **({"sheets": [{"sheet": x[0], "sha256": x[2]} for x in question.images]}
                          if question.images else {})})
    return verdict


def _not_judged(key: str, question: Question, why: str, recheck=None) -> None:
    """Lane OBJ: the escalation read's own label and ok disagreed, so the question is NOT judged (never a pass, never a
    refusal). Kept in the cache (reruns are free), listed in ``config.malformed`` with the reason, and the reason is
    left in ``config.last_not_judged`` for the caller's not-judged issue."""
    config.malformed.append({"key": key, "kind": question.kind, "label": question.label, "returned": "not judged",
                             "why": why})
    if recheck:
        config.recheck_log.append({"key": key, "kind": question.kind, "label": question.label, **recheck})
    config.last_not_judged = why
    config.last_key = None
    return None


def lookup_summary(keys=None) -> dict:
    """Lane FRICTION2: the look-up bound as installed and the look-ups the verdicts used this run (each question
    once): {"record": bool, "bound", "off", "used", "refused", "judgments_with_lookups"}. ``keys`` (lane REVIEW): count
    only these judgments (one response's own), not every verdict given this run."""
    seen = {j["key"]: j for j in config.log if keys is None or j["key"] in keys}.values()
    used = sum(1 for j in seen for x in j.get("lookups", ()) if isinstance(x, dict) and not x.get("refused"))
    refused = sum(1 for j in seen for x in j.get("lookups", ()) if isinstance(x, dict) and x.get("refused"))
    return {"record": config.record is not None, "bound": config.bound,
            "off": config.record is None or config.bound <= 0, "used": used, "refused": refused,
            "judgments_with_lookups": sum(1 for j in seen if j.get("lookups"))}


def recheck_summary(keys=None) -> dict:
    """Lane OBJ: escalations per kind among the recheck-format verdicts used this run (each question once): asked,
    label/ok mismatches, escalations, escalations whose read was final, and not judged. ``keys``: as lookup_summary."""
    out: dict = {}
    for r in {x["key"]: x for x in config.recheck_log if keys is None or x["key"] in keys}.values():
        d = out.setdefault(r["kind"], {"asked": 0, "mismatch": 0, "escalated": 0, "escalation_final": 0,
                                       "not_judged": 0})
        d["asked"] += 1
        d["mismatch"] += bool(r.get("mismatch"))
        d["escalated"] += bool(r.get("escalated"))
        d["escalation_final"] += bool(r.get("escalated") and r.get("judged", True))
        d["not_judged"] += r.get("judged") is False
    return out


def elsewhere(verdict: Verdict, doc_id: str, where: str, shown: str = "") -> str | None:
    """For a pinpoint-bound pass: the other passage of the same document a look-up served, if any."""
    from .model import same_place
    if not verdict.ok:
        return None
    for x in verdict.lookups:
        if x.get("doc") == doc_id and x.get("returned") and not x.get("refused") and x.get("where") \
                and not same_place(x["where"], where):
            return x["where"]
    return None


def _save() -> None:
    if config.cache_path:
        config.cache_path.write_text(json.dumps(config.cache, indent=2), encoding="utf-8")


def label(key: str, truth: bool, by: str, note: str = "") -> None:
    """Record what a person found: was the statement really supported (or the argument sufficient)?"""
    if key not in config.cache:
        raise KeyError(f"no verdict with key {key}")
    config.cache[key]["label"] = {"truth": bool(truth), "by": by, "note": note}
    _save()


def sample_for_review(n: int, kind: str | None = None, seed: int | None = None,
                      verdict: str = "accepted") -> list[dict]:
    """Draw unlabelled verdicts at random, for a person to check.

    ``verdict`` is "accepted" (to measure false accepts) or "rejected" (false
    rejects). Sampling at random matters: a record built only from the cases
    someone happened to look at says little about the rest.
    """
    want = verdict == "accepted"
    pool = [{"key": k, **v} for k, v in config.cache.items()
            if v["ok"] == want and "label" not in v and (kind is None or v["question"]["kind"] == kind)]
    random.Random(seed).shuffle(pool)
    return pool[:n]


def measured(kind: str) -> TrackRecord:
    """The record of one kind of judgment, from the labels in the cache."""
    done = [v for v in config.cache.values() if v["question"]["kind"] == kind and "label" in v]
    acc = [v for v in done if v["ok"]]
    rej = [v for v in done if not v["ok"]]
    return TrackRecord(len(acc), sum(not v["label"]["truth"] for v in acc),
                       source="labels in the verdict cache",
                       notes="only as representative as the cases that were labelled",
                       rejected=len(rej), false_rejects=sum(bool(v["label"]["truth"]) for v in rej))


def jurors(kind: str) -> int:
    """How many independent reads must ALL pass for a question of this kind, as installed: a panel with rule "all"
    (adapters.panel_judge; the figure judge of adapters.with_figures for kind ``figure``), else 1."""
    j = config.judge
    if j is None:
        return 1
    if kind == "figure" and getattr(j, "figure_judge", None) is not None:
        j = j.figure_judge
    j = judge_for(kind, j)
    subs = getattr(j, "judges", None)
    if subs and len(subs) > 1 and getattr(j, "rule", "all") == "all":
        return len(subs)
    return 1


PANEL_NOTE = ("panel of {n} reads that must all pass: its JOINT miss rate is an input (use_judge(joint_false_accept=)); "
              "while unmeasured the placeholder is the smaller single-read rate, with no credit for independence "
              "(ET1, 8 Dec 2026: reads of one prompt by similar models need not err independently)")


def rates(kind: str, key: str | None = None) -> dict:
    """The error rates the estimate uses for one kind: measured if a record exists, else assumed. A panel of n
    reads that must all pass uses its JOINT false-accept rate (``config.joint_false_accept``), never a product of
    the jurors' rates; while none is supplied, the smaller single-read rate stands for it (``PANEL_NOTE``).
    ``key`` (lane OBJ): a judgment listed in ``config.assumed_keys`` was asked outside the measured configuration, so
    no record applies to it: assumed rates, with ``assumed_because``."""
    if key is not None and key in config.assumed_keys:
        n = jurors(kind)
        fa = config.assume.get(kind, ASSUMED_BY_KIND.get(kind, (ASSUMED_FALSE_ACCEPT,))[0])
        fr = config.assume_reject.get(kind, ASSUMED_BY_KIND.get(kind, (0, ASSUMED_FALSE_REJECT))[1])
        out = {"false_accept": fa, "false_accept_upper": fa, "basis": "assumed", "false_reject": fr,
               "false_reject_upper": fr, "reject_basis": "assumed", "assumed_because": config.assumed_keys[key]}
        if n > 1:
            out.update(panel=n, joint="placeholder: the smaller single-read rate, no independence credit",
                       panel_note=PANEL_NOTE.format(n=n))
        return out
    rec = config.records.get(kind)
    shipped = None
    if rec is None:  # lane EXEG: the shipped measured record, only where the judge matches it exactly
        shipped = measured_record(kind)
        rec = track_record(shipped) if shipped is not None else None
    n = jurors(kind)
    joint = None
    if rec is not None and rec.accepted:
        fa, fa_up, basis = rec.rate or 0.0, rec.upper, "measured"
    elif n > 1 and kind in config.joint_false_accept:
        fa = config.joint_false_accept[kind]
        fa_up, basis, joint = fa, "assumed", "supplied joint rate"
    else:
        fa = config.assume.get(kind, ASSUMED_BY_KIND.get(kind, (ASSUMED_FALSE_ACCEPT,))[0])
        fa_up, basis = fa, "assumed"
        if n > 1:
            joint = "placeholder: the smaller single-read rate, no independence credit"
    if rec is not None and rec.rejected:
        fr, fr_up, rbasis = rec.reject_rate or 0.0, rec.reject_upper, "measured"
    else:
        fr = config.assume_reject.get(kind, ASSUMED_BY_KIND.get(kind, (0, ASSUMED_FALSE_REJECT))[1])
        fr_up, rbasis = fr, "assumed"
    out = {"false_accept": fa, "false_accept_upper": fa_up, "basis": basis,
           "false_reject": fr, "false_reject_upper": fr_up, "reject_basis": rbasis}
    if basis == "measured" or rbasis == "measured":
        out.update(bound="exact (Clopper-Pearson) one-sided 95% upper bound", n_bad=rec.accepted,
                   n_sound=rec.rejected, false_accepts=rec.false_accepts, false_rejects=rec.false_rejects,
                   source=rec.source, record=("shipped: " + f"{shipped['model']} {shipped['run']}") if shipped
                   else "supplied (use_judge(records=))")
    if n > 1:
        out.update(panel=n, joint=joint, panel_note=PANEL_NOTE.format(n=n))
    return out
