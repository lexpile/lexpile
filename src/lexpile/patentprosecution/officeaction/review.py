"""Review someone else's office action response (lane REVIEW, 10 December 2026).

Operator, 10 Dec 2026: "the review function for running other people's office actions through to make sure they
have high integrity and can be issued a certificate".

``review(reply_text, matter, reader)`` checks a reply written by someone else against the record (``Matter``) and
returns a ``Review``: one disposition for every sentence of the reply, and the findings, kept in three lists that
never mix:

- integrity defects: true statements about the reply (a misquotation, a wrong pinpoint, a statement the cited
  passage does not support, an absence a quoted passage contradicts, an examiner statement not in the action, claim
  words not in the claim), each with the reply's sentence verbatim, the record passage that shows it and the reason;
- house-rule flags: this library's own drafting rules (no claim-scope characterization, nothing called
  conventional, no interview, our own specification quotation only, always quote), which are ordinary practice in
  other people's papers; listed only on request, never counted as defects;
- tool notes: what the library says about its own reading and re-rendering of the reply (the reader's items, the
  generated prose, its own template checks); never findings about the reply.

The steps are code except where noted: (i) the text is normalized only where that is safe (mojibake of USPTO text,
HTML entities, markdown emphasis), with a map back to the characters as given; (ii) the reply is split into
sections by its headings and the matter's rejection statements (statute, claims, reference names), with an
unassigned bucket, never dropping text; (iii) a reader (a model) reads all sections in ONE ``exegize``, so one
response holds every answer; (iv) a code-only pass checks every quotation it can attribute (``check_citations``'s
regular expression, reference names with pinpoints, claim words, the action's words, pinned authorities). The judge,
if installed, is asked integrity kinds only: a review never asks or requires a persuasion judgment.

Reader recall is not measured: a statement the reader did not find is not checked, and the certificate says so.
"""
from __future__ import annotations

import difflib
import hashlib
import html
import json
import re
from dataclasses import dataclass, field

from . import judge as _judge
from .exegize import _quotes, _plain, check_citations, exegize, sentences
from .model import Matter, Pincite, normalize

REVIEW_VERSION = "lexpile-review/0.1"

# ------------------------------------------------------------------ the certificate's wording (PROPOSED)
# The operator has NOT ruled on this wording (10 Dec 2026). It is kept in this one constant so it can be changed in
# one place. "{...}" fields are filled in when the certificate is made.
REVIEW_CERTIFICATE_WORDING = {
    "status": "proposed wording, not yet ruled on by the operator (lane REVIEW, 10 December 2026)",
    "type": "REVIEW CERTIFICATE for a reply written by someone else (not a response certificate: no program of "
            "this library is certified)",
    "attests": ("For the reply text identified by reply_sha256 and the record identified by record_sha256, this "
                "certificate records the disposition of each sentence of the reply (exact, supported, defect, "
                "not-checked, boilerplate or unread), as found by {package} ({review}) with the reader {reader} and "
                "the judge {judge}."),
    "does_not_attest": [
        "that the reader found every statement in the reply: the reader's recall is not measured, so a statement it "
        "did not find was not checked",
        "that the record was confirmed by a person: {confirmed}",
        "that any sentence marked not-checked, unread or boilerplate is true",
        "anything about persuasion, the strength of the arguments, or the legal sufficiency of the reply",
    ],
}

DISPOSITIONS = ("exact", "supported", "defect", "not-checked", "boilerplate", "unread")

# integrity classes, most serious first (the report's order)
MISQUOTATION = "misquotation"
EXAMINER = "examiner statement not in the action"
CLAIM_WORDS = "claim words not in the claim"
ABSENCE = "absence contradicted by a quoted passage"
WRONG_PIN = "wrong pinpoint"
UNSUPPORTED = "statement not supported by the cited passage"
INTEGRITY_CLASSES = (MISQUOTATION, EXAMINER, CLAIM_WORDS, ABSENCE, WRONG_PIN, UNSUPPORTED)

# house rules of this library's drafting (ordinary practice elsewhere): flags, never defects
H_SCOPE = "claim-scope characterization"
H_CONVENTIONAL = "conventional / well known"
H_INTERVIEW = "interview mention"
H_OWN = "own-specification paraphrase"
H_QUOTE = "citation without quotation"
HOUSE_RULES = (H_SCOPE, H_CONVENTIONAL, H_INTERVIEW, H_OWN, H_QUOTE)

# reasons a sentence is not checked
R_OWN = "applicant's own assertion with no citation"
R_AUTH = "authority not in the pinned set"
R_AUTH_NOQ = "authority cited without a quotation (its proposition is not checked)"
R_PIN = "pinpoint form the record cannot resolve"
R_JUDGE = "judge not asked"
R_PLACE = "reader could not place it"
R_ARG = "argument or conclusion (persuasion: a review does not judge it)"
R_FILED = "a paper said to be filed with the reply (not in the record)"
R_AMEND = "claim amendment (its support is not reviewed)"
R_LISTING = "claim listing (not reviewed)"
R_NOTREC = "a document not in the record"
R_AMENDED = "claim words as amended by this reply (the amended text is not in the record)"
R_HOUSE_OWN = "our own specification or claims restated (checked for quotation only, a house rule)"
R_NOREADER = "no reader: the code-only pass found nothing it could check here"
R_NOREADING = "no reading of this section (the reader was not run on it)"
R_NOTEXT = "no text of the cited document is loaded"
# reasons that mean an integrity question about the sentence is open (they rank above a pass)
_OPEN = (R_JUDGE, R_PLACE)

# ------------------------------------------------------------------ issue codes -> where they go
# "integrity": a true statement about the reply when it can be attributed to a sentence of it (else a tool note);
# "house": a house-rule flag; "tool": a note about the library's own reading or re-rendering; "coverage": feeds the
# not-checked reasons and the coverage figures. Codes not listed are tool notes. See lanes/REVIEW/NOTES-REVIEW.md.
ISSUE_CLASS: dict[str, tuple[str, str]] = {
    # integrity (attributed through the fact or the reader's item to the reply's own sentence)
    "absence-contradicted": ("integrity", ABSENCE),
    "absence-term-found": ("integrity", UNSUPPORTED),
    "not-supported": ("integrity", UNSUPPORTED),
    "no-anchor": ("integrity", UNSUPPORTED),
    "wrong-pinpoint": ("integrity", WRONG_PIN),
    "quote-not-found": ("integrity", MISQUOTATION),
    "elision-drops-negation": ("integrity", MISQUOTATION),
    "examiner-statement-not-in-action": ("integrity", EXAMINER),
    "names-other-reference": ("integrity", WRONG_PIN),
    "bad-page-range": ("integrity", WRONG_PIN),  # only when the reply's own text holds the backwards range
    # house rules
    "forbidden-statement": ("house", H_SCOPE),
    "own-document-paraphrase": ("house", H_OWN),
    "citation-without-quotation": ("house", H_QUOTE),
    "interview-substance-needed": ("house", H_INTERVIEW),
    # coverage (feeds not-checked and the open-question count)
    "not-judged": ("coverage", R_JUDGE),
    "authority-quote-not-found": ("coverage", R_AUTH),
    "authority-unchecked": ("coverage", R_AUTH),
    "pinpoint-form-unresolvable": ("coverage", R_PIN),
    "unchecked-quote": ("coverage", R_NOTEXT),
    "unsupported-assertion": ("coverage", R_OWN),
    "reference-not-of-record": ("coverage", R_NOTREC),
    # tool notes: the library's reading of the reply, its generated prose and its own template checks
    "source-not-in-draft": ("tool", "the reader's item quotes words the reply does not contain"),
    "unmapped-statement": ("tool", "the reader could not express a sentence"),
    "draft-sentence-unread": ("tool", "no reader item accounts for a sentence"),
    "quote-not-carried": ("tool", "a quotation of the reply is in no reader item"),
    "misread": ("tool", "the restates judge refused the reader's reading"),
    "fact-left-out": ("tool", "a fact the code version does not use"),
    "unplaced-paragraph": ("tool", "a paragraph no pack scheme valid for its rejection expresses"),
    "bad-item": ("tool", "a malformed reader item"),
    "printed-quotation-altered": ("tool", "the library's own re-rendered prose"),
    "claim-recites-not-in-claim": ("tool", "the library's own re-rendered prose (\"Claim N recites\")"),
    "position-not-in-record": ("tool", "the library's own examiner-position sentence"),
    "empty-slot": ("tool", "the library's own re-rendered prose"),
    "internal-label": ("tool", "the library's own re-rendered prose"),
    "unclaimed-feature": ("tool", "a reader element that is not claim wording"),
    "element-not-in-claim": ("tool", "a reader element that is not claim wording"),
    "scheme-missing-premise": ("tool", "the library's pack scheme over the reader's items"),
    "rejection-unanswered": ("tool", "the code version's answers (persuasion structure, not integrity)"),
    "claim-still-rejected": ("tool", "the code version's answers (persuasion structure, not integrity)"),
    "attacks-references-individually": ("tool", "the code version's answers (persuasion structure)"),
    "bare-traversal": ("tool", "the code version's answers (persuasion structure)"),
    "action-parse-unconfirmed": ("tool", "stated in the certificate (record not confirmed by a person)"),
    "integrity-estimate-low": ("tool", "the library's own estimate"),
    "output-pass-failed": ("tool", "the library's own re-rendering"),
}

# code-only boilerplate, used only when no reader read the sentence: a closed list
_BOILER = re.compile(
    r"^(?:(?:Applicants?|It is)\s+(?:respectfully\s+)?(?:requests?|requested|solicit\w*)\s+(?:that\s+)?"
    r"(?:reconsideration|withdrawal|entry|allowance|the Examiner (?:telephone|contact|call|inform))"
    r"|Respectfully submitted|Favorable (?:re)?consideration|Reconsideration and withdrawal|Please (?:apply|charge)"
    r"|If (?:necessary|any (?:additional )?fees?)|The Commissioner is (?:hereby )?authorized|Date\s*:|Page\s*:?\s*\d"
    r"|Attorney Docket|Application No|Customer Number|Reg\. No|Tel\.|Telephone|Facsimile|E-?mail"
    r"|(?:REMARKS|CONCLUSION|Remarks|Conclusion)\b\.?$|Applicants? (?:ha(?:s|ve) made a diligent|gratefully)"
    r"|All of the pending claims have been addressed|However, the absence of a reply"
    r"|In addition, because the arguments|Finally, nothing in this paper)", re.I)

_PIN_LIKE = re.compile(
    r"\[\d{3,5}\]|¶|\bpara(?:graph)?s?\.?\s*\[?\d|\bcol(?:umn)?s?\.?\s*\d|\b\d{1,2}:\d{1,3}\b|\bFIGS?\.?\s*\d"
    r"|\bpp?\.\s*\d|\bpages?\s+\d|\bMPEP\b|\bF\.\s?[234]d\b|USPQ|\bU\.S\.\s+\d|\bId\.\s+at\b", re.I)
_SAYS = re.compile(r"\b(?:states?|stated|notes?|noted|asserts?|alleges?|contends?|says|finds|found|concedes?|"
                   r"admits?|acknowledges?|explains?|reasons?|takes the position|concluded?s?|characterizes?)\b", re.I)
_AUTH_CITE = re.compile(r"\bMPEP\b|\bv\.\s|\bF\.\s?[234]d\b|USPQ|\bU\.S\.C\.|\bC\.?F\.?R\.?", re.I)
_CLAIM_VERB = re.compile(r"\b(?:recit\w*|requir\w*|calls? for|claimed|claim language|as amended|amended)\b", re.I)
_ACTION_NAME = re.compile(r"\b(?:Office Action|Action|Examiner|OA)\b")
_INTERVIEW = re.compile(r"\binterview", re.I)
_TRIGGER = re.compile(r"\b(conventional\w*|well[- ]known|routine\w*|commonplace|off[- ]the[- ]shelf)\b", re.I)


# ------------------------------------------------------------------ (i) normalization with a map back
_MOJIBAKE = {"â€œ": "“", "â€\x9d": "”", "â€™": "’", "â€˜": "‘", "â€“": "–",
             "â€”": "—", "â€¦": "…", "Â§": "§", "Â¶": "¶", "Â\xa0": " ", "Â°": "°",
             "Â©": "©", "Â®": "®"}
_NORM_RULES = (
    ("mojibake", re.compile("|".join(re.escape(k) for k in sorted(_MOJIBAKE, key=len, reverse=True))),
     lambda m: _MOJIBAKE[m[0]]),
    ("html entity", re.compile(r"&(?:amp|apos|quot|lt|gt|nbsp|#\d{2,5}|#x[0-9a-fA-F]{2,4});"),
     lambda m: html.unescape(m[0]).replace("\xa0", " ")),
    ("markdown emphasis", re.compile(r"\*\*+|__+|(?<![\w*])\*(?=[^\s*])|(?<=[^\s*])\*(?![\w*])"), lambda m: ""),
)


@dataclass
class Normalized:
    original: str
    text: str
    spans: list  # for each character of text, its (start, end) in original
    changes: list  # {"kind", "from", "to", "at"}

    def original_span(self, a: int, b: int) -> tuple[int, int]:
        if b <= a:
            return (self.spans[a][0], self.spans[a][0]) if a < len(self.spans) else (len(self.original),) * 2
        return self.spans[a][0], self.spans[b - 1][1]

    def as_given(self, a: int, b: int) -> str:
        s, e = self.original_span(a, b)
        return self.original[s:e]

    def summary(self) -> dict:
        out: dict = {}
        for c in self.changes:
            d = out.setdefault(c["kind"], {})
            k = f"{c['from']!r} -> {c['to']!r}"
            d[k] = d.get(k, 0) + 1
        return out


def normalize_reply(text: str, *, rules=("mojibake", "html entity", "markdown emphasis")) -> Normalized:
    """Normalize a reply by code only where safe, keeping a map back to the characters as given (lane REVIEW).
    Mojibake of UTF-8 read as cp1252 ("Â§" -> "§", "â€œ" -> "“"), HTML entities ("&amp;", "&apos;"), and markdown
    emphasis marks ("**", "__", a paired "*"). Nothing else is changed; every change is recorded."""
    active = [r for r in _NORM_RULES if r[0] in rules]
    out, spans, changes = [], [], []
    i, n = 0, len(text)
    while i < n:
        for kind, pat, fn in active:
            m = pat.match(text, i)
            if m and m.end() > i:
                rep = fn(m)
                out.append(rep)
                spans += [(i, m.end())] * len(rep)
                changes.append({"kind": kind, "from": m[0], "to": rep, "at": i})
                i = m.end()
                break
        else:
            out.append(text[i])
            spans.append((i, i + 1))
            i += 1
    return Normalized(text, "".join(out), spans, changes)


# ------------------------------------------------------------------ sentences with positions
@dataclass
class Sentence:
    index: int
    start: int  # in the normalized text
    end: int
    text: str  # as given (original characters)
    normalized: str
    kind: str = "sentence"  # sentence | heading | claim-listing | debris (USPTO XML debris, see debris_reason)
    section: str = ""
    disposition: str = ""
    reason: str = ""
    detail: str = ""  # for supported: the judgment kind and whether its rate is measured or assumed
    citation_bearing: bool = False
    items: list = field(default_factory=list)
    findings: list = field(default_factory=list)  # indices into Review.findings

    @property
    def key(self) -> str:
        return _plain(normalize(self.normalized))


def _n(count: int, word: str, plural: str | None = None) -> str:
    """"1 integrity defect", "2 integrity defects": the count with its noun in the right number."""
    return f"{count} {word if count == 1 else (plural or word + 's')}"


# debris that USPTO full-text XML leaves in a reply's text (release 0.3.1): narrow code rules, each piece kept as a
# unit of its own and marked boilerplate with its reason; nothing is dropped.
# (1) an image element flattened to text: "SVG <file>.svg 2.177 4.483 Chemistry Black and white"
_DEBRIS_IMAGE = re.compile(
    r"\b(?:SVG|TIFF?|JPE?G|PNG|GIF)\s+[\w.\-]+\.(?:svg|tiff?|jpe?g|png|gif)\s+\d+(?:\.\d+)?\s+\d+(?:\.\d+)?"
    r"(?:\s+(?:Chemistry|Drawings?|Figures?|Math(?:ematics)?|Tables?|Characters?|Graphics?|Flowcharts?|Other))?"
    r"(?:\s+(?:Black and white|Colou?r|Gr[ae]yscale))?")
# (2) the document header at the very start: "REM 18792139 6 50 2026-08-10 68,222" (code, application number,
#     page figures, date, a number), before the reply's first word
_DEBRIS_HEADER = re.compile(r"\A\s*REM\s+\d{8}\s+\d+\s+\d+\s+\d{4}-\d{2}-\d{2}\s+\d[\d,]*(?=\s)")
DEBRIS_IMAGE = "image file-name line from the USPTO full-text XML (code)"
DEBRIS_HEADER = "document header from the USPTO full-text XML: REM, application number, figures, date (code)"


def debris_reason(s: str) -> str:
    """The reason a unit is USPTO XML debris, or "" (the unit must be the debris itself, whole)."""
    s = s.strip()
    m = _DEBRIS_HEADER.match(s + " ")
    if m and m.end() == len(s):
        return DEBRIS_HEADER
    if _DEBRIS_IMAGE.fullmatch(s):
        return DEBRIS_IMAGE
    return ""


def _split_debris(text: str, units: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
    """Cut the debris pieces out of the sentence units as units of kind "debris"; the text around them stays in
    sentence units. Every character of a unit stays in a unit (only whitespace between units is left out)."""
    spans = [(m.start(), m.end()) for m in _DEBRIS_IMAGE.finditer(text)]
    h = _DEBRIS_HEADER.match(text)
    if h:
        spans.insert(0, (h.end() - len(h[0].lstrip()), h.end()))
    if not spans:
        return units
    out: list[tuple[int, int, str]] = []
    for a, b, kind in units:
        inside = [(max(x, a), min(y, b)) for x, y in spans if x < b and y > a] if kind == "sentence" else []
        if not inside:
            out.append((a, b, kind))
            continue
        cur = a
        for x, y in inside:
            if text[cur:x].strip():
                s0 = cur + len(text[cur:x]) - len(text[cur:x].lstrip())
                out.append((s0, x - (len(text[cur:x]) - len(text[cur:x].rstrip())), "sentence"))
            out.append((x, y, "debris"))
            cur = y
        if text[cur:b].strip():
            out.append((cur + len(text[cur:b]) - len(text[cur:b].lstrip()), b, "sentence"))
    return out


_HEADING_MD = re.compile(r"^\s{0,3}(#{1,6})\s+(.*\S)\s*$")
_LISTING = re.compile(r"^\s*\d{1,3}\s*\.\s*\((?:Original|Currently Amended|Previously Presented|Cancell?ed|New|"
                      r"Withdrawn|Amended|Previously Amended|Not Entered)\)", re.I)


def _flat_map(s: str, offset: int) -> tuple[str, list[int]]:
    out, idx, prev_space = [], [], True
    for i, ch in enumerate(s):
        if ch.isspace():
            if not prev_space:
                out.append(" ")
                idx.append(offset + i)
            prev_space = True
        else:
            out.append(ch)
            idx.append(offset + i)
            prev_space = False
    while out and out[-1] == " ":
        out.pop()
        idx.pop()
    return "".join(out), idx


# a sentence that ends inside its closing quotation mark (US style: ...the claimed "connector." Claim 1 recites)
_QUOTE_END = re.compile(r"(?<=[.!?][\"\u201d])\s+(?=[A-Z\u201c\"])"
                        r"(?![^\"\u201c\n]{0,80}?\sv\.\s)(?!MPEP\b|Id\.|See\b|In re\b)")  # not before its citation


def split_sentences(text: str) -> list[tuple[int, int, str]]:
    """(start, end, kind) of every sentence of ``text``: markdown headings and claim-listing lines are units of
    their own; a short line with no closing punctuation in a multi-line text is a heading; the rest is split by
    ``exegize.sentences`` (so a review and a reading count the same sentences); USPTO XML debris (an image file-name
    line, the leading "REM <application number> ..." header) is cut out as a unit of kind "debris". Every character
    outside a unit is whitespace."""
    units: list[tuple[int, int, str]] = []
    lines = [(m.start(), m.end(), m[0]) for m in re.finditer(r"[^\n]*\n?", text) if m[0]]
    multi = sum(1 for _, _, ln in lines if ln.strip()) > 1
    para: list[tuple[int, int]] = []

    def flush():
        if not para:
            return
        a, b = para[0][0], para[-1][1]
        chunk = text[a:b]
        flat, idx = _flat_map(chunk, a)
        cur = 0
        parts = [q for s0 in sentences(chunk) for q in _QUOTE_END.split(s0) if q.strip()]
        for s in parts:
            j = flat.find(s, cur)
            if j < 0:
                units.append((idx[cur] if cur < len(idx) else a, b, "sentence"))
                cur = len(flat)
                break
            units.append((idx[j], idx[j + len(s) - 1] + 1, "sentence"))
            cur = j + len(s)
        para.clear()

    for a, b, ln in lines:
        body = ln.rstrip("\n")
        if not body.strip():
            flush()
            continue
        st = a + len(body) - len(body.lstrip())
        en = a + len(body.rstrip())
        if _HEADING_MD.match(body):
            flush()
            units.append((st, en, "heading"))
        elif _LISTING.match(body):
            flush()
            units.append((st, en, "claim-listing"))
        elif multi and len(body.strip()) <= 120 and not re.search(r"[.:;?!,\"”)]\s*$", body.strip()) \
                and re.search(r"[A-Za-z]{3}", body) and not para:
            units.append((st, en, "heading"))
        else:
            para.append((a, a + len(body)))
    flush()
    return _split_debris(text, units)


# ------------------------------------------------------------------ (ii) sections
_GROUND_PAT = {
    "102": re.compile(r"\b102\b|\banticipat", re.I),
    "103": re.compile(r"\b103\b|\bobvious(?!ness[- ]type)", re.I),
    "112b": re.compile(r"112\s*\(\s*b\s*\)|112,?\s*(?:second|2nd)|\bindefinit", re.I),
    "112a": re.compile(r"112\s*\(\s*a\s*\)|112,?\s*(?:first|1st)|written description|\benablement", re.I),
    "101": re.compile(r"\b101\b|patent[- ]eligib|abstract idea|judicial exception", re.I),
    "odp": re.compile(r"double[- ]patenting", re.I),
    "objection": re.compile(r"\bobject(?:ion|ions|ed)\b", re.I),
}
_SECTION_HEAD = re.compile(
    r"^(?:Claim Rejections?\b|Rejections? (?:of|under)\b|(?:Non-?statutory |Nonstatutory |Obviousness[- ]type )?"
    r"Double Patenting\b|Objections? to\b|Claim Objections?\b|Allowable Subject Matter\b|Conclusion\b|"
    r"Request for (?:an )?Interview\b|Interview\b|Remarks\b|Status of (?:the )?Claims\b|Amendments? to the\b|"
    r"Entry of Amendments?\b|Response to Arguments\b|Introductory Comments\b|Summary\b)", re.I)
_CLOSING = re.compile(r"^(?:#+\s*)?(?:\d+\.\s*)?(?:Conclusion|Request for (?:an )?Interview|Interview|Remarks|"
                      r"Status of (?:the )?Claims|Amendments? to the|Entry of Amendments?|Introductory|Summary|"
                      r"Allowable Subject Matter|Fees?|Petition|Information Disclosure|Listing of Claims|REMARKS)",
                      re.I)
_CLAIMS_IN = re.compile(r"\bclaims?\s+((?:\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*|\s*,?\s*and\s+|\s*,?\s*or\s+|\s+))*"
                        r"\d+(?:\s*[-–]\s*\d+)?)", re.I)


def _claims_named(text: str) -> set:
    out: set = set()
    for m in _CLAIMS_IN.finditer(text):
        for a, b in re.findall(r"(\d+)(?:\s*[-–]\s*(\d+))?", m[1]):
            lo, hi = int(a), int(b) if b else int(a)
            if hi >= lo and hi - lo < 200:
                out.update(range(lo, hi + 1))
    return out


def _grounds_named(text: str) -> set:
    g = {k for k, p in _GROUND_PAT.items() if p.search(text)}
    if "odp" in g and not re.search(r"\b103\b", text):
        g.discard("103")
    return g


def match_rejections(text: str, matter: Matter) -> list:
    """The rejections a heading (with the rejection statement that follows it) names: ground first (statute or its
    words), then the claims named, then reference names. One match, several (a combined heading), or none."""
    grounds, claims = _grounds_named(text), _claims_named(text)
    cands = [r for r in matter.rejections if r.ground in grounds]
    if not cands:
        return []
    if claims:
        hit = [r for r in cands if claims & set(r.claims)]
        if hit:
            return hit
    if len(cands) == 1:
        return cands

    def refs(r):
        return sum(1 for x in r.all_references if x.short and re.search(rf"\b{re.escape(x.short)}\b", text))
    best = max(refs(r) for r in cands)
    return [r for r in cands if refs(r) == best]


@dataclass
class Section:
    rejection: str | None  # a rejection id, None for unassigned / combined, "claims" for the claim listing
    label: str
    units: list = field(default_factory=list)  # sentence indices
    heading: str = ""
    why: str = ""


def split_sections(text: str, units: list, matter: Matter) -> list[Section]:
    """Per-rejection sections by code. A section starts at a heading (a markdown heading, a short heading line, or a
    sentence that opens with a heading phrase such as "Claim Rejections - 35 U.S.C. 102") that names a rejection by
    its ground, claims and references; a closing heading (Conclusion, Interview, Status of the claims, ...) or a
    heading naming several rejections starts an unassigned stretch; any other heading stays in the current section.
    Claim-listing lines go to their own bucket. Every sentence is in exactly one section."""
    secs: list[Section] = []
    cur: Section | None = None
    cur_level = 99
    by_key: dict = {}

    def start(rid, label, heading, why, level):
        nonlocal cur, cur_level
        key = (rid, label) if rid is not None else None
        cur = by_key.get(key) if key else None
        if cur is None:
            cur = Section(rid, label, heading=heading, why=why)
            secs.append(cur)
            if key:
                by_key[key] = cur
        cur_level = level

    start(None, "unassigned", "", "text before the first rejection heading", 99)
    unassigned = cur
    listing: Section | None = None
    for i, (a, b, kind) in enumerate(units):
        s = text[a:b]
        if kind == "claim-listing":
            if listing is None:
                listing = Section("claims", "claim listing", why="claim-listing lines (N. (Status) ...)")
                secs.append(listing)
            listing.units.append(i)
            continue
        md = _HEADING_MD.match(s)
        level = len(md[1]) if md else 99
        head_text = md[2] if md else s
        is_head = kind == "heading" or bool(_SECTION_HEAD.match(s.strip()))
        if is_head:
            window = head_text if kind == "heading" else s[:400]
            if not md:  # a plain or inline heading: the rejection statements follow it, up to the next heading
                follow = []
                for x, y, k in units[i + 1:i + 8]:
                    if k != "sentence" or _SECTION_HEAD.match(text[x:y].strip()):
                        break
                    follow.append(text[x:y])
                window = s[:600] + " " + " ".join(follow)[:1500]
            hits = match_rejections(window, matter)
            if len(hits) == 1:
                start(hits[0].id, hits[0].id, head_text[:160], f"heading names {hits[0].id} "
                      f"({hits[0].ground}, claims, references)", level)
            elif len(hits) > 1:
                start(None, "+".join(r.id for r in hits), head_text[:160],
                      "combined heading: " + ", ".join(r.id for r in hits) + " (read against every rejection)", level)
            elif _CLOSING.match(head_text.strip()) or (md and level <= cur_level):
                cur = unassigned
                cur_level = 99
        cur.units.append(i)
    return [x for x in secs if x.units]


# ------------------------------------------------------------------ findings and the Review
@dataclass
class Finding:
    category: str  # integrity | house | tool
    cls: str
    reason: str
    sentence: int | None = None  # index of the reply's sentence (None: not attributed)
    text: str = ""  # the reply's sentence verbatim
    ref: str = ""
    where: str = ""
    passage: str = ""  # the record's words that show it, quoted
    passage_where: str = ""
    by: str = "code"  # "code" or "judge <kind> (<rates>)"
    code: str = ""  # the check or issue code it came from
    key: str | None = None

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v not in (None, "", [])}


def _first_sentence(s: str, n: int = 260) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    m = re.match(r"(.+?[.!?])(?:\s|$)", s)
    s = m[1] if m and len(m[1]) > 30 else s
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def _clip(s: str, n: int = 400) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def _rates_note(kind: str, key: str | None) -> str:
    try:
        r = _judge.rates(kind, key)
    except Exception:  # noqa: BLE001 - a rate that cannot be read is reported as unknown, never guessed
        return f"{kind} (rate unknown)"
    basis = r.get("basis", "assumed")
    return f"{kind}, {'measured' if basis == 'measured' else 'assumed'} false-accept rate {r.get('false_accept'):g}"


@dataclass
class Review:
    reply: str  # as given
    normalized: Normalized
    matter: Matter
    sentences: list[Sentence]
    sections: list[Section]
    findings: list[Finding]  # integrity defects
    house: list[Finding]
    tool_notes: list[Finding]
    open_questions: list[dict]  # integrity questions left unjudged (kind, label, why)
    persuasion_not_asked: int = 0
    reader: str = ""
    judge: str = ""
    exegesis: object = None
    code_checks: list = field(default_factory=list)  # every quotation the code-only pass checked
    notes: list = field(default_factory=list)

    # ---- figures
    @property
    def reply_sha256(self) -> str:
        return hashlib.sha256(self.reply.encode("utf-8")).hexdigest()

    @property
    def record_sha256(self) -> str:
        return self.matter.fingerprint()

    def counts(self) -> dict:
        by = {d: 0 for d in DISPOSITIONS}
        for s in self.sentences:
            by[s.disposition] = by.get(s.disposition, 0) + 1
        cb = [s for s in self.sentences if s.citation_bearing]
        checked = [s for s in cb if s.disposition in ("exact", "supported", "defect")]
        not_checked: dict = {}
        for s in self.sentences:
            if s.disposition in ("not-checked", "unread"):
                k = f"{s.disposition}: {s.reason or 'no reason recorded'}"
                not_checked[k] = not_checked.get(k, 0) + 1
        defects_by: dict = {}
        for f in self.findings:
            defects_by[f.cls] = defects_by.get(f.cls, 0) + 1
        return {"sentences": len(self.sentences), "by_disposition": by,
                "statements_checked": by["exact"] + by["supported"] + by["defect"],
                "not_checked": by["not-checked"] + by["unread"],
                "citation_bearing": len(cb), "citation_bearing_checked": len(checked),
                "citation_coverage": round(len(checked) / len(cb), 4) if cb else 1.0,
                "integrity_defects": len(self.findings), "defect_sentences": by["defect"],
                "integrity_defects_by_class": defects_by,
                "house_rule_flags": len(self.house), "tool_notes": len(self.tool_notes),
                "open_integrity_questions": len(self.open_questions),
                "persuasion_questions_not_asked": self.persuasion_not_asked,
                "not_checked_by_reason": not_checked}

    @property
    def clean(self) -> bool:
        c = self.counts()
        return c["integrity_defects"] == 0 and not self.open_questions and c["citation_coverage"] >= 1.0

    def result_line(self) -> str:
        """The certificate's result line. Defects are counted once each (a quotation that runs over several
        sentences is one defect); statements checked and sentences not checked are counted in sentences, so when
        the defects cover more sentences than there are defects the line says how many."""
        c = self.counts()
        spread = (f" (in {_n(c['defect_sentences'], 'sentence')})"
                  if c["defect_sentences"] != c["integrity_defects"] else "")
        return (f"findings: {_n(c['integrity_defects'], 'integrity defect')}{spread} among "
                f"{_n(c['statements_checked'], 'statement')} checked; {_n(c['not_checked'], 'sentence')} not checked")

    def summary_line(self, house_rules: bool = False) -> str:
        c = self.counts()
        line = self.result_line()
        line += (f" (citation-bearing sentences checked {c['citation_bearing_checked']} of {c['citation_bearing']}; "
                 f"integrity questions left unjudged {c['open_integrity_questions']}; clean: "
                 f"{'yes' if self.clean else 'no'})")
        if house_rules:
            line += f"; house-rule flags {c['house_rule_flags']} (not defects)"
        return line

    # ---- the report
    def report(self, house_rules: bool = False, sound: bool = True) -> str:
        c = self.counts()
        out = [f"REVIEW OF A REPLY ({REVIEW_VERSION}; reader {self.reader or 'none'}; judge {self.judge or 'none'})",
               "  " + self.summary_line(house_rules),
               f"  reply sha256 {self.reply_sha256}; record sha256 {self.record_sha256}; record confirmed by "
               f"{self.matter.parse_confirmed_by or 'nobody (unconfirmed)'}",
               "  reader recall is not measured: a statement the reader did not find was not checked", ""]
        order = {k: i for i, k in enumerate(INTEGRITY_CLASSES)}
        out.append(f"INTEGRITY DEFECTS ({len(self.findings)}; most serious class first)")
        for f in sorted(self.findings, key=lambda f: (order.get(f.cls, 99), f.sentence if f.sentence is not None
                                                      else 10 ** 6)):
            out += _finding_lines(f)
        if not self.findings:
            out.append("  none found")
        out += ["", "NOT CHECKED (by reason)"]
        groups: dict = {}
        for s in self.sentences:
            if s.disposition in ("not-checked", "unread"):
                groups.setdefault(f"{s.disposition}: {s.reason or 'no reason recorded'}", []).append(s)
        for k in sorted(groups, key=lambda k: (-len(groups[k]), k)):
            ss = groups[k]
            out.append(f"  {k} ({len(ss)})")
            for s in ss[:12]:
                out.append(f"    - S{s.index + 1} [{s.section}] “{_clip(s.text, 160)}”")
            if len(ss) > 12:
                out.append(f"    ... and {len(ss) - 12} more")
        if self.open_questions:
            out += ["", f"INTEGRITY QUESTIONS LEFT UNJUDGED ({len(self.open_questions)})"]
            for q in self.open_questions[:40]:
                out.append(f"  - {q['kind']}: {_clip(q['label'], 160)}" + (f" ({_clip(q['why'], 120)})"
                                                                           if q.get("why") else ""))
        out += ["", "COVERAGE",
                f"  sentences {c['sentences']}, one disposition each (counted in sentences): "
                + ", ".join(f"{k} {v}" for k, v in c["by_disposition"].items()),
                f"  integrity defects {c['integrity_defects']} (counted once each, as in the summary), in "
                f"{_n(c['defect_sentences'], 'sentence')} (the \"defect\" figure above): a quotation that runs over "
                f"several sentences is one defect",
                f"  citation-bearing sentences {c['citation_bearing']}, checked {c['citation_bearing_checked']} "
                f"({c['citation_coverage']:.0%})",
                f"  persuasion questions not asked (a review never asks them): {c['persuasion_questions_not_asked']}",
                "  sections: " + "; ".join(f"{x.label} {len(x.units)} sentence(s)" + (f" [{x.why}]" if x.why else "")
                                           for x in self.sections)]
        if self.normalized.changes:
            out.append("  normalized by code: " + json.dumps(self.normalized.summary(), ensure_ascii=False))
        if house_rules:
            out += ["", f"HOUSE-RULE FLAGS ({len(self.house)}; this library's drafting rules, not defects)"]
            out += [line for f in self.house for line in _finding_lines(f)] or ["  none"]
        if sound:
            good = [s for s in self.sentences if s.disposition in ("exact", "supported")]
            out += ["", f"APPENDIX: SOUND STATEMENTS ({len(good)})"]
            for s in good:
                out.append(f"  - S{s.index + 1} [{s.disposition}{'; ' + s.detail if s.detail else ''}] "
                           f"“{_clip(s.text, 220)}”")
        out += ["", f"TOOL NOTES: {len(self.tool_notes)} (the library's own reading and re-rendering; not findings "
                    f"about the reply; listed in the JSON output)"]
        return "\n".join(out) + "\n"

    # ---- the certificate
    def certificate(self) -> dict:
        from . import __version__
        c = self.counts()
        w = REVIEW_CERTIFICATE_WORDING
        conf = self.matter.parse_confirmed_by
        fill = {"package": f"lexpile {__version__}", "review": REVIEW_VERSION, "reader": self.reader or "none",
                "judge": self.judge or "none",
                "confirmed": (f"the record names {conf} as having confirmed it (parse_confirmed_by)" if conf else
                              "nobody has confirmed it (parse_confirmed_by is empty): the record is unconfirmed")}
        result = self.result_line()
        return {
            "certificate": w["type"],
            "wording_status": w["status"],
            "attests": w["attests"].format(**fill),
            "does_not_attest": [x.format(**fill) for x in w["does_not_attest"]],
            "result": result,
            "clean": self.clean,
            "clean_means": "no integrity defect found, no integrity question left unjudged, and every "
                           "citation-bearing sentence checked",
            "reply_sha256": self.reply_sha256,
            "record_sha256": self.record_sha256,
            "record_confirmed_by": conf or None,
            "package": fill["package"], "review_version": REVIEW_VERSION,
            "reader": self.reader or None, "judge": self.judge or None,
            "reader_recall": "not measured",
            "counts": c,
            "normalized": self.normalized.summary(),
            "sections": [{"section": x.label, "rejection": x.rejection, "sentences": len(x.units), "why": x.why,
                          "heading": x.heading} for x in self.sections],
            "sentences": [{"n": s.index + 1, "section": s.section, "disposition": s.disposition,
                           **({"reason": s.reason} if s.reason else {}), **({"detail": s.detail} if s.detail else {}),
                           "citation_bearing": s.citation_bearing, "text": s.text,
                           **({"findings": s.findings} if s.findings else {})} for s in self.sentences],
            "integrity_defects": [f.as_dict() for f in self.findings],
            "integrity_questions_unjudged": self.open_questions,
            "judgments": self._judgments(),
        }

    def _judgments(self) -> list:
        ex = self.exegesis
        if ex is None:
            return []
        keys = ex.response.judgment_keys()
        return [{k: j.get(k) for k in ("key", "kind", "label", "ok", "reason", "by")}
                for j in {j["key"]: j for j in _judge.config.log if j["key"] in keys}.values()
                if _judge.figure_of(j["kind"]) == _judge.INTEGRITY]

    def to_dict(self, house_rules: bool = True) -> dict:
        d = self.certificate()
        d["house_rule_flags"] = [f.as_dict() for f in self.house] if house_rules else len(self.house)
        d["tool_notes"] = [f.as_dict() for f in self.tool_notes]
        d["code_checks"] = self.code_checks
        d["notes"] = self.notes
        return d


def _finding_lines(f: Finding) -> list[str]:
    where = f" S{f.sentence + 1}" if f.sentence is not None else " (not attributed to a sentence)"
    out = [f"  - [{f.cls}]{where}: “{_clip(f.text, 1500)}”"]
    if f.passage or f.passage_where:
        out.append(f"      record: {f.ref + ' ' if f.ref else ''}{f.passage_where or f.where}"
                   + (f": “{_clip(f.passage, 420)}”" if f.passage else ""))
    out.append(f"      why: {f.reason}")
    if f.by != "code":
        out.append(f"      found by: {f.by}")
    return out


# ------------------------------------------------------------------ code-only checks over the reply's sentences
def _closest(quote: str, passage: str) -> tuple[str, list[tuple[str, str]]]:
    """The words of ``passage`` closest to ``quote`` (word-level), and the differing word pairs (quoted, source)."""
    qw = quote.split()
    pw = passage.split()
    if not qw or not pw:
        return "", []
    best = (0.0, 0, 0)
    n = len(qw)
    for i in range(0, max(1, len(pw) - n + 1)):
        for span in (n - 1, n, n + 1):
            win = pw[i:i + span]
            if not win:
                continue
            r = difflib.SequenceMatcher(None, [w.lower().strip(".,;:\"'“”") for w in qw],
                                        [w.lower().strip(".,;:\"'“”") for w in win], autojunk=False).ratio()
            if r > best[0]:
                best = (r, i, i + span)
    win = pw[best[1]:best[2]]
    diffs = []

    def bare(w):
        return w.lower().strip(".,;:\"'()\u201c\u201d")
    sm = difflib.SequenceMatcher(None, [bare(w) for w in qw], [bare(w) for w in win], autojunk=False)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op != "equal":
            diffs.append((" ".join(qw[a1:a2]), " ".join(win[b1:b2])))
    return " ".join(win), diffs


def _locate(piece: str, text: str) -> tuple[str, list]:
    """The closest words of a long text to ``piece``: windows starting where the piece's first word (or the longest
    run of words they share) occurs are compared word by word, and the best is kept."""
    pw = text.split()
    qw = piece.split()
    if not pw or not qw:
        return "", []

    def bare(w):
        return w.lower().strip(".,;:\"'()\u201c\u201d")
    bp, bq = [bare(w) for w in pw], [bare(w) for w in qw]
    sm = difflib.SequenceMatcher(None, bp, bq, autojunk=False)
    m = sm.find_longest_match(0, len(pw), 0, len(qw))
    starts = {max(0, m.a - m.b)} | {i for i, w in enumerate(bp) if w == bq[0]}
    best = (-1.0, "", [])
    for st in sorted(starts)[:300]:
        win = pw[st:st + len(qw) + 2]
        r = difflib.SequenceMatcher(None, bq, [bare(w) for w in win], autojunk=False).ratio()
        if r > best[0]:
            best = (r, *_closest(piece, " ".join(pw[max(0, st - 1):st + len(qw) + 3])))
    return best[1], best[2]


def _passage_at(ref, where: str) -> str:
    try:
        runs, _how, _bad = ref.pinpoint_runs(where) if where else ([], "", [])
    except Exception:  # noqa: BLE001
        runs = []
    return " ".join(v for run in runs for _, v in run)


def _misquote_detail(ref, where: str, quote: str, label: str = "") -> tuple[str, str]:
    """(record words, reason) for a quotation not found at its place: per piece between elisions, the first piece
    that is not in the passage (or the reference), with the closest words of the record and the words that differ."""
    passage = _passage_at(ref, where) or ""
    pool = passage or (ref.quoted_text or "")
    pieces = [p.strip(" .,;:") for p in re.split(r"\.\.\.|…", quote) if p.strip(" .,;:")]
    for p in pieces or [quote]:
        if normalize(p) in normalize(pool):
            continue
        if tolerant_in(p, pool):
            continue
        words, diffs = _closest(p, passage) if passage else _locate(p, pool)
        if diffs:
            dd = "; ".join(f"“{a}” where the record reads “{b}”" if a and b else
                           (f"“{a}”, which the record does not have" if a else
                            f"no “{b}”, which the record has") for a, b in diffs[:4])
            return words, f"the quoted words are not in {label or ref.short + ' ' + where}: the reply has {dd}"
        return words, f"the quoted words are not in {label or ref.short + ' ' + where}"
    return passage[:300], f"the quoted words are not in {label or ref.short + ' ' + where} as quoted"


_QMARKS = re.compile(r"[\"'\u2018\u2019\u201c\u201d`\u00b4]")


def tolerant_in(quote: str, text: str) -> bool:
    """Whether a quotation is in a text under the conventions of legal quotation that the exact matcher does not
    take (lane REVIEW): quotation marks inside the quotation are folded away (a quotation within a quotation turns
    double marks single); a bracketed alteration stands for the letters or the word it replaces ("compris[es]" for
    "comprising", "[a]" for "the"); an ellipsis may drop words; case and closing punctuation are folded. Nothing
    else: a changed word outside brackets is still a misquotation."""
    if not quote or not text:
        return False
    def fold(x: str) -> str:  # punctuation that typography moves (",", "." of "e.g.", ";", ":") is folded away
        return re.sub(r"\s+", " ", re.sub(r"(?<!\.)\.(?!\.)|[,;:]", " ", _QMARKS.sub("", x)))
    body = fold(html.unescape(normalize(text)))
    pieces = [fold(p) for p in re.split(r"\.\.\.+|\u2026", normalize(quote)) if p.strip(" .,;:")]
    pos = 0
    for p in pieces:
        p = p.strip(" .,;:")
        if not p:
            continue
        pat = ""
        for part in re.split(r"(\[[^\]]*\])", p):
            if part.startswith("[") and part.endswith("]"):
                pat += r"\S*"
            else:
                pat += r"\s+".join(re.escape(w) for w in part.split(" ")) if part.strip() else (r"\s+" if part else "")
        pat = re.sub(r"(?:\\s\+)+", r"\\s+", pat).replace(r"\S*\s+", r"(?:\S*\s+)?")
        m = re.compile(pat).search(body, pos)
        if m is None:
            return False
        pos = m.end()
    return True


def _ref_by_name(matter: Matter, name: str):
    key = (name or "").strip().lower()
    for r in list(matter.references.values()) + [matter.spec]:
        if r is not None and key in {x.lower() for x in (r.id, r.short, r.citation) if x}:
            return r
    return None


def _code_checks(norm: str, sents: list[Sentence], matter: Matter) -> list[dict]:
    """The code-only pass (no model): ``check_citations``'s regular expression over the whole text, then each
    quotation of each sentence that it did not take: paired with a citation as legal writing pairs them (a
    parenthetical straight after the citation, else the citation straight after the quotation, else the first one
    after it, else the reference last named), then checked at that place; or against the claims, the office action
    or a pinned authority. Each row: sentence index, quotation, what it was checked against, the result."""
    import bisect

    from .model import quote_in
    rows: list[dict] = []
    flat, idx = _flat_map(norm, 0)
    starts = [s.start for s in sents]

    def sent_at(pos: int) -> int | None:
        i = bisect.bisect_right(starts, pos) - 1
        return i if 0 <= i < len(sents) else None

    seen_q: set = set()
    for r in check_citations(flat, matter):
        sp = r.get("quote_span") or r.get("cite_span")
        si = sent_at(idx[sp[0]]) if sp and sp[0] < len(idx) else None
        ce = r.get("cite_span")
        se = sent_at(idx[min(ce[1], len(idx)) - 1]) if ce and ce[1] > 0 else None
        r = dict(r, sentence=si, sentence_end=se, via="check_citations (regular expression)")
        ref0 = _ref_by_name(matter, r.get("reference") or "")
        if r.get("result") == "failed" and r.get("quote") and ref0 is not None and tolerant_in(
                r["quote"], _passage_at(ref0, r.get("where") or "")):
            r.update(result="verified", note="verified under quotation conventions (brackets, nested marks, "
                                             "ellipses) the exact matcher does not take", code="")
        rows.append(r)
        if r.get("quote") and si is not None:
            seen_q.add(normalize(r["quote"]))
    action = next((r for r in matter.references.values() if getattr(r, "kind", "") == "office_action"), None)
    names = [(n, r) for r in matter.references.values() for n in {r.short, r.id} if n and len(n) > 2]
    if action is not None:
        names += [("Office Action", action), ("Action", action)]
    names.sort(key=lambda x: -len(x[0]))
    pin_pat = re.compile(r"\W{0,4}(?:at\s+)?(?:(?:paragraphs?|paras?\.?|\u00b6+)\s*\[?(\d{3,5})\]?"
                         r"|(\[\d{3,5}\](?:\s*[-\u2013]\s*\[\d{3,5}\])?)|(\d{1,3}:\d{1,3}(?:\s*[-\u2013]\s*\d{1,3})?)"
                         r"|(?:p|pp|page|pages)\.?\s*(\d{1,3}(?:\s*[-\u2013]\s*\d{1,3})?)\b|(\d{1,3}(?:\s*[-\u2013]\s*\d{1,3})?)\b)",
                         re.I)
    claims = {n: c.text for n, c in matter.claims.items() if c.text}
    for s in sents:
        if s.kind == "claim-listing":
            continue
        txt = norm[s.start:s.end]
        cites: list = []  # (start, end, reference, pinpoint or None)
        taken: list = []
        for n, r in names:
            for m in re.finditer(rf"\b{re.escape(n)}\b", txt):
                if any(a <= m.start() < b for a, b in taken):
                    continue
                taken.append((m.start(), m.end()))
                pm = pin_pat.match(txt, m.end())
                pin = None
                if pm:
                    g = pm.groups()
                    pin = (f"[{g[0]}]" if g[0] else g[1] or g[2] or (f"p. {g[3]}" if g[3] else None)
                           or (f"p. {g[4]}" if g[4] and r is action else None))
                cites.append((m.start(), pm.end() if pm and pin else m.end(), r, pin))
        for m in re.finditer(r"\bId\.\s*(?:at\s+)?", txt):  # "Id. at [0041]": the reference cited last
            prev = [c for c in cites if c[1] <= m.start()]
            pm = pin_pat.match(txt, m.end())
            if prev and pm and (pm.group(1) or pm.group(2) or pm.group(3)):
                g = pm.groups()
                cites.append((m.start(), pm.end(), max(prev, key=lambda c: c[1])[2],
                              f"[{g[0]}]" if g[0] else g[1] or g[2]))
        cites.sort(key=lambda c: c[0])
        for qa, qb, q in _quotes(txt):
            nq = normalize(q)
            if len(q.split()) < 2 or nq in seen_q or any(nq == normalize(n) for n, _ in names):
                continue
            pick = None
            for c in reversed([c for c in cites if c[1] <= qa]):  # (a) a parenthetical straight after a citation
                if c[3] and re.fullmatch(r"\s*[,;:]?\s*\(\s*", txt[c[1]:qa]):
                    pick = c
                break
            if pick is None:  # (b) the citation straight after the quotation ('." Koga, paragraph [0037]')
                after = [c for c in cites if c[0] >= qb and re.fullmatch(r"[\W\s]{0,6}", txt[qb:c[0]])]
                pick = next((c for c in after if c[3]), None) if after else None
            if pick is None:  # (c) a pinpointed citation closing the same clause ('..." when unlocked (Strempke [0139])')
                pick = next((c for c in cites if c[3] and c[0] >= qb and c[0] - qb <= 60
                             and not re.search(r"[\"\u201c\u201d;]", txt[qb + 1:c[0]])), None)
            if pick is None:  # (d) the reference last named before it, the action only with a verb of saying
                before = [c for c in cites if c[1] <= qa]
                pick = before[-1] if before else None
                acts = [c for c in before if c[2] is action]
                if acts and _SAYS.search(txt[acts[-1][1]:qa]) and not _AUTH_CITE.search(txt[acts[-1][1]:qa]):
                    pick = acts[-1]  # "The Action concedes that Strempke “...”": the action's words
                elif pick is not None and pick[2] is action and not _SAYS.search(txt[pick[1]:qa]):
                    pick = None
            if pick is not None and _AUTH_CITE.search(txt[pick[1]:qa]):
                pick = None  # "..., MPEP 2113, subsection I, states: “...”": an authority, not the citation before
            ref, pin = (pick[2], pick[3]) if pick else (None, None)
            row = {"sentence": s.index, "quote": q, "via": "review code pass"}
            in_claim = next((n for n, t in claims.items() if quote_in(q, t) is not None), None)
            if in_claim is None:
                in_claim = next((n for n, t in claims.items() if tolerant_in(q, t)), None)
            claim_ctx = bool(re.search(r"\bclaims?\b", txt, re.I)) and bool(_CLAIM_VERB.search(txt))
            if ref is not None and ref is not action and pin:
                with _judge.lenient():
                    c = Pincite(ref, pin, q)
                if c.status == "failed" and tolerant_in(q, _passage_at(ref, pin)):
                    row.update(reference=ref.short, where=pin, result="verified",
                               note="verified under quotation conventions (brackets, nested marks, ellipses) the "
                                    "exact matcher does not take")
                elif c.status == "failed" and in_claim is not None and ref.quoted_text and quote_in(
                        q, ref.quoted_text) is None:  # claim words quoted beside a citation
                    row.update(reference="claims", where=f"claim {in_claim}", result="verified",
                               note=f"the words are in claim {in_claim} as examined")
                else:
                    row.update(reference=ref.short, where=pin, result=c.status, code=c.code, note=c.note,
                               keys=list(c.keys))
            elif ref is action and action is not None:
                body = action.quoted_text
                if body is None:
                    row.update(reference=action.short, where=pin or "", result="unchecked", note=R_NOTEXT)
                elif quote_in(q, body) is not None or tolerant_in(q, body):
                    with _judge.lenient():
                        c = Pincite(action, pin, q) if pin else None
                    if c is not None and c.status == "verified":
                        row.update(reference=action.short, where=pin, result="verified", note=c.note)
                    elif c is not None and c.code == "wrong-pinpoint":
                        row.update(reference=action.short, where=pin, result="failed", code="wrong-pinpoint",
                                   note=c.note, keys=list(c.keys))
                    else:
                        row.update(reference=action.short, where=pin or "the action", result="found" if pin else
                                   "verified", note="the words are in the office action"
                                   + ("; the page named is not resolvable in the record" if pin else ""))
                elif in_claim is not None:
                    row.update(reference="claims", where=f"claim {in_claim}", result="verified",
                               note=f"the words are in claim {in_claim} as examined")
                elif claim_ctx and re.search(r"\bamend|\bpropos", txt, re.I):
                    row.update(reference="claims", where="claims", result="amended", note=R_AMENDED)
                else:
                    row.update(reference=action.short, where=pin or "the action", result="failed",
                               code="examiner-words", note="the words are not in the office action's text")
            elif in_claim is not None:
                row.update(reference="claims", where=f"claim {in_claim}", result="verified",
                           note=f"the words are in claim {in_claim} as examined")
            elif claim_ctx:
                named = sorted(_claims_named(txt) & set(claims))
                if not _CLAIM_VERB.search(txt[:qa]):  # the quotation is not given as claim words
                    row.update(reference="claims", where="claims", result="unchecked",
                               note="a quotation near a claim, not given as its words")
                elif re.search(r"\bamend", txt, re.I) or not named:
                    row.update(reference="claims", where=", ".join(f"claim {n}" for n in named) or "claims",
                               result="amended" if re.search(r"\bamend", txt, re.I) else "unchecked",
                               note=R_AMENDED if re.search(r"\bamend", txt, re.I) else "no claim named")
                else:
                    words, diffs = _closest(q, claims[named[0]])
                    row.update(reference="claims", where=f"claim {named[0]}", result="failed", code="claim-words",
                               passage=words, diffs=diffs, note=f"the words are not in claim {named[0]} as examined")
            elif re.search(r"\bMPEP\b|\bv\.\s|\bF\.\s?[234]d\b|USPQ", txt):
                from .rules import find_authority
                m = re.search(r"MPEP\s*(?:\u00a7+\s*)?(\d{3,4}(?:\.\d+)*)", txt)
                got = find_authority(q, m[1] if m else "")
                row.update(reference="authority", where=m[0] if m else "", result="verified" if got else
                           "not-in-pinned-set", note=got or R_AUTH)
            elif ref is not None and ref.quoted_text and quote_in(q, ref.quoted_text) is not None:
                row.update(reference=ref.short, where="", result="found",
                           note="the words are in the reference; no pinpoint the code pass reads")
            else:
                continue
            rows.append(row)
    return rows


# ------------------------------------------------------------------ the review
def _assign(sents: list[Sentence], source: str) -> list[int]:
    """The sentences a reader item's source covers (by the folded words; a stitched source by its own sentences)."""
    key = _plain(normalize(source or ""))
    if not key:
        return []
    hit = [s.index for s in sents if s.key and (s.key in key or key in s.key)]
    if hit:
        return hit
    out = []
    for piece in sentences(source):
        k = _plain(normalize(piece))
        out += [s.index for s in sents if s.key and len(k) > 12 and (k in s.key or s.key in k)]
    return list(dict.fromkeys(out))


_RANK = {"defect": 6, "open": 5, "supported": 4, "exact": 3, "not-checked": 2, "boilerplate": 1, "unread": 0}


def review(reply_text: str, matter: Matter, reader=None, *, name: str = "review", reader_name: str = "",
           reader_record=None, reader_assumed: float | None = None, faithful: bool = False, ground: bool = True,
           sections="auto", house_rules: bool = False, normalize_rules=("mojibake", "html entity",
                                                                         "markdown emphasis")) -> Review:
    """Review a reply written by someone else against the record (lane REVIEW).

    ``reader``: a model that reads prose into items (as ``exegize`` takes), or None for the code-only pass. The judge
    is the one installed with ``use_judge``; a review asks it integrity kinds only (persuasion is never asked or
    required). ``sections``: "auto" (split by code) or a list of (rejection id or None, text) to read instead;
    ``house_rules`` only sets the default of the report. Other options pass through to ``exegize``."""
    norm = normalize_reply(reply_text, rules=normalize_rules)
    text = norm.text
    units = split_sentences(text)
    sents = [Sentence(i, a, b, norm.as_given(a, b), text[a:b], kind) for i, (a, b, kind) in enumerate(units)]
    secs = split_sections(text, units, matter)
    for sec in secs:
        for i in sec.units:
            sents[i].section = sec.label
    for s in sents:
        s.citation_bearing = s.kind not in ("claim-listing", "debris") and bool(_PIN_LIKE.search(s.normalized) or _quotes(s.normalized))
    findings: list[Finding] = []
    house: list[Finding] = []
    tool: list[Finding] = []
    outcomes: dict[int, list[tuple[str, str, str]]] = {i: [] for i in range(len(sents))}  # (disp, reason, detail)
    open_q: list[dict] = []
    notes: list[str] = []

    def put(i, disp, reason="", detail=""):
        if i is not None and 0 <= i < len(sents):
            outcomes[i].append((disp, reason, detail))

    def defect(cls, i, reason, ref="", where="", passage="", pwhere="", by="code", code="", key=None, upto=None):
        span = [i] if upto is None or i is None or upto <= i else list(range(i, upto + 1))
        said = norm.as_given(sents[span[0]].start, sents[span[-1]].end) if i is not None else ""
        f = Finding("integrity", cls, reason, i, said, ref, where, passage, pwhere, by, code, key)
        sig = (cls, i, ref, (pwhere or where), _plain(normalize(passage))[:60])
        if any((x.cls, x.sentence, x.ref, (x.passage_where or x.where), _plain(normalize(x.passage))[:60]) == sig
               for x in findings):
            return
        findings.append(f)
        for j in (span if i is not None else []):
            put(j, "defect")
            sents[j].findings.append(len(findings) - 1)

    def flag(rule, i, reason, by="code", code=""):
        if any(x.cls == rule and x.sentence == i for x in house):
            return
        house.append(Finding("house", rule, reason, i, sents[i].text if i is not None else "", by=by, code=code))

    def note(code, msg, i=None, why=""):
        tool.append(Finding("tool", code, msg, i, sents[i].text if i is not None else "", code=code,
                            by=why or ISSUE_CLASS.get(code, ("tool", "a note about the library's own reading"))[1]))

    # ---- the code-only pass (always)
    rows = _code_checks(text, sents, matter)
    for r in rows:
        i = r.get("sentence")
        res = r.get("result")
        ref = _ref_by_name(matter, r.get("reference") or "")
        if res == "verified":
            put(i, "exact", "", f"quotation verified by code at {r.get('reference')} {r.get('where') or ''}".strip())
        elif res == "failed" and r.get("code") == "claim-words":
            if _ocr_damage(r.get("diffs") or []):
                put(i, "not-checked", "the reply's text looks damaged (OCR): " + "; ".join(
                    f"{a!r} for {b!r}" for a, b in r["diffs"][:3]))
            else:
                defect(CLAIM_WORDS, i, f"the quoted words are not in {r['where']} as examined: " + "; ".join(
                    f"“{a}” where the claim reads “{b}”" for a, b in (r.get("diffs") or [])[:4]),
                       "claims", r["where"], r.get("passage", ""), r["where"])
        elif res == "failed" and r.get("code") == "examiner-words":
            act = next((x for x in matter.references.values() if getattr(x, "kind", "") == "office_action"), None)
            words, why = _misquote_detail(act, "", r.get("quote") or "", "the Office Action's text")
            defect(EXAMINER, i, "the reply attributes these words to the Office Action, but " + why.replace(
                "the quoted words are not in the Office Action's text", "they are not in the action's text"),
                r.get("reference", ""), r.get("where", ""), words, r.get("where") or "the action")
        elif res == "failed" and ref is not None:
            if r.get("code") == "wrong-pinpoint" or (r.get("keys") and r.get("code") == "wrong-pinpoint"):
                keys = r.get("keys") or []
                at = ", ".join(keys)
                defect(WRONG_PIN, i, f"the quoted words are in {ref.short} at {at or 'another passage'}, not at "
                                     f"{r['where']}", ref.short, r["where"], _passage_at(ref, keys[0]) if keys else "",
                       at)
            else:
                words, why = _misquote_detail(ref, r.get("where") or "", r.get("quote") or "")
                defect(MISQUOTATION, i, why, ref.short, r.get("where") or "", words, r.get("where") or "",
                       code=r.get("via", ""), upto=r.get("sentence_end"))
        elif res == "found":
            put(i, "not-checked", R_PIN, f"words found in {r.get('reference')}; the place is not checked")
        elif res == "amended":
            put(i, "not-checked", R_AMENDED)
        elif res == "not-in-pinned-set":
            put(i, "not-checked", R_AUTH)
        elif res == "unchecked":
            put(i, "not-checked", R_NOTEXT)
    for s in sents:  # code flags of house rules (a trigger word, an interview): not defects
        if s.kind == "sentence" and _INTERVIEW.search(s.normalized):
            flag(H_INTERVIEW, s.index, "the sentence mentions an interview (this library's drafts never do)")
        if s.kind == "sentence" and _TRIGGER.search(s.normalized):
            flag(H_CONVENTIONAL, s.index, f"trigger word “{_TRIGGER.search(s.normalized)[0]}” (this "
                                          f"library's drafts never call a claim feature conventional; not judged here)")

    # ---- the reading (one exegize over all sections), integrity kinds only
    ex = None
    persuasion_skipped = 0
    if reader is not None:
        if sections == "auto":
            # contiguous sentences of one section are re-joined with their original spacing
            sec_list = []
            for x in secs:
                if x.rejection == "claims":
                    continue
                pieces, prev = [], None
                for i in x.units:
                    if prev is not None and i == prev + 1:
                        pieces[-1] = (pieces[-1][0], sents[i].end)
                    else:
                        pieces.append((sents[i].start, sents[i].end))
                    prev = i
                sec_list.append((x.rejection if x.rejection in {r.id for r in matter.rejections} else None,
                                 "\n\n".join(text[a:b] for a, b in pieces)))
        else:
            sec_list = list(sections)
        integ = frozenset(k for k in _judge.KINDS if _judge.figure_of(k) == _judge.INTEGRITY)
        old_only = _judge.config.only
        _judge.config.only = integ if old_only is None else frozenset(old_only) & integ
        try:
            ex = exegize("", matter, reader, name=name, reader_name=reader_name, faithful=faithful,
                         reader_record=reader_record, reader_assumed=reader_assumed, sections=sec_list, ground=ground)
            rep = ex.check("draft")
        finally:
            _judge.config.only = old_only
        _from_reading(ex, rep, matter, sents, put, defect, flag, note, open_q)
        persuasion_skipped = sum(1 for i in rep.issues if i.code == "not-judged" and i.kind
                                 and _judge.figure_of(i.kind) == _judge.PERSUASION)
        for u in ex.restates_unjudged:
            idx = _assign(sents, u.get("source", ""))
            open_q.append({"kind": "restates", "label": u["label"], "why": u["why"],
                           "sentences": [i + 1 for i in idx]})
            for i in idx:
                put(i, "open", R_JUDGE, "restates (whether the reading says what the sentence says) not asked")

    # ---- one disposition per sentence
    for s in sents:
        got = outcomes[s.index]
        if s.kind == "claim-listing":
            got = got + [("not-checked", R_LISTING, "")]
        if s.kind == "debris":  # never a statement of the reply: its reason says which rule cut it out
            got = [("boilerplate", debris_reason(s.normalized) or DEBRIS_IMAGE, "")]
        if not got:
            if s.kind == "heading":
                got = [("boilerplate", "heading", "")]
            elif reader is None and _BOILER.search(s.normalized.strip()):
                got = [("boilerplate", "closed list of standard sentences (code)", "")]
            elif reader is None:
                got = [("unread", R_NOREADER, "")]
            elif sents and any(s.index in sec.units for sec in secs if sec.rejection == "claims"):
                got = [("not-checked", R_LISTING, "")]
            else:
                got = [("unread", R_PLACE, "")]
        disp, reason, detail = max(got, key=lambda x: (_RANK[x[0]], x[0] != "not-checked" or x[1] in _OPEN))
        if disp == "open":
            disp = "not-checked"
        if disp in ("not-checked", "unread"):
            # the most telling reason: an open integrity question first
            rs = [g for g in got if g[0] in ("open", "not-checked", "unread")]
            disp_r = max(rs, key=lambda g: (g[1] in _OPEN, g[0] == "open")) if rs else (disp, reason, detail)
            reason, detail = disp_r[1], disp_r[2]
        s.disposition, s.reason, s.detail = disp, reason if disp in ("not-checked", "unread", "boilerplate") else "", \
            detail
    rv = Review(reply_text, norm, matter, sents, secs, findings, house, tool, open_q, persuasion_skipped,
                reader=reader_name or getattr(reader, "name", "") or ("unnamed reader" if reader else ""),
                judge=(_judge.config.name or _judge.judge_identity(_judge.config.judge) or "installed judge")
                if _judge.config.judge is not None and reader is not None else "",
                exegesis=ex, code_checks=rows, notes=notes)
    return rv


def _ocr_damage(diffs) -> bool:
    """A differing word of the reply that looks like text-capture damage (a capital inside a lower-case word, a
    digit inside letters): reported as not checked, never as a defect of the reply."""
    for a, _b in diffs:
        for w in a.split():
            if re.search(r"[a-z][A-Z]|[A-Za-z]\d[A-Za-z]|\d[a-z]{2}", w):
                return True
    return False


def _from_reading(ex, rep, matter, sents, put, defect, flag, note, open_q) -> None:
    """Turn one exegesis (its items, grades, facts and the check's issues) into outcomes per sentence."""
    items = {it.get("id"): it for it in ex.items if it.get("id")}
    resp = ex.response
    # facts -> items, for attributing issues
    fact_item: dict[int, str] = {id(f): k for k, f in ex.facts.items()}
    key_item: dict[str, str] = {}
    for k, f in ex.facts.items():
        if getattr(f, "judgment", None):
            key_item[f.judgment] = k
        for kk in (getattr(resp, "_fact_keys", {}) or {}).get(id(f), []):
            key_item[kk] = k
    text_item: dict[str, str] = {}
    for k, f in ex.facts.items():
        t = getattr(f, "text", None)
        if isinstance(t, str) and t.strip():
            text_item.setdefault(_plain(normalize(t)), k)
    for g in ex.grades:
        for kk in (g.get("anchor_key"), g.get("supports_key")):
            if kk:
                key_item.setdefault(kk, g["id"])

    def item_of(iss) -> str | None:
        """The reader's item an issue is about: by the judgment it rests on, else by the statement it quotes."""
        k = next((key_item[x] for x in (iss.rests_on or []) if x in key_item), None)
        if k is not None:
            return k
        m = re.match(r'\s*(?:[^"“]{0,60}?)["“](.+?)["”](?::|,| rests| but| yet)', iss.message)
        if not m:
            return None
        said = _plain(normalize(m[1])).rstrip("…. ")
        if said in text_item:
            return text_item[said]
        return next((v for t, v in text_item.items() if len(said) > 20 and t.startswith(said[:70])), None)

    graded = set()
    absence_sentences: set = set()
    for g in ex.grades:
        it = items.get(g["id"]) or {}
        idx = _assign(sents, it.get("source", ""))
        f = ex.facts.get(g["id"])
        graded.add(g["id"])
        ref = getattr(f, "ref", None)
        cite = getattr(f, "cite", None)
        rate_kind = "supports"
        by_j = f"judge {_rates_note(rate_kind, g.get('supports_key'))}" if g.get("supports_key") else "code"
        grade = g["grade"]
        if not idx:
            note("unattributed", f"a graded statement whose source is not in the reply: “{_clip(g['statement'], 120)}”")
            continue
        for i in idx:
            if grade == "exact quotation":
                if g.get("reason") == "the restatement beside it was not judged":
                    put(i, "open", R_JUDGE, "supports over the quotation not asked")
                    open_q.append({"kind": "supports", "label": f"{g['ref']} {g['where']}", "why": "not judged",
                                   "sentences": [i + 1]})
                else:
                    put(i, "exact", "", f"quotation verified by code at {g['ref']} {g['where']}"
                        + (f"; restatement beside it judged ({by_j[6:]})" if g.get("supports_key") else ""))
            elif grade == "fair restatement":
                if g.get("supports_key") and g.get("supports_ok"):
                    put(i, "supported", "", f"{by_j[6:]}; anchored at {g['ref']} {cite.where if cite else ''}")
                else:
                    put(i, "open", R_JUDGE, "anchored by code; supports not asked")
                    open_q.append({"kind": "supports", "label": f"{g['ref']} {g['where']}", "why": "not judged",
                                   "sentences": [i + 1]})
            elif grade == "overstatement":
                defect(UNSUPPORTED, i, _first_sentence(g.get("reason") or "the judge found the passage does not "
                                                       "support the statement"), g["ref"], g["where"],
                       cite.quote if cite is not None and cite.quote else _passage_at(ref, g["where"]) if ref else "",
                       cite.where if cite is not None else g["where"], by_j, "overstatement", g.get("supports_key"))
            elif grade == "wrong place":
                at = cite.where if cite is not None else ""
                words = cite.quote if cite is not None and cite.quote else ""
                g0 = (getattr(ex, "groundings", {}) or {}).get(g["id"]) or {}
                if g0.get("place") == "elsewhere":
                    at, words = g0.get("where") or at, g0.get("words") or words
                    gr = g0.get("ref") or ref
                    reason = (f"the words this statement rests on are at {gr.short if gr else g['ref']} {at}, not at "
                              f"{g['where']}")
                else:
                    keys = list(getattr(cite, "keys", []) or [])
                    at = ", ".join(keys) or at
                    words = words or (_passage_at(ref, keys[0]) if keys and ref is not None else "")
                    reason = f"the quoted words are at {at}, not at {g['where']}"
                defect(WRONG_PIN, i, reason, g["ref"], g["where"], words, at,
                       "judge anchor (the words verified by code)" if g.get("anchor_key") else "code",
                       "wrong place", g.get("anchor_key"))
            elif grade == "misquotation":
                words, why = _misquote_detail(ref, g["where"], (cite.quote if cite else "") or "")
                defect(MISQUOTATION, i, why, g["ref"], g["where"], words, g["where"], "code", "misquotation")
            elif grade == "unsupported":
                defect(UNSUPPORTED, i, "no words of the cited passage carry the statement: "
                       + _first_sentence(g.get("reason") or "no anchor", 220), g["ref"], g["where"],
                       _passage_at(ref, g["where"]) if ref is not None else "", g["where"],
                       "judge anchor", "unsupported", g.get("anchor_key"))
            elif grade == "own-document characterization":
                put(i, "not-checked", R_HOUSE_OWN)
                flag(H_OWN, i, "a statement about our own specification or claims that is not a quotation")
            elif grade == "not grounded":
                put(i, "open", R_JUDGE, "not grounded (no judge, or grounding off)")
            for fl in g.get("flags") or []:
                if fl == "interview":
                    flag(H_INTERVIEW, i, "the sentence mentions an interview", "code")
                elif fl.startswith("conventional"):
                    flag(H_CONVENTIONAL, i, "the guard refused the sentence (calls something conventional or well "
                                            "known)", "judge guard")
                elif fl == "names another reference":
                    defect(WRONG_PIN, i, f"the sentence names another reference of the record than the one its "
                                         f"citation resolves to ({g['ref']} {g['where']})", g["ref"], g["where"],
                           by="code", code="names-other-reference")
    # the check's issues
    for iss in list(rep.issues):
        cat, cls = ISSUE_CLASS.get(iss.code, ("tool", ""))
        if iss.severity == "info" and iss.code != "not-judged":
            continue
        if iss.code == "not-judged":
            if iss.kind and _judge.figure_of(iss.kind) == _judge.INTEGRITY:
                open_q.append({"kind": iss.kind, "label": iss.message, "why": "not judged"})
            continue
        if cat == "integrity":
            k = item_of(iss)
            if iss.code in ("absence-contradicted", "absence-term-found") and iss.severity != "error":
                it = items.get(k) or {}
                idx = _assign(sents, it.get("source", ""))
                open_q.append({"kind": "absence-hit", "label": _clip(iss.message, 200), "why": "not judged",
                               "sentences": [i + 1 for i in idx]})
                for i in idx:
                    put(i, "open", R_JUDGE, "absence-hit recheck not asked")
                continue
            if iss.code == "absence-contradicted" and iss.severity == "error":
                it = items.get(k) or {}
                f = ex.facts.get(k)
                t = next((t for t in ex.facts.values() if isinstance(getattr(t, "cite", None), Pincite) and t.cite.quote
                          and getattr(t, "ref", None) is getattr(f, "ref", 0) and t.cite.quote in iss.message), None)
                for i in _assign(sents, it.get("source", "")):
                    absence_sentences.add(i)
                    defect(ABSENCE, i, f"the reply says {f.ref.short if f else ''} does not disclose it, yet it quotes "
                                       f"{t.ref.short + ' ' + t.cite.where if t else 'a passage'} that does, as the judge "
                                       f"found: " + _first_sentence(iss.message.split('the judge found the text '
                                                                                      'discloses it:')[-1]),
                           f.ref.short if f else "", "", t.cite.quote if t else "", t.cite.where if t else "",
                           "judge absence-hit", iss.code, (iss.rests_on or [None])[0])
                if not it:
                    note(iss.code, iss.message + " (not attributed to a sentence of the reply)")
            elif iss.code == "absence-term-found" and iss.severity == "error":
                it = items.get(k) or {}
                f = ex.facts.get(k)
                m = re.search(r"\[(.+?), text around “(.+?)”\]", iss.message)
                for i in _assign(sents, it.get("source", "")):
                    if i in absence_sentences:
                        continue  # the sentence's absence-contradicted finding already carries it
                    defect(UNSUPPORTED, i, f"the reference's own text holds the searched term, and the judge found "
                                           f"it discloses what the reply says is absent: "
                           + _first_sentence(iss.message.split("the judge found the text discloses it:")[-1]),
                           f.ref.short if f else "", "whole reference", "", m[0] if m else "",
                           "judge absence-hit", iss.code, (iss.rests_on or [None])[0])
                if not it:
                    note(iss.code, iss.message + " (not attributed to a sentence of the reply)")
            elif iss.code == "bad-page-range":
                m = re.search(r"the range '(\d+)-(\d+)'", iss.message)
                hit = None
                if m:
                    pat = re.compile(rf"\b{m[1]}\s*[-–]\s*{m[2]}\b")
                    hit = next((s for s in sents if pat.search(s.normalized)), None)
                if hit is not None:
                    defect(WRONG_PIN, hit.index, f"the reply's own citation range {m[1]}-{m[2]} runs backwards", "",
                           f"{m[1]}-{m[2]}", "", "", "code", iss.code)
                else:
                    note(iss.code, iss.message + " (the range is not in the reply's text: the library's own "
                                                 "rendering joined two pinpoints)")
            elif iss.code == "examiner-statement-not-in-action":
                m = re.search(r"“(.+?)”", iss.message)
                words = (m[1] if m else "").rstrip("…")
                hit = next((s for s in sents if words and normalize(words[:60]) in normalize(s.normalized)), None)
                if hit is not None:
                    defect(EXAMINER, hit.index, "the reply attributes these words to the Office Action, but they are "
                                                "not in the action's text", "Action", "", "", "the action", "code",
                           iss.code)
                else:
                    note(iss.code, iss.message + " (not attributed to a sentence of the reply)")
            else:
                # not-supported / no-anchor / wrong-pinpoint / names-other-reference: the grades and facts above
                # carry them with the passage; anything not covered there is kept as a note
                if k is None or (k not in graded and items.get(k, {}).get("kind") != "absent"):
                    note(iss.code, iss.message + " (not attributed to a sentence of the reply)")
        elif cat == "house":
            k = next((key_item[x] for x in (iss.rests_on or []) if x in key_item), None)
            m = re.search(r"“(.+?)”", iss.message)
            words = (m[1] if m else "").rstrip("… ")
            hit = next((s for s in sents if words and _plain(normalize(words[:60])) in s.key), None)
            if hit is not None:
                flag(cls, hit.index, _first_sentence(iss.message.split(":", 1)[-1] if ":" in iss.message
                                                     else iss.message), f"judge {iss.kind}" if iss.kind else "code",
                     iss.code)
            else:
                flag(cls, None, _clip(iss.message, 300), f"judge {iss.kind}" if iss.kind else "code", iss.code)
        elif cat == "coverage":
            continue  # reflected in the dispositions above (authority, assertions, not judged)
        else:
            note(iss.code, iss.message)
    # the other items
    for k, it in items.items():
        if k in graded:
            continue
        kind = it.get("kind")
        idx = _assign(sents, it.get("source", ""))
        f = ex.facts.get(k)
        if not idx:
            if kind not in ("attack",):
                note("unattributed", f"a {kind} item whose source is not in the reply: "
                                     f"“{_clip(it.get('source', ''), 120)}”")
            continue
        for i in idx:
            if kind == "absent" and f is not None:
                st = getattr(f, "status", "")
                if st == "hunch":
                    put(i, "supported", "", _rates_note("absent", f.judgment) + f"; whole text of {f.ref.short}")
                elif st == "rejected":
                    if i in absence_sentences:
                        continue  # the sentence's absence-contradicted finding already carries it
                    defect(UNSUPPORTED, i, f"the judge, shown the whole text of {f.ref.short}, did not accept that it "
                                           f"lacks this: " + _first_sentence(f.reason or ""), f.ref.short,
                           "whole reference", "", "the whole text", f"judge {_rates_note('absent', f.judgment)}",
                           "absent", f.judgment)
                elif st in ("verified",):
                    put(i, "exact", "", "absence verified by code")
                else:
                    put(i, "open" if _judge.config.judge is not None and f.ref.quoted_text else "not-checked",
                        R_JUDGE if f.ref.quoted_text else R_NOTEXT)
            elif kind == "asserted":
                put(i, "not-checked", R_OWN)
            elif kind == "authority" and f is not None:
                if getattr(f, "status", "") == "found":
                    put(i, "exact", "", f"authority quotation found in {f.found_in}")
                elif getattr(f, "quote", ""):
                    put(i, "not-checked", R_AUTH)
                else:
                    put(i, "not-checked", R_AUTH_NOQ)
            elif kind == "recites":
                e = getattr(f, "element", None)
                if e is not None and getattr(e, "claim", 0):
                    put(i, "exact", "", f"claim words of claim {e.claim} (element resolved by code)")
                else:
                    note("unclaimed-feature", f"the reader's element {it.get('element')!r} is not claim wording", i)
            elif kind == "filed":
                put(i, "not-checked", R_FILED)
            elif kind == "amend":
                put(i, "not-checked", R_AMEND)
            elif kind in ("inference", "attack"):
                put(i, "not-checked", R_ARG)
            elif kind == "boilerplate":
                put(i, "boilerplate", "read as boilerplate by the reader")
            elif kind in ("unmapped", "unplaced"):
                put(i, "not-checked", R_PLACE)
            elif kind == "teaches":  # a fragment, not graded
                put(i, "not-checked", R_PLACE)
