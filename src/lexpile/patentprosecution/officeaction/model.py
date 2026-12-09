"""The record of a matter: claims, references, pincites and the office action.

Everything here is data about the record. Nothing here is an argument.
"""
from __future__ import annotations

import bisect
import functools
import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .errors import QuoteNotFound

# Grounds a rejection (or objection) may have. "102"/"103" are art grounds.
GROUNDS = ("102", "103", "112a", "112b", "101", "odp", "objection", "other")
ART_GROUNDS = ("102", "103")
CLAIM_STATUSES = ("rejected", "allowed", "objected-allowable", "withdrawn", "cancelled", "pending")
FEATURE_KINDS = ("text", "figure")


# ---------------------------------------------------------------- text folding (normalization only)
# Characters folded on BOTH sides (quotation and source) before matching. A folding is normalization only: it is
# recorded on the pincite (``Pincite.normalized``) and never makes a match inexact (lane MECH, 8 Dec 2026).
FOLDINGS: dict[str, dict[str, str]] = {
    "ligature": {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"},
    "soft hyphen or zero-width character": {"­": "", "​": "", "‌": "", "‍": "", "⁠": "",
                                            "﻿": ""},
    "typographic quotation mark": {"“": '"', "”": '"', "„": '"', "‟": '"', "«": '"', "»": '"',
                                   "‘": "'", "’": "'", "‚": "'", "‛": "'"},
    "dash or hyphen look-alike": {**{chr(c): "-" for c in range(0x2010, 0x2016)}, "−": "-", "﹘": "-",
                                  "﹣": "-", "－": "-"},
    "non-breaking or special space": {**{chr(c): " " for c in range(0x2000, 0x200b)}, " ": " ", " ": " ",
                                      "　": " "},
}
_FOLD_MAP = {ch: rep for table in FOLDINGS.values() for ch, rep in table.items()}
_FOLD = str.maketrans(_FOLD_MAP)
_FOLD_CLASS = {ch: name for name, table in FOLDINGS.items() for ch in table}


def foldings_in(text: str) -> list[str]:
    """The FOLDINGS classes whose characters occur in ``text`` (plus a line-break hyphen), in a fixed order."""
    got = {_FOLD_CLASS[ch] for ch in set(text or "") if ch in _FOLD_CLASS}
    if re.search(r"[^\W\d_]-[ \t]*\n\s*[^\W\d_]", text or ""):
        got.add("hyphen at a line break")
    return [n for n in list(FOLDINGS) + ["hyphen at a line break"] if n in got]


_NO_PINPOINT = re.compile(r"(?:not\s+(?:specified|stated|given|cited|identified|indicated|provided)|unspecified|none|"
                          r"n/?a|nil|-+|—|–|\?)\.?", re.I)


def no_pinpoint(where: str | None) -> bool:
    """Lane SAYFIX: the examiner's pinpoint names no place: empty, or a placeholder the reader wrote for "the action cites
    nothing here" ("not specified", "not stated", "none", "n/a", "-"). Code only."""
    w = (where or "").strip()
    return not w or bool(_NO_PINPOINT.fullmatch(w))


def normalize(text: str) -> str:
    """Fold typographic differences so a quote can be matched against a source."""
    text = text.translate(_FOLD)
    text = re.sub(r"(\w)-\s+(\w)", r"\1-\2", text)  # "processor-\nexecutable": a hyphen at a line break (REAL)
    text = re.sub(r"\s+([.,;:!?)\]])", r"\1", text)  # "housing 62 ." in captured text
    text = re.sub(r"([(\[])\s+", r"\1", text)  # "( 452" in captured text
    return re.sub(r"\s+", " ", text).strip().lower()


def _norm_index(text: str) -> tuple[str, list[int]]:
    """normalize(text), plus the index in ``text`` of every character of the result."""
    out: list[str] = []
    idx: list[int] = []
    space = False
    for i, ch in enumerate(text):
        c = _FOLD_MAP.get(ch, ch).lower()
        if not c:
            continue
        if c.isspace():
            space = bool(out)
            continue
        if space and (c[0] in ".,;:!?)]" or (out and out[-1] in "([")):
            space = False
        if space and len(out) > 1 and out[-1] == "-" and out[-2].isalnum() and c[0].isalnum():
            space = False
        if space:
            out.append(" ")
            idx.append(i)
            space = False
        for x in c:
            out.append(x)
            idx.append(i)
    return "".join(out), idx


# ---------------------------------------------------------------- tokens (the unit of an exact match)
# A quotation matches only as a whole sequence of the source's tokens, so it begins and ends on token boundaries of
# the source: "18" never matches inside "183", "safe" never inside "unsafe", no quotation starts mid-word (lane MECH).
# A token is a run of letters and digits, or one punctuation character. Joined into one token: letters-hyphen-letters
# ("meas-uring" from a line break, "self-locking"; the hyphen dropped), numerals with a decimal point or thousands
# comma ("1.5", "1,536"), and numerals or labels joined by a hyphen ("10-20", "p0093-p0095"; the hyphen kept).
_TOKEN = re.compile(r"[^\W_]+|[^\w\s]|_")
_SEP = "\x01"


class _Words:
    """A token sequence with a joined search string, for finding contiguous runs of tokens fast."""

    def __init__(self, words: list[str]):
        self.words = words
        self.joined = _SEP + _SEP.join(words) + _SEP
        offs, pos = [], 1
        for w in words:
            offs.append(pos)
            pos += len(w) + 1
        self.offsets = offs

    def find_all(self, words: list[str], limit: int = 200) -> list[int]:
        """Start token indexes of every occurrence of ``words`` as a contiguous token sequence."""
        if not words:
            return []
        needle = _SEP + _SEP.join(words) + _SEP
        out, pos = [], self.joined.find(needle)
        while pos >= 0 and len(out) < limit:
            out.append(bisect.bisect_left(self.offsets, pos + 1))
            pos = self.joined.find(needle, pos + 1)
        return out


class _Toks(_Words):
    """The tokens of a text: words, their spans in the normalized text and back to the original text."""

    def __init__(self, text: str):
        self.norm, self.idx = _norm_index(text)
        raw = [(m.group(), m.start(), m.end()) for m in _TOKEN.finditer(self.norm)]
        words, spans = [], []
        i = 0
        while i < len(raw):
            w, a, b = raw[i]
            while (i + 2 < len(raw) and raw[i + 1][0] in "-.," and raw[i + 1][1] == b and raw[i + 2][1] == raw[i + 1][2]
                   and raw[i + 2][0][0].isalnum() and w[-1].isalnum()):
                sep, nxt = raw[i + 1][0], raw[i + 2][0]
                letters = not w[-1].isdigit() and not nxt[0].isdigit()
                if sep == "-":
                    w = w + nxt if letters else w + "-" + nxt
                elif w[-1].isdigit() and nxt.isdigit():  # "1.5", "1,536"
                    w = w + sep + nxt
                else:
                    break
                b = raw[i + 2][2]
                i += 2
            words.append(w)
            spans.append((a, b))
            i += 1
        self.spans = spans
        super().__init__(words)

    def raw_span(self, a: int, b: int) -> tuple[int, int]:
        """The span in the original text of tokens [a, b)."""
        return self.idx[self.spans[a][0]], self.idx[self.spans[b - 1][1] - 1] + 1


_TOK_CACHE: dict[str, _Toks] = {}


def _toks(text: str) -> _Toks:
    t = _TOK_CACHE.get(text)
    if t is None:
        if len(_TOK_CACHE) > 4096:
            _TOK_CACHE.clear()
        t = _TOK_CACHE[text] = _Toks(text)
    return t


def tokens(text: str) -> list[str]:
    """The tokens an exact match compares (see _Toks)."""
    return list(_toks(text).words)


def contains_tokens(part: str, whole: str) -> bool:
    """``part`` occurs in ``whole`` as a whole sequence of tokens (word boundaries at both ends)."""
    w = _toks(part).words
    return bool(w) and bool(_toks(whole).find_all(w, 1))


# ---------------------------------------------------------------- elision and the words it may not drop
# One closed list (lane MECH; narrowed by lane PACK on the operator's ruling of 8 Dec 2026, "dropping may or in some
# embodiments is not a defect"): an elided gap, read by code from the source itself, that holds one of these words
# drops a word that reverses the meaning, the integrity error ``elision-drops-negation``. Modal and embodiment
# qualifiers (may, can, optionally, "in some embodiments", preferably, about ...) may be elided: the quotation keeps
# its elision allowance (never exact). Mechanics, not reading: the words are looked up in the source's own gap text.
# "n't" stands for a contraction ("don't", "isn't"); "does not" is caught by "not", "fails to" by "fails".
ELISION_NEGATIONS: tuple[str, ...] = ("not", "no", "never", "none", "neither", "nor", "without", "cannot", "n't",
                                      "unless", "except", "fail", "fails", "failed", "failing")
_QUALIFIER_WORDS = set(ELISION_NEGATIONS)


def qualifiers_in(words: list[str]) -> list[str]:
    """The ELISION_NEGATIONS words among source tokens, in order ("n't" for a contraction's "' t")."""
    out = []
    for i, w in enumerate(words):
        if w in _QUALIFIER_WORDS:
            out.append(w)
        elif w == "t" and i > 0 and words[i - 1] == "'" and (i < 2 or words[i - 2].endswith("n")):
            out.append("n't")
    return out


_ELIDE = re.compile(r"\s*(?:\[\s*(?:\.\s*){3}\]|(?:\.\s*){3}|…)\s*")
_ELIDE_LEAD = re.compile(r"\s*(?:\[\s*(?:\.\s*){3}\]|(?:\.\s*){3}|…)")
_ELIDE_TRAIL = re.compile(r"(?:\[\s*(?:\.\s*){3}\]|(?:\.\s*){3}|…)\s*$")
_BRACKET = re.compile(r"\[([^\]\s.]{1,12})\]")
# OCR confusables (lane MECH): O/0 and l/1/I, in pinpoint labels only ("P0090" read as "POO9O"): a token that is "p"
# and four of [0-9oli] with at least one digit. Never applied to any other word of a quotation.
_LABEL = re.compile(r"p[0-9oli]{4}")
_OCR = str.maketrans({"o": "0", "l": "1", "i": "1"})

ALLOW_TRAILING = "a trailing comma or period inside the quotation mark was ignored"
ALLOW_BRACKET = "a bracketed alteration was read as the original letters"
ALLOW_OCR = "ocr-confusable: a pinpoint label matched with O/0, l/1/I read alike"


def _ocr_words(words: list[str]) -> list[str]:
    return [w.translate(_OCR) if _LABEL.fullmatch(w) and any(c.isdigit() for c in w) else w for w in words]


@dataclass
class _Hit:
    """One match of a quotation in a token sequence."""

    ranges: list[tuple[int, int]]  # token ranges [a, b) of the source, one per elided part
    allowances: list[str]
    dropped: list[str] = field(default_factory=list)  # qualifier words in the elided gaps (empty: none)

    @property
    def lo(self) -> int:
        return self.ranges[0][0]

    @property
    def hi(self) -> int:
        return self.ranges[-1][1]


@functools.lru_cache(maxsize=4096)
def _quote_parts(quote: str, brackets: bool = True) -> tuple[list[list[str]], list[str], bool, bool] | None:
    """The quotation as elided parts of tokens, the allowances its form uses, and whether it opens or closes with an
    ellipsis. None if it holds no words. ``brackets=False``: short brackets are kept as written (the verbatim try that
    ``_match`` makes first: "[P0090]" or "[0,1]" in the source is not an alteration; lane OUTPUT)."""
    q = normalize(quote)
    if not q:
        return None
    used = []
    lead, trail = bool(_ELIDE_LEAD.match(q)), bool(_ELIDE_TRAIL.search(q))
    parts = [p.strip() for p in _ELIDE.split(q) if p.strip()]
    if brackets and any(_BRACKET.search(p) for p in parts):
        parts = [_BRACKET.sub(r"\1", p) for p in parts]
        used.append(ALLOW_BRACKET)
    words = [tokens(p) for p in parts]
    words = [w for w in words if w]
    if not words:
        return None
    return words, used, lead, trail


def _match(quote: str, src: _Toks, accept=None) -> _Hit | None:
    """The best match of ``quote`` in ``src`` whose ranges ``accept`` takes (all, if None).

    Exact first: the quotation's tokens as one contiguous run. Then the allowances legal writing uses: a comma or
    period inside the closing quotation mark (exact in effect); a bracketed alteration; an elision (each part a
    contiguous run, in order; the gap words checked against ELISION_NEGATIONS); last, O/0 and l/1/I in pinpoint
    labels only (``ocr-confusable``). Of several matches, one whose gaps drop nothing is preferred.

    Lane OUTPUT (ET1 mech_faults2 regression): a quotation holding a short bracket ("see [P0090] The", "(p ε [0,1])")
    is first tried verbatim, brackets as written; the bracket-alteration reading is tried only if that fails."""
    qp = _quote_parts(quote)
    if qp is None:
        return None
    if ALLOW_BRACKET in qp[1]:
        raw = _quote_parts(quote, False)
        if raw is not None and raw[1] != qp[1]:
            hit = _match_parts(raw, src, accept)
            if hit is not None and not hit.dropped:
                return hit
    return _match_parts(qp, src, accept)


def _match_parts(qp, src: _Toks, accept=None) -> _Hit | None:
    """``_match`` for one reading of the quotation (``_quote_parts``'s result)."""
    parts, used, lead, trail = qp
    ok = accept or (lambda ranges: True)
    if len(parts) > 1 or lead or trail:  # a closing comma or period after the last elided part
        if len(parts[-1]) > 1 and parts[-1][-1] in (",", ".", ";", ":"):
            parts = parts[:-1] + [parts[-1][:-1]]

    def run(parts, used, seq, occ):
        if len(parts) == 1 and not lead and not trail:
            for p, extra in ((parts[0], []), (parts[0][:-1], [ALLOW_TRAILING])):
                if extra and (len(parts[0]) < 2 or parts[0][-1] not in (",", ".", ";", ":")):
                    break
                for s in occ(p):
                    if ok([(s, s + len(p))]):
                        return _Hit([(s, s + len(p))], used + extra)
            return None
        # an elision (or a quotation opening or closing with one): parts in order, each contiguous; every choice of
        # the first part is tried, and a match whose gaps drop no qualifier is preferred
        later = [occ(p) for p in parts[1:]]
        best = None
        for s in occ(parts[0])[:60]:
            ranges, pos = [(s, s + len(parts[0]))], s + len(parts[0])
            for p, xs in zip(parts[1:], later):
                j = bisect.bisect_left(xs, pos)
                if j == len(xs):
                    ranges = None
                    break
                ranges.append((xs[j], xs[j] + len(p)))
                pos = xs[j] + len(p)
            if not ranges or not ok(ranges):
                continue
            gaps = [seq[a[1]:b[0]] for a, b in zip(ranges, ranges[1:])]
            if lead and ranges[0][0] > 0:  # an opening ellipsis: the word just before it
                gaps.append(seq[ranges[0][0] - 1:ranges[0][0]])
            if trail and ranges[-1][1] < len(seq):  # a closing ellipsis: the word just after it
                gaps.append(seq[ranges[-1][1]:ranges[-1][1] + 1])
            dropped = [w for g in gaps for w in qualifiers_in(g)]
            n = len(parts) + lead + trail
            hit = _Hit(ranges, used + [f"an elision: {n} parts were matched in order"], dropped)
            if best is None or (best.dropped and not dropped):
                best = hit
            if not dropped:
                break
        return best

    hit = run(parts, used, src.words, lambda p: src.find_all(p, 100000))
    if hit is None and any(_LABEL.fullmatch(w) for p in parts for w in p):
        ow = _ocr_words(src.words)
        hit = run([_ocr_words(p) for p in parts], used + [ALLOW_OCR], ow, lambda p: _find_in(ow, p))
    return hit


def _find_in(words: list[str], part: list[str]) -> list[int]:
    """Start indexes of ``part`` as a contiguous run in the token list ``words``."""
    n = len(part)
    if not n:
        return []
    first = part[0]
    return [i for i in range(len(words) - n + 1) if words[i] == first and words[i:i + n] == part]


def quote_in(quote: str, text: str) -> str | None:
    """Whether a quotation is in a text. None: not found (or an elision that drops a negation or qualifier). "":
    found as is. Otherwise a description of the allowance used, from the forms legal writing takes: a comma or period
    inside the closing quotation mark, a bracketed alteration ("[t]he"), an elision ("[...]" or "...", parts matched
    in order), or O/0, l/1/I in a pinpoint label. Matched on token boundaries (see _Toks)."""
    hit = _match(quote, _toks(text))
    if hit is None or hit.dropped:
        return None
    return "; ".join(hit.allowances)


def find_span(text: str, quote: str) -> tuple[int, int] | None:
    """Where ``quote`` sits in ``text`` (start, end), matched on token boundaries as Pincite matches."""
    src = _toks(text)
    hit = _match(quote, src)
    if hit is None:
        return None
    return src.raw_span(hit.lo, hit.hi)


WINDOW = 600


def window(text: str, start: int, end: int, size: int = WINDOW) -> str:
    """The paragraph around text[start:end], or about ``size`` characters each side of it."""
    paras = [(m.start(), m.end()) for m in re.finditer(r"(?:(?!\n[ \t]*\n).)+", text, re.S)]
    for a, b in paras:
        if a <= start and end <= b and b - a <= 2 * size + (end - start):
            return text[a:b].strip()
    a, b = max(0, start - size), min(len(text), end + size)
    return ("..." if a > 0 else "") + text[a:b].strip() + ("..." if b < len(text) else "")


def locator(where: str) -> dict:
    """Turn a short pinpoint string into an Lexpile locator.

    "4:10-25" or "col. 4, ll. 10-25" -> column and lines; "[0034]" -> paragraph;
    "p. 3" -> page; "§2131" -> section; anything else -> free-form pinpoint.
    """
    w = where.strip()
    m = re.fullmatch(r"(?:col\.\s*)?(\d+):(\d+(?:\s*[-–]\s*\d+)?)", w)
    if m is None:
        m = re.fullmatch(r"col(?:umn|\.)?\s*(\d+),?\s*(?:ll?\.|lines?)\s*(\d+(?:\s*[-–]\s*\d+)?)", w, re.I)
    if m:
        lines = re.sub(r"\s*[-–]\s*", "–", m[2])
        return {"scheme": "col-line", "col": int(m[1]), "lines": lines}
    m = re.fullmatch(r"(?:¶\s*|para(?:graph)?\.?\s*)?\[(\d{3,5})\]", w, re.I)
    if m:
        # The spec's example writes the paragraph locator as "[0034]".
        return {"scheme": "paragraph", "para": f"[{m[1]}]"}
    m = re.fullmatch(r"(?:p\.|page)\s*(\d+)", w, re.I)
    if m:
        return {"scheme": "page", "page": m[1]}
    m = re.fullmatch(r"§\s*([\w.()]+)", w)
    if m:
        return {"scheme": "section", "section": m[1]}
    return {"scheme": "pinpoint", "text": re.sub(r"\s+", " ", w)}


_FIG_LEAD = r"(?:fig(?:ure)?s?\.?|fi\.)\s*"
_FIG_ONE = r"(\d{1,3})([A-Za-z]?)"


def _figure_span(p: str, carried: bool = False) -> list[str]:
    """Lane SAYFIX: the figure numbers one part of a citation names: "Fig. 4C" -> ["4C"]; a range "Fig. 1-2", "Figs. 1
    to 3", "FIGS. 2A-2C" (or "2A-C") -> every figure in it; with ``carried`` (a figure marker opened the list, "Figs. 1
    and 2"), a bare "2" or "3-4" as well. [] when the part is not of these forms. A range runs forwards, within one
    figure number for lettered figures, and spans at most 40 figures; anything else is left to the caller (unresolved,
    never guessed)."""
    p = p.strip()
    lead = rf"(?:{_FIG_LEAD})" + ("?" if carried else "")
    m = re.fullmatch(rf"{lead}{_FIG_ONE}(?:\s*(?:[-–]|to|through)\s*(\d{{1,3}})?([A-Za-z]?))?", p, re.I)
    if not m or (not re.match(_FIG_LEAD, p, re.I) and len(m[1]) > 2):  # a carried bare number: a figure's, not a ¶
        return []
    a, la, b, lb = m[1], m[2], m[3], m[4] or ""
    if b is None and not lb:  # one figure, as written
        return [f"{a}{la}"]
    a, b = int(a), int(b) if b is not None else int(a)
    if la or lb:  # lettered: "2A-2C", "2A-C"
        if b != a or not (la and lb) or lb.lower() < la.lower():
            return []
        return [f"{a}{chr(c)}" for c in range(ord(la), ord(la) + ord(lb.lower()) - ord(la.lower()) + 1)]
    if b < a or b - a > 40:
        return []
    return [str(n) for n in range(a, b + 1)]


def cited_parts(where: str) -> list[tuple]:
    """Split an examiner's citation into parts: ("para", first, last), ("fig", "4C") or ("other", text)."""
    out: list[tuple] = []
    in_paras = False  # a paragraph marker carries over the list it opens: "par. 35, 41", "¶43-45, 50 and 55"
    in_figs = False  # lane SAYFIX: so does a figure marker: "Figs. 1 and 2", "Figs. 3, 4A"
    for raw in re.split(r"[,;]\s*|\s+and\s+", where.strip()):
        p = raw.strip().strip("()")
        if not p:
            continue
        figs = _figure_span(p, in_figs)  # lane SAYFIX: "Fig. 1-2", "Figs. 1 to 3", "Figs. 2A-2C", "... and 2"
        if figs:
            out += [("fig", x) for x in figs]
            # only a plural marker carries over ("Figs. 1 and 2"); after "Fig. 1, 45" the 45 is not read as a figure
            in_figs = in_figs or bool(re.match(r"fig(?:ure)?s", p, re.I))
            in_paras = False
            continue
        in_figs = False
        nums = re.findall(r"\d{3,5}", p)
        num = r"\[?\s*(\d{1,5})\s*\]?"
        mk = re.fullmatch(rf"(?:¶+|pars?\.?|paras?\.?|paragraphs?)\s*{num}(?:\s*[-–]\s*{num})?", p, re.I)
        if mk is None and in_paras:  # a bare number after a marked one, in the same list
            mk = re.fullmatch(rf"{num}(?:\s*[-–]\s*{num})?", p)
        if mk:  # a marked paragraph number: "para. 71", "¶71", "par. 35", "para [0014]" (a bare "5-6" stays unresolved)
            a, b = int(mk[1]), int(mk[2] or mk[1])
            out.append(("para", min(a, b), max(a, b)))
            in_paras = True
            continue
        in_paras = False
        if nums and re.fullmatch(r"(?:\[?\s*(?:P|¶|para(?:graph)?\.?|paragraphs?)?\s*\d{3,5}\s*\]?\s*[-–]?\s*)+", p, re.I):
            a, b = int(nums[0]), int(nums[-1])
            out.append(("para", min(a, b), max(a, b)))
            continue
        m = re.fullmatch(r"fig(?:ure)?s?\.?\s*(\d+[A-Za-z]?)|fi\.\s*(\d+[A-Za-z]?)", p, re.I)
        if m:
            out.append(("fig", m[1] or m[2]))
            continue
        out.append(("other", p))
    return out


def covers(cited: str, where: str) -> bool:
    """The examiner's (possibly compound) citation includes the paragraph or place ``where`` names."""
    if same_place(cited, where):
        return True
    mine = cited_parts(where)
    if len(mine) != 1:
        return False
    for part in cited_parts(cited):
        if part[0] == "para" and mine[0][0] == "para" and part[1] <= mine[0][1] and mine[0][2] <= part[2]:
            return True
        if part[0] == mine[0][0] == "fig" and part[1].lower() == mine[0][1].lower():
            return True
    return False


def figure_key(where: str) -> str:
    """One key for a figure, however it is written: "Figure 12", "Fig. 12", "FIG. 12", "fig 12", "12" ->
    "Fig. 12"; a lettered view keeps its letter in capitals ("FIG. 4a" -> "Fig. 4A"). Other text is returned
    stripped (lane FIGURE)."""
    m = re.fullmatch(r"\s*(?:fig(?:ure)?s?\.?)?\s*(\d{1,3})\s*([A-Za-z]?)\s*", where or "", re.I)
    return f"Fig. {m[1]}{m[2].upper()}" if m else (where or "").strip()


class FigureEntry(dict):
    """A figure index entry that knows its reference and key (lane FIG2): ``ref.figure("FIG. 12")``."""

    def __init__(self, entry: dict, ref: "Reference", key: str):
        super().__init__(entry)
        self.ref, self.key = ref, key


_QUOTED_NUMERAL = re.compile(r"(?<![\w.])([A-Za-z][A-Za-z-]*)\s+\(?(\d{1,4}[a-z]?'{0,2})\)?(?![\w]|\.\d)")
_NOT_A_PART = frozenset("fig figs figure figures claim claims paragraph paragraphs para page pages line lines col "
                        "column columns step steps table example examples embodiment equation about approximately "
                        "of to and or than at in from by mm cm m kg degrees percent".split())


def quoted_numerals(text: str) -> list[str]:
    """Reference numerals a quotation names as parts ("measuring bar 20", "arms 152"): a number right after a word
    that is not a figure, claim, paragraph, page or unit word (lane FIG2). The citation format of reference numerals
    is structure, read by code the way ``Reference.mentions`` reads it; nothing else in the words is interpreted."""
    out = []
    for m in _QUOTED_NUMERAL.finditer(text or ""):
        if m[1].lower() in _NOT_A_PART:
            continue
        if m[2] not in out:
            out.append(m[2])
    return out


def same_place(a: str, b: str) -> bool:
    """Two pinpoints name the same place, after normalizing how they are written."""
    la, lb = locator(a), locator(b)
    if la["scheme"] == "paragraph" and lb["scheme"] == "paragraph":
        return int(la["para"][1:-1]) == int(lb["para"][1:-1])
    if la["scheme"] == "pinpoint" and lb["scheme"] == "pinpoint":
        return normalize(la["text"]) == normalize(lb["text"])
    return la == lb


@dataclass(eq=False)
class Translation:
    """The translation of a foreign-language reference that quotations are checked against."""

    text: str | None = None
    source: str = ""  # e.g. "machine translation relied on by the examiner"
    passages: dict[str, str] = field(default_factory=dict)


def references_named(text: str, refs) -> list:
    """The references among ``refs`` that ``text`` names, by the closed list ``Reference.name_forms`` matched as whole
    tokens (lane EXEG). Code only: the names are structured fields of the record, not a reading."""
    if not text:
        return []
    text = _CITE_PAREN.sub(" ", text)  # a citation parenthetical names where the words are, not what is said
    out = []
    for r in refs:
        for form, cs in r.name_forms():
            pat = r"(?<![\w])" + re.escape(form) + r"(?![\w])"
            if any(not _CITE_AFTER.match(text, mm.end()) for mm in re.finditer(pat, text, 0 if cs else re.I)):
                out.append(r)
                break
    return out


# A citation, not a statement: a parenthetical holding a pinpoint ("(Strempke [0111])", "(Smith, col. 5, ll. 3-8)"), or
# a name followed straight by a pinpoint ("Strempke [0111]", "Smith, 5:3-8", "Smith at col. 5"). Structure only.
_PIN = r"(?:\[\d{3,5}\]|¶|cols?\.|paras?\.|pp?\.|pages?\b|figs?\.|figures?\b|claims?\s+\d|\d+:\d+|abstract\b)"
_CITE_PAREN = re.compile(r"\((?:[^()]*?\s)?" + _PIN + r"[^()]*\)", re.I)
_CITE_AFTER = re.compile(r"[’']?s?,?\s*(?:at\s+)?" + _PIN, re.I)


def names_other_reference(text: str, cited, refs) -> list:
    """Lane EXEG (the empirics seat's wrong-reference-named misses): the prior-art references ``text`` names that are
    not ``cited``, when it does not also name ``cited``; [] otherwise. ``cited`` may be one reference or several (an
    Inference rests on several). Only prior-art references count: the office action names references as a matter of
    course, and our own specification is quoted, never named in a paraphrase."""
    cited = [cited] if isinstance(cited, Reference) else [c for c in cited if c is not None]
    cited = [c for c in cited if getattr(c, "kind", "") == "prior_art"]
    art = [r for r in refs if getattr(r, "kind", "") == "prior_art"]
    if not cited:
        return []
    named = references_named(text, art + [c for c in cited if c not in art])
    if any(c in named for c in cited):
        return []
    return [r for r in named if r not in cited]


_ITEM = re.compile(r"\bitems?\s+((?:\d{1,4}[a-zA-Z]?)(?:\s*(?:,|and|&|arranged in|in)\s*\d{1,4}[a-zA-Z]?)*)", re.I)


def item_numerals(where: str) -> list[str]:
    """Lane RECFIX: the reference numerals an "item N" / "items 60, 3060" / "items 60 arranged in 3060" pinpoint names
    (structure only), in order; [] for any other pinpoint."""
    out: list[str] = []
    for mm in _ITEM.finditer(where or ""):
        out += [n for n in re.findall(r"\d{1,4}[a-zA-Z]?", mm[1]) if n not in out]
    return out


_EVENT_HEADING = re.compile(r"^=== (?:ABSTRACT|ABST|SPEC|CLM)\b[^\n]*===[ \t]*$", re.M)


def document_text(text: str | None) -> str | None:
    """Lane RECFIX: a reference text file in the event layout may open with lines the loader wrote before its first
    "=== ABST/SPEC/CLM ===" heading: a label (in real_18792139 the action's citation, which carried Koga's title for
    Boivin), a source note, "TITLE: …", "INVENTORS: …". They are not the document's text, so they are never searched,
    quoted or shown to a judge as the reference. The title is the publication's own words and is kept (without its
    "TITLE:" tag); everything else before the first heading is dropped. A text with no such heading, or one that starts
    with it, is returned as it is. Code only: the layout is the loader's own."""
    if not text:
        return text
    m = _EVENT_HEADING.search(text)
    if m is None or not text[:m.start()].strip():
        return text
    title = [ln[len("TITLE:"):].strip() for ln in text[:m.start()].splitlines() if ln.startswith("TITLE:")]
    return ("\n".join(t for t in title if t) + "\n\n" if any(title) else "") + text[m.start():]


@dataclass(eq=False)
class Reference:
    """A document of record: a prior-art reference, the specification, the office action."""

    id: str
    citation: str
    short: str = ""
    kind: str = "prior_art"
    date: date | None = None
    text: str | None = None  # full text, if loaded (original language)
    passages: dict[str, str] = field(default_factory=dict)  # pinpoint -> text at that pinpoint
    language: str = ""  # e.g. "de"; empty means English or unknown
    translation: Translation | None = None
    figures: list | dict = field(default_factory=list)  # sheet list, or a figure index {"Fig. 12": entry}
    names: tuple = ()  # lane EXEG: other names the record holds for it (number, inventor, "names" in matter.json)
    source_kind: str = ""  # lane RECFIX: "publication", "patent", "foreign" (the loader's source_kind), else ""

    def __post_init__(self):
        self.short = self.short or self.citation

    def name_forms(self) -> tuple[tuple[str, bool], ...]:
        """The closed list of names a sentence may call this reference by, as held in the record: (form,
        case-sensitive). The short name and any inventor or extra name match case-sensitively as whole tokens; the
        citation and the publication number match without regard to case (lane EXEG, names-other-reference)."""
        out = [(self.short, True)] + [(n, not re.search(r"\d", n)) for n in self.names]
        if self.citation and self.citation != self.short:
            out.append((self.citation, False))
        return tuple(dict.fromkeys((f.strip(), cs) for f, cs in out if f and f.strip()))

    def cite(self, quote: str, where: str) -> "Pincite":
        """A quotation at a location. Fails if the words are not there."""
        return Pincite(self, where, quote)

    def at(self, where: str) -> "Pincite":
        """A location with no quotation. It cannot be checked against the text."""
        return Pincite(self, where, None)

    @property
    def quoted_text(self) -> str | None:
        """The text quotations are checked against: the translation, if there is one."""
        if self.translation is not None and self.translation.text is not None:
            return self.translation.text
        return self.text

    def resolve(self, where: str) -> tuple[list[str], list[str]]:
        """The examiner's pinpoint as the record's keys, by a small table of unambiguous forms: P0071, para. 71,
        ¶71, [P0018-P0019] and ranges -> "[0071]"...; "Fig. 4"/"Figure 4"/"FIG. 4" -> "Fig. 4" (a figure key);
        "abstract"; "claim N"; an exact index key. Returns (keys, unresolved parts); nothing is guessed."""
        keys, bad = [], []
        if not where or not where.strip():
            return keys, bad
        if where.strip() in self.passages:
            return [where.strip()], bad
        lines = self._page_lines(where.strip())  # "page 3, lines 1-5" (lane MECH), before the split on commas
        if lines is not None:
            return (lines, bad) if lines else (keys, [where.strip()])
        for part in cited_parts(where):
            if part[0] == "para":
                got = [k for n in range(part[1], part[2] + 1)
                       for k in self.passages if re.fullmatch(rf"\[0*{n}\]", k)]
                (keys.extend(got) if got else bad.append(f"{part[1]}-{part[2]}" if part[2] != part[1] else str(part[1])))
            elif part[0] == "fig":
                keys.append(f"Fig. {part[1]}")
            else:
                t = part[1].strip()
                cm = re.fullmatch(r"(?:claims?|cls?\.)\s*(\d+)(?:\s*[-–]\s*(\d+))?", t, re.I)
                pm = re.fullmatch(r"(?:pp?\.|pages?)\s*(\d+)(?:\s*[-–]\s*(\d+))?", t, re.I)
                k = next((k for k in self.passages if k.lower() == t.lower()), None)
                if k:
                    keys.append(k)
                elif cm and all(f"claim {n}" in self.passages for n in range(int(cm[1]), int(cm[2] or cm[1]) + 1)):
                    keys += [f"claim {n}" for n in range(int(cm[1]), int(cm[2] or cm[1]) + 1)]
                elif pm and int(pm[2] or pm[1]) >= int(pm[1]):  # a page, or pages: the page key, else its line keys
                    got = []
                    for n in range(int(pm[1]), int(pm[2] or pm[1]) + 1):
                        here = [f"p. {n}"] if f"p. {n}" in self.passages else \
                            [x for x in self.passages if x.startswith(f"p. {n}, l. ")]
                        if not here:
                            got = []
                            break
                        got += here
                    (keys.extend(got) if got else bad.append(t))
                else:
                    bad.append(t)
        return list(dict.fromkeys(keys)), bad

    def keyed_by(self) -> dict[str, int]:
        """The pinpoint forms this reference's index is keyed by, each with its highest number: "paragraph" ([0071]),
        "column and line" (4:10-25), "page" (p. 3, or p. 3, l. 4), "claim" (claim 4). Code; lane OUTPUT."""
        out: dict[str, int] = {}
        for k in self.passages:
            for form, rx in (("paragraph", r"\[0*(\d+)\]"), ("column and line", r"(\d+):\d+(?:\s*[-–]\s*\d+)?"),
                             ("page", r"p\. (\d+)(?:, l\. \d+)?"), ("claim", r"claim (\d+)")):
                mk = re.fullmatch(rx, k.strip())
                if mk:
                    out[form] = max(out.get(form, 0), int(mk[1]))
        return out

    _FORM_EXAMPLE = {"paragraph": "[0071]", "column and line": "4:10-25", "page": "p. 3", "claim": "claim 4"}

    def unresolvable_form(self, where: str) -> str | None:
        """Why a pinpoint's FORM cannot name a passage of this reference, or None (lane OUTPUT; ET1 mech_faults2 h2):
        a form the index is not keyed by ("col. 3, ll. 1-5" on a paragraph-keyed reference), or a page, paragraph or
        claim past the index. A form the reference is keyed by, within the index, that finds no passage gives None
        (it stays the whole-document fallback), and so does any form code does not classify (a figure, "abstract")."""
        keyed = self.keyed_by()
        w = (where or "").strip()
        if not keyed or not w:
            return None
        if item_numerals(w):  # lane RECFIX D2: a reference numeral is not a passage form ("items 60, 3060" is no
            return None  # paragraph past the index); check() says what it is
        nums = [int(x) for x in re.findall(r"\d+", w)]
        if re.match(r"(?:col(?:umn|s?\.)?\s*\d+|\d+\s*:\s*\d+)", w, re.I):
            form, top = "column and line", None
        elif re.match(r"(?:claims?|cls?\.)\s*\d+", w, re.I):
            form, top = "claim", nums
        elif re.match(r"(?:pp?\.|pg\.|pages?)\s*\d+", w, re.I):
            form, top = "page", nums[:2] if re.match(r"(?:pp?\.|pg\.|pages?)\s*\d+\s*[-–]\s*\d+\s*$", w, re.I) else nums[:1]
        elif any(p[0] == "para" for p in cited_parts(w)) or re.match(r"\[?\s*(?:P|¶)\s*\d{3,5}", w, re.I):
            form = "paragraph"
            top = [n for p in cited_parts(w) if p[0] == "para" for n in (p[1], p[2])] or nums
        else:
            return None
        forms = ", ".join(f"{f} ({self._FORM_EXAMPLE[f]}{', to ' + str(n) if f != 'column and line' else ''})"
                          for f, n in keyed.items())
        if form not in keyed:
            need = ""
            if form == "column and line" and self.source_kind == "patent":
                # lane RECFIX D1 (real_18792139 Murphy, US 12,502,942): say what is missing, in one message
                need = (f". The text held for {self.short} is a granted patent's application as filed, keyed by its own "
                        f"paragraph numbers; a column:line place can only be read in the granted patent's printed text "
                        f"(its columns and line numbers), which is not in the record, so a quotation cited there is "
                        f"never verified at its place")
            return (f"pinpoint-form-unresolvable: {self.short} is keyed by {forms}; a {form} pinpoint ({w!r}) cannot "
                    f"name one of its passages{need}")
        if top and form != "column and line" and max(top) > keyed[form]:
            return (f"pinpoint-form-unresolvable: {w!r} is past {self.short}'s index ({form}s run to {keyed[form]}); "
                    f"it is keyed by {forms}")
        return None

    def _page_lines(self, where: str) -> list[str] | None:
        """"page 3, lines 1-5" / "p. 3, l. 4" / "pg. 3, ll. 1-5" as the record's "p. N, l. M" keys: None if the
        pinpoint is not of that form, [] if any line is missing from the index."""
        m = re.fullmatch(r"(?:p\.|pg\.|page)\s*(\d+),?\s*(?:ll?\.|lines?)\s*(\d+)(?:\s*[-–]\s*(\d+))?", where, re.I)
        if not m:
            return None
        a, b = int(m[2]), int(m[3] or m[2])
        ks = [f"p. {m[1]}, l. {n}" for n in range(a, b + 1)]
        return ks if b >= a and all(k in self.passages for k in ks) else []

    def pinpoint_runs(self, where: str) -> tuple[list[list[tuple[str, str]]], str, list[str]]:
        """The passages a pinpoint names, as runs of adjacent passages: a quotation may run within a run, never
        across two (lane MECH). Returns (runs, how, unresolved parts); ``how`` is "index" (an index key, or a form
        ``passage`` reads: "[0034]", "¶ [0034]", "[0034]-[0036]", "p. 5, ll. 3-9"), "resolved" (``resolve`` read
        every part: "P0071", "para. 71", "[0147], [0150]", "page 3, lines 1-5", "pp. 2-3", "cl. 4"), "partly
        resolved" (some parts unresolved), or "" (nothing resolved: no passage for this pinpoint)."""
        p = self.passage(where)
        pool = dict(self.passages)
        if self.translation is not None:
            pool.update(self.translation.passages)
        if p is not None:
            w = where.strip()
            key = w if w in pool else next((k for k in pool if same_place(k, w)), w)
            return [[(key, p)]], "index", []
        keys, bad = self.resolve(where)
        got = []
        for k in keys:
            if k in pool:
                got.append((k, pool[k]))
            else:  # a figure is not a passage: a quotation cited to it is not checked there (found, never verified)
                bad.append(k)
        if not got:
            return [], "", bad
        order = {k: i for i, k in enumerate(pool)}
        got.sort(key=lambda kv: order.get(kv[0], len(order)))
        runs: list[list[tuple[str, str]]] = []
        for k, v in dict.fromkeys(got):
            if runs and _adjacent(runs[-1][-1][0], k) and order.get(k, -9) == order.get(runs[-1][-1][0], -99) + 1:
                runs[-1].append((k, v))
            else:
                runs.append([(k, v)])
        return runs, ("partly resolved" if bad else "resolved"), bad

    def neighbours(self, key: str) -> tuple[tuple[str, str] | None, tuple[str, str] | None]:
        """The passages just before and after an index key, when they are its numbered neighbours."""
        pool = dict(self.passages)
        if self.translation is not None:
            pool.update(self.translation.passages)
        ks = list(pool)
        if key not in pool:
            return None, None
        i = ks.index(key)
        prev = (ks[i - 1], pool[ks[i - 1]]) if i > 0 and _adjacent(ks[i - 1], key) else None
        nxt = (ks[i + 1], pool[ks[i + 1]]) if i + 1 < len(ks) and _adjacent(key, ks[i + 1]) else None
        return prev, nxt

    def passage(self, where) -> str | None:
        if isinstance(where, (list, tuple)):  # a list of record keys (from resolve): joined, labelled
            got = [(k, self.passage(k)) for k in where]
            got = [(k, v) for k, v in got if v]
            return "\n".join(f"[{self.short}, {k}] {v}" for k, v in got) if got else None
        if re.fullmatch(r"Fig\. \d+[A-Za-z]?", where.strip()) and where.strip() not in self.passages:
            fd = self.figure_description(where)
            return fd[1] if fd else None
        pool = dict(self.passages)
        if self.translation is not None:
            pool.update(self.translation.passages)
        if where.strip() in pool:
            return pool[where.strip()]
        for k, v in pool.items():
            if same_place(k, where):
                return v
        return _range(pool, where)

    def spans(self, where: str) -> list[tuple[str, str]]:
        """The pinpoint's passage joined with its neighbors in index order: [(label, text), ...]."""
        pool = dict(self.passages)
        if self.translation is not None:
            pool.update(self.translation.passages)
        keys = list(pool)
        hit = next((i for i, k in enumerate(keys) if k == where.strip() or same_place(k, where)), None)
        if hit is None:
            return []
        out = []
        for a, b in ((hit - 1, hit), (hit, hit + 1), (hit - 1, hit + 1)):
            if a >= 0 and b < len(keys) and all(_adjacent(keys[i], keys[i + 1]) for i in range(a, b)):
                out.append((f"spans {keys[a]} to {keys[b]}", " ".join(pool[k] for k in keys[a:b + 1])))
        return out

    def cited(self, where: str, limit: int = 6) -> list[tuple[str, str]]:
        """What an examiner's compound citation points to, as (pinpoint, text) pairs: "Fig. 3, P0035-P0038",
        "[P0018-P0019]", "P0071, P0090", "Abstract". Paragraph ranges are joined from the index; a figure
        gives the passage that describes it. At most ``limit`` passages (added 8 Dec 2026, lane REAL)."""
        if not where:
            return []
        out: list[tuple[str, str]] = []
        for part in cited_parts(where):
            if part[0] == "para":
                for n in range(part[1], part[2] + 1):
                    k = next((k for k in self.passages if re.fullmatch(rf"\[0*{n}\]", k)), None)
                    if k:
                        out.append((k, self.passages[k]))
            elif part[0] == "fig":
                fd = self.figure_description(f"Fig. {part[1]}")
                if fd:
                    out.append((f"{fd[0]} (describing Fig. {part[1]})", fd[1]))
            else:
                p = self.passage(part[1])
                if p:
                    out.append((part[1], p))
        return list(dict.fromkeys(out))[:limit]

    def mentions(self, numeral: str, limit: int = 3) -> list[tuple[str, str]]:
        """Indexed passages that name a reference numeral ("support member 180"), first ones first.
        For an examiner's mapping that gives a numeral and no pinpoint (added 8 Dec 2026, lane REAL)."""
        n = numeral.strip()
        if not re.fullmatch(r"\d{1,4}[a-zA-Z]?", n):
            return []
        pat = re.compile(rf"[A-Za-z][A-Za-z-]*\s+{re.escape(n)}(?![\d.]\d)\b")
        return [(k, v) for k, v in self.passages.items() if pat.search(v)][:limit]

    def item_passages(self, where: str, limit: int = 4) -> list[tuple[str, str]]:
        """Lane RECFIX D2: for an "item N" / "items 60, 3060" pinpoint, the indexed passages that name the numeral(s)
        beside a word ("batteries 60"), those naming every numeral first. A numeral names a part, not a passage, so
        these are CANDIDATES for the place the examiner meant (shown to a same-passage question), never the place:
        ``resolve`` and ``pinpoint_runs`` do not read an item pinpoint, and a quotation cited to one is never verified
        there. Code only."""
        nums = item_numerals(where)
        if not nums:
            return []
        hits: dict[str, int] = {}
        for n in nums:
            for k, _ in self.mentions(n, limit=10 ** 6):
                hits[k] = hits.get(k, 0) + 1
        order = {k: i for i, k in enumerate(self.passages)}
        keys = sorted(hits, key=lambda k: (-hits[k], order.get(k, 0)))[:limit]
        return [(k, self.passages[k]) for k in sorted(keys, key=lambda k: order.get(k, 0))]

    def figure_description(self, where: str) -> tuple[str, str] | None:
        """The passage that describes a figure ("FIG. 5 is a left side elevation ..."), when the
        figure itself has no text: [(pinpoint, text)] or None."""
        m = re.fullmatch(r"\s*(?:fig(?:ure)?s?\.?)\s*(\d+[A-Za-z]?)\s*", where, re.I)
        if not m:
            return None
        pat = re.compile(rf"\bFIG(?:URE)?\.?\s*{re.escape(m[1])}\s+(?:is|shows|illustrates|depicts)\b", re.I)
        return next(((k, v) for k, v in self.passages.items() if pat.search(v)), None)

    def figure(self, where: str) -> "FigureEntry | None":
        """The figure index entry for a figure pinpoint ("Figure 12", "FIG. 12" -> the "Fig. 12" entry:
        {"sheets": [{"sheet", "file", "sha256", "path", "inventory", "upright"}], "map_by", "numerals", ...}), or None
        when the record holds no figure index or no such figure (lane FIGURE). The entry is a dict that also knows
        its reference and key (``.ref``, ``.key``), so ``Depicts(ref.figure("FIG. 12"), ...)`` can point at it."""
        if not isinstance(self.figures, dict):
            return None
        e = self.figures.get(figure_key(where))
        return None if e is None else FigureEntry(e, self, figure_key(where))

    def presence(self, figure: str, numeral) -> str | None:
        """Lane FIG2: is ``numeral`` printed in ``figure``? A LOOKUP in the sheet inventory (two reads): "present",
        "uncertain" (one read), "absent", or None (no inventory for a sheet of that figure, or no such figure)."""
        from .load.inventory import presence
        e = self.figure(figure)
        if not e or not e.get("sheets"):
            return None
        return presence(e["sheets"], figure, str(numeral))

    def figure_images(self, keys, why: dict | None = None) -> tuple | None:
        """The sheet images for figure keys, as Question.images entries (label, path, sha256), one per sheet;
        None if any key has no sheet in the record (lane FIGURE). Lane FIG2: a sheet whose inventory gives its
        orientation is shown upright (its upright copy, by that copy's sha256), and the label says so; ``why``
        (key -> words) adds why a sheet is shown ("the examiner's mapping of 1.b")."""
        out, seen = [], set()
        for k in keys:
            e = self.figure(k)
            if not e or not e.get("sheets"):
                return None
            for s in e["sheets"]:
                if s.get("sha256") in seen or not s.get("path"):
                    if not s.get("path"):
                        return None
                    continue
                seen.add(s["sha256"])
                up = s.get("upright") if isinstance(s.get("upright"), dict) else None
                label = f"{self.short} sheet {s.get('sheet')} ({figure_key(k).replace('Fig.', 'FIG.')})"
                if up and up.get("path") and up.get("sha256"):
                    label += f", shown upright (rotated {up.get('rotation')} degrees clockwise)"
                if why and why.get(figure_key(k)):
                    label += f"; {why[figure_key(k)]}"
                out.append((label, up["path"], up["sha256"]) if up and up.get("path") and up.get("sha256")
                           else (label, s["path"], s["sha256"]))
        return tuple(out) or None

    @property
    def figure_names(self) -> list[str]:
        """Figure names in the record ("Fig. 2"); entries that are only drawing sheets have none."""
        out = []
        for v in self.passages.values():  # named in the reference's own description of the drawings (REAL, ET1 #2)
            for mm in re.finditer(r"\bFIG(?:URE)?S?\.\s*(\d+[A-Z]?)\b", v):
                if f"Fig. {mm[1]}" not in out:
                    out.append(f"Fig. {mm[1]}")
        for f in self.figures:
            if isinstance(f, str):
                out.append(f)
            elif isinstance(f, dict):
                out += [str(f[k]) for k in ("name", "label", "figure") if f.get(k)]
        return out


def _adjacent(x: str, y: str) -> bool:
    """Two index keys are numbered neighbours: "[0040]" then "[0041]", "p. 14, l. 11" then "p. 14, l. 12"."""
    mx, my = re.fullmatch(r"(.*?)(\d+)\]?", x.strip()), re.fullmatch(r"(.*?)(\d+)\]?", y.strip())
    return bool(mx and my and mx[1] == my[1] and int(my[2]) == int(mx[2]) + 1)


def _range(pool: dict[str, str], where: str) -> str | None:
    """Join the indexed passages a range spans: "[0034]-[0036]" or "p. 5, ll. 3-9"."""
    w = where.strip()
    m = re.fullmatch(r"(?:¶\s*)?\[(\d{3,5})\]\s*[-–]\s*(?:¶\s*)?\[(\d{3,5})\]", w)
    if m:
        width = len(m[1])
        keys = [f"[{n:0{width}d}]" for n in range(int(m[1]), int(m[2]) + 1)]
    else:
        m = re.fullmatch(r"(?:p\.|page)\s*(\d+),?\s*(?:ll?\.|lines)\s*(\d+)\s*[-–]\s*(\d+)", w, re.I)
        if not m:
            return None
        keys = [f"p. {m[1]}, l. {n}" for n in range(int(m[2]), int(m[3]) + 1)]
    got = [pool[k] for k in keys if k in pool]
    return "\n".join(got) if got and len(got) == len(keys) else None


def _run_words(run: list[tuple[str, str]]) -> tuple[_Words, list[tuple[str, int, int]]]:
    """The tokens of a run of passages, each passage tokenized on its own, and each passage's token bounds."""
    words, bounds = [], []
    for k, v in run:
        w = _toks(v).words
        bounds.append((k, len(words), len(words) + len(w)))
        words += w
    return _Words(words), bounds


def _touched(hit: "_Hit", bounds) -> list[str]:
    return [k for k, a, b in bounds if any(x < b and y > a for x, y in hit.ranges)]


def _ocr_where(where: str) -> str:
    """A pinpoint label with O/0 and l/1/I read alike ("POO9O" -> "P0090"); other text unchanged (lane MECH)."""
    return re.sub(r"(?i)(?<![A-Za-z])([P¶]\s*|\[)([0-9OolI]{3,5})(?=\]|\b)",
                  lambda m: m[1] + m[2].translate(str.maketrans("OolI", "0011"))
                  if any(c.isdigit() for c in m[2]) else m[0], where)


@dataclass(eq=False)
class Pincite:
    """One place in one reference, with the exact words relied on (if any).

    Building a pincite runs the mechanical check. Its ``status`` is one of:

    - ``verified``  the words are in the passage loaded for that pinpoint (an index key, or a pinpoint
                    ``Reference.resolve`` reads: "P0071", "para. 71", "[0147], [0150]", "page 3, lines 1-5");
    - ``found``     no passage is resolved for the pinpoint, but the words are in the reference's text
                    (the pinpoint itself was not checked: never exact, never verified);
    - ``unchecked`` no words quoted, or no text loaded;
    - ``failed``    the words are not there; ``code`` says how: "quote-not-found", "wrong-pinpoint" (the words are
                    at another passage, e.g. the neighbouring one, and not at this one), or
                    "elision-drops-negation" (an elided gap of the source holds a negation, ELISION_NEGATIONS).

    The match is on token boundaries of the source (see ``_Toks``), after the FOLDINGS (``normalized``). A
    quotation from a reference that has a translation is checked against the translation, and ``against`` says so.
    """

    ref: Reference
    where: str
    quote: str | None = None
    status: str = field(default="unchecked", init=False)  # unchecked | verified | found | failed
    note: str = field(default="", init=False)
    against: str = field(default="", init=False)  # what the quote was checked against
    allowances: list[str] = field(default_factory=list, init=False)  # matching allowances used, if any
    code: str = field(default="", init=False)  # failed: quote-not-found | wrong-pinpoint | elision-drops-negation
    resolved: str = field(default="", init=False)  # how the pinpoint was read: index | resolved | partly resolved | ""
    keys: list[str] = field(default_factory=list, init=False)  # the index keys the words were found at
    shown_keys: list[str] = field(default_factory=list, init=False)  # the passages a resolved pinpoint shows
    normalized: list[str] = field(default_factory=list, init=False)  # FOLDINGS applied: normalization only
    dropped: list[str] = field(default_factory=list, init=False)  # negation words an elision dropped

    def __post_init__(self):
        from . import judge as _judge

        if self.quote is None:
            return
        full = self.ref.quoted_text
        tr = self.ref.translation
        of = (f" of the translation ({tr.source or 'source not stated'})"
              if tr is not None and tr.text is not None else "")
        runs, how, bad = self.ref.pinpoint_runs(self.where)
        ocr = []
        if not runs and _ocr_where(self.where) != self.where:  # "POO9O" in an OCR-captured pinpoint label
            runs, how, bad = self.ref.pinpoint_runs(_ocr_where(self.where))
            ocr = [ALLOW_OCR] if runs else []
        if not runs and full is None:
            return
        self.resolved = how
        q_fold = foldings_in(self.quote)
        drop = None  # (hit, words, bounds) of a match whose elided gap drops a negation
        if runs:
            self.against = f"the passage at {self.where}" + (
                f" in the translation ({tr.source or 'source not stated'})" if tr else "")
            for run in runs:
                seq, bounds = _run_words(run)
                hit = _match(self.quote, seq)
                if hit is not None and not hit.dropped:
                    return self._verified(hit, run, bounds, ocr, q_fold, of, [])
                if hit is not None and drop is None:
                    drop = (hit, seq, bounds)
            key = self._index_key(runs)
            if key is not None:  # the spans allowance: a quotation that runs from the cited passage into a neighbour
                prev, nxt = self.ref.neighbours(key)
                run = [x for x in (prev, (key, runs[0][0][1]), nxt) if x]
                if len(run) > 1:
                    seq, bounds = _run_words(run)
                    _, a, b = next(x for x in bounds if x[0] == key)
                    hit = _match(self.quote, seq, lambda rs: any(x < b and y > a for x, y in rs))
                    if hit is not None and any(x.startswith("an elision") for x in hit.allowances):
                        # an elision stays inside the cited passage: each part verbatim and in order there
                        hit = None
                    if hit is not None and not hit.dropped:
                        t = _touched(hit, bounds)
                        return self._verified(hit, run, bounds, ocr, q_fold, of, [f"spans {t[0]} to {t[-1]}"])
                    if hit is not None and drop is None:
                        drop = (hit, seq, bounds)
        else:
            self.against = "the full text" + of
            src = _toks(full)
            hit = _match(self.quote, src)
            if hit is not None and not hit.dropped:
                self.allowances = list(hit.allowances)
                self.status = "found"
                self.normalized = list(dict.fromkeys(q_fold + foldings_in(full[slice(*src.raw_span(hit.lo, hit.hi))])))
                how_ = "; ".join(self.allowances)
                self.note = ("quote found in the reference" + of + "; the pinpoint was not checked (no passage "
                             "resolved for it)" + (f" ({how_})" if how_ else "") + self._fold_note())
                why = self.ref.unresolvable_form(self.where)
                if why:  # lane OUTPUT: the FORM cannot name a passage of this reference: an error at draft and file
                    self.code = "pinpoint-form-unresolvable"
                    self.note += "; " + why
                return
            if hit is not None:
                drop = (hit, src, None)
        self.status = "failed"
        if drop is not None:
            hit, seq, _ = drop
            gaps = [" ".join(seq.words[a[1]:b[0]]) for a, b in zip(hit.ranges, hit.ranges[1:])]
            self.code, self.dropped = "elision-drops-negation", list(dict.fromkeys(hit.dropped))
            self.note = (f"elision-drops-negation: the elided words of {self.ref.short} at {self.where} include "
                         f"{', '.join(repr(w) for w in self.dropped)}"
                         + (f" (gap: “{' | '.join(g for g in gaps if g)[:200]}”)" if any(gaps) else ""))
        else:
            cited = {k for run in runs for k, _ in run}
            pool = dict(self.ref.passages)
            if tr is not None:
                pool.update(tr.passages)
            at = [k for k, v in pool.items() if k not in cited and quote_in(self.quote, v) is not None]
            if at and how in ("partly resolved", ""):  # it may be in the part of the pinpoint no rule resolved
                self.status, self.allowances = "found", []
                self.note = (f"quote found in the reference{of} at {', '.join(at[:3])}; the pinpoint was not checked "
                             f"(no passage resolved for {', '.join(bad) or self.where})")
                return
            if at:
                self.code = "wrong-pinpoint"
                self.note = (f"wrong-pinpoint: the quoted words are at {', '.join(at[:3])} of {self.ref.short}, not "
                             f"at {self.where}")
            else:
                self.code = "quote-not-found"
                elsewhere = bool(runs) and full and quote_in(self.quote, full) is not None
                self.note = (f"the quoted words are in {self.ref.short} but not at {self.where}" if elsewhere
                             else f"the quoted words do not appear in {self.ref.short}" + of)
        if _judge.config.strict:
            from .errors import ElisionDropsNegation, WrongPinpoint
            exc = {"elision-drops-negation": ElisionDropsNegation, "wrong-pinpoint": WrongPinpoint}.get(
                self.code, QuoteNotFound)
            raise exc(f'{self.ref.short} {self.where}: "{self.quote}": {self.note}')

    def _index_key(self, runs) -> str | None:
        """The one index key a single-passage pinpoint names (for the spans allowance), else None."""
        if len(runs) != 1 or len(runs[0]) != 1:
            return None
        k = runs[0][0][0]
        pool = dict(self.ref.passages)
        if self.ref.translation is not None:
            pool.update(self.ref.translation.passages)
        if k in pool:
            return k
        return next((x for x in pool if same_place(x, k)), None)

    def _verified(self, hit, run, bounds, ocr, q_fold, of, span):
        self.status = "verified"
        self.keys = _touched(hit, bounds)
        self.shown_keys = [k for k, _ in run] if self.resolved != "index" else []
        self.allowances = span + list(hit.allowances) + [x for x in ocr if x not in hit.allowances]
        texts = dict(run)
        fold = list(q_fold)
        for k, a, b in bounds:  # the source words matched, in each passage they touch
            lo = max([a] + [x for x, y in hit.ranges if x < b and y > a][:1])
            hi = min([b] + [y for x, y in hit.ranges if x < b and y > a][-1:])
            if lo < hi:
                t = _toks(texts[k])
                fold += foldings_in(texts[k][slice(*t.raw_span(lo - a, hi - a))])
        self.normalized = list(dict.fromkeys(fold))
        how = "; ".join(self.allowances)
        res = (f"; the pinpoint {self.where} was read as {', '.join(self.keys)}"
               if self.resolved in ("resolved", "partly resolved") else "")
        self.note = "quote found at the pinpoint" + of + (f" ({how})" if how else "") + res + self._fold_note()

    def _fold_note(self) -> str:
        return f" [normalization only: {', '.join(self.normalized)}]" if self.normalized else ""

    @property
    def exact(self) -> bool:
        """A boundary-true verbatim match at a resolved pinpoint, with no allowance (a comma or period inside the
        closing quotation mark aside). Spans, elisions, bracket alterations, OCR confusables and the whole-document
        fallback are not exact (lane MECH)."""
        return (self.status == "verified" and bool(self.quote)
                and not [a for a in self.allowances if a != ALLOW_TRAILING])

    @property
    def shown(self) -> str | None:
        """The text a judge is shown for this pincite.

        The passage at the pinpoint (for a pinpoint ``Reference.resolve`` read, the passages it resolved to); else,
        when the full text is loaded, the paragraph around the quote (or about 600 characters each side); the bare
        quote only when nothing else is loaded (see ``shown_scope``).
        """
        p = self.ref.passage(self.where)
        if p is not None:
            span = next((x for x in self.allowances if x.startswith("spans ")), None)
            if span:
                return dict(self.ref.spans(self.where)).get(span, p)
            return p
        if self.shown_keys:
            pool = dict(self.ref.passages)
            if self.ref.translation is not None:
                pool.update(self.ref.translation.passages)
            got = [pool.get(k) or (self.ref.figure_description(k) or (None, None))[1] for k in self.shown_keys]
            return "\n".join(x for x in got if x)
        full = self.ref.quoted_text
        if full is not None and self.quote:
            span = find_span(full, self.quote)
            if span:
                return window(full, *span)
        return self.quote

    @property
    def shown_scope(self) -> str | None:
        """What the judge saw: "passage", "window", "quotation only", or None."""
        if self.ref.passage(self.where) is not None or self.shown_keys:
            return "passage"
        if self.ref.quoted_text is not None and self.quote and find_span(self.ref.quoted_text, self.quote):
            return "window"
        return "quotation only" if self.quote else None

    @property
    def labelled(self) -> str | None:
        """``shown`` with a one-line label saying where it comes from."""
        text = self.shown
        if text is None:
            return None
        where = f"{self.where} = {', '.join(self.shown_keys)}" if self.shown_keys else self.where
        scope = {"passage": where, "window": f"text around the quotation, cited as {self.where}",
                 "quotation only": f"{self.where}, the quotation only"}.get(self.shown_scope or "", self.where)
        span = next((x for x in self.allowances if x.startswith("spans ")), None)
        who = self.ref.short
        if re.match(r"claims? \d", self.where.strip(), re.I) and self.ref.citation and self.ref.citation != who:
            who = f"{who}, {self.ref.citation}"  # "claim 1" of which patent: the number is shown (REAL, 18411942)
        return f"[{who}, {span.replace('spans ', '') if span else scope}] {text}"

    def link(self) -> dict:
        out: dict = {"source": self.ref.id, "locator": locator(self.where)}
        if self.quote:
            out["quote"] = self.quote
        return out


def pincite(ref: Reference, quote: str, where: str) -> Pincite:
    """Functional form of ``ref.cite(quote, where)``."""
    return Pincite(ref, where, quote)


@dataclass(eq=False)
class Element:
    """One limitation of one claim, in the claim's own words.

    ``part(words)`` gives a narrower element: a verbatim slice of this one, for
    a part of a limitation the examiner treated separately (or not at all).
    """

    claim: int
    label: str
    text: str
    parent: "Element | None" = field(default=None, repr=False)

    @property
    def id(self) -> str:
        return f"{self.claim}.{self.label}"

    @property
    def root(self) -> "Element":
        return self.parent.root if self.parent is not None else self

    def part(self, words: str) -> "Element":
        if not contains_tokens(words, self.text):  # a slice on word boundaries (lane MECH)
            raise ValueError(f"“{words}” is not a slice of element {self.id} “{self.text}”")
        return Element(self.claim, f"{self.label}~{len(words)}", words, parent=self)

    def __repr__(self):
        return f"<{self.id} {self.text!r}>"


@dataclass(eq=False)
class Claim:
    number: int
    text: str
    depends_on: int | None = None
    elements: list[Element] = field(default_factory=list)
    status: str | None = None  # see CLAIM_STATUSES; None means derive it (Matter.claim_status)
    status_note: str = ""
    oa_page: str = ""

    @classmethod
    def make(cls, number: int, text: str, elements: dict[str, str], depends_on: int | None = None,
             **kw) -> "Claim":
        c = cls(number, text, depends_on, **kw)
        c.elements = [Element(number, label, words) for label, words in elements.items()]
        return c

    def element(self, key: str) -> Element:
        """Find an element by label, or by words it contains."""
        for e in self.elements:
            if e.label == key:
                return e
        hits = [e for e in self.elements if key.lower() in e.text.lower()]
        if len(hits) == 1:
            return hits[0]
        raise KeyError(f"claim {self.number}: no single element matches {key!r}")


@dataclass(eq=False)
class Feature:
    """One thing the examiner points to for a limitation: "latch 22" at "4:10-25"."""

    feature: str = ""
    where: str = ""
    kind: str = "text"  # "text" | "figure"
    keys: list = field(default_factory=list)  # the record's own pinpoints the examiner's ``where`` resolves to
    unresolved: list = field(default_factory=list)  # parts of ``where`` no code rule resolved (flagged, not guessed)


def _guess_kind(where: str) -> str:
    return "figure" if re.search(r"\bfig(?:ure|s?\.)?|drawing", where, re.I) else "text"


@dataclass(eq=False)
class Mapping:
    """The examiner's assertion that a claim element is found at a place in a reference.

    ``features`` holds every feature the examiner names for the limitation (the
    old single ``where``/``feature`` is a one-item list). ``unmapped_part`` is a
    verbatim slice of the element the examiner mapped to nothing.
    ``acknowledged_missing`` records the examiner conceding this reference lacks
    the element; another mapping (normally to a secondary reference) supplies it.
    """

    element: Element
    reference: Reference
    where: str = ""
    feature: str = ""  # what the examiner points to, e.g. "latch 22"
    oa_page: str = ""
    features: list[Feature] = field(default_factory=list)
    unmapped_part: str = ""
    acknowledged_missing: bool = False
    examiner_words: str = ""  # the examiner's own words for this mapping, if captured
    pinpoint_scope: object = None  # None, "unclear", or a list of element ids one pinpoint covers

    def __post_init__(self):
        if not self.features and (self.where or self.feature):
            self.features = [Feature(self.feature, self.where, _guess_kind(self.where), *self.reference.resolve(self.where))]
        elif self.features:
            self.where = self.where or self.features[0].where
            self.feature = self.feature or " and ".join(f.feature for f in self.features if f.feature)

    @property
    def pointed(self) -> bool:
        """Did the examiner point to something in the reference for this element: a pinpoint or a feature (lane
        PRINTFIX)? A mapping with neither is the element listed under a reference with nothing cited there."""
        return bool((self.where or "").strip() or (self.feature or "").strip()
                    or any((f.feature or "").strip() or (f.where or "").strip() for f in self.features))

    @property
    def scope_unclear(self) -> bool:
        return self.pinpoint_scope == "unclear"

    @property
    def has_figure(self) -> bool:
        return any(f.kind == "figure" for f in self.features)

    @property
    def unmapped(self) -> Element | None:
        """The unmapped part as an element an argument can name, or None."""
        return self.element.part(self.unmapped_part) if self.unmapped_part else None


@dataclass(eq=False)
class Rationale:
    """The examiner's stated reason to combine or modify. Phrase it to follow "asserts that"."""

    text: str
    oa_page: str = ""
    claims: list[int] = field(default_factory=list)  # empty: the whole rejection rests on it
    basis: str = ""  # optional 103 sub-ground: "103-official-notice", "103-design-choice", "103-ranges"


@dataclass(eq=False)
class ExaminerSays:
    """Any other statement in the office action, such as an acknowledged difference."""

    text: str
    oa_page: str = ""
    reference: str = ""  # the reference id the statement is about, if any


@dataclass(eq=False)
class Finding:
    """Something the action says outside any rejection, e.g. a 112(f) interpretation."""

    id: str
    kind: str
    text: str
    claims: list[int] = field(default_factory=list)
    oa_page: str = ""


@dataclass(eq=False)
class Item:
    """One separate issue the examiner raises under a ground (e.g. one 112(b) problem)."""

    id: str
    text: str
    claims: list[int] = field(default_factory=list)
    oa_page: str = ""
    basis: str = ""  # optional; for 112(a): "112a-written-description" or "112a-enablement"
    # lane OBJ, objection items only (all optional; filled by the action reader from the action's own words, held by
    # load.reading.hold): the examiner's words for the item; each authority the action cites for it, as written
    # ("37 CFR 1.84(p)(5)"); what is objected to (OBJECTION_TARGETS); each string the examiner quotes from the paper,
    # with the place named ({"words": "wherein , and when", "place": "claim 10, lines 2 and 3"})
    examiner_words: str = ""
    cited: list[str] = field(default_factory=list)
    target: str = ""
    quoted: list[dict] = field(default_factory=list)


OBJECTION_TARGETS = ("claims", "specification", "title", "abstract", "drawings", "amendment", "papers")


def _quoted(xs) -> list[dict]:
    """An item's ``quoted`` entries as {"words", "place"} (a bare string is words with no place)."""
    out = []
    for x in xs or []:
        if isinstance(x, str):
            out.append({"words": x, "place": ""})
        elif isinstance(x, dict) and isinstance(x.get("words"), str):
            out.append({"words": x["words"], "place": str(x.get("place") or "")})
    return out


@dataclass(eq=False)
class Rejection:
    """A rejection, or an objection (ground "objection"), with what the examiner said."""

    id: str
    ground: str  # one of GROUNDS
    claims: list[int]
    references: list[Reference]
    mappings: list[Mapping] = field(default_factory=list)
    rationale: Rationale | None = None
    oa_page: str = ""
    statute: str = ""
    builds_on: "Rejection | None" = None  # a rejection whose mappings this one relies on
    by_reference: dict[int, int] = field(default_factory=dict)  # claim -> claim it is rejected "as"
    items: list[Item] = field(default_factory=list)
    corresponds: dict[str, str] = field(default_factory=dict)  # element id -> element id, from the record
    rationales: list[Rationale] = field(default_factory=list)  # reasons that cover only some claims
    relies_on: dict[int, tuple["Rejection", int]] = field(default_factory=dict)  # claim -> (rejection, claim)
    stated_claims: list[int] = field(default_factory=list)  # the claims the heading names, if they differ
    acknowledged: list[ExaminerSays] = field(default_factory=list)  # concessions tied to no one element
    basis: str = ""  # optional pack sub-ground (see rules.pack_grounds)

    def __post_init__(self):
        from .rules import PACK_TO_SHORT, SHORT_TO_PACK
        if self.ground not in SHORT_TO_PACK and self.ground in PACK_TO_SHORT:  # a pack ground name
            self.ground, b = PACK_TO_SHORT[self.ground]
            self.basis = self.basis or b
        self.statute = self.statute or {"112a": "112(a)", "112b": "112(b)"}.get(self.ground, self.ground)
        self.by_reference = {int(k): int(v) for k, v in self.by_reference.items()}

    def rationale_for(self, claim: int, ancestors=()) -> Rationale | None:
        """The narrowest stated reason covering a claim (a group reason, else the general one)."""
        for r in self.rationales:
            if claim in r.claims or any(a in r.claims for a in ancestors):
                return r
        return self.the_rationale

    @property
    def all_rationales(self) -> list[Rationale]:
        return ([self.rationale] if self.rationale else []) + list(self.rationales)

    @property
    def art(self) -> bool:
        return self.ground in ART_GROUNDS

    def item(self, id: str) -> Item | None:
        return next((i for i in self.items if i.id == id), None)

    @property
    def leans_on(self) -> list["Rejection"]:
        """Rejections this one relies on: builds_on, then each relies_on target."""
        out = [self.builds_on] if self.builds_on else []
        for r, _ in self.relies_on.values():
            if r not in out and r is not self:
                out.append(r)
        return out

    def mappings_for(self, element: Element, _seen=None) -> list[Mapping]:
        e = element.root
        seen = _seen or set()
        seen.add(id(self))
        own = [m for m in self.mappings if m.element is e]
        for r in self.leans_on:
            if id(r) not in seen:
                own += r.mappings_for(e, seen)
        return own

    def mapping(self, element: Element, _seen=None) -> Mapping | None:
        """The mapping that supplies the element (not one where the examiner concedes it is missing). Of several, the
        first the examiner pointed to (a pinpoint or a feature) before one with neither (lane PRINTFIX: real_18449618
        listed a limitation under Crouch with no cite and relied on Krishnan [0033] for it)."""
        e = element.root
        seen = _seen or set()
        seen.add(id(self))
        own = [m for m in self.mappings if m.element is e and not m.acknowledged_missing]
        if own:
            return next((m for m in own if m.pointed), own[0])
        for r in self.leans_on:
            if id(r) not in seen:
                hit = r.mapping(e, seen)
                if hit is not None:
                    return hit
        return None

    def positions(self, element: Element) -> list[Mapping]:
        """The mappings a statement of the examiner's position for the element names (lane PRINTFIX): every
        mapping the examiner pointed to (pinpoint or feature), one per reference, in order; when none is pointed,
        the one ``mapping`` gives. Never a mapping with nothing cited beside one that cites something."""
        first = self.mapping(element)
        if first is None:
            return []
        out, refs = [], set()
        for m in self.mappings_for(first.element):
            if not m.acknowledged_missing and m.pointed and id(m.reference) not in refs:
                refs.add(id(m.reference))
                out.append(m)
        return out or [first]

    def conceded(self, element: Element) -> list[Reference]:
        """References the examiner acknowledges do not have the element."""
        return [m.reference for m in self.mappings_for(element) if m.acknowledged_missing]

    @property
    def all_references(self) -> list[Reference]:
        refs = list(self.builds_on.all_references) if self.builds_on else []
        for r in self.references:
            if r not in refs:
                refs.append(r)
        return refs

    @property
    def the_rationale(self) -> Rationale | None:
        return self.rationale or (self.builds_on.the_rationale if self.builds_on else None)

    @property
    def chain(self) -> list["Rejection"]:
        """This rejection and every rejection it builds on, nearest first."""
        return [self] + (self.builds_on.chain if self.builds_on else [])


# ----------------------------------------------------------- prior rounds
@dataclass(eq=False)
class PriorArgument:
    id: str
    rejection_ground: str = ""
    scheme: str = ""
    element_text: str = ""
    summary: str = ""


@dataclass(eq=False)
class ExaminerReply:
    answers: str  # the PriorArgument id
    text: str
    oa_page: str = ""
    round: int = 0


@dataclass(eq=False)
class PriorRound:
    round: int
    arguments: list[PriorArgument] = field(default_factory=list)
    examiner_reply: list[ExaminerReply] = field(default_factory=list)


@dataclass
class StageRecord:
    """The error record of a stage before the judge (reading the action, splitting claims).

    ``measured`` is a ``judge.TrackRecord`` or None. ``assumed`` is a stated
    placeholder rate with no evidence behind it, or None for "unmeasured".
    """

    stage: str
    by: str = ""
    measured: object = None
    assumed: float | None = None
    note: str = ""

    def as_dict(self) -> dict:
        return {"stage": self.stage, "by": self.by or None,
                "measured": self.measured.as_dict() if self.measured is not None else None,
                "assumed_error_rate": self.assumed, "note": self.note,
                "in_estimate": self.measured is not None}


# ------------------------------------------------------------ the file history
RECORD_KINDS = ("office_action", "response", "amendment", "claims_version", "specification", "drawings",
                "reference", "ids", "notice", "interview_summary", "other")


class Record:
    """The file history of the matter: every document a module may look things up in.

    The specification and references already loaded are members (the same objects,
    not copies). Each document is a ``Reference`` (id, citation as title, date,
    text, pinpoint passages) with a record kind from RECORD_KINDS.
    """

    def __init__(self):
        self.docs: dict[str, Reference] = {}
        self.kinds: dict[str, str] = {}

    def add(self, doc: Reference, kind: str) -> Reference:
        self.docs[doc.id] = doc
        self.kinds[doc.id] = kind if kind in RECORD_KINDS else "other"
        return doc

    def get(self, id: str) -> Reference | None:
        return self.docs.get(id)

    def list(self, kind: str | None = None) -> list[Reference]:
        return [d for i, d in self.docs.items() if kind is None or self.kinds[i] == kind]

    def passage(self, id: str, where: str) -> str | None:
        d = self.docs.get(id)
        return d.passage(where) if d is not None else None

    def find(self, words: str, kind: str | None = None) -> list[tuple[str, str, str]]:
        """Exact search (spacing and quote marks aside): [(document id, pinpoint or "", window)]."""
        out = []
        nw = normalize(words)
        if not nw:
            return out
        for d in self.list(kind):
            hits = [k for k, v in d.passages.items() if nw in normalize(v)]
            body = d.text or ""
            if hits:
                out += [(d.id, k, d.passages[k]) for k in hits]
            elif body and nw in normalize(body):
                m = re.search(re.escape(words.strip()), body, re.I)
                out.append((d.id, "", window(body, m.start(), m.end()) if m else body[:600]))
        return out

    def index(self, kinds=None) -> list[dict]:
        """What is available, without the text: id, kind, date, title, pinpoints."""
        return [{"id": i, "kind": self.kinds[i], "date": d.date.isoformat() if d.date else "",
                 "title": d.citation, "pinpoints": list(d.passages)[:200]}
                for i, d in self.docs.items() if kinds is None or self.kinds[i] in kinds]

    def lookup(self, id: str, where_or_words: str) -> str | None:
        """A pinpoint passage of a document, else the window around exact words in it."""
        d = self.docs.get(id)
        if d is None:
            return None
        hit = d.passage(where_or_words) if where_or_words else None
        if hit is not None:
            return hit
        found = self.find(where_or_words) if where_or_words else []
        return next((w for i, _, w in found if i == id), None)


@dataclass(eq=False)
class Matter:
    """One application at one point in prosecution: the claims, the record, the action."""

    application: str
    claims: dict[int, Claim]
    references: dict[str, Reference]
    rejections: list[Rejection]
    spec: Reference = field(default_factory=lambda: Reference("app", "Specification", "Spec.", kind="application"))
    final: bool = False
    effective_filing_date: date | None = None
    parse_confirmed_by: str | None = None  # who confirmed the office action was read into this form correctly
    prior_rounds: list[PriorRound] = field(default_factory=list)
    stages: list[StageRecord] = field(default_factory=list)  # model stages that built this record
    findings: list[Finding] = field(default_factory=list)  # statements outside any rejection
    history: list[tuple[Reference, str]] = field(default_factory=list)  # file-history documents beyond the above
    title: str = ""  # the title of record (lane OBJ: title-descriptive compares it with a claim's preamble)

    @property
    def record(self) -> Record:
        """The whole file history: history documents, the specification, every reference."""
        rec = Record()
        for d, kind in self.history:
            rec.add(d, kind)
        rec.add(self.spec, "specification")
        for r in self.references.values():
            rec.add(r, "office_action" if r.kind == "office_action" else "reference")
        return rec

    # ---- claim structure -------------------------------------------------
    def ancestors(self, n: int) -> list[int]:
        out, seen = [], {n}
        cur = self.claims[n].depends_on
        while cur is not None and cur not in seen:
            out.append(cur)
            seen.add(cur)
            cur = self.claims[cur].depends_on if cur in self.claims else None
        return out

    def dependents(self, n: int) -> list[int]:
        return sorted(c for c in self.claims if n in self.ancestors(c))

    def rejection(self, id: str) -> Rejection:
        for r in self.rejections:
            if r.id == id:
                return r
        raise KeyError(id)

    def claim_status(self, n: int) -> str:
        """The claim's status as recorded, or derived: in a rejection -> rejected, else pending."""
        c = self.claims[n]
        if c.status:
            return c.status
        return "rejected" if any(n in r.claims for r in self.rejections if r.ground != "objection") else "pending"

    def allowable(self) -> list[int]:
        """Claims the action allows or finds allowable (objected to as dependent on a rejected claim)."""
        return sorted(n for n in self.claims if self.claim_status(n) in ("allowed", "objected-allowable"))

    def pull_up_options(self, limit: int = 12, only_compiling: bool = True):
        """Responses that pull allowable dependent claims up into their base claims (see response.pull_up_options)."""
        from .response import pull_up_options

        return pull_up_options(self, limit, only_compiling)

    def rejected_pull_up_options(self, limit: int = 12) -> list[dict]:
        """Rejected dependents that could be pulled up, each flagged "needs argument" (see
        response.rejected_pull_up_options); not compiled options."""
        from .response import rejected_pull_up_options

        return rejected_pull_up_options(self, limit)

    # ---- prior rounds ----------------------------------------------------
    def prior_arguments(self) -> list[tuple[int, PriorArgument]]:
        return [(r.round, a) for r in self.prior_rounds for a in r.arguments]

    def replies(self, answers: str | None = None) -> list[ExaminerReply]:
        out = [x for r in self.prior_rounds for x in r.examiner_reply]
        return [x for x in out if answers is None or x.answers == answers]

    # ---- entry points ----------------------------------------------------
    def respond(self, strategy=None, name: str | None = None):
        from .response import Response

        resp = Response(self, name or getattr(strategy, "__name__", "response"))
        if strategy is not None:
            resp.run(strategy)
        return resp

    def fingerprint(self) -> str:
        """A hash of the record this matter holds, for the build certificate."""
        import hashlib

        parts = [self.application, self.spec.text or ""]
        parts += [f"{n}:{c.text}:{c.depends_on}:{self.claim_status(n)}" for n, c in sorted(self.claims.items())]
        parts += [f"history {d.id}:{k}:{d.date}:{d.text or ''}" for d, k in self.history]
        for r in self.references.values():
            parts.append(f"{r.id}:{r.citation}:{r.text or ''}:{r.language}")
            if r.translation is not None:
                parts.append(f"tr:{r.translation.source}:{r.translation.text or ''}")
        for rj in self.rejections:
            parts.append(f"{rj.id}:{rj.ground}:{rj.claims}:{[r.id for r in rj.all_references]}:{sorted(rj.by_reference.items())}")
            for mp in rj.mappings:
                parts.append(f"{mp.element.id}>{mp.reference.id}@{mp.where}")
                parts += [f"  {f.feature}@{f.where}/{f.kind}" for f in mp.features[1:]]
                if mp.unmapped_part or mp.acknowledged_missing:
                    parts.append(f"  unmapped:{mp.unmapped_part}:ack:{mp.acknowledged_missing}")
            parts += [f"item {i.id}:{i.claims}:{i.text}" + (f":{i.basis}" if i.basis else "") for i in rj.items]
            if rj.basis:
                parts.append(f"basis {rj.basis}")
            parts.append(rj.the_rationale.text if rj.the_rationale else "")
        for pr in self.prior_rounds:
            parts += [f"round {pr.round} arg {a.id}:{a.scheme}:{a.element_text}:{a.summary}" for a in pr.arguments]
            parts += [f"round {pr.round} reply {x.answers}:{x.text}" for x in pr.examiner_reply]
        return hashlib.sha256("\n".join(parts).encode()).hexdigest()

    def audit(self):
        from .response import audit_matter

        return audit_matter(self)

    def survey(self):
        """Ask the judge, per mapping, whether the cited passage discloses the element as mapped.

        Costs one call per mapping whose passage is loaded, and one per rationale.
        Returns findings; a finding the judge disputes offers a candidate argument.
        """
        from .response import survey_matter

        return survey_matter(self)

    # ---- loading ---------------------------------------------------------
    @classmethod
    def from_dict(cls, data: dict, base: Path | None = None) -> "Matter":
        def _date(v):
            return date.fromisoformat(v) if v else None

        def _text(d):
            if d.get("text_file") and base is not None:
                return (base / d["text_file"]).read_text(encoding="utf-8")
            return d.get("text")

        def _figures(v):
            """A figure index (lane FIGURE): keys folded by figure_key, sheet paths made absolute from ``base``."""
            if not isinstance(v, dict):
                return list(v or [])
            out = {}
            for k, e in v.items():
                e = dict(e)
                e["sheets"] = [dict(s, path=str((base / s["file"]) if base is not None else Path(s["file"])))
                               for s in e.get("sheets", [])]
                for s in e["sheets"]:  # lane FIG2: the upright copy written from the sheet inventory
                    if isinstance(s.get("upright"), dict) and s["upright"].get("file"):
                        s["upright"] = dict(s["upright"], path=str((base / s["upright"]["file"]) if base is not None
                                                                   else Path(s["upright"]["file"])))
                out[figure_key(k)] = e
            return out

        def _ref(r):
            tr = r.get("translation")
            return Reference(
                r["id"], r["citation"], r.get("short", ""), r.get("kind", "prior_art"),
                # lane RECFIX: a loader's header lines are not the reference's text
                _date(r.get("date")), document_text(_text(r)) if r.get("kind", "prior_art") == "prior_art" else _text(r),
                dict(r.get("passages", {})),
                language=r.get("language", ""),
                translation=Translation(_text(tr), tr.get("source", ""), dict(tr.get("passages", {})))
                if tr else None,
                figures=_figures(r.get("figures")),
                names=tuple(x for x in ([r.get("number"), r.get("inventor")] + list(r.get("names") or [])) if x),
                source_kind=r.get("source_kind") or "",
            )

        refs = {r["id"]: _ref(r) for r in data.get("references", [])}
        claims = {
            c["number"]: Claim.make(c["number"], c["text"], c.get("elements", {}), c.get("depends_on"),
                                    status=c.get("status"), status_note=c.get("status_note", ""),
                                    oa_page=c.get("oa_page", ""))
            for c in data["claims"]
        }
        elements = {e.id: e for c in claims.values() for e in c.elements}

        def _mapping(m):
            ref = refs[m["reference"]]
            feats = [Feature(f.get("feature", ""), f.get("where", ""), f.get("kind") or _guess_kind(f.get("where", "")),
                             *ref.resolve(f.get("where", "")))
                     for f in m.get("features", [])]
            return Mapping(elements[m["element"]], refs[m["reference"]], m.get("where", ""),
                           m.get("feature", ""), m.get("oa_page", ""), feats,
                           m.get("unmapped_part", ""), bool(m.get("acknowledged_missing", False)),
                           m.get("examiner_words", ""), m.get("pinpoint_scope"))

        def _rat(r):
            return Rationale(r["text"], r.get("oa_page", ""), list(r.get("claims", [])), r.get("basis", ""))

        rejections: dict[str, Rejection] = {}
        for r in data.get("rejections", []):
            rat = r.get("rationale")
            rejections[r["id"]] = Rejection(
                id=r["id"], ground=str(r["ground"]), claims=list(r.get("claims", [])),
                references=[refs[i] for i in r.get("references", [])],
                mappings=[_mapping(m) for m in r.get("mappings", [])],
                rationale=_rat(rat) if rat else None,
                oa_page=r.get("oa_page", ""), statute=r.get("statute", ""),
                builds_on=rejections[r["builds_on"]] if r.get("builds_on") else None,
                by_reference=dict(r.get("by_reference", {})),
                items=[Item(i["id"], i.get("text", ""), list(i.get("claims", [])), i.get("oa_page", ""),
                            i.get("basis", ""), i.get("examiner_words", ""), [str(c) for c in i.get("cited") or []],
                            str(i.get("target") or ""), _quoted(i.get("quoted")))
                       for i in r.get("items", [])],
                corresponds=dict(r.get("corresponds", {})),
                rationales=[_rat(x) for x in r.get("rationales", [])],
                stated_claims=list(r.get("stated_claims", [])),
                acknowledged=[ExaminerSays(a.get("text", ""), a.get("oa_page", ""), a.get("reference", ""))
                              for a in (r.get("acknowledged") or [])],
                basis=r.get("basis", ""),
            )
        for r in data.get("rejections", []):  # relies_on may point forward, so a second pass
            rejections[r["id"]].relies_on = {
                int(c): (rejections[v["rejection"]], int(v["claim"])) for c, v in (r.get("relies_on") or {}).items()}
        rounds = [PriorRound(
            int(p["round"]),
            [PriorArgument(a["id"], a.get("rejection_ground", ""), a.get("scheme", ""),
                           a.get("element_text", ""), a.get("summary", "")) for a in p.get("arguments", [])],
            [ExaminerReply(x["answers"], x.get("text", ""), x.get("oa_page", ""), int(p["round"]))
             for x in p.get("examiner_reply", [])],
        ) for p in data.get("prior_rounds", [])]
        stages = [StageRecord(s["stage"], s.get("by", ""), None, s.get("assumed"), s.get("note", ""))
                  for s in data.get("stages", [])]
        if data.get("read_by"):
            rb = data["read_by"]
            stages.append(StageRecord("reading the office action into the record",
                                      json.dumps(rb, ensure_ascii=False) if not isinstance(rb, str) else rb,
                                      note="unmeasured; not in the estimate"))
        findings = [Finding(f.get("id", f"F{i + 1}"), f.get("kind", ""), f.get("text", ""), list(f.get("claims", [])),
                            f.get("oa_page", "")) for i, f in enumerate(data.get("findings", []))]
        for i, f in enumerate(data.get("interpretations") or []):
            findings.append(Finding(f.get("id", f"interp-{i + 1}"), f.get("kind", "interpretation"),
                                    f.get("examiner_words") or f.get("text") or f.get("limitation", ""),
                                    sorted(f.get("claims", [])), f.get("oa_page", "")))
        spec = data.get("spec", {})
        return cls(
            application=data["application"], claims=claims, references=refs,
            rejections=list(rejections.values()),
            spec=Reference("app", spec.get("citation", "Specification"), spec.get("short", "Spec."),
                           kind="application", text=_text(spec), passages=dict(spec.get("passages", {})),
                           figures=_figures(spec.get("figures"))),
            final=bool(data.get("final", False)),
            effective_filing_date=_date(data.get("effective_filing_date")),
            parse_confirmed_by=data.get("parse_confirmed_by"),
            prior_rounds=rounds, stages=stages, findings=findings,
            history=[(Reference(h["id"], h.get("title") or h.get("citation") or h["id"], h.get("short", ""),
                                kind=h.get("kind", "other"), date=_date(h.get("date")), text=_text(h),
                                passages=dict(h.get("passages", {}))), h.get("kind", "other"))
                     for h in data.get("record") or []],
            title=str(data.get("title") or ""),
        )

    @classmethod
    def from_json(cls, path: str | Path) -> "Matter":
        p = Path(path)
        return cls.from_dict(json.loads(p.read_text(encoding="utf-8")), p.parent)
