"""Read prose back into code.

``exegize(text, matter, reader)`` takes a passage from a draft response and
returns the code it amounts to, together with a ``Response`` built from that
code. The draft can then be checked, compiled and certified like any other.

Reading prose is a model's job. ``reader`` is a function that is given a prompt
and returns a list of items (or JSON text of one). Code does the rest, and
holds the reader to four things:

1. Every sentence of the draft is accounted for: read into an item, marked as
   boilerplate, or declared unmapped.
2. Every item's ``source`` is the draft's own words.
3. Every quotation in the draft is carried into an item.
4. Every name resolves: references and rejections to the record, elements to
   claim wording. A feature that is not in the claims becomes an
   ``unclaimed-feature`` error, a reference outside the record a
   ``reference-not-of-record`` error.

If a judge is installed it is also asked, for each item, whether the item says
what its source sentence says ("restates").

Only the code version is certified, never the draft. So a gap between the two
(a sentence left out, a quotation dropped, a reading the judge rejects) does
not stop the code compiling. It is a warning, and the certificate lists it
under what was left out. ``faithful=True`` turns those into errors.

``check_citations(text, matter)`` needs no model: it finds each quotation that
is followed by a pinpoint to a reference of record and checks the words are there.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Callable

from . import judge as _judge
from .facts import (AcknowledgeAllowable, Absent, Argue, Asserted, Authority, ByAmendment, DefeatsReference, Depicts,
                    FallsWith, Filed, Inference, Mischaracterized, MissingElement, MissingLimitation, NoRationale,
                    Recites, Teaches, TeachesAway)
from .facts import OWN_KINDS  # lane EXEG
from .model import Element, ExaminerSays, Matter, Pincite, Reference, normalize
from .response import Issue, Response

ITEM_KINDS = ("teaches", "absent", "asserted", "recites", "filed", "authority", "inference", "attack", "amend",
              "boilerplate", "unmapped", "unplaced")  # recites..inference, Argue: lane INFER; unplaced: lane EXEG
ARGUMENTS = {"MissingElement": MissingElement, "Mischaracterized": Mischaracterized,
             "MissingLimitation": MissingLimitation, "TeachesAway": TeachesAway,
             "DefeatsReference": DefeatsReference, "NoRationale": NoRationale, "ByAmendment": ByAmendment}

# a curly opening mark pairs only with a curly closing mark, a straight mark with a straight one (REAL, ET1 #7)
_QUOTE = re.compile(r"(?:\u201c([^\u201c\u201d]{3,}?)\u201d|\"([^\"\u201c\u201d]{3,}?)\")")


def _quotes(text: str) -> list:
    """(start, end, words) of each quotation in text."""
    return [(q.start(), q.end(), q[1] if q[1] is not None else q[2]) for q in _QUOTE.finditer(text)]


# lane REVIEW: markdown emphasis marks ("**", "__") are not words of the draft: a reader that drops them, or keeps
# them, reads the same sentence
_EMPHASIS = re.compile(r"\*+|__+")


def _plain(s: str) -> str:
    return re.sub(r"\s+", " ", _EMPHASIS.sub("", s)).strip()


def _authority_section(it: dict) -> str:
    """The MPEP section to narrow an authority search to: the reader's own "section" when it is a section number,
    else the number in the citation ("MPEP 2143.01, subsection VI" -> "2143.01"), else none (lane REVIEW: a sectioned
    reading put the rejection id there, so every authority search failed)."""
    sec = str((it["reader_section"] if "reader_section" in it else it.get("section")) or "")
    if re.fullmatch(r"\d{3,4}(?:\.\d+)*", sec.strip()):
        return sec.strip()
    m = re.search(r"MPEP\s*(?:\u00a7+\s*)?(\d{3,4}(?:\.\d+)*)", str(it.get("cite") or ""))
    return m[1] if m else ""


def sentences(text: str) -> list[str]:
    """Split prose into sentences, keeping citation sentences with what they cite."""
    flat = re.sub(r"\s+", " ", text).strip()
    guarded = re.sub(r"\b(col|ll|l|No|Pat|Pub|U\.S|Fig|Figs|para|p|pp|v|Cir|Fed|e\.g|i\.e|et al|Bros|Co|Cal)\.",
                     lambda m: m[0].replace(".", "\x00"), flat)
    guarded = re.sub(r"(\d)\.(\d)", "\\1\x00\\2", guarded)
    parts = [p.replace("\x00", ".").strip() for p in re.split(r"(?<=[.!?])\s+(?=[\u201c\"A-Z])", guarded)]
    out: list[str] = []
    for p in (x for x in parts if x):
        has_pin = re.search(r"col\.|\bll?\.|\u00b6|\[\d{3,5}\]|\u00a7|\bat \d|\d:\d", p)
        has_verb = re.search(r"\b(is|are|was|does|do|recites?|discloses?|asserts?|requests?|rejects?|would|"
                             r"teach(?:es)?|cannot|depends?|has|have|explains?|shows?)\b", re.sub(r"\(.*?\)", "", p))
        if out and has_pin and not has_verb and len(p) < 160:
            out[-1] += " " + p  # "Smith, col. 5, ll. 3-8." belongs to the sentence before it
        else:
            out.append(p)
    return out


def fitting(rej) -> list[str]:
    """The argument kinds whose pack scheme answers this rejection's ground (and basis): the only ones the reader
    is offered for it."""
    from .rules import fits
    return sorted(n for n, c in ARGUMENTS.items() if fits(c.scheme, rej.ground, rej.basis))


def fitting_schemes(rej) -> list[str]:
    """Every pack scheme that answers this rejection's ground (for an ``Argue`` attack), plus the structural answers
    of an objection or an itemized ground (lane INFER)."""
    from .rules import SCHEMES, fits
    bases = [rej.basis] + [i.basis for i in rej.items if getattr(i, "basis", "")]
    out = sorted(k for k in SCHEMES if SCHEMES[k].get("pack") is not None and any(fits(k, rej.ground, b) for b in bases))
    return out + (["AcknowledgeAllowable", "FallsWith"] if rej.ground == "objection" or rej.items else [])


EXEGIZE_PROMPT = "patents-exegize/0.3"  # lane EXEG: a section is read against its own rejection; "unplaced" items
# 0.3 (lane OBJ): every pinpoint a statement cites goes in "where"; "text" is never a lead-in cut off before its
# quotation; inference premises are never asserted items; "item" only where the rejection lists items; MissingElement
# and MissingLimitation need an absent fact (the four causes of the 15 malformed attacks on 19082775)


def _ground_words(rej) -> str:
    from .response import ground_phrase
    return ground_phrase(rej) + (f" ({rej.basis})" if getattr(rej, "basis", "") else "")


def prompt(text: str, matter: Matter, rejection=None) -> str:
    """The instructions and the record given to a reader. With ``rejection`` (lane EXEG), the draft is the section that
    answers that rejection: the reader is told its ground and offered only the arguments and pack schemes valid for
    that ground; a paragraph none of them can express is read as ``unplaced``, never forced into one."""
    refs = "\n".join(f"  {r.id}: {r.short} ({r.citation})" for r in matter.references.values())
    if rejection is None:
        rejs = "REJECTIONS:\n" + "\n".join(
            f"  {r.id}: section {r.ground}, claims {r.claims}, over {[x.short for x in r.all_references]}"
            + (f", items {[i.id for i in r.items]}" if r.items else "")
            + f"; arguments that fit this ground: {', '.join(fitting(r)) or 'none'}"
            + f"; schemes (argument \"Argue\"): {', '.join(fitting_schemes(r)) or 'none'}"
            for r in matter.rejections)
    else:
        r = rejection
        rejs = (f"THE REJECTION THIS SECTION ANSWERS (every attack item names it):\n"
                f"  {r.id}: {_ground_words(r)}, claims {r.claims}, over {[x.short for x in r.all_references]}"
                + (f", items {[i.id for i in r.items]}" if r.items else "")
                + f"\nTHE ONLY ARGUMENTS VALID FOR THIS GROUND (use no other): {', '.join(fitting(r)) or 'none'}"
                + f"\nTHE ONLY SCHEMES VALID FOR THIS GROUND (argument \"Argue\" with \"scheme\"): "
                  f"{', '.join(fitting_schemes(r)) or 'none'}"
                + "\nA paragraph whose argument none of these can express is an \"unplaced\" item; do not force it "
                  "into one that does not fit the ground.")
    els = "\n".join(f"  {e.id}: {e.text}" for c in matter.claims.values() for e in c.elements)
    return f"""Read the draft below into items. Return a JSON list. Account for every sentence.

REFERENCES OF RECORD:
{refs}
{rejs}
CLAIM ELEMENTS (id: wording):
{els}

ITEM KINDS (every item has "kind" and "source", the exact sentence or sentences of the draft it reads):
  teaches   {{"id", "ref", "where" (every pinpoint the sentence cites for it, as written, e.g. "[0146], [0148]"),
             "quote" (exact quoted words, if any), "text" (what the draft says the passage shows, in the draft's own
             words: the whole statement, never a lead-in cut off before its quotation)}}
  absent    {{"id", "ref", "what" (completes "<ref> does not disclose ..."), "terms" (words to search for)}}
  asserted  {{"id", "text"}}  a technical statement with no source cited
  recites   {{"id", "element" (id)}}  the draft quotes claim words
  filed     {{"id", "text", "ownership" ("common" or "")}}  a paper filed with the reply (terminal disclaimer, declaration)
  authority {{"id", "cite", "proposition", "quote" (exact quoted words of the MPEP or case, if any), "section"}}
  inference {{"id", "conclusion" (the draft's own sentence of reasoning, exactly), "premises" (ids of teaches, absent,
             recites, filed, authority or inference items; never an asserted item), "backing" (id or null)}}
  attack    {{"rejection", "argument" (one of those listed as fitting that rejection, or "Argue" with "scheme", or
             "AcknowledgeAllowable" / "FallsWith" with "item"), "element" (id or wording), "item" (an item id the
             rejection lists; omit it when the rejection lists none), "facts" (ids, amendment ids too), "missing"
             (NoRationale only), "amendment" (id, ByAmendment only), "acknowledged" (ByAmendment only), "with"
             (FallsWith: item ids)}}
            MissingElement and MissingLimitation rest on at least one absent fact (what the reference lacks); teaches
            facts may stand beside it. A paragraph that only quotes what the reference has instead is not one of
            them: Mischaracterized (one teaches fact) where it fits the ground, else Argue with a valid scheme.
  amend     {{"id", "claim", "add" or "incorporate" or "delete" or "replace" ([old words, new words]), "support_where",
             "support_quote"}}
  boilerplate  a sentence with no argument in it (a heading, a courtesy, a request for relief)
  unmapped  {{"why"}}  a sentence that argues something none of the above can express
  unplaced  {{"why"}}  a paragraph whose argument fits none of the arguments or schemes valid for its rejection

Do not improve the draft. If it cites the wrong place or argues a feature that is not claimed, read it as written.

DRAFT:
{text}
"""


@dataclass
class Exegesis:
    text: str
    items: list[dict]
    code: str
    response: Response
    issues: list[Issue]
    reader: str = ""
    unread: list[str] = field(default_factory=list)
    grades: list[dict] = field(default_factory=list)  # lane EXEG: one row per cited statement (see GRADES)
    unplaced: list[dict] = field(default_factory=list)  # lane EXEG: paragraphs no valid scheme could express
    extra_keys: list[str] = field(default_factory=list)  # lane EXEG: guard keys asked of graded statements
    facts: dict = field(default_factory=dict)  # lane REVIEW: item id -> the fact built from it
    amendments: dict = field(default_factory=dict)  # lane REVIEW: item id -> the amendment built from it
    restates_unjudged: list[dict] = field(default_factory=list)  # lane REVIEW: restates questions not answered
    groundings: dict = field(default_factory=dict)  # lane REVIEW: item id -> what the grounding step found

    def check(self, level: str = "draft"):
        return self.response.check(level)

    def estimate(self, level: str = "draft") -> dict:
        """Lane EXEG: the integrity estimate of a draft read from prose (never "compiles"): as drafted, and what it
        would be if every offered quotation were adopted (a statement replaced by its quotation is exact, q = 0)."""
        from .response import residual
        rep = self.check(level)
        integ = (rep.confidence.get("response") or {}).get(_judge.INTEGRITY) or {}
        pi = (rep.confidence.get("prior_bad") or {}).get("pi", 0.05)
        oks = {j["key"]: j["ok"] for j in _judge.config.log}
        extra = 1.0
        for k in dict.fromkeys(self.extra_keys):  # the guard on graded statements: not in the response's own figure
            if oks.get(k):
                r = _judge.rates("guard")
                extra *= 1 - residual(pi, r["false_accept_upper"] if r["basis"] == "measured" else r["false_accept"],
                                      r["false_reject_upper"] if r["reject_basis"] == "measured" else r["false_reject"])
        # every statement FOUND counts, also one no argument of the code version uses (it is still the draft's)
        r_s = _judge.rates("supports")
        q = residual(pi, r_s["false_accept_upper"] if r_s["basis"] == "measured" else r_s["false_accept"],
                     r_s["false_reject_upper"] if r_s["reject_basis"] == "measured" else r_s["false_reject"])
        a_s = _assumed_supports()
        q_multi = residual(pi, a_s["false_accept"], a_s["false_reject"])
        multi_keys = _assumed_keys()
        unused = [g for g in self.grades if not g.get("used")]
        for k in dict.fromkeys(g["supports_key"] for g in unused if g.get("supports_ok") and g.get("supports_key")):
            extra *= 1 - (q_multi if k in multi_keys else q)
        # lane OBJ: a multi-place supports question an argument uses is in the response's own figure; until
        # judge.rates takes the key (assumed_keys), it entered there at the measured rate: swap it for the assumed one
        n_multi = 0
        for k in dict.fromkeys(g["supports_key"] for g in self.grades if g.get("used") and g.get("supports_ok")
                               and g.get("supports_key") in multi_keys):
            n_multi += 1
            if not _rates_take_key() and r_s["basis"] == "measured":
                extra *= (1 - q_multi) / (1 - q) if q < 1 else 1
        n_multi += sum(1 for g in unused if g.get("supports_key") in multi_keys)
        # a defect of a fact no argument uses is not in the check's errors; the grounding step's own (no-anchor, a
        # wrong pinpoint it found) always are
        unused_defects = sum(1 for g in unused if g["grade"] in DEFECT_GRADES
                             and not (g.get("anchor_key") and g["grade"] in ("unsupported", "wrong place")))
        drafted = round((integ.get("all_correct") if integ.get("all_correct") is not None else 1.0) * extra, 4)
        fixed = [g for g in self.grades if g.get("fix") and g.get("supports_ok") is True and g.get("supports_key")]
        adopted = drafted
        for k in dict.fromkeys(g["supports_key"] for g in fixed):
            qq = q_multi if k in multi_keys else q
            adopted /= (1 - qq) if qq < 1 else 1
        refused_fixable = [g for g in self.grades if g.get("fix") and g["grade"] in ("overstatement", "wrong place")]
        ierr = rep.errors_by_figure().get(_judge.INTEGRITY, 0) + unused_defects
        return {"label": DRAFT_LABEL if _judge.config.judge is not None else DRAFT_LABEL_UNJUDGED,
                "as_drafted": drafted, "with_offered_quotations": round(min(1.0, adopted), 4),
                "integrity_errors_as_drafted": ierr,
                "integrity_errors_with_offered_quotations": max(0, ierr - len(refused_fixable)),
                "paraphrases_replaced": len(fixed),
                "status": (integ.get("measured_status") or "")
                + (f"; {n_multi} multi-place supports judgment(s) on assumed rates (the shown text is not the "
                   f"measured configuration)" if n_multi else ""),
                "multi_place_assumed": n_multi,
                "statements_found": len(self.grades)}

    def report(self, list: str = "defects", level: str = "draft") -> str:  # noqa: A002 - the setting's name
        """Lane EXEG: the grades of every statement the reader found, with the offered quotation form of each grounded
        statement. ``list="defects"`` (default): defects in the body; exact quotations and fair restatements counted
        in a summary line and listed in an appendix. ``list="all"``: every statement in the body."""
        if list not in ("defects", "all"):
            raise ValueError('list must be "defects" or "all"')
        est = self.estimate(level)
        counts: dict[str, int] = {}
        for g in self.grades:
            counts[g["grade"]] = counts.get(g["grade"], 0) + 1
        flagged = [g for g in self.grades if g["flags"]]
        out = [f"DRAFT READ FROM PROSE ({est['label']})",
               f"  integrity estimate as drafted {est['as_drafted']:.4f}; with the offered quotations adopted "
               f"{est['with_offered_quotations']:.4f} ({est['paraphrases_replaced']} paraphrase(s) replaced by their "
               f"quotation); integrity errors {est['integrity_errors_as_drafted']} as drafted, "
               f"{est['integrity_errors_with_offered_quotations']} with the offered quotations; {est['status']}",
               f"  statements found {len(self.grades)}: " + (", ".join(f"{k} {v}" for k, v in sorted(counts.items()))
                                                           or "none")
               + (f"; flagged regardless of accuracy {len(flagged)}" if flagged else ""),
               f"  unplaced paragraphs {len(self.unplaced)}"]
        if self.restates_unjudged:  # lane REVIEW: never silently skipped
            out.append(f"  restates questions NOT JUDGED {len(self.restates_unjudged)} (whether the code version says "
                       f"what the draft says was not asked): "
                       + "; ".join(f"{u['label']} ({u['why']})" for u in self.restates_unjudged[:6])
                       + (" ..." if len(self.restates_unjudged) > 6 else ""))
        good = [g for g in self.grades if g["grade"] in SOUND_GRADES and not g["flags"]]
        body = self.grades if list == "all" else [g for g in self.grades if g not in good]
        if list == "defects":
            out.append(f"  exact quotations {sum(g['grade'] == 'exact quotation' for g in good)} and fair restatements "
                       f"{sum(g['grade'] == 'fair restatement' for g in good)}: not defects, listed in the appendix")
        out.append("")
        out.append("STATEMENTS" if list == "all" else "DEFECTS")
        out += [line for g in body for line in _grade_lines(g)]
        if self.unplaced:
            out += ["", "UNPLACED PARAGRAPHS (no argument or scheme valid for the rejection fits; not forced)"]
            out += [f"  - [{u['rejection'] or '?'}] {u['why']}: “{u['source'][:200]}”" for u in self.unplaced]
        if list == "defects" and good:
            out += ["", "APPENDIX: exact quotations and fair restatements"]
            out += [line for g in good for line in _grade_lines(g)]
        return "\n".join(out) + "\n"

    def prose(self, writer=None, **kw) -> str:
        """Text generated from the code version. This, not the draft, is what is certified."""
        from .prose import prose

        return prose(self.response, writer, **kw)

    def certificate(self, level: str = "file") -> dict:
        cert = self.response.certificate(level)
        cert["certifies"] = ("the code version below and prose generated from it; "
                             "NOT the draft text it was read from")
        cert["code_sha256"] = hashlib.sha256(self.code.encode()).hexdigest()
        cert["draft"] = {
            "note": "provenance only: the draft is not certified",
            "left_out_of_the_code": [i.message for i in self.issues if i.code in FIDELITY],
            "sha256": hashlib.sha256(self.text.encode()).hexdigest(),
            "read_by": self.reader or None,
            "sentences": len(sentences(self.text)),
            "read_into_items": sum(1 for i in self.items if i["kind"] not in ("boilerplate", "unmapped")),
            "boilerplate": [i["source"] for i in self.items if i["kind"] == "boilerplate"],
            "unmapped": [i["source"] for i in self.items if i["kind"] == "unmapped"],
            "unread": self.unread,
            "restates_not_judged": [{"reading": u["label"], "why": u["why"], "source": u["source"]}
                                    for u in self.restates_unjudged],
            "code": self.code,
        }
        return cert


FIDELITY = ("source-not-in-draft", "unmapped-statement", "draft-sentence-unread", "quote-not-carried", "misread",
            "fact-left-out", "unplaced-paragraph")

# lane EXEG: the grades of a cited statement (operator ruling, 8 Dec 2026: a fair restatement of prior art or the action
# passes; dropping "may" is not a defect; our own specification and claims are quotation only)
GRADES = ("exact quotation", "fair restatement", "overstatement", "wrong place", "unsupported", "misquotation",
          "own-document characterization", "not grounded")
SOUND_GRADES = ("exact quotation", "fair restatement")
DEFECT_GRADES = ("overstatement", "wrong place", "unsupported", "misquotation", "own-document characterization")
FLAGS = ("interview", "conventional/well-known (guard)")
DRAFT_LABEL = "estimate for a draft read from prose; all statements FOUND were checked; reader recall not measured"
DRAFT_LABEL_UNJUDGED = ("estimate for a draft read from prose; no judge installed, so the statements found were not "
                        "judged; reader recall not measured")
# Words that put a statement to the guard's third point (calling something conventional, routine or well known): a
# trigger for the question, never the verdict. A closed list.
GUARD_TRIGGERS = re.compile(r"\b(conventional\w*|routine\w*|well[- ]known|standard|typical\w*|ordinary|commonplace|"
                            r"common(?:ly)?|generic|off[- ]the[- ]shelf)\b", re.I)


def _grade_lines(g: dict) -> list[str]:
    flags = ("; " + ", ".join(g["flags"])) if g["flags"] else ""
    where = g["where"] or "(no pinpoint)"
    if g.get("places"):
        where += f" (judged against the places cited together: {'; '.join(g['places'])})"
    head = f"  - [{g['grade']}{flags}] {g['ref']} {where}: “{g['statement'][:220]}”"
    out = [head]
    if g.get("rates"):
        out.append(f"      rates: {g['rates']}")
    if g.get("reason"):
        out.append(f"      why: {g['reason'][:300]}")
    if g.get("anchor_note"):
        out.append(f"      anchor: {g['anchor_note'][:300]}")
    if g.get("fix"):
        out.append(f"      offered quotation: {g['fix'][:400]}")
    return out


def _prefix(items: list, tag: str, rid: str) -> list:
    """One section's items, ids prefixed (``s1_F1``) so sections never collide, each marked with its section's
    rejection (lane EXEG)."""
    out = []
    for it in items:
        it = dict(it)
        if it.get("id"):
            it["id"] = tag + str(it["id"])
        for k in ("facts", "premises", "with_facts"):
            if isinstance(it.get(k), list):
                it[k] = [tag + str(x) for x in it[k]]
        for k in ("backing", "amendment"):
            if it.get(k):
                it[k] = tag + str(it[k])
        if "section" in it:  # lane REVIEW: the reader's own "section" (an authority's MPEP section) is kept apart
            it["reader_section"] = it["section"]
        it["section"] = rid
        out.append(it)
    return out


def _placement(it: dict, matter: Matter) -> str:
    """Why an attack does not fit the rejection it answers ("" when it does): lane EXEG, a paragraph is never forced
    into a scheme that does not fit its ground."""
    rej = next((r for r in matter.rejections if r.id == it.get("rejection")), None)
    if it.get("section") and it.get("rejection") != it["section"]:
        return f"the reading names rejection {it.get('rejection')!r} in the section that answers {it['section']}"
    if rej is None:
        return ""
    name = it.get("argument", "")
    if name in ARGUMENTS and name not in fitting(rej):
        return (f"{name} does not answer {_ground_words(rej)}; valid: "
                f"{', '.join(fitting(rej)) or 'none'} or Argue with a valid scheme")
    if name == "Argue" and it.get("scheme") not in fitting_schemes(rej):
        return f"scheme {it.get('scheme')!r} does not answer {_ground_words(rej)}"
    return ""


# ------------------------------------------------- lane OBJ (part C): a statement that cites several places
# Citations a draft sentence gives, read by code: a paragraph number ("[0102]", "[0103]-[0104]") or a page ("p. 6",
# "pp. 5-6"), attributed to the reference named just before it, else to the last reference named earlier in the
# sentence, else to the item's own reference. Words inside quotation marks are not read (they are the source's).
_PARA_PIN = re.compile(r"\[\d{3,5}\](?:\s*[-–]\s*\[\d{3,5}\])?")
_PAGE_PIN = re.compile(r"\bpp?\.\s*\d+(?:\s*[-–]\s*\d+)?")
_COL_PIN = re.compile(r"\b\d{1,3}:\d{1,3}(?:\s*[-–]\s*\d{1,3})?")  # column:lines, "5:3-8"
MULTI_PLACE_RATES = ("assumed: a statement citing several places is asked with all of them shown together, which is "
                     "not the single-passage configuration the measured supports record was taken on")


def _ref_names(matter: Matter) -> list[tuple[str, object]]:
    out = []
    for r in matter.references.values():
        for n in {r.short, r.id} | ({"Office Action", "Action"} if getattr(r, "kind", "") == "office_action" else set()):
            if n:
                out.append((n, r))
    return sorted(out, key=lambda x: -len(x[0]))


def _place_text(ref, where: str) -> str | None:
    with _judge.lenient():
        c = Pincite(ref, where)
    return c.labelled if c.shown else None


def places(it: dict, ref, matter: Matter) -> list[tuple]:
    """Lane OBJ: every place a cited statement cites, as (reference, where, labelled passage), in the order cited: the
    item's own ``where`` (each part of a compound pinpoint that is not one run of neighbouring passages is a place of
    its own), then each further citation in its source sentence (code reads them, see ``_PARA_PIN``). A place no rule
    resolves is left out; a place whose passage is already shown inside another is left out. One place: the statement
    is asked exactly as before (a single-pinpoint question is unchanged)."""
    cand: list[tuple] = []
    where = it.get("where") or ""
    if where:
        runs, _how, _bad = ref.pinpoint_runs(where)
        if len(runs) == 1:
            cand.append((ref, where))
        else:
            cand += [(ref, run[0][0] if len(run) == 1 else ", ".join(k for k, _ in run)) for run in runs]
    src = re.sub(r"“[^”]*”|\"[^\"]*\"", lambda m_: " " * len(m_[0]), it.get("source", "") or "")
    names = _ref_names(matter)
    hits = []
    for n, r in names:
        for m_ in re.finditer(rf"\b{re.escape(n)}\b", src):
            if not any(a <= m_.start() < b for a, b, *_ in hits):
                hits.append((m_.start(), m_.end(), "name", r))
    for pat in (_PARA_PIN, _PAGE_PIN, _COL_PIN):
        for m_ in pat.finditer(src):
            hits.append((m_.start(), m_.end(), "pin", m_[0]))
    hits.sort(key=lambda h: h[0])
    last, prev_end, prev_ref = None, -99, None
    for a, b, what, val in hits:
        if what == "name":
            last, prev_end, prev_ref = val, b, val
            continue
        owner = prev_ref if a - prev_end <= 3 else (last or ref)
        prev_ref = None
        if owner is not None and getattr(owner, "kind", "") not in OWN_KINDS:
            cand.append((owner, val))
    out: list[tuple] = []
    for r, w in cand:
        if not w or getattr(r, "kind", "") in OWN_KINDS:
            continue
        text = _place_text(r, w)
        if not text:
            continue
        body = normalize(text.partition("] ")[2])
        if any(r is r2 and body and body in normalize(t2.partition("] ")[2]) for r2, _, t2 in out):
            continue
        out = [(r2, w2, t2) for r2, w2, t2 in out
               if not (r2 is r and normalize(t2.partition("] ")[2]) in body)]  # a wider place shown later wins
        out.append((r, w, text))
    return out


class _PlacesPincite(Pincite):
    """Lane OBJ: a pincite whose judge is shown every place its statement cites, each labelled with its source. The
    quotation check is the ordinary one, at the pincite's own place; only what the judge is shown differs."""

    @property
    def labelled(self) -> str | None:  # type: ignore[override]
        return self.__dict__.get("_places_text") or Pincite.labelled.fget(self)


def _with_places(c: Pincite, pl: list[tuple]) -> Pincite:
    if len(pl) < 2 or c.shown is None:
        return c
    c.__class__ = _PlacesPincite
    c.__dict__["_places_text"] = ("PLACES CITED TOGETHER (" + str(len(pl)) + "):\n\n" + "\n\n".join(t for _, _, t in pl))
    c.__dict__["places"] = [(r.short, w) for r, w, _ in pl]
    return c


# Words a statement cannot end on: a reader's "text" that ends on one, and runs on into its quotation in the draft, is
# a lead-in cut off before its quotation ("It reads", "... and cites only"). A closed list (lane OBJ).
LEAD_IN_ENDS = frozenset("only on in of to as by at from with that the a an reads states says is are was describes "
                         "provides cites quoting stating notes recites".split())
FRAGMENT_WORDS = 4  # a statement of fewer words than this, with no quotation it runs into, is a reader fragment


def _statement(it: dict, err) -> None:
    """Lane OBJ: the statement a cited item makes, held to the draft. A reader's ``text`` that is a lead-in cut off
    before the quotation the draft gives it ("It reads: “...”") is completed by that quotation: under
    FRAGMENT_WORDS words the statement IS the quotation (no author sentence); else the lead-in and the quotation
    together. A statement under FRAGMENT_WORDS words with no quotation is a reader fragment (bad-item, not graded)."""
    t = (it.get("text") or "").strip()
    q = (it.get("quote") or "").strip()
    if not t:
        return
    words = t.rstrip(" :,;").split()
    if q:
        nt, ns, nq = normalize(t.rstrip(" :,;")), normalize(it.get("source") or ""), normalize(q)
        i = ns.find(nt)
        if i >= 0 and nt != nq and nq not in nt:
            rest = ns[i + len(nt):].lstrip(" :,;\"'“”")
            cut = len(words) < FRAGMENT_WORDS or words[-1].lower() in LEAD_IN_ENDS
            if cut and nq and rest.startswith(nq[:30]):
                it["lead_in"] = t
                it["text"] = None if len(words) < FRAGMENT_WORDS else f"{t.rstrip(' :,;')} “{q}”"
                return
    if not q and len(words) < FRAGMENT_WORDS:
        it["fragment"] = True
        err("bad-item", f"reader fragment, not graded: {it.get('id')} “{t}” is not a statement")


def _assumed_keys() -> dict:
    """judge.config.assumed_keys (key -> why): judgments the integrity figure takes at assumed rates whatever the
    shipped measured record says (lane OBJ: a multi-place question was not the measured configuration)."""
    d = getattr(_judge.config, "assumed_keys", None)
    if d is None:
        d = {}
        _judge.config.assumed_keys = d
    return d


def _rates_take_key() -> bool:
    import inspect
    try:
        return "key" in inspect.signature(_judge.rates).parameters
    except (TypeError, ValueError):
        return False


def _assumed_supports() -> dict:
    return {"false_accept": _judge.config.assume.get("supports", _judge.ASSUMED_FALSE_ACCEPT),
            "false_reject": _judge.config.assume_reject.get("supports", _judge.ASSUMED_FALSE_REJECT)}


def _anchor(statement: str, ref, where: str, matter: Matter, label: str, pl: list | None = None) -> dict:
    """Lane EXEG, the grounding step for a statement that cites a place and quotes nothing: one narrow question (kind
    ``anchor``) shown the statement and the passage at the cited pinpoint (labelled with its source), with a look-up
    index of the NAMED reference only. The model returns the exact words; code checks them verbatim with the
    library's exact matcher, first at the cited pinpoint, then at any other passage of the reference. A return that
    is not verbatim anywhere is discarded, never repaired. No pinpoint (or none that resolves): the look-up finds the
    passage, and the place is marked "pinpoint supplied by the reader"."""
    out = {"words": None, "where": None, "place": None, "key": None, "reason": "", "returned": None,
           "pinpoint_supplied": False, "ref": ref}
    multi = bool(pl) and len(pl) > 1  # lane OBJ: several places cited together, each shown with its label
    runs, _how, _bad = ref.pinpoint_runs(where) if where else ([], "", [])
    passage = "\n".join(v for run in runs for _, v in run)
    rec = _judge.config.record if _judge.config.record is not None else getattr(matter, "record", None)
    takes = _judge.config.judge is not None and _judge._takes_lookup(_judge.config.judge)
    index = ()
    named = {ref.id} | ({r.id for r, _, _ in pl} if multi else set())
    if rec is not None and takes and rec.get(ref.id) is not None:
        index = tuple((d["id"], d["kind"], d["date"], d["title"], tuple(d["pinpoints"])) for d in rec.index()
                      if d["id"] in named)
    if multi:
        shown = "PLACES CITED TOGETHER (" + str(len(pl)) + "):\n\n" + "\n\n".join(t for _, _, t in pl)
        passage = shown
    elif passage:
        shown = f"[{ref.short}, {where}] {passage}"
    elif index:
        shown = (f"[{ref.short}] No passage is shown: the statement cites no pinpoint of {ref.short} that the record "
                 f"resolves{f' ({where!r})' if where else ''}. Look up the passage of {ref.short} it rests on.")
    else:
        out["reason"] = "no passage at the pinpoint and no look-up available"
        return out
    old = _judge.config.record
    if old is None and index:
        _judge.config.record = rec
    try:
        v = _judge.ask(_judge.Question("anchor", statement, shown, label=label, lookups=index))
    finally:
        _judge.config.record = old
    if v is None:
        out["reason"] = "not judged"
        return out
    out["key"] = _judge.config.last_key
    words = (getattr(v, "value", "") or "").strip().strip("“”\"").strip()
    out["returned"], out["reason"] = words or None, v.reason
    if not v.ok or not words or words.lower() == "none":
        out["place"] = "none"
        return out
    with _judge.lenient():
        if multi:  # verbatim at one of the places cited: that place is the fact's pinpoint
            for r_, w_, _t in pl:
                c = Pincite(r_, w_, words)
                if c.exact:
                    out.update(words=words, where=w_, place="pinpoint", ref=r_)
                    return out
        elif passage:
            c = Pincite(ref, where, words)
            if c.exact:
                out.update(words=words, where=where, place="pinpoint")
                return out
        nw = normalize(words)
        cited = {(r_.id, k) for r_, w_, _t in (pl if multi else []) for run in r_.pinpoint_runs(w_)[0] for k, _ in run}
        cited |= {(ref.id, k) for run in runs for k, _ in run}
        for r_ in ([ref] + [x for x, _, _ in pl if x is not ref] if multi else [ref]):
            for k, text in list(r_.passages.items()):
                if (r_.id, k) not in cited and nw and nw in normalize(text):
                    c = Pincite(r_, k, words)
                    if c.exact:
                        out.update(words=words, where=k, place="elsewhere" if passage else "supplied",
                                   pinpoint_supplied=not passage, ref=r_)
                        return out
    out["place"] = "discarded"  # not verbatim in the reference: discarded, not repaired
    return out


def exegize(text: str, matter: Matter, reader: Callable[[str], list | str], *, name: str = "draft",
            reader_name: str = "", faithful: bool = False, reader_record=None,
            reader_assumed: float | None = None, sections: list | None = None, ground: bool = True) -> Exegesis:
    """Read a draft into code.

    Only the code version is certified. Whatever the draft says that the code
    does not is reported as a warning and listed in the certificate as left out.
    Set ``faithful=True`` to make any such gap an error instead.

    ``sections`` (lane EXEG): [(rejection id, section text), ...]. Each section is read against its own rejection:
    the reader is told the ground and offered only the arguments and schemes valid for it; one reading per section,
    all built into one response. ``text`` may then be empty (the sections are joined).

    ``ground`` (lane EXEG, default on, needs a judge): a statement that cites a place but quotes nothing is grounded
    (``_anchor``), built as a paraphrase over the words found, and judged by ``supports``; every cited statement is
    graded (``Exegesis.grades``, ``Exegesis.report()``).
    """
    if sections:
        items, bodies = [], []
        for n, (rid, body) in enumerate(sections, 1):
            rej0 = next((r for r in matter.rejections if r.id == rid), None)
            raw = reader(prompt(body, matter, rej0))
            got = json.loads(raw) if isinstance(raw, str) else list(raw)
            items += _prefix(got, f"s{n}_", rid)
            bodies.append(body)
        text = text or "\n\n".join(bodies)
    else:
        raw = reader(prompt(text, matter))
        items = json.loads(raw) if isinstance(raw, str) else list(raw)
        items = [dict(x) if isinstance(x, dict) else x for x in items]  # the reader's own items are never changed
    issues: list[Issue] = []
    flat = _plain(normalize(text))

    def err(code, msg):
        issues.append(Issue(code, "warning" if code in FIDELITY and not faithful else "error", msg))

    # ---- lane EXEG: an attack that does not fit its rejection's ground is an unplaced paragraph, never built
    unplaced: list[dict] = []
    for it in items:
        if it.get("kind") == "attack":
            why = _placement(it, matter)
            if why:
                it["kind"], it["why"], it["reader_chose"] = "unplaced", why, it.get("argument")
        if it.get("kind") == "unplaced":
            unplaced.append({"rejection": it.get("rejection") or it.get("section"), "why": it.get("why", ""),
                             "source": it.get("source", ""), "reader_chose": it.get("reader_chose")})
            err("unplaced-paragraph", f"no argument valid for the rejection expresses: \"{it.get('source', '')[:100]}\""
                                      + (f" ({it['why']})" if it.get("why") else ""))

    # ---- the reader is held to the draft's own words
    covered = ""
    for it in items:
        if it.get("kind") not in ITEM_KINDS:
            err("bad-item", f"unknown item kind {it.get('kind')!r}")
            it["kind"] = "unmapped"
        src = it.get("source", "")
        if not src or _plain(normalize(src)) not in flat:
            err("source-not-in-draft", f"an item claims to read words the draft does not contain: \"{src[:80]}\"")
        covered += " " + _plain(normalize(src))
        if it["kind"] == "unmapped":
            err("unmapped-statement", f"the draft says something this package cannot express: \"{src[:100]}\""
                                      + (f" ({it['why']})" if it.get("why") else ""))
    unread = [s for s in sentences(text) if _plain(normalize(s)) not in covered]
    for s in unread:
        err("draft-sentence-unread", f"no item accounts for: \"{s[:100]}\"")
    carried = normalize(" ".join(str(it.get(k, "")) for it in items
                                 for k in ("quote", "element", "add", "support_quote", "what")))
    element_words = normalize(" ".join(e.text for c in matter.claims.values() for e in c.elements))
    boiler = [normalize(i.get("source", "")) for i in items if i["kind"] == "boilerplate"]
    for _, _, q in _quotes(text):
        # each piece between ellipses, without the punctuation US style puts inside the marks (REAL: "connector."
        # and "a connecting recess ... mounted" were reported as not carried though the claim holds them)
        pieces = [normalize(p).strip(" .,;:") for p in re.split(r"\.\.\.|…", q)]
        pieces = [p for p in pieces if p]
        if pieces and all(p in carried or p in element_words or any(p in b for b in boiler) for p in pieces):
            continue
        nq = normalize(q)
        if nq not in carried and nq not in element_words and not any(nq in b for b in boiler):
            err("quote-not-carried", f"the draft quotes \u201c{q[:80]}\u201d but no item carries those words")

    # ---- build the objects, and the code that would build them
    lines: list[str] = []
    names: dict[str, object] = {}
    var: dict[int, str] = {}

    def ref(key: str) -> tuple[Reference, str]:
        for r in matter.references.values():
            if key.lower() in (r.id.lower(), r.short.lower()):
                v = re.sub(r"\W", "_", r.id)
                if id(r) not in var:
                    var[id(r)] = v
                    lines.append(f'{v} = m.references["{r.id}"]')
                return r, v
        stray = Reference(re.sub(r"\W", "_", key.lower()), key)
        v = stray.id
        if key not in names:
            names[key] = stray
            lines.append(f'{v} = Reference("{stray.id}", {key!r})   # not of record')
        return names[key], v

    def rejection(key: str):
        for r in matter.rejections:
            if r.id == key:
                v = re.sub(r"\W", "_", r.id)
                if id(r) not in var:
                    var[id(r)] = v
                    lines.append(f'{v} = m.rejection("{r.id}")')
                return r, v
        err("unknown-rejection", f"the draft answers a rejection that is not in the action: {key!r}")
        return None, None

    def element(key: str, amendments: dict) -> tuple[Element, str]:
        pool = [e for c in matter.claims.values() for e in c.elements]
        pool += [e for a in amendments.values() for e in a[0].new_elements]
        hits = [e for e in pool if e.id == key] or [e for e in pool if normalize(key) == normalize(e.text)] \
            or [e for e in pool if normalize(key) in normalize(e.text)]
        if len(hits) == 1:
            e = hits[0]
            if id(e) not in var:
                taken = len([1 for k in var.values() if re.fullmatch(r"e\d+", k)])
                var[id(e)] = f"e{taken + 1}"
                owner = next((v for a, v in amendments.values() if e in a.new_elements and a.add), None)
                lines.append(f"{var[id(e)]} = {owner}.new_elements[0]" if owner else
                             f'{var[id(e)]} = m.claims[{e.claim}].element("{e.label}")   # {e.text}')
            return e, var[id(e)]
        stray = Element(0, "?", key)
        v = f"stray{len([1 for k in names if str(k).startswith('stray:')]) + 1}"
        names[f"stray:{key}"] = stray
        lines.append(f"{v} = Element(0, '?', {key!r})   # not claim wording")
        return stray, v

    facts: dict[str, tuple[object, str]] = {}
    amendments: dict[str, tuple[object, str]] = {}
    judged_keys: list[str] = []  # lane REVIEW: every judgment this reading asked (scopes the certificate)
    restates_unjudged: list[dict] = []
    groundings: dict[str, dict] = {}  # lane EXEG: item id -> what the grounding step found
    resp = Response(matter, name)
    body: list[str] = [f'r = m.respond(name="{name}")']

    with _judge.lenient():
        for it in items:
            kind = it["kind"]
            if kind == "teaches":
                r, rv = ref(it["ref"])
                where = it.get("where") or ""
                _statement(it, err)  # lane OBJ: a lead-in completed by its quotation; a reader fragment
                pl = places(it, r, matter) if r is not None and r.id in {x.id for x in matter.references.values()} \
                    else []
                multi = len(pl) > 1
                if multi:
                    it["places"] = [f"{x.short} {w}" for x, w, _ in pl]
                g = None
                if (ground and not it.get("quote") and _judge.config.judge is not None and r is not None
                        and getattr(r, "kind", "") not in OWN_KINDS and (r.text or r.passages)):
                    g = _anchor(it.get("text") or it.get("source", ""), r, where, matter,
                                f"anchor {r.short} {where or '(no pinpoint)'}", pl if multi else None)
                    groundings[it["id"]] = g
                if g is not None and g["words"] and g["place"] in ("pinpoint", "supplied"):
                    # the fact is a paraphrase over the words the grounding step found and code verified
                    gr = g.get("ref") or r
                    gv = rv if gr is r else ref(gr.id)[1]
                    cite = Pincite(gr, g["where"], g["words"])
                    call = (f'{gv}.cite({g["words"]!r}, {g["where"]!r})   # anchor found by the grounding step'
                            + (" (pinpoint supplied by the reader)" if g["pinpoint_supplied"] else ""))
                else:
                    cite = Pincite(r, where, it.get("quote") or None)
                    call = (f'{rv}.cite({it["quote"]!r}, {where!r})' if it.get("quote")
                            else f'{rv}.at({where!r})')
                if multi:
                    cite = _with_places(cite, pl)
                    call += f"   # judged against {len(pl)} places cited together: {', '.join(it['places'])}"
                fact = Teaches(cite, it.get("text") or None)
                if multi and fact.judgment:
                    _assumed_keys()[fact.judgment] = MULTI_PLACE_RATES
                facts[it["id"]] = (fact, it["id"])
                lines.append(f'{it["id"]} = Teaches({call}, {it.get("text") or None!r})')
                if g is not None and g["place"] == "elsewhere":
                    issues.append(Issue("wrong-pinpoint", "error",
                                        f"{r.short} {where}: the statement “{(it.get('text') or '')[:80]}” rests on "
                                        f"words found only at {g['where']} (grounding step): cite {g['where']}",
                                        kind="anchor", rests_on=[g["key"]] if g["key"] else []))
                elif g is not None and g["place"] in ("none", "discarded"):
                    issues.append(Issue("no-anchor", "error",
                                        f"{r.short} {where or '(no pinpoint)'}: no words of the reference carry "
                                        f"“{(it.get('text') or '')[:80]}”"
                                        + (" (the words returned were not verbatim in the reference, so they were "
                                           "discarded)" if g["place"] == "discarded" else f": {g['reason'][:160]}"),
                                        kind="anchor", rests_on=[g["key"]] if g["key"] else []))
            elif kind == "absent":
                r, rv = ref(it["ref"])
                terms = tuple(it.get("terms", ()))
                facts[it["id"]] = (Absent(r, it["what"], terms), it["id"])
                lines.append(f'{it["id"]} = Absent({rv}, {it["what"]!r}' + (f", terms={terms!r})" if terms else ")"))
            elif kind == "asserted":
                facts[it["id"]] = (Asserted(it["text"]), it["id"])
                lines.append(f'{it["id"]} = Asserted({it["text"]!r})')
            elif kind == "recites":
                e, ev = element(str(it.get("element", "")), amendments)
                facts[it["id"]] = (Recites(e), it["id"])
                lines.append(f'{it["id"]} = Recites({ev})')
            elif kind == "filed":
                facts[it["id"]] = (Filed(it.get("text", ""), ownership=it.get("ownership") or ""), it["id"])
                lines.append(f'{it["id"]} = Filed({it.get("text", "")!r}'
                             + (f', ownership={it["ownership"]!r})' if it.get("ownership") else ")"))
            elif kind == "authority":
                facts[it["id"]] = (Authority(it.get("cite", ""), it.get("proposition", ""), quote=it.get("quote") or "",
                                             section=_authority_section(it)), it["id"])
                lines.append(f'{it["id"]} = Authority({it.get("cite", "")!r}, {it.get("proposition", "")!r}, '
                             f'quote={it.get("quote") or ""!r})')
            elif kind == "amend":
                sup, sup_code = None, "None"
                if it.get("support_where"):
                    sup = Pincite(matter.spec, it["support_where"], it.get("support_quote") or None)
                    sup_code = (f'm.spec.cite({it["support_quote"]!r}, {it["support_where"]!r})'
                                if it.get("support_quote") else f'm.spec.at({it["support_where"]!r})')
                rp = tuple(it["replace"]) if isinstance(it.get("replace"), (list, tuple)) and len(it["replace"]) == 2 else None
                what = (f'incorporate={it["incorporate"]}' if it.get("incorporate") is not None
                        else f'delete={it["delete"]!r}' if it.get("delete") else f'replace={rp!r}' if rp
                        else f'add={it.get("add")!r}')
                a = resp.amend(it["claim"], add=it.get("add"), incorporate=it.get("incorporate"), support=sup,
                               delete=it.get("delete") or None, replace=rp)
                amendments[it["id"]] = (a, it["id"])
                body.append(f'{it["id"]} = r.amend({it["claim"]}, {what}, support={sup_code})')

        infs = [i for i in items if i["kind"] == "inference"]
        inf_ids = {i.get("id") for i in infs}
        done: set = set()
        ordered: list[dict] = []
        while len(ordered) < len(infs):  # lane OBJ: an inference may rest on one stated later; build those first
            ready = [i for i in infs if id(i) not in done and all(
                p not in inf_ids or p in {x.get("id") for x in ordered} or p == i.get("id")
                for p in i.get("premises", []))]
            if not ready:  # a cycle: build the rest in reading order (their missing premises are reported)
                ready = [i for i in infs if id(i) not in done]
            for i in ready:
                done.add(id(i))
                ordered.append(i)
        for it in ordered:  # lane INFER
            # lane OBJ: an unsourced assertion is not a premise (an Inference rests on facts); it is left out of the
            # inference, said so, and the inference is built over the rest
            unsourced = [p for p in it.get("premises", []) if p in facts and isinstance(facts[p][0], Asserted)]
            if unsourced:
                err("fact-left-out", f"inference {it.get('id')}: {unsourced} are assertions with no source, which "
                                     f"cannot be premises; the inference is built without them")
            prem = [p for p in it.get("premises", []) if p in facts and p not in unsourced]
            lost = [p for p in it.get("premises", []) if p not in facts]
            if lost:
                err("bad-item", f"the inference names premises that were never stated: {lost}")
            back = facts.get(it.get("backing") or "", (None, None))
            try:
                facts[it["id"]] = (Inference(it.get("conclusion", "") or "?", *[facts[p][0] for p in prem],
                                             backing=back[0]), it["id"])
            except (TypeError, ValueError) as e:
                err("bad-item", f"inference {it.get('id')}: {e}")
                continue
            lines.append(f'{it["id"]} = Inference({it.get("conclusion", "")!r}, {", ".join(facts[p][1] for p in prem)}'
                         + (f", backing={back[1]})" if back[1] else ")"))

        for it in (i for i in items if i["kind"] == "attack"):
            rej, jv = rejection(it["rejection"])
            name = it.get("argument", "")
            if rej is None:
                continue
            if name in ("Argue", "AcknowledgeAllowable", "FallsWith"):  # lane INFER: any pack scheme, and the two
                built = _build_argue(it, rej, jv, facts, amendments, element, err)  # structural answers
                if built is not None:
                    arg, call = built
                    resp.attack(rej, arg)
                    body.append(f"r.attack({jv}, {call})")
                continue
            cls = ARGUMENTS.get(name)
            if cls is None:
                err("bad-item", f"unknown argument {it.get('argument')!r}")
                continue
            missing = [f for f in it.get("facts", []) if f not in facts]
            if missing:
                err("bad-item", f"the attack names facts that were never stated: {missing}")
                continue
            fs = [facts[f][0] for f in it.get("facts", [])]
            fv = [facts[f][1] for f in it.get("facts", [])]
            need = {MissingElement: (Absent,), MissingLimitation: (Absent,), Mischaracterized: (Teaches, Depicts)}
            if cls in need:  # REAL: a Teaches given to MissingElement crashed the build in argument_text
                wrong = [v for f, v in zip(fs, fv) if not isinstance(f, need[cls])]
                if len(wrong) == len(fs) and fs:
                    err("bad-item", f"{cls.__name__} takes {' or '.join(t.__name__ for t in need[cls])} facts; "
                                    f"the reading gives it only {wrong}")
                    continue
                if wrong:  # the right kind first; the others are said to be left out, never dropped silently
                    err("fact-left-out", f"{cls.__name__} takes {' or '.join(t.__name__ for t in need[cls])} "
                                         f"facts; the reading also names {wrong}, which the code version leaves out")
                    keep = [i for i, f in enumerate(fs) if isinstance(f, need[cls])]
                    fs, fv = [fs[i] for i in keep], [fv[i] for i in keep]
            if cls in (MissingElement, Mischaracterized, MissingLimitation):
                e, ev = element(it.get("element", ""), amendments)
                if cls is MissingLimitation:
                    arg, call = cls(e, fs), f"MissingLimitation({ev}, [{', '.join(fv)}])"
                elif not fs:
                    err("bad-item", f"{cls.__name__} needs a fact")
                    continue
                else:
                    if len(fs) > 1:  # the argument takes one fact; say so rather than drop the rest silently
                        err("fact-left-out", f"{cls.__name__} takes one fact; the draft's reading also names "
                                        f"{fv[1:]}, which the code version leaves out")
                    arg, call = cls(e, fs[0]), f"{cls.__name__}({ev}, {fv[0]})"
            elif cls in (TeachesAway, DefeatsReference):
                arg, call = cls(*fs), f"{cls.__name__}({', '.join(fv)})"
            elif cls is NoRationale:
                arg, call = cls(it.get("missing", "")), f'NoRationale({it.get("missing", "")!r})'
            else:
                if it.get("amendment") not in amendments:
                    err("bad-item", f"the attack relies on an amendment that was never stated: {it.get('amendment')!r}")
                    continue
                a, av = amendments[it["amendment"]]
                ack = ExaminerSays(it["acknowledged"]) if it.get("acknowledged") else None
                arg = ByAmendment(a, absent=fs, acknowledged=ack)
                call = f"ByAmendment({av}, absent=[{', '.join(fv)}]" + (
                    f', acknowledged=ExaminerSays({it["acknowledged"]!r}))' if ack else ")")
            resp.attack(rej, arg)
            body.append(f"r.attack({jv}, {call})")

            # the argument restates its facts, so the judge is shown the draft's sentences for them too
            by_id = {x.get("id"): x for x in items if x.get("id")}
            shown = " ".join([it.get("source", "")] + [by_id[f].get("source", "") for f in it.get("facts", [])
                                                       if f in by_id])
            label = f"reading of {it['rejection']} {it['argument']}"
            v = _judge.ask(_judge.Question("restates", resp.argument_text(rej, arg), shown, label=label))
            if v is not None:
                if _judge.config.last_key:
                    judged_keys.append(_judge.config.last_key)
                if not v.ok:
                    err("misread", f"the item does not say what the draft says: {v.reason}")
            elif _judge.config.judge is not None:
                # lane REVIEW: an unanswered restates question is recorded as not judged (it was silently skipped)
                why = _judge.config.last_not_judged
                restates_unjudged.append({"label": label, "source": it.get("source", ""),
                                          "why": why or ("the installed judge asks only "
                                                         + ", ".join(sorted(_judge.config.only))
                                                         if _judge.config.only is not None else "no verdict returned")})

    # a fact the draft states that no argument relies on is a statement the code version leaves out
    used = {f for it in items if it["kind"] in ("attack", "inference")
            for f in list(it.get("facts", [])) + list(it.get("premises", [])) + [it.get("backing")]}
    for it in items:
        if it["kind"] in ("teaches", "absent", "asserted", "inference") and it.get("id") not in used:
            err("fact-left-out", f"the draft states this but no argument in the code relies on it: "
                                 f"\"{it.get('source', '')[:100]}\"")

    # lane CONF ("We should always be quoting"): each draft sentence that cites a document without quoting it
    unquoted = [it for it in items if it.get("kind") == "teaches" and not it.get("quote")]
    if unquoted:
        issues.append(Issue("citation-without-quotation", "warning",
                            f"{len(unquoted)} of {sum(1 for it in items if it.get('kind') == 'teaches')} cited "
                            f"statements quote nothing: " + "; ".join(f"{it.get('ref')} {it.get('where')}"
                                                                     for it in unquoted[:10])))
    # ---- lane EXEG: each cited statement graded; the offered quotation form of each grounded one
    grades, extra_keys = [], []
    used_facts = {id(f) for _, a in resp.attacks for f in a.all_facts()}
    for it in (i for i in items if i.get("kind") == "teaches" and i.get("id") in facts and not i.get("fragment")):
        f = facts[it["id"]][0]
        g = groundings.get(it["id"])
        row = _grade(it, f, g, flat, resp, issues, extra_keys, matter)
        row["used"] = id(f) in used_facts  # an argument of the code version rests on it
        grades.append(row)
    resp.source = "exegized attorney draft"
    resp.extra_issues = issues
    # lane REVIEW: the judgments this reading asked, so the certificate lists this response's judgments only; and the
    # restates questions left unanswered, reported as not judged by check() (info at draft, error at file)
    judged_keys += [f.judgment for f, _ in facts.values() if getattr(f, "judgment", None)]
    judged_keys += [g["key"] for g in groundings.values() if g.get("key")] + list(extra_keys)
    resp.extra_keys = list(dict.fromkeys(k for k in judged_keys if k))
    resp.extra_unjudged = [("restates", u["label"] + (f"; {u['why']}" if u["why"] else "")) for u in restates_unjudged]
    # the reading is a model stage the code version rests on; the certificate's confidence section lists it
    from .model import StageRecord
    resp.stages.append(StageRecord(
        "draft-reading", by=reader_name or getattr(reader, "name", "") or "unnamed reader",
        measured=reader_record, assumed=reader_assumed,
        note=("a model read the draft into items; code held it to the draft's words, but whether each item says "
              "what its sentence says is the reader's (and, if installed, the restates judge's) call; "
              + ("measured" if reader_record is not None else
                 "error rate assumed" if reader_assumed is not None else "unmeasured"))))
    return Exegesis(text, items, "\n".join(lines + [""] + body) + "\n", resp, issues, reader_name, unread,
                    grades, unplaced, extra_keys, {k: f for k, (f, _) in facts.items()},
                    {k: a for k, (a, _) in amendments.items()}, restates_unjudged, groundings)


def _quotation_form(ref, words: str, where: str) -> str:
    """The template sentence of a quoted fact, with its citation: ready to substitute for a paraphrase."""
    return f"{ref.short} states: “{words}” ({ref.short}, {where})."


def _grade(it: dict, f, g: dict | None, flat: str, resp: Response, issues: list, extra_keys: list,
           matter: Matter) -> dict:
    """Lane EXEG: the grade of one cited statement (GRADES), the flags that apply regardless of accuracy (FLAGS), and
    the offered quotation form. The draft's own source sentence is also checked for naming another reference."""
    from .model import names_other_reference
    from .response import GUARD_RUBRIC, _INTERVIEW
    ref, c = f.ref, f.cite
    text = it.get("text") or ""
    row = {"id": it.get("id"), "ref": ref.short, "where": it.get("where") or "",
           "statement": text or (f"“{c.quote}”" if c.quote else ""),
           "source": it.get("source", ""), "section": it.get("section"),
           "places": list(it.get("places") or []), "lead_in": it.get("lead_in"),
           "rates": (MULTI_PLACE_RATES if f.judgment and f.judgment in _assumed_keys() else None),
           "statement_words": "the draft's own" if text and normalize(text) in flat else "the reader's restatement",
           "grade": "", "reason": "", "fix": None, "flags": [], "anchor_note": "", "pinpoint_supplied": False,
           "supports_key": f.judgment, "supports_ok": (f.status == "hunch") if f.judgment else None,
           "anchor_key": (g or {}).get("key")}
    if getattr(ref, "kind", "") in OWN_KINDS:
        own_exact = bool(c.quote) and not f.paraphrase and c.status == "verified"
        row["grade"] = "exact quotation" if own_exact else "own-document characterization"
        row["reason"] = "" if own_exact else "our own specification and claims are quotation only"
        if c.quote and c.status == "verified":
            row["fix"] = _quotation_form(ref, c.quote, c.where)
    elif it.get("quote"):
        if c.status == "failed":
            row["grade"] = "wrong place" if getattr(c, "code", "") == "wrong-pinpoint" else "misquotation"
            row["reason"] = f.reason or c.note
        elif f.status == "rejected":
            row["grade"], row["reason"] = "overstatement", f.reason
        elif f.status == "elsewhere":
            row["grade"], row["reason"] = "wrong place", f.reason
        else:
            row["grade"] = "exact quotation"
            row["reason"] = ("" if not f.paraphrase else "the restatement beside it passed supports" if f.status == "hunch"
                             else "the restatement beside it was not judged")
        if c.status != "failed" and c.quote:
            row["fix"] = _quotation_form(ref, c.quote, c.where) if f.paraphrase else None
    elif g is None:
        row["grade"], row["reason"] = "not grounded", "no judge installed (or grounding off): the statement was not grounded"
    else:
        row["pinpoint_supplied"] = bool(g.get("pinpoint_supplied"))
        if g["words"]:
            row["fix"] = _quotation_form(ref, g["words"], g["where"])
            row["anchor_note"] = (f"“{g['words'][:160]}” at {g['where']}"
                                  + (" (pinpoint supplied by the reader)" if g["pinpoint_supplied"] else ""))
        if g["place"] == "elsewhere":
            row["grade"] = "wrong place"
            row["reason"] = f"the words it rests on are at {g['where']}, not at {it.get('where')}"
        elif g["words"] and f.status == "rejected":
            row["grade"], row["reason"] = "overstatement", f.reason
        elif g["words"] and f.status == "hunch":
            row["grade"] = "fair restatement"
            row["reason"] = "supports passed over the anchor" + (" (pinpoint supplied by the reader)"
                                                                if g["pinpoint_supplied"] else "")
        elif g["words"]:
            row["grade"], row["reason"] = "fair restatement", "anchored; supports not judged"
        else:
            row["grade"] = "unsupported"
            row["reason"] = ("the words returned were not verbatim in the reference (discarded): "
                             f"“{(g.get('returned') or '')[:120]}”" if g["place"] == "discarded"
                             else g.get("reason") or "no anchor")
    # regardless of accuracy: an interview (code), something called conventional or well known (guard, on a trigger)
    sentence = it.get("source") or text
    if _INTERVIEW.search(sentence):
        row["flags"].append("interview")
    if GUARD_TRIGGERS.search(sentence) and _judge.config.judge is not None:
        shown = sentence + "\n\nTHE DOCUMENTS IT RESTS ON:\n- " + resp._whose(f)
        v = _judge.ask(_judge.Question("guard", "", shown, tuple(GUARD_RUBRIC), f"statement {ref.short} "
                                                                                 f"{it.get('where') or ''}"))
        if v is not None:
            extra_keys.append(_judge.config.last_key)
            if not v.ok:
                row["flags"].append("conventional/well-known (guard)")
                issues.append(Issue("forbidden-statement", "error", f"“{sentence[:80]}”: {v.reason}", None, "guard",
                                    [_judge.config.last_key]))
    # the empirics seat's wrong-reference misses: the DRAFT's sentence names another reference than its cite's
    refs = list(matter.references.values())
    already = f.paraphrase and names_other_reference(text, [ref], refs)  # raised by the check on the fact itself
    other = [] if already else names_other_reference(sentence, [ref], refs)
    if other:
        issues.append(Issue("names-other-reference", "error",
                            f"“{sentence[:100]}” names {', '.join(r.short for r in other)}, but its citation "
                            f"resolves to {ref.short}, which it does not name"))
        row["flags"].append("names another reference")
    return row


def _build_argue(it, rej, jv, facts, amendments, element, err):
    """An attack the reader gave as ``Argue`` with a pack scheme (or a structural answer). The target is an element,
    an item of the rejection, its stated reason ("rationale") or the whole ground (none). Lane INFER."""
    name = it.get("argument")
    item = it.get("item")
    if item and not rej.items and it.get("element") and name == "Argue":
        item = None  # lane OBJ: a rejection that lists no items has no item to name; the element is the target
    if item and not any(i.id == item for i in rej.items):
        err("bad-item", f"there is no item {item!r} in {rej.id}")
        return None
    if name == "AcknowledgeAllowable":
        return AcknowledgeAllowable(item), f"AcknowledgeAllowable({item!r})"
    if name == "FallsWith":
        w = tuple(it.get("with") or ())
        return FallsWith(item, with_=w), f"FallsWith({item!r}, with_={w!r})"
    prem, pv = [], []
    for f in it.get("facts", []):
        if f in facts:
            prem.append(facts[f][0])
            pv.append(facts[f][1])
        elif f in amendments:
            prem.append(amendments[f][0])
            pv.append(amendments[f][1])
        else:
            err("bad-item", f"the attack names a fact or amendment that was never stated: {f!r}")
            return None
    tgt, tv = None, "None"
    if it.get("element"):
        tgt, tv = element(str(it["element"]), amendments)
    elif item:
        tgt, tv = item, repr(item)
    elif it.get("target") == "rationale" and rej.the_rationale is not None:
        tgt, tv = rej.the_rationale, f"{jv}.the_rationale"
    try:
        arg = Argue(it.get("scheme", ""), tgt, *prem)
    except ValueError as e:
        err("bad-item", str(e))
        return None
    return arg, f"Argue({it.get('scheme', '')!r}, {tv}" + "".join(f", {v}" for v in pv) + ")"


# ------------------------------------------------- citations
CITATION_PROMPT = "patents-citations/0.1"


def citation_prompt(paragraphs: str, matter: Matter) -> str:
    """The narrow prompt for one paragraph (or a few short ones): the text and the reference names."""
    refs = "\n".join(f"  {r.short}: {r.citation}" for r in list(matter.references.values()) + [matter.spec]
                     if r is not None)
    return f"""List every citation in the text below to one of these documents:
{refs}

Return a JSON list, one object per citation (an empty list if there is none):
  {{"reference": the short name above, "cite": the citation exactly as written in the text,
    "where": the pinpoint ("[0147]", "p. 3", "5:3-8", "claim 1", "FIG. 12"),
    "quote": the exact quoted words the citation is given for, copied from the text, or null,
    "statement": what the text says that place shows, in a few words}}
A citation with several pinpoints is one object per pinpoint. Copy, do not correct.

TEXT:
{paragraphs}
"""


def _chunks(text: str, max_chars: int) -> list[str]:
    """Paragraphs (split at blank lines), packed together up to ``max_chars``; 0 = one per chunk."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    out: list[str] = []
    for p in paras:
        if out and max_chars and len(out[-1]) + len(p) + 2 <= max_chars:
            out[-1] += "\n\n" + p
        else:
            out.append(p)
    return out


def _resolve(matter: Matter, name: str):
    key = (name or "").strip().lower()
    for r in list(matter.references.values()) + [matter.spec]:
        if r is not None and key in (r.id.lower(), r.short.lower(), r.citation.lower()):
            return r
    return None


def _tolerant(quote: str, ref) -> bool | None:
    """Diagnostic only: would the quote be found if bracketed alterations and ellipses were honoured?"""
    if not ref.text or not re.search(r"\[|\.\.\.|\u2026", quote):
        return None
    pieces = [x for x in re.split(r"\[[^\]]*\]|\.\.\.|\u2026", quote) if len(x.strip()) > 3]
    body = normalize(ref.text)
    return bool(pieces) and all(normalize(x) in body for x in pieces)


def _citations_by_reader(text: str, matter: Matter, reader, max_chars: int, workers: int) -> list[dict]:
    from concurrent.futures import ThreadPoolExecutor

    chunks = _chunks(text, max_chars)

    def read(i_chunk):
        i, chunk = i_chunk
        try:
            raw = reader(citation_prompt(chunk, matter))
            got = json.loads(raw) if isinstance(raw, str) else list(raw)
            return i, chunk, got, None
        except Exception as e:  # noqa: BLE001 - reported per chunk, never silently dropped
            return i, chunk, [], f"{type(e).__name__}: {e}"

    with ThreadPoolExecutor(max(1, workers)) as ex:
        results = list(ex.map(read, enumerate(chunks)))
    rows: list[dict] = []
    for i, chunk, got, error in results:
        if error:
            rows.append({"chunk": i, "result": "not-read", "note": error, "paragraph": chunk[:200]})
            continue
        flat = normalize(chunk)
        for c in got:
            if not isinstance(c, dict):
                rows.append({"chunk": i, "result": "bad-item", "note": repr(c)[:200]})
                continue
            row = {"chunk": i, "reference": c.get("reference"), "where": c.get("where"), "cite": c.get("cite"),
                   "quote": c.get("quote") or None, "statement": c.get("statement"), "paragraph": chunk}
            # code holds the reader to the draft: the citation and the quotation must be in that paragraph
            if not c.get("cite") or normalize(str(c["cite"])) not in flat:
                row.update(result="not-in-draft", note="the citation string is not in the paragraph")
            elif row["quote"] and normalize(str(row["quote"])) not in flat:
                row.update(result="not-in-draft", note="the quotation is not in the paragraph")
            elif (ref := _resolve(matter, str(c.get("reference") or ""))) is None:
                row.update(result="reference-not-of-record", note=f"no reference named {c.get('reference')!r}")
            elif not row["quote"]:
                row.update(reference=ref.short, result="no quotation to check")
            elif not c.get("where"):
                row.update(reference=ref.short, result="no pinpoint")
            else:
                with _judge.lenient():
                    pc = Pincite(ref, str(c["where"]), str(row["quote"]))
                row.update(reference=ref.short, result=pc.status, note=pc.note)
                if pc.status == "failed":
                    row["tolerant"] = _tolerant(str(row["quote"]), ref)
            rows.append(row)
    return rows


def check_citations(text: str, matter: Matter, reader: Callable[[str], list | str] | None = None, *,
                    max_chars: int = 0, workers: int = 1) -> list[dict]:
    """Check the quotations a draft gives for its citations to the record.

    With a ``reader`` (a model; e.g. ``adapters.claude_citation_reader()``), the draft is read
    one paragraph at a time (``max_chars`` packs short paragraphs together up to that length;
    0 = one per call; ``workers`` calls at once). The model sees only that text and the list of
    reference names, and returns each citation: reference, pinpoint, the citation as written,
    the quotation (if any) and what it is said to show. Code then holds it to the draft (the
    citation and the quotation must be in that paragraph) and runs ``Pincite`` on each quoted
    citation, so the result is the code's quote check, not the model's opinion.

    Without a reader, a regular expression is used. It knows only "Smith, col. 5, ll. 3-8",
    "Smith at 5:3-8" and "Jones \u00b6 [0034]" and MISSES every other form ("(Strempke [0147])",
    "Action p. 2", "'559 patent, claim 1", ranges, figures). Use it only as an offline fallback.
    A quotation belongs to the first citation after it, or to a parenthetical straight after
    the citation. A citation with neither is listed as "no quotation to check".
    """
    if reader is not None:
        return _citations_by_reader(text, matter, reader, max_chars, workers)
    flat = re.sub(r"\s+", " ", text)
    found = []
    for r in [x for x in list(matter.references.values()) + [matter.spec] if x is not None]:
        pat = (rf"{re.escape(r.short)}[^.;\u201c\"]{{0,40}}?(?:col\.\s*(\d+),?\s*(?:ll?\.|lines?)\s*(\d+)\s*[-\u2013]\s*(\d+)"
               rf"|(?:at\s+)?(\d+):(\d+)\s*[-\u2013]\s*(\d+)|(?:\u00b6|para(?:graph)?\.?)\s*\[?(\d{{3,5}})\]?)")
        for m in re.finditer(pat, flat):
            where = f"{m[1]}:{m[2]}-{m[3]}" if m[1] else f"{m[4]}:{m[5]}-{m[6]}" if m[4] else f"[{m[7]}]"
            found.append((m.start(), m.end(), r, where))
    found.sort(key=lambda f: f[0])
    quotes = _quotes(flat)
    rows, prev_end = [], 0
    for i, (start, end, r, where) in enumerate(found):
        nxt = found[i + 1][0] if i + 1 < len(found) else len(flat)
        before = [q for q in quotes if prev_end <= q[0] and q[1] <= start]
        after = [q for q in quotes if end <= q[0] <= end + 4 and q[1] <= nxt]  # "(\u201c...\u201d)" after the cite
        pick = after[0] if after else before[-1] if before else None
        prev_end = max(end, pick[1]) if pick else end
        if pick is None:
            rows.append({"reference": r.short, "where": where, "quote": None, "result": "no quotation to check",
                         "cite_span": (start, end)})
            continue
        with _judge.lenient():
            c = Pincite(r, where, pick[2])
        # lane REVIEW: where the citation and the quotation are in the whitespace-collapsed text, and how it failed
        rows.append({"reference": r.short, "where": where, "quote": pick[2], "result": c.status, "note": c.note,
                     "code": c.code, "keys": list(c.keys), "cite_span": (start, end), "quote_span": (pick[0], pick[1])})
    return rows
