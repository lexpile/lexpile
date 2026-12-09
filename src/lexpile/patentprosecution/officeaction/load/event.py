"""Load a public USPTO case from an empirics event folder (lane REALSET) into a matter.json.

An event folder (``nx_expred/data/<SET>/<id>/``) holds what was public on the reply date for one
office action: ``inputs/01_office_action_N.txt`` (USPTO XML text of the action, one line, no page
numbers), ``02a_claims_as_examined.txt`` and ``02b_claims_as_amended_marked.txt`` (claim listings from
the USPTO XML, the second with 1.121(c) markup ``<s>``/``<u>``), ``03_reply/`` (the papers filed in
reply), ``04_references/`` (applied references' text: applications as filed from USPTO XML, or OCR of
a full-document PDF), ``05_earlier/`` and ``05_docket.json`` (earlier prosecution), ``07_metadata.json``,
``08_specification.txt``, ``09_drawings.pdf``, ``applied_references.json`` and ``MANIFEST.json``. The
examiner's next action is in the sibling ``<SET>_keys/<id>/next_action.txt``.

The sealed sets are never opened: a path through ``HOLDOUT`` or ``holdout_keys`` is refused.

Structured fields come from the folder by code. The rejection list (statements of rejection) comes
from one narrow reader question (``STATEMENTS``), held by code to the action's words; everything
else in the action's prose goes through ``reading.read_action`` and ``reading.hold`` exactly as for a
composite pack (there is no element table, so each art rejection gets the ``mappings`` question).
The matter is then built by ``build.load_pack``, and this module adds what the folder has that a
pack does not: the as-filed reply and the next action (record entries dated after the action,
flagged ``postdates_action``), the earlier papers, the reference passages in this source's layout,
and a figure index of the application's drawing sheets (sheets rendered from the PDF, figure labels
by local OCR).

    from lexpile.patentprosecution.officeaction.load.event import load_event
    b = load_event(r"...\\nx_expred\\data\\TUNING\\T-027", "examples/real_18746849", reader=fn)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from ..model import item_numerals, normalize
from . import claimmarks as cm
from . import reading as rd
from .build import Built, load_pack
from .figures import labels_in
from .pack import Pack, sha256
from .passages import paragraphs

SEALED = ("holdout", "holdout_keys")
LOADER = "lexpile.patentprosecution.officeaction.load.event"
STATEMENTS_VERSION = "realset-statements/0.1"

# ------------------------------------------------------------------ the one new narrow question
STATEMENTS = (
    'List every statement of rejection in this office action: each sentence of the form "Claim(s) ... is/are '
    'rejected under ...", including double patenting. Leave out objections. Return {"rejections": [{"id": "R1", '
    '"ground": "102"|"103"|"112a"|"112b"|"101"|"odp"|"other", "statute": as cited, e.g. "102(a)(1)", "claims": '
    '[every claim number the statement lists, ranges written out], "references": [the names from REFERENCES '
    'that the statement applies, spelled as there; [] if none], "quote": the statement sentence}], "tail": the '
    'first 8 to 15 words of the first section heading and text that comes after the last statement of rejection '
    'and its discussion (for example "Allowable Subject Matter ..." or "Conclusion ..."), or null}. Number the '
    'rejections R1, R2, ... in the order they appear.')


def statements_question(action: str, refs: list[dict]) -> str:
    names = "; ".join(f"{r['name']} = {r['label']}" for r in refs) or "none"
    return f"{STATEMENTS}\n{rd.RULES}\nREFERENCES: {names}\nTEXT:\n{action}\n"


# ------------------------------------------------------------------ reading claim listings
_STATUS = (r"(?:Currently\s+Amended|Presently\s+Amended|Previously\s+Presented|Previously\s+Amended|Original|New|"
           r"Cancell?ed|Canceled|Withdrawn(?:\s*-\s*Currently\s+Amended)?|Not\s+Entered|Amended|Rejected|Allowed)")
_FURNITURE = [
    r"(?:U\.\s?S\.\s+)?(?:Application|Appl\.|Patent\s+Application)\s+(?:Serial\s+)?No\.?\s*:?\s*\d{2}/\d{3},\d{3}",
    r"(?:U\.\s?S\.\s+)?Serial\s+No\.?\s*:?\s*\d{2}/\d{3},\d{3}",
    r"(?:Attorney|Atty\.?)\s+Docket\s+(?:No\.?|Number)\s*:?\s*[\w/-]+(?:\.\d+)?(?:\s+\([^)]{1,40}\))?",
    r"(?:Response|Reply|Amendment)\s+(?:to|after|in\s+response\s+to)\s+[\w\s-]{0,40}?(?:Office\s+)?Action\s+"
    r"(?:dated|of|mailed)\s+[A-Z][a-z]+\.?\s+\d{1,2},\s+\d{4}",
    r"Response\s+to\s+(?:Non-?\s?Final\s+|Final\s+)?Office\s+Action\b",
    r"Filed\s*:\s*[A-Z][a-z]+\.?\s+\d{1,2},\s+\d{4}",
    r"First\s+Named\s+Inventor\s*:?\s*(?:[A-Z][\w.]*\s+){1,3}[A-Z][\w.]*",
    r"Page\s*:?\s*\d+\s*of\s*\S+",
    r"(?:-\s?\d{1,3}\s?-\s*){1,}",
    r"(?:LISTING\s+OF\s+(?:THE\s+)?CLAIMS|AMENDMENTS?\s+TO\s+THE\s+CLAIMS|Listing\s+of\s+Claims:?|Amendments\s+to\s+the\s+"
    r"Claims:?)",
    r"This\s+listing\s+of\s+claims\s+(?:will\s+)?replaces?\s+all\s+prior\s+versions,?\s+and\s+listings,?\s+of\s+claims\s+in\s+"
    r"the\s+application:?",
]


def _markers(body: str, doubled: bool) -> list[tuple[int, int, int]]:
    """Claim markers in order: (number, marker start, text start)."""
    out, pos, n = [], 0, 1
    while True:
        if doubled:
            pat = rf"(?:(?<=\s)|^){n}\s+(?:{n}\s*\.(?!\d)|\[Claim\s+{n}\])\s*(?=\S)"
        else:
            pat = rf"(?:(?<=\s)|^)(?:{n}\s*\.(?!\d)|\[Claim\s+{n}\])\s*(?=\S)"
        m = re.compile(pat).search(body, pos)
        if not m:
            return out
        out.append((n, m.start(), m.end()))
        pos, n = m.end(), n + 1


NOT_CLEANED = "NOT CLEANED: "
_ABBREV = r"(?:e\.g|i\.e|etc|approx|vs|no|nos|fig|figs|eq|wt|ca|cf|al|ex)"


def amendment_marks(t: str) -> tuple[str, list[str]]:
    """37 CFR 1.121(c) markings left in a claim's text by the USPTO XML (lane LOADFIX item 2), applied by code where
    the marking is unambiguous: a double-bracket deletion "[[;]]" is removed (a space put back when the removal glues
    punctuation to a word: "location[[;]],and" -> "location, and"); a stray underline marker "_" at a word's edge
    ("by_ determining") is dropped (never one between two word characters, "x_1"). ``<s>``/``<u>`` are handled by
    ``split_listing``. What looks like markup but is not unambiguous is left in and reported with the NOT_CLEANED
    prefix: text after a sentence-ending period that goes on in lower case (struck words whose strike-through the
    text lost, e.g. real_18449618 claim 18). Returns (text, log)."""
    log: list[str] = []
    for m in re.finditer(r"\[\[([^\[\]]{0,200})\]\]", t):
        log.append(f"double-bracket deletion removed: {m[0]}")
    if log:
        t = re.sub(r"\[\[[^\[\]]{0,200}\]\]([,;:])(?=[A-Za-z])", r"\1 ", t)  # at the removal site only
        t = re.sub(r"\[\[[^\[\]]{0,200}\]\]", "", t)
    for m in re.finditer(r"(?<=\w)_(?=\s|$)|(?<=\s)_(?=\w)|(?<=\s)_(?=\s)", t):
        log.append(f"underline marker '_' dropped: …{t[max(0, m.start() - 20):m.end() + 20]}…")
    t = re.sub(r"(?<=\w)_(?=\s|$)|(?<=\s)_(?=\w)|(?<=\s)_(?=\s)", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    for m in re.finditer(r"(?<=[a-z0-9)\]])\.\s+(?=[a-z]{2,})", t):
        before = re.search(r"(\w+)$", t[:m.start()])
        if before and re.fullmatch(_ABBREV, before[1], re.I) or re.search(r"\b[a-z]\.[a-z]$", t[:m.start()], re.I):
            continue
        if True:
            log.append(f"{NOT_CLEANED}the text goes on in lower case after a period (struck words whose strike-"
                       f"through the source text lost?), left in: …{t[max(0, m.start() - 40):m.end() + 80]}…")
    return t, log


def clean_claim(text: str) -> tuple[str, list[str]]:
    """One claim's text without status labels and page furniture. Returns (text, what was removed)."""
    removed: list[str] = []
    t = re.sub(r"\s+", " ", text).strip()
    m = re.match(rf"\(\s*{_STATUS}\s*\)\s*", t, re.I)
    if m:
        removed.append(m[0].strip())
        t = t[m.end():]
    for pat in _FURNITURE:
        for x in re.findall(pat, t):
            removed.append(x.strip())
        t = re.sub(pat, " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    t, marks = amendment_marks(t)
    removed += marks
    while True:  # trailing status word(s), and a trailing run of line numbers after the last period
        m = re.search(rf"(?<=[.;:,)])\s+(?:{_STATUS})\s*$", t, re.I) or re.search(r"(?<=\.)(?:\s+'?\d{1,3}){2,}\s*$", t)
        if not m:
            break
        removed.append(m[0].strip())
        t = t[:m.start()].rstrip()
    # whatever follows the claim's last period with no lowercase word in it (docket numbers, line numbers)
    dot = t.rfind(".")
    if 0 <= dot < len(t) - 1:
        tail = t[dot + 1:]
        if tail.strip() and not re.search(r"[a-z]{3}", re.sub(_STATUS, " ", tail, flags=re.I)):
            removed.append(tail.strip())
            t = t[:dot + 1]
    return t, removed


def split_listing(text: str) -> tuple[dict[int, str], list[int], dict[int, list[str]]]:
    """A claim listing (USPTO XML text) into ({number: clean text}, cancelled numbers, {number: removed strings}).

    Handles "1 1. A ...", "1 1.A ...", "1 [Claim 1] A ..." and the single "1. A ..." form, with 1.121 status
    labels before or after the text. Claims are found in order: claim n+1 must start after claim n. A listing
    with markup has ``<s>`` spans dropped and ``<u>`` tags unwrapped first (the clean amended text).
    """
    body = re.sub(r"<s>.*?</s>", "", text, flags=re.S)
    body = re.sub(r"</?u>", "", body)
    body = body.replace("\u2047", "")
    starts = _markers(body, True)
    single = _markers(body, False)
    if len(starts) < 0.8 * len(single):  # the doubled "1 1." form is the XML's own; prefer it when it is there
        starts = single
    out, cancelled, log = {}, [], {}
    for i, (num, _, s) in enumerate(starts):
        e = starts[i + 1][1] if i + 1 < len(starts) else len(body)
        seg = body[s:e]
        if i + 1 < len(starts):  # the single form leaves the next claim's doubled number at the end
            seg = re.sub(rf"\s{num + 1}\s*$", " ", seg)
        t, removed = clean_claim(seg)
        if re.fullmatch(rf"\(?\s*(?:cancell?ed|canceled)\s*\)?\.?(?:\s+(?:{_STATUS}))*", t, re.I) or not t:
            cancelled.append(num)
            t = "(Cancelled)"
        out[num] = t
        if removed:
            log[num] = removed
    # a range of cancelled claims written once: "1 1 - 10. (Cancelled)" leaves 2..9 unfound; the
    # numbering above then starts at 1 and stops. Re-find from the first number after the range.
    if not out or (len(out) == 1 and cancelled):
        m = re.search(r"(?:(?<=\s)|^)(\d+)\s*(?:\d+\s*)?[-–]\s*(\d+)\s*\.?\s*\(\s*Cancell?ed\s*\)", body, re.I)
        if m:
            lo, hi = int(m[1]), int(m[2])
            rest = body[m.end():]
            more, n, pos = {}, hi + 1, 0
            found = []
            while True:
                mm = re.compile(rf"(?:(?<=\s)|^){n}\s+(?:{n}\s*\.(?!\d)|\[Claim\s+{n}\])\s*(?=\S)").search(rest, pos)
                if not mm:
                    break
                found.append((n, mm.start(), mm.end()))
                pos, n = mm.end(), n + 1
            for i, (num, _, s) in enumerate(found):
                e = found[i + 1][1] if i + 1 < len(found) else len(rest)
                t, removed = clean_claim(rest[s:e])
                if re.fullmatch(r"\(?\s*(?:cancell?ed|canceled)\s*\)?\.?", t, re.I):
                    cancelled.append(num)
                    t = "(Cancelled)"
                more[num] = t
                if removed:
                    log[num] = removed
            out = {n: "(Cancelled)" for n in range(lo, hi + 1)} | more
            cancelled = sorted(set(cancelled) | set(range(lo, hi + 1)))
    return out, cancelled, log


# ------------------------------------------------------------------ reference texts in this layout
_SECTION = re.compile(r"^=== (ABSTRACT|ABST|SPEC|CLM)(?: \(([^)]*)\))? ===\s*$", re.M)
_SEC_HEAD = re.compile(r"^\W*(?:ABST|SPEC|CLM)\s+\d{8}(?:\s+\d+){0,2}(?:\s+\d{4}-\d{2}-\d{2})?\s*")


_EVENT_HEADING_RX = re.compile(r"^=== (?:ABSTRACT|ABST|SPEC|CLM)\b[^\n]*===[ \t]*$", re.M)


def sections(text: str) -> dict[str, str]:
    """{"ABST"|"SPEC"|"CLM": section text} from the event layout's "=== SPEC (as filed, date) ===" headings."""
    parts = _SECTION.split(text)
    out: dict[str, str] = {}
    for i in range(1, len(parts) - 2, 3):
        name = "ABST" if parts[i] in ("ABSTRACT", "ABST") else parts[i]
        body = _SEC_HEAD.sub("", parts[i + 2].strip(), count=1).strip()
        out.setdefault(name, body)
    return out


def reference_passages_event(text: str, kind: str, claims_issued: bool) -> tuple[dict[str, str], list[str]]:
    """Passage index of one reference in the event layout, and notes on what could not be keyed.

    ``[NNNN]`` keys are the paragraph numbers printed in the text (an application as filed: usually, not
    always, the publication's numbers). ``claim N`` keys only when the claims in the text are the claims the
    examiner relies on (a publication's claims as filed; not a patent's claims as filed, which may differ from
    the claims as issued). Every passage is a slice of the text.
    """
    notes: list[str] = []
    sec = sections(text)
    out: dict[str, str] = {}
    if not sec:
        out.update(paragraphs(text))
        notes.append("no ABST/SPEC/CLM sections (OCR of a full-document copy): only printed [NNNN] markers are keys; "
                     "column:line pinpoints cannot be resolved")
        return out, notes
    if sec.get("ABST"):
        out["abstract"] = re.sub(r"\s+", " ", sec["ABST"]).strip()
    out.update(paragraphs(sec.get("SPEC", "")))
    if sec.get("SPEC") and not any(k.startswith("[") for k in out):
        notes.append("the specification text prints no [NNNN] paragraph numbers: paragraph pinpoints cannot be resolved")
    if kind == "patent":
        notes.append("a patent: its text here is the application as filed, so column:line pinpoints cannot be resolved")
    if sec.get("CLM"):
        if kind == "patent" and not claims_issued:
            notes.append("claims in the text are the claims as filed, not as issued: no 'claim N' keys")
        else:
            cl, _, _ = split_listing(sec["CLM"])
            out.update({f"claim {n}": t for n, t in cl.items() if t != "(Cancelled)"})
    flat = normalize(text)
    bad = [k for k, v in out.items() if normalize(v) not in flat]
    for k in bad:
        out.pop(k)
    if bad:
        notes.append(f"{len(bad)} passages dropped: not slices of the text ({bad[:5]})")
    return out, notes


# ------------------------------------------------------------------ the publication's own text (lane LOADFIX item 1)
# The event folder holds a published application's text AS FILED (USPTO XML of the application), whose [NNNN]
# numbers need not be the publication's printed paragraph numbers the examiner cites (real_18449618: Crouch off by
# one; real_18695072: Fujiwara's printed [0035] was the as-filed [0024]). When the case folder holds
# refs/<number>.publication.txt (the publication's own text, written by examples/publication_texts.py from a fetched
# page), load_event uses it for the reference and keeps the as-filed copy beside it as refs/<number>.as_filed.txt.
PUBLICATION_SUFFIX = ".publication.txt"
AS_FILED_SUFFIX = ".as_filed.txt"


def publication_text(*, label: str, number: str, published: str | None, source: str, abstract: str | None,
                     paragraphs: list[tuple[str, str]], claims: list[tuple[int, str]],
                     title: str | None = None, inventors: list[str] | None = None) -> str:
    """A publication's text in the event layout ("=== ABST/SPEC/CLM (...) ==="), so ``reference_passages_event``
    keys it: each paragraph on its own line under its printed label "[NNNN]", claims "N. text". ``paragraphs`` are
    (printed label, text) in order; every label must be a printed one (the caller refuses a page without them)."""
    bad = [lab for lab, _ in paragraphs if not re.fullmatch(r"\[\d{4,5}\]", lab)]
    if bad or not paragraphs:
        raise ValueError(f"{number}: paragraphs without a printed [NNNN] label: {bad[:5] or 'none at all'}")
    where = f"publication {number}" + (f", published {published}" if published else "")
    lines = [f"{label} (full text; [NNNN] = the publication's own paragraph numbers)",
             f"Source: {source}. Replaces the as-filed application text (kept as the {AS_FILED_SUFFIX} file beside "
             f"this one), whose paragraph numbers need not be the publication's.", ""]
    if title:
        lines += [f"TITLE: {title}", ""]
    if inventors:  # lane RECFIX: the publication's own bibliographic data, compared with the action's citation
        lines += ["INVENTORS: " + "; ".join(inventors), ""]
    if abstract:
        lines += [f"=== ABST ({where}) ===", re.sub(r"\s+", " ", abstract).strip(), ""]
    lines += [f"=== SPEC ({where}) ==="]
    lines += [f"{lab} {re.sub(r'\s+', ' ', t).strip()}" for lab, t in paragraphs]
    lines += [""]
    if claims:
        lines += [f"=== CLM ({where}) ==="]
        for n, t in claims:  # every claim, canceled ones too: split_listing finds claims in unbroken order
            t = re.sub(r"\s+", " ", t).strip()
            rng = re.fullmatch(r"(\d+)\s*\.?\s*[-–]\s*(\d+)\s*\.?\s*\(\s*cancell?ed\s*\)\.?", t, re.I)
            if rng:  # "14. -15. (canceled)": one line per claim
                lines += [f"{k}. (canceled)" for k in range(int(rng[1]), int(rng[2]) + 1)]
                continue
            lines.append(t if re.match(rf"{n}\s*\.", t) else f"{n}. {t}")
        lines += [""]
    return "\n".join(lines)


def use_publication_text(out: Path, entry: dict, number: str) -> list[str] | None:
    """If ``out/refs/<number>.publication.txt`` exists, make it the reference's text: the as-filed copy that
    ``load_pack`` wrote as refs/<number>.txt is moved to refs/<number>.as_filed.txt, the passages are re-keyed from
    the publication (its printed [NNNN], abstract, claims), and a source note says so. Returns notes, or None when
    there is no publication text."""
    pub = out / "refs" / f"{number}{PUBLICATION_SUFFIX}"
    if not pub.is_file():
        return None
    asf = out / "refs" / f"{number}{AS_FILED_SUFFIX}"
    cur = out / entry["text_file"] if entry.get("text_file") else None
    if cur is not None and cur.is_file() and cur.resolve() != pub.resolve():
        cur.replace(asf)
    text = pub.read_text(encoding="utf-8")
    passages, notes = reference_passages_event(text, "publication", claims_issued=True)
    head = text.split("\n", 2)[1] if text.count("\n") >= 1 else ""
    entry["text_file"] = f"refs/{pub.name}"
    entry["passages"] = passages
    entry["as_filed_text_file"] = f"refs/{asf.name}" if asf.is_file() else None
    entry["text_source"] = [head.removeprefix("Source: ").split(". Replaces")[0] or "the publication's own text"]
    entry["source_note"] = (f"The text is the publication's own, with its printed [NNNN] paragraph numbers "
                            f"({pub.name}); it replaces the application-as-filed copy from the event folder, kept as "
                            f"{asf.name}, whose paragraph numbers did not always match the ones the examiner cites.")
    cit_notes = publication_citation(entry, text)
    return [f"text replaced by the publication's own ({pub.name}; {sum(1 for k in passages if k.startswith('['))} "
            f"printed paragraphs); the as-filed copy is kept as {asf.name}"] + notes + cit_notes


# ------------------------------------------------------------------ a granted patent's own text (lane CLAIMS)
# For a granted patent the event folder holds its application as filed, whose claims are not the issued claims and
# whose text has no column or line numbers. When the case folder holds refs/<number>.patent.txt (written by
# examples/publication_texts.py from fetched pages: the paragraphs of the pre-grant publication of the same application
# with their printed [NNNN], or for a patent granted without one the application as filed, and the CLAIMS AS ISSUED),
# load_event uses it, keeps the as-filed copy as refs/<number>.as_filed.txt, and reads the grant's description
# (refs/<number>.grant.txt) to estimate column:line pinpoints as candidate paragraphs (load.colline).
def patent_text(*, label: str, number: str, application: str, issued: str | None, source: str, abstract: str | None,
                paragraphs: list[tuple[str, str]], paragraph_source: str, claims: list[tuple[int, str]],
                title: str | None = None, inventors: list[str] | None = None, publication: str | None = None) -> str:
    """A granted patent's text in the event layout: the paragraphs (printed "[NNNN]" labels only) of
    ``paragraph_source`` and the claims as issued, so ``reference_passages_event`` keys "claim N" from the issued
    claims. Header lines PATENT, APPLICATION and PARAGRAPHS say which document each part is."""
    bad = [lab for lab, _ in paragraphs if not re.fullmatch(r"\[\d{4,5}\]", lab)]
    if bad or not paragraphs:
        raise ValueError(f"{number}: paragraphs without a printed [NNNN] label: {bad[:5] or 'none at all'}")
    if not claims:
        raise ValueError(f"{number}: no issued claims")
    lines = [f"{label} (paragraphs: {paragraph_source}; claims: as issued)",
             f"Source: {source}. Replaces the as-filed application text (kept as the {AS_FILED_SUFFIX} file beside this "
             f"one), whose claims are the claims as filed, not as issued.", "",
             f"PATENT: {number}" + (f", issued {issued}" if issued else ""), f"APPLICATION: {application}",
             f"PARAGRAPHS: {paragraph_source}"] + ([f"PUBLICATION: {publication}"] if publication else []) + [""]
    if title:
        lines += [f"TITLE: {title}", ""]
    if inventors:
        lines += ["INVENTORS: " + "; ".join(inventors), ""]
    if abstract:
        lines += [f"=== ABST (patent {number}) ===", re.sub(r"\s+", " ", abstract).strip(), ""]
    lines += [f"=== SPEC ({re.sub(r'[()]', '', paragraph_source)}) ==="]  # no parentheses inside a heading
    lines += [f"{lab} {re.sub(r'\s+', ' ', t).strip()}" for lab, t in paragraphs] + [""]
    lines += [f"=== CLM (patent {number}" + (f", issued {issued}" if issued else "") + ": the claims as issued) ==="]
    for n, t in claims:
        t = re.sub(r"\s+", " ", t).strip()
        lines.append(t if re.match(rf"{n}\s*\.", t) else f"{n}. {t}")
    return "\n".join(lines + [""])


def _head_value(text: str, key: str) -> str | None:
    head = text[:_EVENT_HEADING_RX.search(text).start()] if _EVENT_HEADING_RX.search(text) else ""
    return next((ln[len(key) + 1:].strip() for ln in head.splitlines() if ln.startswith(key + ":")), None)


def use_patent_text(out: Path, entry: dict, number: str) -> list[str] | None:
    """If ``out/refs/<number>.patent.txt`` exists, make it the reference's text (paragraphs as there, "claim N" from the
    claims as issued); the as-filed copy is kept as refs/<number>.as_filed.txt. Returns notes, or None."""
    from .colline import GRANT_SUFFIX, PATENT_SUFFIX
    pat = out / "refs" / f"{number}{PATENT_SUFFIX}"
    if not pat.is_file():
        return None
    asf = out / "refs" / f"{number}{AS_FILED_SUFFIX}"
    cur = out / entry["text_file"] if entry.get("text_file") else None
    if cur is not None and cur.is_file() and cur.resolve() not in (pat.resolve(), asf.resolve()):
        # copied, not moved: the old file stays until the lead removes it, so a program reading the previous
        # matter.json while this load runs never finds its text missing
        write_atomic(asf, cur.read_bytes())
    text = pat.read_text(encoding="utf-8")
    passages, notes = reference_passages_event(text, "grant", claims_issued=True)
    entry["text_file"] = f"refs/{pat.name}"
    entry["passages"] = passages
    entry["as_filed_text_file"] = f"refs/{asf.name}" if asf.is_file() else None
    src = text.split("\n", 2)[1] if text.count("\n") >= 1 else ""
    entry["text_source"] = [src.removeprefix("Source: ").split(". Replaces")[0] or "the patent's own page"]
    para_src = _head_value(text, "PARAGRAPHS") or "?"
    entry["grant"] = {"patent": (_head_value(text, "PATENT") or number), "application": _head_value(text, "APPLICATION"),
                      "paragraphs": para_src, "publication": _head_value(text, "PUBLICATION"),
                      "grant_text_file": (f"refs/{number}{GRANT_SUFFIX}"
                                          if (out / "refs" / f"{number}{GRANT_SUFFIX}").is_file() else None)}
    entry["source_note"] = (f"The paragraphs are those of {para_src} ([NNNN] as printed there); 'claim N' are the claims "
                            f"AS ISSUED ({pat.name}). The application-as-filed copy is kept as {asf.name}. The grant's "
                            f"printed column and line numbers are not in the record: a column:line pinpoint is estimated "
                            f"from the grant's description (load.colline), never read.")
    n_claims = sum(1 for k in passages if k.startswith("claim "))
    return [f"text replaced by the patent's own ({pat.name}): {sum(1 for k in passages if k.startswith('['))} "
            f"paragraphs of {para_src}; {n_claims} claims as issued, keyed 'claim N'; the as-filed copy is kept as "
            f"{asf.name}"] + [x for x in notes if "as filed, so column:line" not in x] + publication_citation(entry, text)


def colline_for(out: Path, m: dict) -> list[str]:
    """For each patent reference holding a grant description, the column:line pinpoints the matter's mappings cite,
    estimated as candidate paragraphs (load.colline); ``entry["colline"]`` and the parallel citation data. Notes."""
    from . import colline as cl
    notes = []
    for e in m.get("references", []):
        g = e.get("grant") or {}
        if e.get("kind") != "prior_art" or not g.get("grant_text_file"):
            continue
        items, _ = cl.read_grant((out / g["grant_text_file"]).read_text(encoding="utf-8"))
        cites = []
        for r in m.get("rejections", []):
            for mp in r.get("mappings", []):
                if mp.get("reference") != e["id"]:
                    continue
                for w in [mp.get("where") or ""] + [f.get("where") or "" for f in mp.get("features") or []]:
                    if cl.parse_colline(w):
                        cites.append({"where": w.strip(), "examiner_words": mp.get("examiner_words") or "",
                                      "element": mp.get("element")})
        if not cites:
            continue
        rec = cl.resolve_pinpoints(items, e.get("passages") or {}, cites)
        rec["grant_text_file"] = g["grant_text_file"]
        e["colline"] = rec
        pub = g.get("publication") or ""
        mm = re.fullmatch(r"US(\d{4})(\d{7})(A\d)", pub)
        para = f"US {mm[1]}/{mm[2]} {mm[3]}" if mm else f"application {g.get('application')} as filed"
        e["parallel_citation"] = {"patent": g.get("patent"), "paragraphs_of": para,
                                  "form": f"{e.get('short')}, col. C, ll. A-B (corresponding to {para}, ¶ [NNNN])"}
        for w, p in rec["pinpoints"].items():
            keys = ", ".join(f"{x['key']} ({x['support']:.0%})" for x in p["candidates"]) or "none"
            notes.append(f"{e.get('short')} {w!r} ({', '.join(str(x) for x in p['elements'])}): {p['status']}; "
                         f"ranked candidates of {para}: {keys}; window: {p['window']}")
    return notes


def _fold(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def publication_citation(entry: dict, text: str) -> list[str]:
    """Lane RECFIX: the citation printed for a publication is the publication's own where the text file carries its
    bibliographic data (the "TITLE:" and "INVENTORS:" lines written by examples/publication_texts.py). The action's
    citation ("Boivin et al. (US 20230016127, VIBRATION DAMPING MOUNTS …)") is kept when it agrees; when its title or
    its first-named inventor disagrees with the publication's (real_18792139: Boivin cited under Koga's title), the
    publication's title and inventor are used, the action's words are kept in ``action_citation`` and a note (caveat)
    says so. Code only: the comparison is of words, case and punctuation aside."""
    head = text[:_EVENT_HEADING_RX.search(text).start()] if _EVENT_HEADING_RX.search(text) else ""
    title = next((ln[6:].strip() for ln in head.splitlines() if ln.startswith("TITLE:")), "")
    inventors = next(([x.strip() for x in ln[10:].split(";") if x.strip()] for ln in head.splitlines()
                      if ln.startswith("INVENTORS:")), [])
    cit = entry.get("citation") or ""
    m = re.fullmatch(r"\s*(?P<name>[^()]*?)\s*\((?P<num>[^,()]+)(?:,\s*(?P<title>.+))?\)\s*", cit)
    if not m or not (title or inventors):
        return []
    name = re.sub(r"\s*,?\s*et\s+al\.?\s*$", "", m["name"]).strip()
    surnames = {_fold(n.split()[-1]) for n in inventors if n.split()}
    bad_title = bool(title) and bool(m["title"]) and _fold(m["title"]) != _fold(title)
    bad_name = bool(inventors) and bool(name) and _fold(name.split()[-1]) not in surnames
    if not (bad_title or bad_name):
        return []
    if bad_name:
        last = inventors[0].split()[-1]
        name = last.title() if last.isupper() else last
    lead = name + (" et al." if len(inventors) > 1 or (not inventors and "et al" in m["name"]) else "")
    new = f"{lead} ({m['num'].strip()}" + (f", {title or m['title'].strip()}" if m["title"] else "") + ")"
    entry["action_citation"] = cit
    entry["citation"] = new
    what = " and ".join(x for x in (f"title “{title}”" if bad_title else "",
                                     f"inventors {', '.join(inventors)}" if bad_name else "") if x)
    return [f"citation: the action cites this reference as “{cit}”, but the publication's own data give {what}; the "
            f"publication's is used (“{new}”); the action's wording is kept as action_citation"]


# ------------------------------------------------------------------ the event
KIND = {"CTNF": "office_action", "CTFR": "office_action", "CTRS": "office_action", "CTAV": "office_action",
        "CTEQ": "office_action", "NOA": "office_action", "REM": "response", "A...": "amendment", "A.NE": "amendment",
        "A.PE": "amendment", "AMSB": "amendment", "CLM": "claims_version", "SPEC": "specification",
        "ABST": "specification", "EXIN": "interview_summary", "RCEX": "other", "ELC.": "response", "LET.": "other",
        "M327": "notice", "IDS": "ids", "892": "ids", "1449": "ids", "DRW": "drawings"}
REPLY_KIND = {"REM": "response", "A...": "amendment", "A.NE": "amendment", "AMSB": "amendment", "CLM": "amendment",
              "SPEC": "amendment", "ELC.": "response"}


def _code(stem: str) -> str:
    """'A____' -> 'A...', 'A_NE' -> 'A.NE', 'ELC_' -> 'ELC.' (the folder writes '.' as '_')."""
    s = stem
    if re.fullmatch(r"A_+", s):
        return "A..."
    return re.sub(r"_", ".", s) if "_" in s else s


def _paper(f: Path) -> dict:
    m = re.match(r"(\d{4}-\d{2}-\d{2})_(.+)_(\d+)\.txt$", f.name)
    date, code, seq = (m[1], _code(m[2]), int(m[3])) if m else (None, f.stem, 0)
    return {"file": f, "date": date, "code": code, "seq": seq}


def _refuse_sealed(p: Path) -> None:
    if any(part.lower() in SEALED for part in p.resolve().parts):
        raise PermissionError(f"{p}: a sealed set (HOLDOUT) is never opened by this loader")


@dataclass
class Event:
    dir: Path
    inputs: Path
    keys: Path | None
    id: str
    app: str
    manifest: dict
    metadata: dict
    applied: list[dict]
    r0: dict | None
    action_code: str
    action_date: str
    action_label: str
    reply: list[dict] = field(default_factory=list)
    earlier: list[dict] = field(default_factory=list)
    docket: list[dict] = field(default_factory=list)
    next_meta: dict | None = None

    @property
    def action_text(self) -> str:
        return (self.inputs / "01_office_action_N.txt").read_text(encoding="utf-8")

    @property
    def reply_date(self) -> str | None:
        return max((p["date"] for p in self.reply if p["date"]), default=None)

    @property
    def next_action_file(self) -> Path | None:
        f = self.keys / "next_action.txt" if self.keys else None
        return f if f and f.is_file() else None


def read_event(event_dir: str | Path) -> Event:
    d = Path(event_dir)
    _refuse_sealed(d)
    inp = d / "inputs"
    if not (inp / "MANIFEST.json").is_file():
        raise FileNotFoundError(f"{d}: no inputs/MANIFEST.json")
    keys = d.parent.parent / f"{d.parent.name}_keys" / d.name
    _refuse_sealed(keys)
    man = json.loads((inp / "MANIFEST.json").read_text(encoding="utf-8"))
    md = json.loads((inp / "07_metadata.json").read_text(encoding="utf-8")) if (inp / "07_metadata.json").is_file() else {}
    ar = json.loads((inp / "applied_references.json").read_text(encoding="utf-8")) \
        if (inp / "applied_references.json").is_file() else {}
    r0p = d.parent.parent / "baseline_inputs" / d.name / "r0.json"
    r0 = json.loads(r0p.read_text(encoding="utf-8")) if r0p.is_file() else None
    what = next((f["what"] for f in man["files"] if f["path"] == "01_office_action_N.txt"), "")
    m = re.search(r"\((\w+) mailed (\d{4}-\d{2}-\d{2})\)", what)
    code, date = (m[1], m[2]) if m else ("?", "")
    head = (inp / "01_office_action_N.txt").read_text(encoding="utf-8")[:80]
    am = re.search(r"(\d{2})/(\d{3}),(\d{3})", head)
    app = "".join(am.groups()) if am else ""
    ev = Event(d, inp, keys if keys.is_dir() else None, d.name, app, man, md, ar.get("applied_references", []), r0,
               code, date, {"CTNF": "Non-Final Rejection", "CTFR": "Final Rejection",
                            "CTRS": "Requirement for Restriction/Election"}.get(code, code))
    ev.reply = sorted((_paper(f) for f in sorted((inp / "03_reply").glob("*.txt"))), key=lambda p: (p["date"] or "", p["seq"])) \
        if (inp / "03_reply").is_dir() else []
    ev.earlier = sorted((_paper(f) for f in sorted((inp / "05_earlier").glob("*.txt"))), key=lambda p: (p["date"] or "", p["seq"])) \
        if (inp / "05_earlier").is_dir() else []
    ev.docket = json.loads((inp / "05_docket.json").read_text(encoding="utf-8")) if (inp / "05_docket.json").is_file() else []
    if ev.keys and (ev.keys / "next_action.meta.json").is_file():
        ev.next_meta = json.loads((ev.keys / "next_action.meta.json").read_text(encoding="utf-8"))
    return ev


def ref_entries(ev: Event) -> list[dict]:
    """The applied references as pack-info style entries: name, number, label, text file (relative to inputs)."""
    out, seen = [], set()
    for r in ev.applied:
        short = (r.get("short_name") or "").strip()
        name = short if short and not re.match(r"(?:U\.?S\.?|\d)", short) else r["id"]
        while name in seen:
            name += "'"
        seen.add(name)
        f = ev.inputs / r["file"] if r.get("file") else None
        out.append({"name": name, "number": r["id"], "label": r.get("citation") or r["id"], "kind": r.get("kind"),
                    "status": r.get("status"), "source": r.get("source") or [],
                    "text": str(f.relative_to(ev.inputs)).replace("\\", "/") if f and f.is_file() else None})
    return out


def match_ref(name: str | None, refs: list[dict]) -> str | None:
    """A reader's reference name -> one of ``refs``' names, by code: exact, surname, or number digits; else None."""
    if not name:
        return None
    low = name.strip().lower()
    for r in refs:
        if low == r["name"].lower() or low == r["number"].lower() or low == (r["label"] or "").lower():
            return r["name"]
    digits = re.sub(r"\D", "", name)
    if len(digits) >= 4:
        hits = [r["name"] for r in refs if digits in re.sub(r"\D", "", r["number"])
                or re.sub(r"\D", "", r["number"]).endswith(digits)]
        if len(hits) == 1:
            return hits[0]
    word = re.split(r"[\s'’(,]", name.strip())[0].lower()
    hits = [r["name"] for r in refs if word and (r["name"].lower().startswith(word) or
                                                (r["label"] or "").lower().startswith(word))]
    return hits[0] if len(hits) == 1 else None


def hold_statements(ans: dict | list | None, action: str, claims: dict[int, str], refs: list[dict]) \
        -> tuple[list[dict], str | None, list[str]]:
    """Hold the STATEMENTS answer to the action: quote in the action, a known ground, claims in the claim set,
    references matched to the applied list. Returns (pipeline-style rejections, tail, dropped)."""
    flat = normalize(action)
    dropped: list[str] = []
    items = ans.get("rejections", []) if isinstance(ans, dict) else (ans or [])
    tail = ans.get("tail") if isinstance(ans, dict) else None
    if tail and normalize(tail) not in flat:
        dropped.append(f"tail not in the action: {str(tail)[:60]!r}")
        tail = None
    out = []
    for i, r in enumerate(items, 1):
        rid = r.get("id") or f"R{i}"
        q = r.get("quote")
        if not (isinstance(q, str) and q.strip() and normalize(q) in flat):
            dropped.append(f"{rid}: statement not found in the action; left out: {str(q)[:80]!r}")
            continue
        g = r.get("ground")
        if g not in rd.GROUNDS:
            dropped.append(f"{rid}: unknown ground {g!r}; left out")
            continue
        cl = [c for c in r.get("claims", []) if isinstance(c, int)]
        bad = [c for c in cl if c not in claims]
        if bad:
            dropped.append(f"{rid}: claims {bad} are not in the claim set; removed")
        names = []
        for nm in r.get("references", []) or []:
            got = match_ref(nm, refs)
            if got is None:
                dropped.append(f"{rid}: reference {nm!r} matches no applied reference; left out")
            elif got not in names:
                names.append(got)
        out.append({"id": rid, "basis": g, "statute": r.get("statute") or g,
                    "claims": [c for c in cl if c in claims],
                    "refs": [{"canonical": next(x["number"] for x in refs if x["name"] == n), "name": n} for n in names],
                    "text": q})
    # lane LOADFIX item 3: an art statement read with no reference ("Claim 20 is rejected under the same analysis as
    # claim 4.") sits under the statement of rejection that heads it in the action ("Claims 18-20 are rejected under
    # 35 U.S.C. 103 as being unpatentable over Crouch ... in view of Krishnan"). By code: the nearest earlier held
    # statement in the action's text, same ground, with references, whose claims include all of this one's, gives its
    # references. Otherwise the statement stays with none (check() then refuses to print its heading).
    pos = {id(r): flat.find(normalize(r["text"])) for r in out}
    for r in out:
        if r["basis"] not in ("102", "103") or r["refs"]:
            continue
        heads = [h for h in out if h is not r and h["basis"] == r["basis"] and h["refs"]
                 and 0 <= pos[id(h)] < pos[id(r)] and set(r["claims"]) <= set(h["claims"])]
        if heads:
            h = max(heads, key=lambda x: pos[id(x)])
            r["refs"] = [dict(x) for x in h["refs"]]
            r["refs_from"] = h["id"]
            dropped.append(f"{r['id']}: the statement names no reference; it sits under {h['id']} (claims "
                           f"{h['claims']}), whose references it takes: {', '.join(x['name'] for x in h['refs'])}")
        else:
            dropped.append(f"{r['id']}: a §{r['basis']} statement with no reference, and no earlier statement of the "
                           f"same ground covering its claims names any; left with none")
    ids = [r["id"] for r in out]
    if len(set(ids)) != len(ids):
        for i, r in enumerate(out, 1):
            r["id"] = f"R{i}"
    return out, tail, dropped


def r0_cross_check(ev: Event, rejections: list[dict]) -> list[str]:
    """Where the statements read and the study's own R0 read of the action disagree on which claims each
    statute rejects. Both are model reads; the disagreement is listed, never resolved here."""
    if not ev.r0:
        return ["no R0 read for this event: the rejection list is not cross-checked"]
    want: dict[str, set] = {}
    for c in ev.r0.get("claims_oan", []):
        for s in c.get("statutes", []):
            g = s.lower()
            key = "112" if g.startswith("112") else "odp" if ("double" in g or g in ("odp", "dp")) else g[:3]
            want.setdefault(key, set()).add(c["claim"])
    got: dict[str, set] = {}
    for r in rejections:
        key = "112" if r["basis"].startswith("112") else r["basis"]
        got.setdefault(key, set()).update(r["claims"])
    out = []
    for k in sorted(set(want) | set(got)):
        a, b = want.get(k, set()), got.get(k, set())
        if a != b:
            out.append(f"R0 vs statements read, {k}: R0 {sorted(a)}, statements {sorted(b)}")
    return out


def event_pack(ev: Event, claims: dict[int, str], cancelled: list[int], rejections: list[dict],
               tail: str | None) -> Pack:
    """A ``Pack`` built by code from the event, so ``build.load_pack`` can do the rest."""
    p = Pack(ev.dir, ev.inputs)
    p.files = {"action": ev.inputs / "01_office_action_N.txt", "claims": ev.inputs / "02a_claims_as_examined.txt"}
    if (ev.inputs / "08_specification.txt").is_file():
        p.files["spec"] = ev.inputs / "08_specification.txt"
    p.biblio = {"application": ev.app, "title": ev.metadata.get("inventionTitle"), "oa_mailed": ev.action_date,
                "art_unit": ev.metadata.get("groupArtUnitNumber"), "filing_date": ev.metadata.get("filingDate")}
    p.claims, p.cancelled = claims, cancelled
    p.refs = [r for r in ref_entries(ev)]
    for r in p.refs:
        if r["text"]:
            p.files[f"ref:{r['name']}:text"] = ev.inputs / r["text"]
    inv: dict = {"type": "final" if ev.action_code == "CTFR" else "nonfinal", "type_label": ev.action_label,
                 "mailed": ev.action_date, "app_no": ev.app, "art_unit": ev.metadata.get("groupArtUnitNumber"),
                 "parser": "lane REALSET statements read + nx_expred R0 read", "rejections": rejections,
                 "claims": {"rejected": [], "withdrawn": [], "allowed": []}, "objections": []}
    allow = []
    for c in (ev.r0 or {}).get("claims_oan", []):
        if c.get("withdrawn") == "yes":
            inv["claims"]["withdrawn"].append(c["claim"])
        elif c.get("rejected") == "yes":
            inv["claims"]["rejected"].append(c["claim"])
        elif c.get("objected") == "allowable-if-rewritten":
            allow.append(c["claim"])
    if allow:
        inv["objections"].append({"subtype": "allowable-if-rewritten", "claims": allow})
    p.inventory = inv
    p.tail = tail
    if not ev.r0:
        p.notes.append("no R0 read: claim statuses are not loaded")
    return p


# ------------------------------------------------------------------ drawings
def _tesseract() -> str | None:
    return shutil.which("tesseract") or (r"C:\Program Files\Tesseract-OCR\tesseract.exe"
                                         if Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe").is_file() else None)


def drawing_index(ev: Event, out: Path, *, ocr: bool = True) -> tuple[dict, dict, list[str]]:
    """Render the application's drawings PDF to one PNG per sheet and index figure labels by local OCR.

    Returns (figure index for spec["figures"], stats, notes). The OCR (Tesseract, sparse text; the sheet turned
    90 and 270 degrees when nothing is found upright) is code, cached by the sheet's sha256 in
    ``figures/sheet_ocr.json``; a sheet with no label found stays unassigned and is listed.
    """
    notes: list[str] = []
    pdf = ev.inputs / "09_drawings.pdf"
    if not pdf.is_file():
        return {}, {"sheets": 0}, ["no drawings PDF in the event"]
    try:
        import fitz
    except ImportError:
        return {}, {"sheets": 0}, ["PyMuPDF not installed: drawings not rendered"]
    dest = out / "figures" / "application"
    dest.mkdir(parents=True, exist_ok=True)
    cache_f = out / "figures" / "sheet_ocr.json"
    cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.is_file() else {}
    tess = _tesseract() if ocr else None
    index: dict[str, dict] = {}
    unassigned = []
    with fitz.open(pdf) as doc:
        n_sheets = len(doc)
        for i, page in enumerate(doc, 1):
            f = dest / f"APP{ev.app}_DRW_SHEET_{i}.png"
            if not f.is_file():
                page.get_pixmap(matrix=fitz.Matrix(2, 2), colorspace=fitz.csGRAY).save(str(f))
            digest = sha256(f)
            labels = labels_in(page.get_text())
            by = "text layer of the drawings PDF (code)"
            if not labels and tess:
                hit = cache.get(digest)
                if hit is None:
                    hit = {"labels": [], "rotation": None}
                    for rot in (0, 90, 270):
                        src = f
                        if rot:
                            src = dest / f".rot{rot}_{f.name}"
                            page.get_pixmap(matrix=fitz.Matrix(2, 2).prerotate(rot), colorspace=fitz.csGRAY).save(str(src))
                        try:
                            txt = subprocess.run([tess, str(src), "stdout", "--psm", "11"], capture_output=True,
                                                 text=True, encoding="utf-8", errors="replace",
                                                 timeout=120).stdout or ""
                        finally:
                            if rot:
                                src.unlink(missing_ok=True)
                        labs = labels_in(re.sub(r"(?i)\bF[I1l|]G", "FIG", txt))
                        if labs:
                            hit = {"labels": labs, "rotation": rot}
                            break
                    cache[digest] = hit
                labels, by = hit["labels"], f"local Tesseract OCR of the sheet image (code; turned {hit['rotation']} " \
                                            f"degrees), OCR errors possible"
            if not labels:
                unassigned.append(i)
                continue
            sheet = {"sheet": i, "file": str(f.relative_to(out)).replace("\\", "/"), "sha256": digest,
                     "source": f"{pdf} page {i}"}
            for lab in labels:
                e = index.setdefault(lab, {"sheets": [], "map_by": by})
                e["sheets"].append(sheet)
                if by not in e["map_by"]:
                    e["map_by"] += f"; {by}"
    write_atomic(cache_f, json.dumps(cache, indent=1))
    if unassigned:
        notes.append(f"drawing sheets {unassigned} of {n_sheets}: no figure label found by OCR; not indexed")
    return index, {"sheets": n_sheets, "figures": len(index), "unassigned": unassigned}, notes


def write_atomic(path: Path, data: str | bytes) -> None:
    """Write a case-folder file so a reader never sees it half written (lane CLAIMS: another lane may run the examples
    while a case is reloaded): a temporary file in the same folder, then one replace. Text is written as
    ``Path.write_text`` writes it (UTF-8, the platform's line ends), bytes as they are."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    if isinstance(data, bytes):
        tmp.write_bytes(data)
    else:
        tmp.write_text(data, encoding="utf-8")
    os.replace(tmp, path)


# ------------------------------------------------------------------ the record
def _text_sha(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def _pages(text: str) -> dict[str, str]:
    parts = re.split(r"=== PAGE (\d+) ===", text)
    out = {f"p. {parts[i]}": re.sub(r"\s+", " ", parts[i + 1]).strip() for i in range(1, len(parts) - 1, 2)
           if parts[i + 1].strip()}
    return out


def claim_statuses(clean_log: dict[int, list[str]]) -> dict[int, str]:
    """The 37 CFR 1.121(c) status identifier each claim carried in the listing ("Currently amended", "Original",
    ...), from what ``clean_claim`` removed (lane LOADFIX item 2)."""
    out = {}
    for n, removed in clean_log.items():
        for x in removed:
            m = re.fullmatch(rf"\(\s*({_STATUS})\s*\)", x, re.I)
            if m:
                out[n] = re.sub(r"\s+", " ", m[1]).strip()
                break
    return out


# ------------------------------------------------------------------ struck words (lane CLAIMS)
_AMENDED_STATUS = re.compile(r"(?:currently|presently)\s+amended|^amended$|withdrawn\s*-\s*currently", re.I)


def _listing_date(text: str) -> str | None:
    return (re.search(r"\d{4}-\d{2}-\d{2}", text[:120]) or [None])[0]


def previous_listing(ev: Event, before: str | None) -> tuple[dict[int, str], str | None]:
    """The claims document filed before the listing the action examined (the claims before the amendment): the
    latest CLM paper in the earlier papers dated before ``before``. Returns ({number: text}, record id) or ({}, None)."""
    cands = [p for p in ev.earlier if p["code"] == "CLM" and p["date"] and (before is None or p["date"] < before)]
    if not cands:
        return {}, None
    p = max(cands, key=lambda x: (x["date"], x["seq"]))
    cl, _, _ = split_listing(p["file"].read_text(encoding="utf-8", errors="replace"))
    return cl, f"clm-{p['date']}-{p['seq']}"


def later_listing(ev: Event) -> dict[int, str]:
    """The claims as examined, as the reply's marked listing shows them (``02b``, dated after the action): struck runs
    kept, inserted runs dropped. A cross-check only: nothing from it goes into the claims' text."""
    f = ev.inputs / "02b_claims_as_amended_marked.txt"
    if not f.is_file() or f.stat().st_size <= 200:
        return {}
    segs = cm.marked_segments(f.read_text(encoding="utf-8"), _markers)
    out = {}
    for n, seg in segs.items():
        t, _ = clean_claim(cm.old_view(seg))
        if t and not re.match(r"\(?\s*cancell?ed\b", t, re.I):
            out[n] = t
    return out


def struck_words(out: Path, ev: Event, claims: dict[int, str], clean_log: dict[int, list[str]], action: str,
                 spec_text: str) -> tuple[dict[int, str], dict[str, dict], dict[str, str], list[str]]:
    """Lane CLAIMS: the claims as examined without the words an amendment struck, by code, with the evidence per claim.

    (a) the marked source ``out/claims_examined.st96.xml`` (the listing's own ST.96 claims document with its Del/Ins
    markings), used for a claim only when its text read without the markings is the listing's claim word for word;
    (b) with no marked source, a reconstruction from the claim before the amendment, accepted only when the action's
    quotation of the claim decides every insertion (claimmarks.reconstruct); (c) word fragments joined. Then the
    detector (claimmarks.suspects) runs on every claim's final text. Returns (claims, evidence {"N": {...}}, later
    cross-check {"N": result}, notes). ``clean_log`` is updated in place (stale "NOT CLEANED" lines of a resolved
    claim are replaced by what was done)."""
    statuses = claim_statuses(clean_log)
    raw02a = (ev.inputs / "02a_claims_as_examined.txt").read_text(encoding="utf-8")
    prev, prev_id = previous_listing(ev, _listing_date(raw02a))
    later = later_listing(ev)
    vocab = cm.vocabulary(spec_text, claims.values())
    notes: list[str] = []
    marked: dict[int, str] = {}
    xml_f = out / cm.MARKED_FILE
    if xml_f.is_file():
        xml = xml_f.read_text(encoding="utf-8")
        if cm.is_st96_claims(xml):
            text, low = cm.st96_marked(xml)
            marked = cm.marked_segments(text, _markers)
            notes.append(f"marked source {cm.MARKED_FILE}: {len(marked)} claims, "
                         f"{len(re.findall(r'<s>', text))} struck and {len(re.findall(r'<u>', text))} inserted runs"
                         + (f"; {low} marked runs sit in OCR low-confidence wrappers" if low else ""))
        else:
            notes.append(f"{cm.MARKED_FILE} is not an ST.96 claims document: not used")
    new = dict(claims)
    evidence: dict[str, dict] = {}
    checks_later: dict[str, str] = {}
    for n, cur in sorted(claims.items()):
        if cur == "(Cancelled)":
            continue
        amended = bool(_AMENDED_STATUS.search(statuses.get(n, "")))
        ev_n: dict = {}
        text, cls, marked_ok = cur, None, False
        seg = marked.get(n)
        if seg is not None:
            old_t, _ = clean_claim(cm.old_view(seg))
            if cm._alnum(old_t) == cm._alnum(cur):
                marked_ok = True
                new_t, new_log = clean_claim(cm.new_view(seg))
                struck, ins = cm.struck_runs(seg), cm.inserted_runs(seg)
                if ins and not struck:  # insertions only: the listing's text is already the claim as amended
                    ev_n.update({"marked_source": "insertions only, nothing struck: text unchanged", "inserted": ins})
                if struck:
                    text, cls = new_t, "marked source"
                    ev_n.update({"struck": struck, "inserted": ins,
                                 "identity": "the marked text read without its markings is the listing's claim, word "
                                             "for word (letters and digits)"})
                    if prev.get(n):
                        pw = set(cm._words(prev[n])[1])
                        miss = sorted({w for s in struck for w in cm._words(s)[1]} - pw)
                        ev_n["previous"] = (f"every struck word is a word of claim {n} in {prev_id}" if not miss else
                                            f"struck words not in claim {n} of {prev_id}: {', '.join(miss[:8])}")
                    clean_log[n] = [x for x in clean_log.get(n, []) if not x.startswith(NOT_CLEANED)] + \
                        [x for x in new_log if x.startswith(NOT_CLEANED)]
            else:
                ev_n["marked_source"] = "not used: its text read without the markings is not this claim's text"
        if cls is None and amended and not marked and prev.get(n):
            rec, rnotes, rstruck = cm.reconstruct(cur, prev[n], action)
            ev_n["reconstruction"] = rnotes
            if rec is not None:
                q = cm.quotation_gaps(rec, action)
                bad = [w for w in cm.suspects(rec, action, vocab, amended=True, previous=prev[n], quoted=q)]
                if not bad:
                    text, cls = rec, "reconstruction"
                    ev_n["struck"] = rstruck
                else:
                    ev_n["reconstruction"].append("rejected: the result still shows signs " + "; ".join(bad))
        if cls is not None or not amended:  # (c): never on an amended claim still read from the text layer
            fixed, flog = cm.repair_fragments(text, vocab)
            if flog:
                text = fixed
                cls = cls or "fragments joined"
                ev_n["fragments"] = flog
        if cls is not None:
            q0, q1 = cm.quotation_gaps(cur, action), cm.quotation_gaps(text, action)
            struck_quoted = [w for w in q1["action_extra"]
                             if any(cm._alnum(w) and cm._alnum(w) in cm._alnum(s) for s in ev_n.get("struck", []))]
            ev_n["action"] = {"claim words in a run the action quotes (5+ words)": [q0["covered"], q1["covered"]],
                              "words the action quotes that the evidence shows struck": struck_quoted}
            new[n] = text
            clean_log.setdefault(n, []).append(f"{cls}: " + (
                "struck words removed from the listing's marked ST.96 document" if cls == "marked source" else
                "struck words removed by reconstruction from the claim before (" + str(prev_id) + ") and the action's "
                "quotation" if cls == "reconstruction" else "word fragments joined") + " (lane CLAIMS; source.claims_evidence)")
        flags = cm.suspects(text, action, vocab, amended=amended, previous=prev.get(n),
                            text_layer=amended and not marked_ok and cls != "reconstruction")
        if later.get(n):
            checks_later[str(n)] = ("same words" if cm._alnum(later[n]) == cm._alnum(text) else
                                    "DIFFERENT words") + " as the reply's marked listing read without its insertions"
        if cls is None and not flags and not ev_n:
            continue
        ev_n["class"] = cls or ("flagged" if flags else "unchanged")
        ev_n["status"] = statuses.get(n)
        if flags:
            ev_n["flags"] = flags
        evidence[str(n)] = ev_n
    return new, evidence, checks_later, notes


def claims_caveats(evidence: dict[str, dict]) -> list[str]:
    """One CLAIMS caveat per claim whose text was changed (what, on what evidence) and one per claim still flagged."""
    out = []
    for n, e in sorted(evidence.items(), key=lambda kv: int(kv[0])):
        cls = e.get("class")
        if cls in ("marked source", "reconstruction", "fragments joined"):
            what = {"marked source": "struck words removed by code from the listing's own marked ST.96 claims document "
                                     f"({cm.MARKED_FILE}; identity with the listing checked)",
                    "reconstruction": "struck words removed by reconstruction from the claim before the amendment, "
                                      "every insertion decided by the action's quotation of the claim",
                    "fragments joined": "word fragments joined"}[cls]
            struck = "; ".join(f"“{s[:80]}{'…' if len(s) > 80 else ''}”" for s in e.get("struck", []))
            out.append(f"CLAIMS: claim {n}: {what}" + (f"; struck: {struck}" if struck else "") + ".")
        for f in e.get("flags", []):
            out.append(f"CLAIMS: claim {n}: SUSPECTED STRUCK WORDS LEFT IN THE TEXT: {f}. Check the claim against the "
                       f"amendment's PDF before quoting or printing it (matter claims[].text_suspect).")
    return out


def project_reading(raw: dict | None, before: dict[int, str], after: dict[int, str]) -> tuple[dict | None, list[str]]:
    """The reading's mapping elements carried over to the cleaned claims (claimmarks.project): an element the reader
    cut from the text with struck words becomes the same slice of the claim without them. A copy; the saved reading is
    not changed. Returns (reading, notes)."""
    if raw is None:
        return None, []
    changed = {n for n in after if after[n] != before.get(n)}
    if not changed:
        return raw, []
    import copy
    rd2, notes = copy.deepcopy(raw), []
    for rec in rd2.get("rejections", []):
        for mp in rec.get("mappings") or []:
            n = mp.get("claim")
            el = mp.get("element")
            if n not in changed or not isinstance(el, str) or normalize(el) in normalize(after[n]):
                continue
            got = cm.project(before[n], after[n], el)
            if got:
                mp["element"] = got
                notes.append(f"{rec.get('id')}: claim {n} element carried to the cleaned claim: “{el[:70]}” -> "
                             f"“{got[:70]}”")
            else:
                notes.append(f"{rec.get('id')}: claim {n} element “{el[:70]}” is wholly struck text; left as read")
    return rd2, notes


def event_record(ev: Event, out: Path | None, claims_clean: dict[int, str], ref_ids: dict[str, str],
                 statuses: dict[int, str] | None = None) -> tuple[list[dict], list[str], dict]:
    """Record entries: the members already loaded, the claims as examined, earlier papers, docket entries
    without text, and, dated after the action and flagged ``postdates_action``, the as-filed reply (each paper,
    and the claims as amended) and the examiner's next action. Returns (entries, notes, summary)."""
    entries: list[dict] = []
    notes: list[str] = []

    def write(rid: str, text: str) -> str:
        rel = f"record/{rid}.txt"
        if out:
            (out / "record").mkdir(exist_ok=True)
            write_atomic(out / rel, text)
        return rel

    entries.append({"id": "action", "kind": "office_action", "date": ev.action_date, "code": ev.action_code,
                    "title": ev.action_label, "same_as": "action"})
    entries.append({"id": "app", "kind": "specification", "date": ev.metadata.get("filingDate"),
                    "title": "Specification (as filed)", "same_as": "app"})
    for name, rid in ref_ids.items():
        entries.append({"id": f"ref-{rid}", "kind": "reference", "date": None, "title": name, "same_as": rid})
    raw = (ev.inputs / "02a_claims_as_examined.txt").read_text(encoding="utf-8")
    cdate = (re.search(r"\d{4}-\d{2}-\d{2}", raw[:120]) or [None])[0]
    # lane LOADFIX item 2: each claim keeps its 1.121(c) status identifier as a fixed prefix, "(Currently amended)
    # ...", where the listing gives one: Response.claims_presented_before reads it (the model's place for it)
    statuses = statuses or {}
    lab = {n: (f"({statuses[n]}) " if n in statuses and t != "(Cancelled)" else "") for n, t in claims_clean.items()}
    clean = "\n\n".join(f"{n}. {lab[n]}{t}" for n, t in sorted(claims_clean.items()))
    entries.append({"id": "claims-examined", "kind": "claims_version", "date": cdate,
                    "title": "Claims as examined in the action", "text_file": write("claims-examined", clean),
                    "passages": {f"claim {n}": lab[n] + t for n, t in claims_clean.items()},
                    "statuses": {str(n): v for n, v in sorted(statuses.items())},
                    "sha256": sha256(ev.inputs / "02a_claims_as_examined.txt"),
                    "source": str(ev.inputs / "02a_claims_as_examined.txt"),
                    "note": "the CLM listing the action examined (USPTO XML text), split and cleaned by code "
                            "(page furniture and 1.121 markings removed; see source.claims_cleaning); each passage "
                            "starts with the claim's status identifier as the listing gives it"})
    have = set()
    for p in ev.earlier:
        t = p["file"].read_text(encoding="utf-8", errors="replace")
        rid = f"{p['code'].lower().rstrip('.').replace('.', '-')}-{p['date']}-{p['seq']}"
        e = {"id": rid, "kind": KIND.get(p["code"], "other"), "date": p["date"], "code": p["code"],
             "title": p["code"], "text_file": write(rid, t), "passages": _pages(t), "sha256": sha256(p["file"]),
             "source": str(p["file"]), "text_status": "earlier prosecution paper as in the event folder"}
        entries.append(e)
        have.add((p["date"], p["code"]))
    listed = 0
    for d in ev.docket:
        key = (d.get("date"), d.get("code"))
        if key in have or d.get("date") == ev.action_date and d.get("code") == ev.action_code:
            continue
        if d.get("date") and ev.action_date and d["date"] > ev.action_date:
            continue  # the reply papers, below
        rid = f"{(d.get('code') or 'doc').lower().rstrip('.').replace('.', '-')}-{(d.get('doc_id') or '')[:10].lower()}"
        entries.append({"id": rid, "kind": KIND.get(d.get("code"), "other"), "date": d.get("date"),
                        "code": d.get("code"), "title": d.get("desc") or d.get("code"), "text": None,
                        "text_status": "listed in the docket only; no text on disk"})
        listed += 1
    # ---- the as-filed reply (dated after the action)
    reply_ids = []
    for p in ev.reply:
        t = p["file"].read_text(encoding="utf-8", errors="replace")
        rid = f"reply-{p['code'].lower().rstrip('.').replace('.', '-')}-{p['seq']}"
        entries.append({"id": rid, "kind": REPLY_KIND.get(p["code"], "other"), "date": p["date"], "code": p["code"],
                        "title": next((f["what"] for f in ev.manifest["files"]
                                       if f["path"] == f"03_reply/{p['file'].name}"), p["code"]),
                        "text_file": write(rid, t), "passages": _pages(t), "sha256": sha256(p["file"]),
                        "source": str(p["file"]), "role": "as_filed_reply", "postdates_action": True})
        reply_ids.append(rid)
    amended = ev.inputs / "02b_claims_as_amended_marked.txt"
    if amended.is_file() and amended.stat().st_size > 200:
        t = amended.read_text(encoding="utf-8")
        cl, canc, _ = split_listing(t)
        entries.append({"id": "reply-claims-amended", "kind": "amendment", "date": ev.reply_date, "code": "CLM",
                        "title": "Claims as amended with the reply (1.121(c) markup: <s>struck</s>, <u>inserted</u>)",
                        "text_file": write("reply-claims-amended", t),
                        "passages": {f"claim {n}": x for n, x in cl.items()}, "sha256": sha256(amended),
                        "source": str(amended), "role": "as_filed_reply", "postdates_action": True,
                        "note": "passages are the clean amended text (struck words dropped, inserted words kept), "
                                "split by code; the text file keeps the markup"})
        reply_ids.append("reply-claims-amended")
    else:
        notes.append("no claims-as-amended listing with the reply (claims unchanged, or the amendment is inside "
                     "another paper)")
    nxt = None
    if ev.next_action_file:
        t = ev.next_action_file.read_text(encoding="utf-8", errors="replace")
        code = (ev.next_meta or {}).get("code") or "?"
        nxt = {"id": "next-action", "kind": "office_action", "date": (ev.next_meta or {}).get("date"), "code": code,
               "title": {"NOA": "Notice of Allowance", "CTFR": "Final Rejection", "CTNF": "Non-Final Rejection",
                         "CTAV": "Advisory Action"}.get(code, code),
               "text_file": write("next-action", t), "sha256": sha256(ev.next_action_file),
               "source": str(ev.next_action_file), "role": "next_action", "postdates_action": True,
               "text_status": f"the examiner's next action ({(ev.next_meta or {}).get('text_source', '?')} text)"}
        entries.append(nxt)
    else:
        notes.append("the examiner's next action is not on disk")
    if listed:
        notes.append(f"{listed} docket entries on or before the action are listed with no text (none on disk)")
    notes.append("Entries with postdates_action are dated after the action (the as-filed reply and the examiner's "
                 "next action). They are there to read the reply into a program and compare outcomes; a drafter "
                 "must be given drafter_view(matter) (matter.drafter.json), which leaves them out.")
    summary = {"reply": {"date": ev.reply_date, "papers": reply_ids, "file": "as_filed_reply.txt"},
               "next_action": ({"code": nxt["code"], "date": nxt["date"], "file": "next_action.txt",
                                "sha256": nxt["sha256"]} if nxt else None)}
    return entries, notes, summary


def as_filed_text(ev: Event) -> str:
    """The as-filed reply as one text: each reply paper in date order, then the claims as amended (markup kept)."""
    parts = [f"AS-FILED REPLY to the {ev.action_label} mailed {ev.action_date} in application {ev.app}\n"
             f"(public USPTO file wrapper; papers as in {ev.inputs}\\03_reply; text from USPTO XML or the PDF text layer)\n"]
    for p in ev.reply:
        parts.append(f"\n===== {p['date']} {p['code']} ({p['file'].name}) =====\n")
        parts.append(p["file"].read_text(encoding="utf-8", errors="replace"))
    amended = ev.inputs / "02b_claims_as_amended_marked.txt"
    if amended.is_file() and amended.stat().st_size > 200:
        parts.append(f"\n===== {ev.reply_date} CLM, claims as amended (1.121(c) markup: <s>struck</s>, "
                     f"<u>inserted</u>) =====\n")
        parts.append(amended.read_text(encoding="utf-8"))
    return "".join(parts)


def drafter_view(matter: dict) -> dict:
    """The matter as a fresh drafter may see it: no record entry dated after the action, no reply or
    next-action summary."""
    out = {k: v for k, v in matter.items() if k not in ("as_filed", "next_action")}
    if isinstance(out.get("source"), dict) and "claims_later_check" in out["source"]:
        # lane CLAIMS: the cross-check against the reply's listing reads a paper dated after the action
        out["source"] = {k: v for k, v in out["source"].items() if k != "claims_later_check"}
    out["record"] = [e for e in matter.get("record", []) if not e.get("postdates_action")]
    out["record_notes"] = [n for n in matter.get("record_notes", []) if "postdates_action" not in n] + \
        ["drafter view: the as-filed reply and the examiner's next action are left out"]
    return out


# ------------------------------------------------------------------ a cached CLI reader with a call cap
class Budget:
    """A hard cap on model subprocess calls, counted in a log file shared across runs."""

    def __init__(self, cap: int, log: str | Path):
        self.cap, self.log, self.lock = cap, Path(log), threading.Lock()

    def used(self) -> int:
        return sum(1 for _ in self.log.open(encoding="utf-8")) if self.log.is_file() else 0

    def take(self, what: str) -> None:
        with self.lock:
            if self.used() >= self.cap:
                raise RuntimeError(f"call cap of {self.cap} reached; not calling ({what})")
            with self.log.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"what": what}) + "\n")


READER_SYSTEM = ("You read a United States patent office action and answer one narrow question about it, as "
                 "instructed. Return only the JSON asked for.")


def cli_reader(model: str, cache: str | Path, budget: Budget | None = None, *, label: str = "",
               timeout: float = 900) -> Callable[[str], object]:
    """prompt -> JSON value, through ``adapters.call`` (``claude -p``, subscription, no tools); cached by the
    prompt's sha256 and the model; one retry on unparsable JSON; every subprocess call counted by ``budget``."""
    from .. import adapters
    cache = Path(cache)
    lock = threading.Lock()
    store = json.loads(cache.read_text(encoding="utf-8")) if cache.is_file() else {}

    def reader(prompt: str):
        key = hashlib.sha256(f"{model}\n{READER_SYSTEM}\n{prompt}".encode("utf-8")).hexdigest()
        with lock:
            if key in store:
                return store[key]["answer"]
        why, text = "", ""
        for attempt in (1, 2):
            if budget:
                budget.take(f"{label} {prompt[:60]!r}")
            p = prompt if attempt == 1 else prompt + adapters._RETRY.format(why=why)
            ans = adapters.call(p, model=model, system=READER_SYSTEM, role="reader", timeout=timeout)
            text = ans.text
            try:
                val = adapters.extract_json(text)
                break
            except ValueError as e:
                why = str(e)
        else:
            raise adapters.ModelOutputError(f"reader answer could not be parsed after a retry: {text[:200]!r}")
        with lock:
            store[key] = {"answer": val, "model": ans.model, "attempts": attempt, "prompt_head": prompt[:120]}
            cache.write_text(json.dumps(store, indent=1, ensure_ascii=False), encoding="utf-8")
        return val

    reader.name = f"{model} via claude -p (lane REALSET reader, {rd.SCHEMA}, {STATEMENTS_VERSION})"
    return reader


# ------------------------------------------------------------------ the load
READING_FILE = "action.reading.json"
STATEMENTS_FILE = "action.statements.json"


def _patch_refs(raw: dict, refs: list[dict], rejections: list[dict]) -> list[str]:
    """Reader names of references -> applied names (code match); each rejection's quote -> its held statement."""
    notes = []
    stmt = {r["id"]: r for r in rejections}
    for rec in raw.get("rejections", []):
        s = stmt.get(rec.get("id"))
        if s:
            rec["quote"] = s["text"]
        only = [x["name"] for x in s["refs"]] if s else []
        for key in ("mappings", "acknowledged_missing"):
            for mp in rec.get(key) or []:
                got = match_ref(mp.get("reference"), refs)
                if got is None and len(only) == 1:
                    got = only[0]
                if got is None:
                    notes.append(f"{rec.get('id')}: {key} reference {mp.get('reference')!r} matches no applied reference")
                elif got != mp.get("reference"):
                    mp["reference"] = got
    return notes


def load_event(event_dir: str | Path, out_dir: str | Path, *, reader: Callable | None = None,
               reader_name: str = "", ocr: bool = True) -> Built:
    """Build ``out_dir/matter.json`` (and matter.drafter.json, as_filed_reply.txt, next_action.txt) from one event.

    The statements read and the action reading are saved next to matter.json (``action.statements.json``,
    ``action.reading.json``) and reused on a rerun; with no saved reading and no reader, the matter has no
    rejections beyond what code can give (none) and the caveats say so.
    """
    ev = read_event(event_dir)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    claims, cancelled, clean_log = split_listing((ev.inputs / "02a_claims_as_examined.txt").read_text(encoding="utf-8"))
    refs = ref_entries(ev)
    action = ev.action_text
    # ---- lane CLAIMS: words an earlier amendment struck, out of the claims as examined (with the evidence per claim)
    layer = dict(claims)  # the listing's text layer, before
    spec_raw = (ev.inputs / "08_specification.txt").read_text(encoding="utf-8") \
        if (ev.inputs / "08_specification.txt").is_file() else ""
    claims, claims_evidence, claims_later, struck_notes = struck_words(out, ev, claims, clean_log, action, spec_raw)
    # ---- the statements of rejection
    sf = out / STATEMENTS_FILE
    if sf.is_file():
        st = json.loads(sf.read_text(encoding="utf-8"))
    elif reader:
        st = {"answer": reader(statements_question(action, refs)), "read_by": reader_name or getattr(reader, "name", "reader"),
              "question": STATEMENTS_VERSION}
        sf.write_text(json.dumps(st, indent=1, ensure_ascii=False), encoding="utf-8")
    else:
        st = None
    rejections, tail, st_dropped = hold_statements(st["answer"] if st else None, action, claims, refs)
    # ---- the action reading (existing narrow questions)
    p = event_pack(ev, claims, cancelled, rejections, tail)
    rf = out / READING_FILE
    raw = None
    if rf.is_file():
        raw = json.loads(rf.read_text(encoding="utf-8"))
    elif reader and st is not None:
        from .pack import pack_rejections
        raw = rd.read_action(reader, action, claims, pack_rejections(p), [], tail=tail)
        raw["read_by"] = (reader_name or getattr(reader, "name", "reader")) + ", not confirmed by a person"
        rf.write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
    patch_notes = _patch_refs(raw, refs, rejections) if raw else []
    held_reading, projected = project_reading(raw, layer, claims)
    built = load_pack(p, out, reading=held_reading)
    m = built.matter
    for c in m["claims"]:  # a claim that still shows signs of struck words carries them (lane CLAIMS)
        flags = (claims_evidence.get(str(c["number"])) or {}).get("flags")
        if flags:
            c["text_suspect"] = flags
    # ---- references: this source's layout
    ref_notes = []
    by_name = {r["name"]: r for r in refs}
    for e in m["references"]:
        if e["kind"] != "prior_art":
            continue
        r = by_name.get(e["short"])
        if not r or not r["text"]:
            continue
        text = (ev.inputs / r["text"]).read_text(encoding="utf-8", errors="replace")
        e["passages"], notes = reference_passages_event(text, r["kind"] or "", claims_issued=False)
        e["citation"] = r["label"]
        e["source_kind"] = r["kind"]
        e["text_source"] = r["source"] or ["as in the event folder"]
        if r["kind"] == "foreign":
            e["language"] = None
            notes.append("a foreign document: the text is the file-wrapper copy as in the event folder (language "
                         "and translation status not recorded)")
        pub_notes = use_publication_text(out, e, r["number"]) if r["kind"] == "publication" else \
            use_patent_text(out, e, r["number"]) if r["kind"] == "patent" else None
        if pub_notes is not None:
            notes = pub_notes
        ref_notes += [f"{e['short']}: {n}" for n in notes]
    for r in refs:
        if not r["text"]:
            ref_notes.append(f"{r['name']} ({r['number']}): {r['status']}; no text, nothing about it can be checked")
    # ---- specification
    spec_text = (ev.inputs / "08_specification.txt").read_text(encoding="utf-8") if "spec" in p.files else ""
    sp = sections(spec_text.replace("=== ABSTRACT (as filed)", "=== ABST (as filed)"))
    if sp.get("ABST"):
        m["spec"]["passages"].setdefault("abstract", re.sub(r"\s+", " ", sp["ABST"]).strip())
    m["spec"]["citation"] = f"Specification of {ev.app} as filed"
    figs, fig_stats, fig_notes = drawing_index(ev, out, ocr=ocr)
    m["spec"]["figures"] = figs
    m["spec"]["figure_sheets"] = fig_stats.get("sheets", 0)
    # ---- final: the document code is structured; the reading's answer is compared, not used
    reading_final = (built.matter.get("final") if raw else None)
    m["final"] = ev.action_code == "CTFR"
    # ---- record
    ref_ids = {e["short"]: e["id"] for e in m["references"] if e["kind"] == "prior_art"}
    record, rec_notes, summary = event_record(ev, out, claims, ref_ids, claim_statuses(clean_log))
    m["record"], m["record_notes"] = record, rec_notes
    m["as_filed"], m["next_action"] = summary["reply"], summary["next_action"]
    reply_text = as_filed_text(ev)
    write_atomic(out / "as_filed_reply.txt", reply_text)
    m["as_filed"]["sha256"] = _text_sha(reply_text)
    if ev.next_action_file:
        write_atomic(out / "next_action.txt", ev.next_action_file.read_bytes())
    # ---- provenance, who read what, caveats
    files = {"action": ev.inputs / "01_office_action_N.txt", "claims_examined": ev.inputs / "02a_claims_as_examined.txt",
             "spec": ev.inputs / "08_specification.txt", "drawings": ev.inputs / "09_drawings.pdf",
             "metadata": ev.inputs / "07_metadata.json", "applied_references": ev.inputs / "applied_references.json"}
    files.update({f"ref:{r['name']}": ev.inputs / r["text"] for r in refs if r["text"]})
    files.update({f"ref:{r['name']}:publication": out / "refs" / f"{r['number']}{PUBLICATION_SUFFIX}" for r in refs
                  if (out / "refs" / f"{r['number']}{PUBLICATION_SUFFIX}").is_file()})
    for suffix, tag in ((".patent.txt", "patent"), (".grant.txt", "grant")):  # lane CLAIMS
        files.update({f"ref:{r['name']}:{tag}": out / "refs" / f"{r['number']}{suffix}" for r in refs
                      if (out / "refs" / f"{r['number']}{suffix}").is_file()})
    if ev.next_action_file:
        files["next_action"] = ev.next_action_file
    r0p = ev.dir.parent.parent / "baseline_inputs" / ev.id / "r0.json"
    if r0p.is_file():
        files["r0_read"] = r0p
    m["source"] = {"event": str(ev.dir), "event_id": ev.id, "loader": LOADER,
                   "files": {k: {"path": str(v), "sha256": sha256(v)} for k, v in files.items() if v.is_file()},
                   "statements": ({"file": STATEMENTS_FILE, "read_by": st.get("read_by"), "dropped_by_code": st_dropped}
                                  if st else None),
                   "reading": ({"file": READING_FILE, "read_by": raw.get("read_by"),
                                "sha256": hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest(),
                                "dropped_by_code": built.dropped} if raw is not None else None),
                   "claims_cleaning": {str(k): v for k, v in clean_log.items()},
                   "claims_evidence": claims_evidence,
                   "claims_later_check": claims_later}
    if (out / cm.MARKED_FILE).is_file():
        m["source"]["files"]["claims_examined_marked"] = {"path": cm.MARKED_FILE, "sha256": sha256(out / cm.MARKED_FILE)}
        meta_f = out / cm.MARKED_META
        if meta_f.is_file():
            m["source"]["claims_marked_source"] = json.loads(meta_f.read_text(encoding="utf-8"))
    for k, v in m["source"]["files"].items():  # the case folder's own files: relative to it, wherever it was loaded
        if k.endswith((":publication", ":patent", ":grant")):
            v["path"] = f"refs/{Path(v['path']).name}"
    m["note"] = (f"A real office action ({ev.action_label}, mailed {ev.action_date}, art unit "
                 f"{ev.metadata.get('groupArtUnitNumber')}) with the reply actually filed and the examiner's next action, "
                 f"loaded by {LOADER} from public USPTO file-wrapper material (empirics event {ev.dir.parent.name}/{ev.id}).")
    m["read_by"] = event_read_by(ev, st, raw)
    cross = r0_cross_check(ev, rejections)
    col_notes = colline_for(out, m)  # lane CLAIMS: column:line pinpoints of granted patents, as candidates
    keep = [c for c in m["caveats"] if not c.startswith(("SOURCE:", "CLAIMS:", "MAPPINGS:", "PASSAGES:", "DATES:",
                                                          "NO ELEMENT TABLE"))]
    m["caveats"] = event_caveats(ev, st, raw, clean_log, fig_stats) + keep + \
        [f"STATEMENTS: {x}" for x in st_dropped] + [f"READING: {x}" for x in patch_notes] + \
        [f"REFERENCES: {x}" for x in ref_notes] + [f"FIGURES: {x}" for x in fig_notes] + \
        [f"CROSS-CHECK: {x}" for x in cross] + [f"PINPOINTS: {x}" for x in pinpoint_caveats(m)] + \
        [f"PINPOINTS: {x}" for x in col_notes] + \
        [f"CLAIMS: {x}" for x in struck_notes + projected] + claims_caveats(claims_evidence)
    if raw is not None and reading_final is not None and bool(reading_final) != m["final"]:
        m["caveats"].append(f"FINAL: the document code is {ev.action_code}; the reading said final={reading_final}. "
                            f"The code is used.")
    built.stats["passages"] = {e["id"]: len(e.get("passages", {})) for e in m["references"]} | \
        {"spec": len(m["spec"]["passages"])}
    built.stats["figures"] = fig_stats
    built.stats["cross_check"] = cross
    built.stats["statements_dropped"] = st_dropped
    write_atomic(out / "matter.json", json.dumps(m, indent=1, ensure_ascii=False))
    write_atomic(out / "matter.drafter.json", json.dumps(drafter_view(m), indent=1, ensure_ascii=False))
    return built


_COL_LINE = re.compile(r"\b(?:col(?:umn|s?\.)?\s*\d+|\d+\s*:\s*\d+)", re.I)


def pinpoint_caveats(m: dict) -> list[str]:
    """Lane RECFIX D1: the examiner's pinpoints the loaded texts cannot read, per reference, in plain words with what
    would be needed: a column:line place on a text not keyed by column and line (a granted patent held as its
    application as filed); a claim of a patent whose issued claims are not loaded; a reference numeral ("item 20"),
    which names a part, not a passage. Code only (the pinpoint's form and the index's keys)."""
    refs = {e["id"]: e for e in m.get("references", []) if e.get("kind") == "prior_art"}
    found: dict = {}
    for r in m.get("rejections", []):
        for mp in r.get("mappings", []):
            e = refs.get(mp.get("reference"))
            if e is None or mp.get("acknowledged_missing"):
                continue
            keys = list(e.get("passages") or {})
            for w in [mp.get("where") or ""] + [f.get("where") or "" for f in mp.get("features") or []]:
                w = w.strip()
                if not w:
                    continue
                kind = ("col" if _COL_LINE.match(w) and not any(re.fullmatch(r"\d+:\d+.*", k) for k in keys) else
                        "claim" if re.match(r"(?:claims?|cls?\.)\s*\d+", w, re.I) and e.get("source_kind") == "patent"
                        and not any(k.startswith("claim ") for k in keys) else
                        "item" if item_numerals(w) else None)
                if kind:
                    got = found.setdefault((e["id"], kind), {})
                    got.setdefault(w, [])
                    if mp["element"] not in got[w]:
                        got[w].append(mp["element"])
    out = []
    for (rid, kind), places in found.items():
        e = refs[rid]
        name = f"{e.get('short')} ({e.get('number') or e.get('citation')})"
        listed = "; ".join(f"{w!r} for {', '.join(els)}" for w, els in places.items())
        patent = e.get("source_kind") == "patent" and not str(e.get("text_file", "")).endswith(".patent.txt")
        held = ("a granted patent held as its application as filed, keyed by paragraph" if patent
                else "keyed by paragraph" if any(k.startswith("[") for k in e.get("passages") or {}) else "")
        if kind == "col" and e.get("colline"):  # lane CLAIMS: the grant's description is held; places are estimated
            cl = e["colline"]
            out.append(f"{name}, keyed by the paragraphs of {(e.get('grant') or {}).get('paragraphs')}: the action cites "
                       f"it by column and line ({listed}). The grant's printed columns and lines are not in the record; "
                       f"the place is estimated from the grant's description as candidate paragraphs (colline), "
                       + ("calibrated by the examiner's quoted words; candidates only, a quotation cited there is never "
                          "verified at its place." if cl.get("calibrated") else
                          "but the estimate could NOT be calibrated (no place where the examiner's words quote the "
                          "patent next to a column:line cite), so it is offered to no check: the pinpoint stays "
                          "unresolvable and a quotation cited there is never verified at its place. Needed for more: "
                          "the grant's printed text with its column and line numbers (its PDF)."))
        elif kind == "col":
            out.append(f"{name}, {held or 'not keyed by column and line'}: the action cites it by column and line "
                       f"({listed}). Those places cannot be read in this text, and a quotation cited to one is never "
                       f"verified at its place. Needed: the granted patent's printed text with its column and line "
                       f"numbers (or its PDF), loaded with column:line keys.")
        elif kind == "claim":
            out.append(f"{name}: the action cites its claims ({listed}), but the text held is the application as filed, "
                       f"whose claims are not the issued claims, so no 'claim N' key exists. Needed: the issued claims "
                       f"of the patent, loaded as 'claim N' keys.")
        else:
            out.append(f"{name}: the action cites reference numerals as places ({listed}). A numeral names a part, not "
                       f"a passage: code offers the paragraphs that name it as candidates to a same-passage question, "
                       f"never as the place"
                       + ("; no drawing of this reference is in the record" if not e.get("figures") else "") + ".")
    return out


def event_read_by(ev: Event, st, raw) -> dict:
    rdg = f"{raw.get('read_by')} ({READING_FILE})" if raw else None
    stm = f"{st.get('read_by')} ({STATEMENTS_FILE}, {STATEMENTS_VERSION}), held by code" if st else None
    r0 = ("model read: nx_expred R0 read of the action (data/baseline_inputs/<id>/r0.json), not confirmed by a "
          "person") if ev.r0 else None
    return {
        "claims.text": "code: 02a_claims_as_examined.txt (USPTO XML), split and cleaned by code; struck words removed "
                       "by code from the listing's marked ST.96 document where the case folder holds it (lane CLAIMS, "
                       "source.claims_evidence)",
        "claims.depends_on": "code: lexpile.patentprosecution.officeaction.parse.depends_on",
        "claims.elements": "code: verbatim slices cut where the reading's mappings cut them; leftover claim words cut "
                           "by code; claims with no mapping cut mechanically",
        "claims.status": " + ".join(x for x in (r0, rdg) if x) or "none",
        "rejections.ground/statute/claims/references": stm or "none",
        "rejections.statement": stm or "none",
        "rejections.mappings": rdg,
        "rejections.rationale/builds_on/by_reference/items/acknowledged": rdg,
        "final": f"code: the action's document code ({ev.action_code})",
        "interpretations/prior_rounds/not_expressible": rdg,
        "oa_page": "none: the action text (USPTO XML) has no page numbers",
        "references.passages/spec.passages": "code (lexpile.patentprosecution.officeaction.load.event) over the event folder's texts",
        "spec.figures": "code: sheets rendered from 09_drawings.pdf; labels by local Tesseract OCR",
        "record": "code: event folder papers (05_earlier, 03_reply, 02b) and the next action, with sha256",
    }


def event_caveats(ev: Event, st, raw, clean_log, fig_stats) -> list[str]:
    n_img = len(re.findall(r"media_image\d+\.png", ev.action_text))
    out = [
        f"SOURCE: public USPTO file-wrapper material as collected by the empirics seat (event {ev.dir.parent.name}/"
        f"{ev.id}, {ev.dir}; read-only). The action text is USPTO XML flattened to one line: no page numbers, so no "
        f"oa_page anywhere" + (f"; {n_img} inline images (formulas or tables) appear only as 'media_image' "
                                f"placeholders" if n_img else "") + ". Nothing was checked against the PDF.",
        f"CLAIMS: the CLM listing the action examined (02a, USPTO XML), split by code. Status labels, page furniture "
        f"and unambiguous 1.121 markings (double-bracket deletions, stray underline markers) were removed by code from "
        f"{len(clean_log)} claims (listed in source.claims_cleaning; each claim's status identifier is kept on the "
        f"record's claims-examined passage); a running header the patterns do not know would remain inside a claim's "
        f"text. The listing's text cannot show strike-through: where the case folder holds the listing's own marked "
        f"ST.96 document ({cm.MARKED_FILE}) the struck words are removed from it by code, otherwise reconstructed "
        f"only where the action's quotation decides it; each claim's evidence is in source.claims_evidence, and a "
        f"claim that still shows signs of struck words is named below (SUSPECTED STRUCK WORDS).",
        "ELEMENTS AND MAPPINGS: there is no element table. Elements are cut where the reading's mappings cut the claims "
        "(one 'mappings' question per art rejection, every element held to the claim's words); the rest is cut by code.",
        "REJECTIONS: the list (ground, statute, claims, references, statement) comes from one narrow statements "
        "question held by code to the action's words, cross-checked against the empirics seat's own R0 read; any "
        "disagreement is listed under CROSS-CHECK.",
        "REFERENCES: texts are the references' applications as filed (USPTO XML) or OCR of a full-document copy. "
        "[NNNN] keys are the numbers printed in that text, which usually but not always match the publication's; "
        "patents have no column:line keys, so the examiner's col:line pinpoints cannot be resolved; a patent's claims "
        "in the text are as filed, so no 'claim N' keys for patents. Publication dates are not loaded.",
        "DATES: the record gives the filing and effective filing dates in 07_metadata.json; reference dates are not "
        "loaded, so the audit cannot check prior-art status.",
        f"FIGURES: {fig_stats.get('sheets', 0)} application drawing sheets rendered from the PDF; figure labels by local "
        f"OCR ({fig_stats.get('figures', 0)} figures indexed, sheets with no label: {fig_stats.get('unassigned', [])}); "
        f"no sheet inventory, no numerals read. References have no drawings here.",
        "RECORD: the as-filed reply and the examiner's next action are record entries dated after the action "
        "(postdates_action); matter.drafter.json leaves them out for a fresh drafter. as_filed_reply.txt and "
        "next_action.txt sit beside matter.json: do not hand this folder to a drafter as is.",
        "parse_confirmed_by is null: no person has confirmed this reading of the action.",
    ]
    if st is None:
        out.append("NO STATEMENTS READ: no reader was given, so no rejection is loaded.")
    return out
