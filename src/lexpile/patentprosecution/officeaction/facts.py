"""Facts about the record, and the arguments built from them.

A fact is checked when it is built: the quote must exist (code), and the passage
must support the statement (judge). In strict mode a failure raises, like a
compile error. An argument is checked when a response is checked, because only
then is it known which rejection it answers.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import ClassVar

from . import judge as _judge
from .errors import NotSupported
from .model import Element, ExaminerReply, ExaminerSays, Item, Pincite, Reference, normalize, window


# ---------------------------------------------------------------- facts
@dataclass(eq=False)
class Teaches:
    """One passage, one statement: what a reference says at a pinpoint.

    ``text`` is a full sentence that names the reference, so it reads on its own.
    ``judge_saw`` records what the judge was shown: the passage at the pinpoint,
    a window of the full text around the quote, or the quotation only.
    """

    cite: Pincite
    text: str | None = None  # None (the default form, operator 8 Dec 2026: "We should always be quoting"): the quotation
    status: str = field(default="unchecked", init=False)  # unchecked|verified|found|hunch|elsewhere|failed|rejected
    reason: str = field(default="", init=False)
    judge_saw: str | None = field(default=None, init=False)
    judgment: str | None = field(default=None, init=False)  # key of the judge's verdict, if asked
    elsewhere: str | None = field(default=None, init=False)  # the pinpoint that did support it, if not this one
    paraphrase: bool = field(default=False, init=False)  # the author stated the passage in other words

    def __post_init__(self):
        from .model import normalize
        strip = "“”\"' .,;:"
        q = self.cite.quote or ""
        self.paraphrase = bool(self.text) and (not q or normalize(self.text.strip(strip)) != normalize(q.strip(strip)))
        if not self.paraphrase:  # the fact is the cite alone: its sentence is generated, the exact quotation
            self.text = quotation_sentence(self.cite)
        self.status, self.reason = self.cite.status, self.cite.note
        if self.status == "failed" or self.cite.shown is None:
            return
        if not self.paraphrase:  # lane CONF: a statement that IS the quotation asks no judge (exact when verbatim)
            self.reason = "the fact is the quotation itself, found by code; no judge was asked"
            return
        if self.own_document:  # refused at check (own-document-paraphrase); asking would only spend a call
            self.reason = "a paraphrase of the applicant's own document: not asked (quote it; no setting allows this)"
            return
        self.judge_saw = self.cite.shown_scope
        q = _judge.Question("supports", self.text, self.cite.labelled,
                            label=f"{self.cite.ref.short} {self.cite.where}"
                                  + (" (quotation only)" if self.judge_saw == "quotation only" else ""))
        v = _judge.ask(q)
        self.judgment = _judge.config.last_key if v is not None else None
        if v is None:
            return
        self.reason = v.reason
        alt = _judge.elsewhere(v, self.cite.ref.id, self.cite.where, self.cite.shown or "")
        if alt:  # passed only on another passage: the fact is cited to the wrong place
            self.status, self.elsewhere = "elsewhere", alt
            self.reason = f"supported at {alt}, not at {self.cite.where} (a look-up found it): {v.reason}"
        elif v.ok:
            self.status = "hunch"
        else:
            self.status = "rejected"
            if _judge.config.strict:
                raise NotSupported(f"{self.cite.ref.short} {self.cite.where} does not support "
                                   f"\"{self.text}\": {v.reason}")

    @property
    def ref(self) -> Reference:
        return self.cite.ref

    @property
    def is_quotation(self) -> bool:
        """The fact is the quoted words themselves, found verbatim at a resolved pinpoint with no allowance (a
        trailing comma or period aside): an exact check, nothing for a judge to read."""
        c = self.cite
        return (not self.paraphrase and c.status == "verified" and bool(c.quote)
                and not [a for a in c.allowances if not a.startswith("a trailing")])


    @property
    def own_document(self) -> bool:
        """The fact is about the applicant's own document (the specification, its drawings, the claims)."""
        return getattr(self.cite.ref, "kind", "") in OWN_KINDS


# Operator rulings, 8 December 2026: "We should always be quoting", refined: "paraphrasing is actually ok for raising
# persuasion scores, but it is unacceptable for your own documents (spec, and claims), and it does generate a tiny bit
# of compile risk - but being honest, if it is pretty close, then it should still compile. The attorney is an advocate
# afterall". A fact about our own documents is its quotation (a paraphrase is the integrity error
# own-document-paraphrase, with no setting to allow it). A fact about another document (prior art, the action,
# authority) may carry the author's sentence beside its quotation; that sentence is judged by `supports`.
OWN_KINDS = ("application", "specification", "claims", "drawings")


def quotation_sentence(cite) -> str:
    """The template sentence of a quoted fact: attribution and the exact quotation (the citation follows in print)."""
    return f"{cite.ref.short} states: “{cite.quote}”" if cite.quote else f"{cite.ref.short} at {cite.where}"


def term_pattern(term: str, normalized: bool = True) -> re.Pattern | None:
    """Lane GATE: how an absence's search term is found. It matches at the START of a word only, so "duct" no longer
    hits inside "product" or "conduct" (the old substring test did, and each such hit cost a judged window). The end
    is left open on purpose: the drafted programs search stems ("calibrat", "correlat", "inclin", "batter") and rely
    on plurals and inflections ("ducts", "ducted", "pivotal") being found. ``normalized``: the pattern is for
    ``normalize``d text (else for raw text, case-insensitive, any run of whitespace between the term's words)."""
    t = normalize(term) if normalized else term.strip()
    if not t:
        return None
    body = r"\s+".join(re.escape(w) for w in t.split())
    lead = r"(?<!\w)" if re.match(r"\w", t) else ""
    return re.compile(lead + body, 0 if normalized else re.I)


def term_in(term: str, text: str) -> bool:
    """Lane GATE: ``term`` occurs in ``text`` at the start of a word (after normalization), as ``term_pattern``."""
    p = term_pattern(term)
    return bool(p and text and p.search(normalize(text)))


@dataclass(eq=False)
class Absent:
    """A reference, read as a whole, does not disclose something.

    ``what`` completes the sentence "<Reference> does not disclose ...".
    ``terms`` are the words searched for, in the original text and in any
    translation. Each hit is kept with a window of text around it in
    ``hit_windows``, for the response check to put to the judge.
    """

    ref: Reference
    what: str
    terms: tuple[str, ...] = ()
    method: str = "Full-text reading of the specification and review of all figures"
    status: str = field(default="unchecked", init=False)
    reason: str = field(default="", init=False)
    term_hits: list[str] = field(default_factory=list, init=False)
    hit_windows: list[tuple[str, str]] = field(default_factory=list, init=False)
    judgment: str | None = field(default=None, init=False)

    def __post_init__(self):
        self.terms = tuple(self.terms)
        texts = [t for t in dict.fromkeys([self.ref.quoted_text, self.ref.text]) if t]
        if not texts:
            return
        for term in self.terms:
            pat, raw = term_pattern(term), term_pattern(term, normalized=False)  # lane GATE: at a word's start
            for body in texts:
                nb = normalize(body)
                if pat is not None and pat.search(nb):
                    if term not in self.term_hits:
                        self.term_hits.append(term)
                    held = [(k, v) for k, v in self.ref.passages.items() if pat.search(normalize(v))][:3]
                    if held and all(len(v) <= 2500 for _, v in held):  # the passage that holds the hit (REAL)
                        for k, v in held:
                            if (term, f"[{self.ref.short}, {k}] {v}") not in self.hit_windows:
                                self.hit_windows.append((term, f"[{self.ref.short}, {k}] {v}"))
                        continue
                    for m in list(raw.finditer(body))[:3]:
                        self.hit_windows.append((term, window(body, m.start(), m.end(), 300)))
        if self.terms and not self.term_hits:  # mechanical check: text loaded, no search term found
            self.status = "verified"
        tr = self.ref.translation
        head = f"[{self.ref.short}, full text" + (
            f", translation: {tr.source or 'source not stated'}" if tr and tr.text and texts[0] is tr.text else "") + "]"
        q = _judge.Question("absent", self.text, f"{head} {texts[0]}", label=f"{self.ref.short} (whole)")
        v = _judge.ask(q)
        if v is None:
            return
        self.judgment = _judge.config.last_key
        self.reason = v.reason
        if v.ok:
            self.status = "hunch"
        else:
            self.status = "rejected"
            if _judge.config.strict:
                raise NotSupported(f"\"{self.text}\": {v.reason}")

    @property
    def text(self) -> str:
        return f"{self.ref.short} does not disclose {self.what}"


_FIG_SPAN_WORDS = re.compile(r"\bFIG(?:URE)?S?\.?\s*\d{1,3}[A-Z]?(?:\s*(?:,|and|or|-|–|through|to)\s*\d{1,3}[A-Z]?)*", re.I)
_CLAIM_SPAN = re.compile(r"\b(?:claims?|paragraphs?|paras?\.?|pages?|p\.|col(?:umn)?s?\.?|lines?|ll?\.)\s*\d+(?:\s*[-–,]\s*\d+)*",
                         re.I)


def bare_figure_mapping(rejection, element) -> tuple[list[str], str] | None:
    """Lane FIG2: when the examiner's mapping of ``element`` cites only figures (or a direction in a figure) and its
    words name no reference numeral: (the figure keys, the examiner's words); else None. Code only: the figure-label
    and numeral citation formats are structure."""
    from .load.figures import labels_in
    mps = [mp for mp in rejection.mappings_for(element) if not mp.acknowledged_missing]
    if not mps:
        return None
    figs, words = [], []
    for mp in mps:
        keys = [k for f in mp.features for k in (f.keys or [])]
        where = [f.where for f in mp.features if f.where] or ([mp.where] if mp.where else [])
        keys += [k for w in where for k in labels_in(w)]
        if not keys or not all(k.startswith("Fig. ") for k in keys) or any(f.unresolved for f in mp.features):
            return None
        said = " ".join(x for x in [mp.examiner_words or ""] + [f.feature or "" for f in mp.features] + where if x)
        rest = _CLAIM_SPAN.sub(" ", _FIG_SPAN_WORDS.sub(" ", said))
        if re.search(r"(?<![\w.])\d{1,4}[a-z]?'{0,2}(?![\w])", rest):
            return None
        figs += keys
        words.append(mp.examiner_words or "; ".join(x for x in [f.feature for f in mp.features] + where if x))
    return list(dict.fromkeys(figs)), " | ".join(w for w in words if w)


# Lane SAYFIX: a citation in the action's words, by its form (a paragraph, a figure, column and line, a page or line,
# a numeral "#46" or "(22)", the abstract). "claim N" is left out: in an art rejection it is the applicant's own claim.
_CITATION = re.compile(r"¶|\bpar(?:a(?:graph)?)?s?\.?\s*\[?\s*\d|\[\s*\d{3,5}\s*\]|\bfig(?:ure)?s?\.?\s*\d|"
                       r"\bcol(?:umn)?s?\.?\s*\d|\b\d{1,3}\s*:\s*\d{1,3}\b|\bp(?:age|g)?s?\.\s*\d|\bpages?\s+\d|"
                       r"\bl(?:ine)?s?\.\s*\d|\blines?\s+\d|#\s*\d|\babstract\b|\(\s*\d{1,4}[A-Za-z]?'{0,2}\s*\)", re.I)


def uncited_mapping(rejection, element) -> tuple[list, str] | None:
    """Lane SAYFIX: when every mapping of ``element`` in ``rejection`` (other than one the examiner concedes) names no
    place and no feature (its pinpoint empty, or a placeholder such as "not specified": ``model.no_pinpoint``):
    (the references, the examiner's words for it); else None. Code only: the record's fields."""
    from .model import no_pinpoint
    mps = [mp for mp in rejection.mappings_for(element) if not mp.acknowledged_missing]
    if not mps:
        return None
    for mp in mps:
        if not no_pinpoint(mp.where) or (mp.feature or "").strip() or any(
                (f.feature or "").strip() or not no_pinpoint(f.where) or f.keys for f in mp.features):
            return None
    refs = list(dict.fromkeys(mp.reference for mp in mps))
    return refs, " | ".join(dict.fromkeys(mp.examiner_words for mp in mps if (mp.examiner_words or "").strip()))


_ABBREV = re.compile(r"\b(?:e\.g|i\.e|al|no|nos|pat|pub|publ|fig|figs|para|paras|col|cols|ex|cf|vs|etc|inc|corp|co|"
                     r"ser|appl|u\.s|p|pp|l|ll|[A-Z])$", re.I)


def _sentence_ends(body: str) -> list[int]:
    """Where the action's sentences end: a period followed by a capital or an opening mark, or a blank line (code; the
    period of an abbreviation, "e.g.", "Fig.", "et al.", "U.S.", "No.", does not end one)."""
    out = []
    for m in re.finditer(r"\.\s+(?=[A-Z“\"(\[])|\n[ \t]*\n", body):
        if m.group(0).startswith(".") and _ABBREV.search(body[:m.start()]):
            continue
        out.append(m.start() + 1)
    return out


def _sentence_of(body: str, a: int, b: int, ends: list[int]) -> str:
    """The whole sentence (or sentences) of the action holding body[a:b]."""
    lo = max([e for e in ends if e <= a], default=0)
    hi = min([e for e in ends if e >= b], default=len(body))
    return body[lo:hi]


class NoPartDesignated(Absent):
    """Lane FIG2: the Office Action's mapping of a limitation cites a figure, or a direction in a figure, and names no
    reference numeral of it: ``NoPartDesignated(action, rejection, element)``. A fact about the action established
    by code, never by a judge: the examiner's words for the element are quoted from the action (found in its text)
    and contain no reference numeral once figure labels and claim numbers are set aside. It fills the side premise
    of ``prima-facie-case-not-made`` (an absence over the office action) for the designation argument under
    37 CFR 1.104(c)(2). Whether the argument carries is a persuasion matter; it needs no figure judgment."""

    def __init__(self, action: Reference, rejection, element: Element):
        self.ref, self.rejection, self.element = action, rejection, element
        self.terms, self.term_hits, self.hit_windows, self.judgment = (), [], [], None
        self.code = ""
        got = bare_figure_mapping(rejection, element)
        self.figures, self.words = (got if got else ([], ""))
        # lane SAYFIX: the same move when the record's mapping names no place at all ("not specified", empty)
        un = None if got else uncited_mapping(rejection, element)
        self.uncited = un is not None
        self.cited_refs = un[0] if un else []
        if un:
            self.words = un[1]
            self.what = f"any passage of {self._refs()} for “{element.text}”"
            self.method = ("code: the record's mapping of this limitation names no place and no feature, and the "
                           "action's sentence holding the examiner's words for it was searched for a citation")
        else:
            self.what = (f"any reference numeral or other designation of the part of "
                         f"{', '.join(k.replace('Fig.', 'Figure') for k in self.figures) or 'the cited figure'} relied "
                         f"on for “{element.text}”")
            self.method = ("code: the examiner's words for this limitation, quoted from the action, searched for a "
                           "reference numeral after figure labels and claim numbers were set aside")
        if getattr(action, "kind", "") != "office_action":
            self.status, self.code = "failed", "wrong-reference"
            self.reason = f"{action.short} is not the office action"
            return
        if not got and not un:
            self.status, self.code = "failed", "part-designated"
            mps = [mp for mp in rejection.mappings_for(element) if not mp.acknowledged_missing]
            from .model import no_pinpoint
            feats = [x for mp in mps for x in [mp.feature] + [f.feature for f in mp.features] if (x or "").strip()]
            if not mps:
                self.reason = f"the record holds no mapping of {element.id} under this rejection"
            elif feats:
                self.reason = (f"the examiner's mapping of {element.id} names a feature (“{feats[0][:80]}”), so the "
                               f"action does point to something for it")
            elif any(not no_pinpoint(u) for mp in mps for f in mp.features for u in f.unresolved):
                self.reason = (f"the examiner's citation for {element.id} "
                               f"({'; '.join(dict.fromkeys(u for mp in mps for f in mp.features for u in f.unresolved))}) "
                               f"was not resolved by code, so it is not known to cite a figure only")
            else:
                self.reason = (f"the examiner's mapping of {element.id} cites more than a figure, or names a reference "
                               f"numeral or a feature, so the action does designate a part")
            return
        body = action.quoted_text
        if un:
            self._check_uncited(body, element)
            return
        if body is None:
            self.status, self.reason = "unchecked", "the action's text is not loaded, so its words were not checked"
            return
        parts = [w.strip() for w in self.words.split(" | ") if w.strip()]
        lost = [w for w in parts if normalize(w) not in normalize(body)]
        if lost:
            self.status, self.code = "failed", "quote-not-found"
            self.reason = f"the examiner's words “{lost[0][:80]}” are not in the action's text"
            return
        self.status = "verified"
        self.reason = (f"code: the examiner's words “{self.words[:200]}” are in the action and name no reference "
                       f"numeral of {', '.join(self.figures)}")

    def _refs(self) -> str:
        names = [r.short for r in self.cited_refs]
        return names[0] if len(names) == 1 else ", ".join(names[:-1]) + f" or {names[-1]}" if names else "the reference"

    def _check_uncited(self, body, element) -> None:
        """Lane SAYFIX: the record names no place for the limitation; the action itself must cite none near the
        examiner's words for it. Code: the words are found in the action (every occurrence), and the sentence that
        holds them, before and after the words, holds no citation (``_CITATION``): a citation anywhere in it may be the
        examiner's for a list that includes this limitation. Anything else refuses: the printed sentence "The Office
        Action does not identify any passage of X for ..." must be true as the action reads."""
        from .model import find_span
        if body is None:
            self.status, self.reason = "unchecked", "the action's text is not loaded, so its words were not checked"
            return
        parts = [w.strip() for w in self.words.split(" | ") if w.strip()]
        if not parts:
            self.status, self.code = "failed", "quote-not-found"
            self.reason = (f"the record holds no examiner's words for {element.id}, so code cannot show where the "
                           f"action speaks to it or that it cites nothing there")
            return
        ends = _sentence_ends(body)
        for w in parts:
            spans = []
            start = 0
            while start < len(body):
                sp = find_span(body[start:], w)
                if sp is None:
                    break
                spans.append((start + sp[0], start + sp[1]))
                start += sp[1]
            if not spans:
                self.status, self.code = "failed", "quote-not-found"
                self.reason = f"the examiner's words “{w[:80]}” are not in the action's text"
                return
            for a, b in spans:
                stretch = _sentence_of(body, a, b, ends)
                hit = _CITATION.search(stretch)
                if hit:
                    self.status, self.code = "failed", "passage-cited"
                    near = stretch[max(0, hit.start() - 40):hit.end() + 30].replace("\n", " ")
                    self.reason = (f"the action's sentence holding the examiner's words for {element.id} cites "
                                   f"something (…{near}…); it may be the place relied on, so code cannot say the "
                                   f"action identifies no passage for it")
                    return
        self.status = "verified"
        self.reason = (f"code: the record's mapping of {element.id} names no place or feature, and the action's "
                       f"sentence holding its words “{self.words[:200]}” cites nothing")

    @property
    def text(self) -> str:
        if getattr(self, "uncited", False):
            return (f"For “{self.element.text}” the Office Action states “{self.words}”, citing no passage of "
                    f"{self._refs()}")
        return (f"For “{self.element.text}” the Office Action states “{self.words}”, naming no reference numeral of "
                f"{', '.join(k.replace('Fig.', 'Figure') for k in self.figures) or 'the cited figure'}")


@dataclass(eq=False)
class Asserted:
    """A technical statement with no source behind it: attorney argument.

    It compiles as a declared gap, so it blocks filing until it is sourced.
    """

    text: str
    status: ClassVar[str] = "needs_support"


class Depicts:
    """A fact about a figure. Two forms (lane FIG2):

    **Text-first** (preferred): ``Depicts(ref.figure("FIG. 12"), numerals=(152, 20), text=ref.cite(quote, where))``.
    It claims only that the numerals are printed in the figure and what the quoted passage says about them.
    Presence is a LOOKUP in the sheet inventory (two image reads per sheet, agreed: class ``sheet-inventory``, an
    assumed rate); the passage is the quotation, checked by code (exact when verbatim at a resolved pinpoint). No
    image judgment is made. Each numeral must be in the quotation (``numeral-not-quoted``); one the inventory lists
    in neither read is ``numeral-not-in-figure``; one only one read lists ("uncertain"), or a sheet with no
    inventory, is put to the figure judge as a narrow presence question (a visual reading, below). For the
    applicant's own figures this is the only form: point (figure and numeral) and quote the specification.

    **Visual reading**: ``Depicts(ref, "Fig. 5", "statement", numerals=())``: a statement about arrangement,
    orientation or relative position that no text states. The figure judge (a panel of two reads) is shown the
    upright sheet(s) and answers shown / not-shown / cannot-tell (or beyond-drawing). "cannot-tell" leaves the fact
    ``undetermined``: not a refusal, not an integrity error, left out of the integrity product and listed
    (``figure-undetermined``). About the applicant's own drawings a visual reading is ``own-document-paraphrase``
    and is never asked. Nothing here edits a numeral."""

    def __init__(self, ref, figure=None, text=None, numerals=()):
        from .model import FigureEntry, figure_key
        self.quote = None  # the Pincite of the text-first form
        if isinstance(ref, FigureEntry):  # Depicts(ref.figure("FIG. 12"), numerals=..., text=ref.cite(...))
            if figure is not None and text is None:
                text, figure = figure, None
            self.ref, self.figure = ref.ref, ref.key
        elif ref is None:
            raise ValueError("Depicts: the record holds no such figure (ref.figure(...) returned None)")
        else:
            self.ref, self.figure = ref, figure_key(figure or "")
        if isinstance(text, Pincite):
            self.quote, self.text = text, None
        else:
            self.text = text or ""
        self.numerals = tuple(str(n) for n in (numerals or ()))
        self.status, self.reason, self.judgment, self.sheets, self.value = "unchecked", "", None, (), ""
        self.presence: dict[str, str | None] = {}  # numeral -> present | uncertain | absent | None (lane FIG2)
        self.code = ""  # numeral-not-quoted | numeral-not-in-figure | quote-not-found ... (an error by code)
        self.lookup = False  # presence established by the sheet inventory (allowance class sheet-inventory)
        if self.text_first:
            self._text_first()
        else:
            self._visual()

    @property
    def text_first(self) -> bool:
        return self.quote is not None

    @property
    def own_document(self) -> bool:
        return getattr(self.ref, "kind", "") in OWN_KINDS

    @property
    def visual(self) -> bool:
        """The fact rests on a figure judgment (a visual reading), not only on a lookup and a quotation."""
        return self.judgment is not None

    @property
    def cite(self) -> Pincite:
        return self.quote if self.quote is not None else self.ref.at(self.figure)

    def _text_first(self):
        c = self.quote
        nums = ", ".join(self.numerals)
        self.text = (f"{self.ref.short} {self.figure.replace('Fig.', 'FIG.')} shows {('numeral ' if len(self.numerals) == 1 else 'numerals ') + nums if nums else 'the parts quoted'}"
                     f"; {quotation_sentence(c)}")
        if c.status == "failed":
            self.status, self.code, self.reason = "failed", getattr(c, "code", "") or "quote-not-found", c.note
            return
        if c.ref is not self.ref:
            self.status, self.code = "failed", "depicts-other-document"
            self.reason = f"the quotation is from {c.ref.short}, the figure is {self.ref.short}'s"
            return
        if not self.numerals:
            self.status, self.code = "failed", "numeral-not-quoted"
            self.reason = "a text-first figure fact names the numeral(s) it points to (numerals=...)"
            return
        from .model import quoted_numerals
        quoted = set(quoted_numerals(c.quote or "")) | set(re.findall(r"(?<![\w.])\d{1,4}[a-z]?'{0,2}(?![\w])",
                                                                     c.quote or ""))
        missing = [n for n in self.numerals if n not in quoted]
        if missing:
            self.status, self.code = "failed", "numeral-not-quoted"
            self.reason = f"numeral(s) {', '.join(missing)} are not in the quoted words, so the quotation does not say what they are"
            return
        if self.ref.figure(self.figure) is None:
            self.status, self.reason = "unchecked", f"{self.ref.short} has no {self.figure} in the record"
            return
        self.presence = {n: self.ref.presence(self.figure, n) for n in self.numerals}
        absent = [n for n, s in self.presence.items() if s == "absent"]
        if absent:
            self.status, self.code = "failed", "numeral-not-in-figure"
            self.reason = (f"the sheet inventory (two reads) lists numeral(s) {', '.join(absent)} in neither read of "
                           f"{self.ref.short} {self.figure}")
            return
        unsure = [n for n, s in self.presence.items() if s != "present"]
        if not unsure:
            self.status, self.lookup = "verified", True
            self.reason = (f"presence of {nums} in {self.figure}: looked up in the sheet inventory (both reads list "
                           f"them); the passage: {c.status}")
            return
        # one read only, or no inventory: a narrow presence question to the figure judge (a visual reading)
        statement = (f"{self.ref.short} {self.figure.replace('Fig.', 'FIG.')} has reference numeral(s) "
                     f"{', '.join(unsure)} printed in it.")
        self._ask(statement, unsure, presence_only=True)
        if self.status == "hunch":
            self.lookup = any(s == "present" for s in self.presence.values())

    def _visual(self):
        if self.own_document:
            # operator (8 Dec 2026): our own documents are pointed at and quoted, never glossed; refused at check
            self.reason = ("a visual reading of the applicant's own drawings: not asked (point to the figure and "
                           "numeral and quote the specification: Depicts(spec.figure(...), numerals=..., text=spec.cite(...)))")
            return
        self._ask(self.text, list(self.numerals))

    def _ask(self, statement: str, numerals: list, presence_only: bool = False):
        caption = self.ref.passage(self.figure)
        ent = self.ref.figure(self.figure) if hasattr(self.ref, "figure") else None
        tied = "; ".join(f"{x['name']} {x['numeral']} ({x['where']})" for x in (ent or {}).get("numerals", [])[:20])
        shown = f"[{self.ref.short}, {self.figure}] FIGURE {self.ref.id} {self.figure}" + (
            f"\n[{self.ref.short}, caption of {self.figure}] {caption}" if caption else "") + (
            f"\nTHE TEXT TIES TO {self.figure}: {tied}" if tied else "")
        images = self.ref.figure_images([self.figure]) if hasattr(self.ref, "figure_images") else None
        rubric = _judge.FIGURE_RUBRIC + ((f"The STATEMENT relies on numeral(s) {', '.join(map(str, numerals))}.",)
                                         if numerals else ()) + (
            ("Only whether each numeral is printed in this figure is asked; read it as printed, never as a "
             "similar numeral.",) if presence_only else ())
        q = _judge.Question("figure", statement, shown, rubric, label=f"{self.ref.short} {self.figure}"
                            + (" (presence)" if presence_only else ""), images=images or ())
        if _judge.config.judge is not None and not getattr(_judge.config.judge, "sees_images", False):
            # the installed judge cannot be shown a drawing: not asked, never a false "no"
            self.reason = "not judged: the installed judge cannot be shown the figure"
            return
        if _judge.config.judge is not None and not images:
            # no sheet image of this figure is in the record: nothing can be shown, so it is not asked
            self.reason = f"not judged: the record holds no sheet image of {self.ref.short} {self.figure}"
            return
        v = _judge.ask(q)
        if v is None:
            return
        self.judgment = _judge.config.last_key
        self.sheets = tuple(x[0] for x in images or ())
        self.value = _judge.figure_value(v)
        self.reason = (f"beyond what a drawing can show: {v.reason}" if self.value == "beyond-drawing"
                       else v.reason)
        if self.value == "shown":
            self.status = "hunch"
        elif self.value in _judge.FIGURE_VALUES_UNDETERMINED:
            self.status = "undetermined"  # lane FIG2: not a refusal; left out of the integrity product, listed
        else:
            self.status = "rejected"
            if presence_only and self.value == "not-shown":
                self.status, self.code = "failed", "numeral-not-in-figure"
            elif _judge.config.strict:
                raise NotSupported(f"{self.ref.short} {self.figure} does not show \"{self.text}\": {v.reason}")


@dataclass(eq=False)
class Recites:
    """What a claim recites, in its own words. Checked by code: the words are the element's."""

    element: Element
    status: ClassVar[str] = "verified"

    @property
    def text(self) -> str:
        return f"Claim {self.element.claim} recites “{self.element.text}”"


@dataclass(eq=False)
class Rebuts:
    """An answer to the examiner's reply to an earlier argument, with new facts.

    Put it on an argument as ``rebuts=`` (or among a rationale argument's facts)
    so that repeating an argument the examiner already answered engages that
    answer instead of restating it.
    """

    reply: ExaminerReply
    facts: list = field(default_factory=list)
    text: str = ""

    def __init__(self, reply: ExaminerReply, *facts, text: str = ""):
        self.authored = bool(text)
        self.reply, self.facts, self.text = reply, list(facts), text or (
            f"The Office Action's reply that {reply.text.rstrip('.')} does not address "
            + "; ".join(getattr(f, "text", "") for f in facts if getattr(f, "text", "")))

    status: ClassVar[str] = "argument"


Fact = Teaches | Absent | Asserted | Depicts | Recites | Rebuts  # also Filed and ExaminerSays, for Argue


def flat_facts(facts) -> list:
    """Facts with any Rebuts or Inference opened up into itself followed by its own facts (an Inference: its
    premises, then its backing)."""
    out = []
    for f in facts:
        out.append(f)
        if isinstance(f, Rebuts):
            out += flat_facts(f.facts)
        elif isinstance(f, Inference):
            out += flat_facts(f.premises + ([f.backing] if f.backing is not None else []))
    return out


# ------------------------------------------------------------ arguments
@dataclass(eq=False)
class Argument:
    """An argument's sentences are generated from its scheme (lane INFER, operator 8 Dec 2026: "the actual arguments
    are just a prose version of the legal standard and the cited passages"): the rule sentence(s), slot-filled fact
    sentences and the scheme's conclusion template. There is no free ``text=``: a sentence of the author's own
    reasoning is an ``Inference`` premise (named premises, one conclusion sentence), where it can be counted,
    guarded and judged."""
    scheme: ClassVar[str] = ""
    target: ClassVar[str] = ""  # "element" | "rationale" | "amendment" | "item"
    text: ClassVar[None] = None  # removed (lane INFER); kept as a class attribute so old readers see None
    rebuts: Rebuts | None = field(default=None, kw_only=True)

    def facts(self) -> list:
        return []

    def all_facts(self) -> list:
        """Every fact the argument rests on, including those of a rebuttal."""
        return flat_facts(self.facts() + ([self.rebuts] if self.rebuts is not None else []))

    def rebuttal(self) -> Rebuts | None:
        return self.rebuts or next((f for f in self.facts() if isinstance(f, Rebuts)), None)


def _as_list(x) -> list:
    """A premise field as a list (lane FRICTION2: a single fact, a list or a tuple are all accepted; None is none)."""
    if x is None:
        return []
    return list(x) if isinstance(x, (list, tuple)) else [x]


# Lane FRICTION2: a named argument class takes the premise kinds its pack scheme's slots take (``accepted_types``);
# a premise of another kind is reported by the check (premise-kind-not-accepted), never a crash. The field names say
# what the premise usually is; any accepted kind may sit in them.
@dataclass(eq=False)
class MissingElement(Argument):
    """102: the single reference does not disclose a claim element. ``absent``: an Absent (or a list of premises)."""

    element: Element
    absent: Absent
    scheme: ClassVar[str] = "no-anticipation-missing-element"
    target: ClassVar[str] = "element"

    def facts(self):
        return _as_list(self.absent)


@dataclass(eq=False)
class Mischaracterized(Argument):
    """102: the passage (or figure) the examiner mapped to the element does not disclose it. ``shows``: a Teaches or
    Depicts (or a list of premises; an ExaminerSays is accepted, the scheme has an examiner_position slot)."""

    element: Element
    shows: Teaches | Depicts
    scheme: ClassVar[str] = "no-anticipation-mischaracterized"
    target: ClassVar[str] = "element"

    def facts(self):
        return _as_list(self.shows)


@dataclass(eq=False)
class MissingLimitation(Argument):
    """103: even combined, the references do not teach or suggest a limitation.

    Every reference in the combination must be covered: by an ``Absent``, by the examiner's concession (recorded on
    the mapping, or an ``ExaminerSays`` premise quoting the action's words verbatim), or by a quotation from that
    reference at the place the examiner cited for the limitation. ``absent`` takes any of these (one, or a list).
    """

    element: Element
    absent: list[Absent]
    scheme: ClassVar[str] = "no-obviousness-missing-limitation"
    target: ClassVar[str] = "element"

    def facts(self):
        return _as_list(self.absent)

    @property
    def acknowledged(self):
        """The examiner's statements among the premises (lane FRICTION2), first one or None."""
        return next((f for f in self.facts() if isinstance(f, ExaminerSays)), None)


def _check_rules(scheme: str, rules) -> tuple:
    """The rule(s) an argument names (``rules=``): each must be one its scheme may rest on (D.2)."""
    from .rules import RULES, SCHEME_RULE, SCHEME_RULE_OPTIONS
    rules = (rules,) if isinstance(rules, str) else tuple(rules or ())
    allowed = tuple(SCHEME_RULE.get(scheme, ())) + SCHEME_RULE_OPTIONS.get(scheme, ())
    for k in rules:
        if k not in RULES or RULES[k].print_only or k not in allowed:
            raise ValueError(f"rule {k!r} is not one scheme {scheme!r} may rest on; it may name: {', '.join(allowed)}")
    return rules


class _OnRationale(Argument):
    target: ClassVar[str] = "rationale"

    def __init__(self, *facts, rebuts: Rebuts | None = None,
                 purpose: Teaches | None = None, rationale=None, rules: tuple = ()):
        self._facts = list(facts)
        self.rules = _check_rules(type(self).scheme, rules)
        self.rebuts = rebuts
        self.purpose = purpose
        self.rationale = rationale  # which stated reason is attacked; default: the rejection's general one
        if purpose is not None and purpose not in self._facts:
            self._facts.insert(0, purpose)

    def facts(self):
        return list(self._facts)


class TeachesAway(_OnRationale):
    """103: a reference discourages the modification the examiner proposes."""

    scheme: ClassVar[str] = "teaching-away"


class DefeatsReference(_OnRationale):
    """103: the modification would make a reference unfit for its intended purpose.

    ``purpose=`` names the fact that states the reference's intended purpose,
    with a pincite. If it is not given, the first quoted ``Teaches`` about an
    applied reference is taken to state it.
    """

    scheme: ClassVar[str] = "combination-defeats-reference"


@dataclass(eq=False)
class NoRationale(Argument):
    """103: the office action gives no reasoned basis to combine. Attorney argument only.

    ``missing`` completes "The Office Action does not articulate a reasoned basis
    for the proposed combination: ...". It is the author's own reasoning, so it is an
    ``Inference`` (lane INFER): pass one, with the facts it rests on; a plain string is read
    as an Inference whose one premise is the examiner's stated reason (the action's own
    words), so it is still counted, guarded and judged (``follows``).
    """

    missing: "str | Inference"
    rationale: object = field(default=None, kw_only=True)  # which stated reason; default: the general one
    scheme: ClassVar[str] = "no-rationale-to-combine"
    target: ClassVar[str] = "rationale"

    def facts(self):
        # lane FRICTION2: a fact given as ``missing`` is a premise (the check then says whether its kind is accepted)
        return [] if self.missing is None or isinstance(self.missing, str) else _as_list(self.missing)


@dataclass(eq=False)
class ByAmendment(Argument):
    """The claim as amended recites something the applied references lack.

    Give an ``Absent`` for every applied reference, or the examiner's own
    acknowledgment of the difference.
    """

    amendment: "object"
    absent: list[Absent] = field(default_factory=list)
    acknowledged: ExaminerSays | None = None
    scheme: ClassVar[str] = "distinguished-by-amendment"
    target: ClassVar[str] = "amendment"

    def __post_init__(self):
        # lane FRICTION2: an ExaminerSays put among the absences is the acknowledgment
        if self.acknowledged is None:
            self.acknowledged = next((f for f in _as_list(self.absent) if isinstance(f, ExaminerSays)), None)

    def facts(self):
        return [f for f in _as_list(self.absent) if f is not self.acknowledged]


# ------------------------------------------- answers to non-art grounds
# Each maps to the Lexpile pack scheme for the ground it answers (scheme_for). The
# kind of cure (claims, drawings, specification) is a field, not a scheme.
@dataclass(eq=False)
class _OnItem(Argument):
    """An answer to one item of a non-art ground (or to the whole ground if it has no items)."""

    target: ClassVar[str] = "item"

    @property
    def item_id(self) -> str | None:
        it = getattr(self, "item", None)
        return it.id if isinstance(it, Item) else it

    def scheme_for(self, ground: str, basis: str = "") -> str:
        return type(self).scheme


@dataclass(eq=False)
class CureByAmendment(_OnItem):
    """112(a), 112(b), objection: the claims are amended to remove the problem.

    Scheme by ground: objection -> objection-cured-by-amendment; 112(b) ->
    indefiniteness-cured-by-amendment; 112(a) -> distinguished-by-amendment. The
    pack has no amendment-only scheme for 101 or double patenting: use ``Argue``.
    """

    item: str | Item | None
    amendment: "object"
    scheme: ClassVar[str] = ""
    cure: ClassVar[str] = "claims"

    def scheme_for(self, ground, basis=""):
        return {"objection": "objection-cured-by-amendment", "112b": "indefiniteness-cured-by-amendment",
                "112a": "distinguished-by-amendment"}.get(ground, "")


@dataclass(eq=False)
class Traverse(_OnItem):
    """The examiner is wrong on this item, shown by facts from the specification or the claims.

    Scheme by ground: 112(a) -> written-description-shown or enablement-shown (by the
    item's basis); 112(b) -> definite-as-written; double patenting ->
    claims-patentably-distinct; objection -> objection-traversed. For 101 name the
    step with EligibleNoException, EligiblePracticalApplication or EligibleSignificantlyMore.
    """

    item: str | Item | None
    facts_: list = field(default_factory=list)
    scheme: ClassVar[str] = ""

    def __init__(self, item, *facts, rebuts: Rebuts | None = None):
        self.item, self.facts_, self.rebuts = item, list(facts), rebuts

    def facts(self):
        return list(self.facts_)

    def scheme_for(self, ground, basis=""):
        if ground == "112a":
            return "enablement-shown" if basis == "112a-enablement" else "written-description-shown"
        return {"112b": "definite-as-written", "odp": "claims-patentably-distinct",
                "objection": "objection-traversed"}.get(ground, "")


OWNERSHIP = ("common", "joint-research-agreement")


@dataclass(eq=False)
class TerminalDisclaimer(_OnItem):
    """Double patenting: a terminal disclaimer over the conflicting patent or application is filed.

    ``ownership`` states the basis 37 CFR 1.321(c) needs: "common" (the application and the reference are
    commonly owned) or "joint-research-agreement". It is a fact about the applicant's own filing, taken as
    given and listed in the certificate as not checked; code checks only that it is stated."""

    item: str | Item | None = None
    over: str = ""  # the patent or application disclaimed over
    ownership: str = ""
    scheme: ClassVar[str] = "terminal-disclaimer-filed"


@dataclass(eq=False)
class HoldInAbeyance(_OnItem):
    """Ask that the item be held in abeyance. A complete reply only for objections of form.

    Not an argument and not in the pack: it compiles as a declared gap.
    """

    item: str | Item | None = None
    until: str = "allowable subject matter is indicated"
    scheme: ClassVar[str] = "held-in-abeyance"


@dataclass(eq=False)
class CorrectedDrawings(_OnItem):
    """Objection to the drawings: replacement sheets are submitted (objection-cured-by-amendment)."""

    item: str | Item | None
    change: str  # what the replacement sheets change, e.g. "Fig. 3 adds reference numeral 22"
    support: Pincite | None = None  # where the application as filed shows it (no new matter)
    scheme: ClassVar[str] = "objection-cured-by-amendment"
    cure: ClassVar[str] = "drawings"


@dataclass(eq=False)
class AmendSpecification(_OnItem):
    """Objection to the specification (or title, abstract): it is amended (objection-cured-by-amendment)."""

    item: str | Item | None
    change: str
    support: Pincite | None = None
    scheme: ClassVar[str] = "objection-cured-by-amendment"
    cure: ClassVar[str] = "specification"


@dataclass(eq=False)
class AcknowledgeAllowable(_OnItem):
    """An objection to a claim the examiner found allowable if rewritten in independent form: the reply
    acknowledges the indication and keeps the claim in dependent form while its base claim is argued.

    Structural, not judged: the claim must be one the record lists as allowed or objected-allowable. The claim
    is clear only once every claim it depends from is clear (the objection falls away with them). Not in the pack:
    it compiles as a procedural sentence and a conclusion."""

    item: str | Item | None = None
    scheme: ClassVar[str] = "acknowledged-allowable"


@dataclass(eq=False)
class FallsWith(_OnItem):
    """A derivative item: one that stands or falls with other items (e.g. a 112 point stated only as a
    consequence of another). Its standing is the standing of those items; nothing is judged for it. Not in the
    pack: it compiles as a conclusion over the arguments that answer the items it follows."""

    item: str | Item | None = None
    with_: tuple = ()  # the item ids it follows
    scheme: ClassVar[str] = "falls-with"

    def __post_init__(self):
        self.with_ = (self.with_,) if isinstance(self.with_, str) else tuple(self.with_)


# ------------------------------------------------- any pack scheme: Argue
@dataclass(eq=False)
class Filed:
    """Something filed with the reply: a terminal disclaimer, an election, a declaration (procedural).

    A fact about the applicant's own paper: taken as given, never put to a judge as something to prove, and
    listed in the certificate as "asserted by the applicant's own filing, not checked". What a scheme genuinely
    needs from it is a named field checked by code: ``ownership`` for a terminal disclaimer."""

    text: str
    ownership: str = ""  # for a terminal disclaimer: "common" or "joint-research-agreement"
    status: ClassVar[str] = "procedural"


@dataclass(eq=False)
class Authority:
    """A premise of law the author adds: a case or MPEP passage, with the proposition it is cited for.

    ``quote`` (exact words) is checked against the pinned authority extracts shipped with the package (and the
    local MPEP cache when ``PATENTS_MPEP_CACHE`` names it); when no copy holds it the premise is reported as
    unchecked (a warning at draft, an error at file). ``proposition`` is the author's own sentence: it is
    guarded, and a judge asks whether the quotation supports it."""

    cite: str  # e.g. "MPEP 804, subsection II.B.3"
    proposition: str
    quote: str = ""
    section: str = ""  # an MPEP section number, to narrow the search ("804")
    status: str = field(default="unchecked", init=False)  # found | not-found | unchecked
    found_in: str = field(default="", init=False)

    def __post_init__(self):
        from .rules import find_authority
        if self.quote:
            where = find_authority(self.quote, self.section)
            self.status, self.found_in = ("found", where) if where else ("not-found", "")

    @property
    def text(self) -> str:
        return self.proposition


DEFINITION_VERBS = ("means", "is defined as", "refers to")


@dataclass(eq=False)
class Definition:
    """A definition the specification itself gives for a claim term, quoted word for word at its pinpoint.

    Operator ruling, 8 December 2026: claim construction is allowed only by verbatim definition. A
    claim-construction answer needs one; the sentence it prints is generated from it, never written by the
    author: ``The specification states that "<term>" means "<exact words>"`` (``verb`` may be one of
    ``DEFINITION_VERBS``), cited to the pinpoint. Code checks the quotation at the pinpoint (a paraphrase raises
    ``QuoteNotFound`` when the pincite is built) and that the quoted words contain the term (``fault``). One
    narrow judge question (kind ``defines``), shown the term and the passage and nothing else, asks whether
    the quoted words define the term, as opposed to giving an example or an embodiment."""

    term: str
    cite: Pincite
    verb: str = "means"
    status: str = field(default="unchecked", init=False)  # the Teaches vocabulary: unchecked|verified|found|hunch|failed|rejected
    reason: str = field(default="", init=False)
    fault: str = field(default="", init=False)  # a code fault found when built (the quoted words lack the term)
    judgment: str | None = field(default=None, init=False)

    def __post_init__(self):
        self.term = (self.term or "").strip()
        if self.verb not in DEFINITION_VERBS:
            raise ValueError(f"verb must be one of {DEFINITION_VERBS}, not {self.verb!r}")
        if not self.term or not self.cite.quote:
            raise ValueError("a Definition names the term and quotes the specification's own words at a pinpoint")
        self.status, self.reason = self.cite.status, self.cite.note
        if self.status == "failed":
            return
        if normalize(self.term) not in normalize(self.cite.quote):
            self.fault = (f"the quoted words do not contain the term “{self.term}”; quote the place where the "
                          f"specification defines that term")
            return
        q = _judge.Question("defines", f"“{self.term}”", self.shown,
                            label=f"{self.cite.ref.short} {self.cite.where} defines “{self.term}”")
        v = _judge.ask(q)
        if v is None:
            return
        self.judgment = _judge.config.last_key
        self.reason = v.reason
        if v.ok:
            self.status = "hunch"
        else:
            self.status = "rejected"
            if _judge.config.strict:
                raise NotSupported(f"{self.cite.ref.short} {self.cite.where} does not define “{self.term}”: "
                                   f"{v.reason}")

    @property
    def shown(self) -> str:
        """What the `defines` judge sees: the quoted words, and the passage at the pinpoint (a window of about
        2,000 characters around the quotation when the passage is longer). Nothing else."""
        passage = self.cite.labelled or f"[{self.cite.ref.short}, {self.cite.where}] {self.cite.quote}"
        if len(passage) > 2000:
            label, _, body = passage.partition("] ")
            i = body.find(self.cite.quote)
            if i >= 0:  # found as written: a window that never cuts the quotation (else the whole passage)
                a, b = max(0, i - 700), min(len(body), i + len(self.cite.quote) + 700)
                passage = f"{label}, an excerpt] " + ("..." if a else "") + body[a:b] + ("..." if b < len(body) else "")
        return f"QUOTED: “{self.cite.quote}”\nPASSAGE {passage}"

    @property
    def ref(self) -> Reference:
        return self.cite.ref

    @property
    def text(self) -> str:
        """The only sentence about what a claim term means that a response may print (by template)."""
        return f"The specification states that “{self.term}” {self.verb} “{self.cite.quote}”"


# ------------------------------------------------------------ the author's own reasoning: Inference (lane INFER)
class Inference:
    """The one place an author writes a sentence of argument: named premises and ONE conclusion sentence.

    Operator, 8 December 2026: "the actual arguments are just a prose version of the legal standard and the cited
    passages. Arguments can be reconstructed from that." What is left over is the attorney's own reasoning, and it
    lives here, so it can be counted and judged:

    - ``premises``: facts (Teaches, Absent, Depicts, Recites, Definition, Authority, Filed, ExaminerSays) or other
      Inferences. Never a bare sentence: quote it, or make it an Inference of its own. At least one is needed
      (``inference-no-premise``).
    - ``conclusion``: one author sentence. The guard runs on it (integrity; an Inference about our own specification or
      claims must still not characterize them). One narrow persuasion question, ``follows``, is shown only the
      premises' sentences and the conclusion: do they, as quoted, support it as a reasonable inference? A conclusion
      that only restates a premise is flagged ``inference-restates-premise`` (info: use the fact).
    - ``backing``: a declaration (``Filed("Declaration of ... under 37 CFR 1.132")``, or a string naming one) or a
      further fact. Without it the report carries ``inference-unbacked``: an examiner can dismiss the conclusion as
      attorney argument without evidence; a further quotation or a declaration would back it.

    Usable as a premise of any argument (it fills no slot that asks for a source of a given kind; its premises do).
    """

    status: ClassVar[str] = "inference"

    def __init__(self, conclusion: str, *premises, backing=None):
        if not isinstance(conclusion, str) or not conclusion.strip():
            raise ValueError("an Inference needs its one conclusion sentence")
        for p in premises:
            if isinstance(p, str):
                raise TypeError("a premise is a fact or an Inference, never a sentence: quote it "
                                "(Teaches(ref.cite(quote, where))) or make it an Inference of its own")
            if not isinstance(p, PREMISE_TYPES + (Inference,)):
                raise TypeError(f"an Inference premise must be a fact or an Inference, not {type(p).__name__}")
        if isinstance(backing, str):  # a declaration named: the applicant's own paper, taken as given
            backing = Filed(backing)
        if backing is not None and not isinstance(backing, BACKING_TYPES):
            raise TypeError(f"backing is a declaration (Filed) or a fact, not {type(backing).__name__}")
        self.conclusion = " ".join(conclusion.split())
        self.premises = list(premises)
        self.backing = backing

    @property
    def text(self) -> str:
        return self.conclusion

    @property
    def backed(self) -> bool:
        return self.backing is not None

    def facts(self) -> list:
        """The facts it rests on directly (not those of nested Inferences), with its backing if that is a fact."""
        return [p for p in self.premises if not isinstance(p, Inference)] + (
            [self.backing] if self.backing is not None else [])

    def __repr__(self):
        return f"Inference({self.conclusion[:60]!r}, {len(self.premises)} premise(s){', backed' if self.backed else ''})"


PREMISE_TYPES = (Teaches, Absent, Depicts, Recites, Definition, Authority, Filed, ExaminerSays, Rebuts)
BACKING_TYPES = (Filed, Teaches, Depicts, Absent, Authority, Definition)


TARGETS = ("element", "rationale", "item", "finding", "amendment", "status")


class Argue(Argument):
    """An argument under ANY scheme of the Lexpile pack.

    ``target`` is what the argument answers: an ``Element`` (a limitation), a
    ``Rationale`` (a stated reason), an ``Item`` or item id (one point of a
    non-art ground; None for the whole ground), a ``Finding`` (answered with
    ``r.answer(finding, ...)``), an amendment, or ``"final"`` (the finality of
    the action, answered with ``r.answer("final", ...)``).

    Premises may be any facts (Teaches, Absent, Depicts, Recites, Asserted,
    Rebuts), an ``ExaminerSays``, an amendment, or ``Filed``. The check counts
    them against the scheme's premise slots in the pack (types, numbers, source
    kinds) and puts the scheme's critical questions to the judge.
    """

    def __init__(self, scheme: str, target=None, *facts, rebuts: Rebuts | None = None, rules: tuple = (),
                 basis_note: str = ""):
        from .rules import NO_TRAVERSAL_RULES, PACK, RULES, SCHEME_RULE_OPTIONS, SCHEMES
        scheme = scheme or getattr(type(self), "scheme", "")
        if scheme not in SCHEMES:
            if scheme == "objection-defect-not-in-record":  # lane OBJ: the record correction is pack 0.3.5's
                raise ValueError(f"scheme {scheme!r} (record correction) is in pack 0.3.5; the pack in use is "
                                 f"{PACK.get('version')}: answer the objection with a cure (ObjectionCured)")
            raise ValueError(f"unknown scheme {scheme!r}; the pack declares: {', '.join(sorted(SCHEMES))}")
        rules = (rules,) if isinstance(rules, str) else tuple(rules)
        for k in rules:  # the rule(s) by which the argument asserts; must be one the scheme may rest on
            if scheme == "objection-traversed" and k in NO_TRAVERSAL_RULES:  # lane OBJ, operator ruling
                raise ValueError(f"rule {k!r}: {NO_TRAVERSAL_RULES[k]}")
            if k not in RULES or RULES[k].print_only:
                raise ValueError(f"unknown rule {k!r}" if k not in RULES else f"rule {k!r} is for print only")
            if k not in (SCHEMES[scheme].get("rule") or ()) + SCHEME_RULE_OPTIONS.get(scheme, ()):
                raise ValueError(f"rule {k!r} is not one scheme {scheme!r} rests on; it may name: "
                                 + ", ".join((SCHEMES[scheme].get("rule") or ()) + SCHEME_RULE_OPTIONS.get(scheme, ())))
        self.scheme = scheme
        self.on = target
        self._facts = list(facts)
        self.rebuts = rebuts
        self.rules = rules
        # lane OBJ: for objection-traversed, an exact quotation from the action showing why the rule named is the one
        # the objection rests on when the action cites another (objection-rule-not-cited); checked by code
        self.basis_note = basis_note

    def facts(self):
        return [f for f in self._facts if not _is_amendment(f)]

    @property
    def premises(self) -> list:
        return list(self._facts)

    @property
    def target(self) -> str:
        t = self.on
        if isinstance(t, Element):
            return "element"
        if type(t).__name__ == "Rationale":
            return "rationale"
        if type(t).__name__ == "Finding":
            return "finding"
        if _is_amendment(t):
            return "amendment"
        if isinstance(t, str) and t in ("final", "status"):
            return "status"
        return "item"

    @property
    def element(self):
        return self.on if isinstance(self.on, Element) else None

    @property
    def amendment(self):
        return self.on if _is_amendment(self.on) else next((f for f in self._facts if _is_amendment(f)), None)

    @property
    def item(self):
        return self.on if self.target == "item" else None

    @property
    def rationale(self):
        return self.on if self.target == "rationale" else None

    @property
    def finding(self):
        return self.on if self.target == "finding" else None

    @property
    def absent(self) -> list:
        return [f for f in self._facts if isinstance(f, Absent)]

    @property
    def acknowledged(self):
        return next((f for f in self._facts if isinstance(f, ExaminerSays)), None)

    @property
    def item_id(self):
        it = self.item
        return it.id if isinstance(it, Item) else it

    def __repr__(self):
        return f"Argue({self.scheme!r}, {self.target})"


def _is_amendment(x) -> bool:
    return type(x).__name__ == "Amendment" and hasattr(x, "incorporate")


def _named(name: str, scheme: str, doc: str):
    def __init__(self, target=None, *facts, rebuts: Rebuts | None = None, rules: tuple = (), basis_note: str = ""):
        Argue.__init__(self, scheme, target, *facts, rebuts=rebuts, rules=rules, basis_note=basis_note)
    return type(name, (Argue,), {"__init__": __init__, "__doc__": doc, "scheme": scheme})


EligibleNoException = _named("EligibleNoException", "eligible-no-exception-recited",
                             "101, Step 2A Prong One: the claim recites no judicial exception. "
                             "Premises: Recites, and the examiner's statement (ExaminerSays) or the item.")
EligiblePracticalApplication = _named("EligiblePracticalApplication", "eligible-practical-application",
                                      "101, Step 2A Prong Two: the claim integrates the exception into a practical "
                                      "application. Premises: Recites, and a Teaches from the application.")
EligibleSignificantlyMore = _named("EligibleSignificantlyMore", "eligible-significantly-more",
                                   "101, Step 2B: the additional elements amount to significantly more. "
                                   "Premises: the examiner's statement (the item).")
WrittenDescriptionShown = _named("WrittenDescriptionShown", "written-description-shown",
                                 "112(a): the application as filed shows possession. Premises: Recites, and a "
                                 "Teaches from the application.")
EnablementShown = _named("EnablementShown", "enablement-shown",
                         "112(a): the specification enables the full scope. Premises: Recites, and a Teaches from "
                         "the application, a reference or a declaration.")
DefiniteAsWritten = _named("DefiniteAsWritten", "definite-as-written",
                           "112(b): the claim is definite as written. Premises: Recites, and a Teaches.")
IndefinitenessCured = _named("IndefinitenessCured", "indefiniteness-cured-by-amendment",
                             "112(b): an amendment removes the unclear wording. Premises: the amendment.")
MeansPlusFunctionSupported = _named("MeansPlusFunctionSupported", "means-plus-function-supported",
                                    "112(f): the specification discloses structure for the function. Premises: "
                                    "Recites, and a Teaches from the application.")
ClaimConstruction = _named("ClaimConstruction", "claim-construction",
                           "A reading of claim words, e.g. against a 112(f) interpretation. Premises: Recites, "
                           "and a Teaches from the application.")
PatentablyDistinct = _named("PatentablyDistinct", "claims-patentably-distinct",
                            "Double patenting: the claims are patentably distinct from the reference claims. "
                            "Premises: Recites, and a Teaches from the reference patent.")
TerminalDisclaimerFiled = _named("TerminalDisclaimerFiled", "terminal-disclaimer-filed",
                                 "Double patenting: a terminal disclaimer is filed. Premises: Filed(...).")
ObjectionCured = _named("ObjectionCured", "objection-cured-by-amendment",
                        "Objection: the matter objected to is corrected. Premises: the amendment.")
ObjectionTraversed = _named("ObjectionTraversed", "objection-traversed",
                            "Objection: the objection is wrong. Premises: a Teaches from the application, and the "
                            "pinned authority the objection rests on, named with rules= (rules.OBJECTION_RULES); "
                            "basis_note= an exact quotation from the action when the rule is not the one it cites.")
ObjectionNotInRecord = _named("ObjectionNotInRecord", "objection-defect-not-in-record",
                              "Objection (pack 0.3.5): a record correction. The action says the paper holds a defect "
                              "at a named place and the paper of record there does not. Target: the item (its "
                              "quoted words and place); premises: a Teaches or Recites quoting the paper of record "
                              "at that place. No rule. Code refuses it when the quoted words are on record there "
                              "(objection-defect-on-record).")
PrimaFacieNotMade = _named("PrimaFacieNotMade", "prima-facie-case-not-made",
                           "Any ground: the action does not address a limitation. Target: the Element. "
                           "Premises: an Absent over the office action (as a reference of kind office_action).")
FinalityPremature = _named("FinalityPremature", "finality-premature",
                           "The final action is premature. Target \"final\". Premises: a Teaches from the "
                           "prosecution history and one from the office action.")

NAMED = (EligibleNoException, EligiblePracticalApplication, EligibleSignificantlyMore, WrittenDescriptionShown,
         EnablementShown, DefiniteAsWritten, IndefinitenessCured, MeansPlusFunctionSupported, ClaimConstruction,
         PatentablyDistinct, TerminalDisclaimerFiled, ObjectionCured, ObjectionTraversed, PrimaFacieNotMade,
         FinalityPremature, ObjectionNotInRecord)
