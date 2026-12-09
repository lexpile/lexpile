"""Passage indexes: pinpoint -> the text at that pinpoint.

A quotation can then be checked AT its pinpoint, not merely somewhere in the
document. Keys are written the way a response cites them:

- "[0034]"            a paragraph of a publication (or of a specification that prints them)
- "claim 3"           a claim of a reference (needed for double patenting)
- "abstract"
- "p. 5"              a page of the specification as filed
- "p. 5, l. 12"       one line of that page

The source files are the pipeline's own text captures, whose layout is fixed
(paragraph markers "[NNNN]", a "Claims ( N )" block, "p.P l.L | words" lines),
so reading them is mechanics. A range ("[0103]-[0104]", "p. 5, ll. 3-8") is
not a key: it has to be resolved by whoever checks the quotation.
"""
from __future__ import annotations

import re

from .pack import split_claims

_MARK = re.compile(r"\[(\d{4,5})\]")
_HEADING = re.compile(r"\n\s*(?:[A-Z][A-Z0-9 ,;:()/&'-]{3,}|=== .* ===|Claims \( ?\d+ ?\)[^\n]*)\s*(?:\n|$)")


def paragraphs(text: str) -> dict[str, str]:
    """Paragraph markers in order -> the paragraph's text.

    Markers must rise; one that does not (a cross-reference such as "see [0012]"
    inside a later paragraph) is treated as text.
    """
    marks, last = [], None
    for m in _MARK.finditer(text):
        n = int(m[1])
        if m.start() > 0 and text[m.start() - 1] not in "\n ":
            continue
        # paragraphs run in sequence; a marker far ahead or behind is a cross-reference
        if last is None or last < n <= last + 3:
            marks.append(m)
            last = n
    out: dict[str, str] = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        seg = text[m.end():end]
        h = _HEADING.search(seg)
        if h:
            seg = seg[:h.start()]
        seg = re.sub(r"\s+", " ", seg).strip()
        if seg:
            out[f"[{m[1]}]"] = seg
    return out


def claims_block(text: str) -> dict[str, str]:
    """'claim N' -> text, from a reference capture's claims block."""
    m = re.search(r"Claims \( ?\d+ ?\)|^=== CLAIMS ===|^CLAIMS\s*$", text, re.M)
    if not m:
        return {}
    block = text[m.end():]
    block = re.sub(r"^.*?(?:What is claimed(?: is)?:)", "", block, count=1, flags=re.S)
    return {f"claim {n}": t for n, t in split_claims(block).items()}


def abstract(text: str) -> dict[str, str]:
    m = re.search(r"^(?:=== ABSTRACT ===|ABSTRACT)\s*\n(?:Abstract\s+)?(.+?)(?:\n\s*\n|\n===|$)", text, re.M | re.S)
    return {"abstract": re.sub(r"\s+", " ", m[1]).strip()} if m else {}


def reference_passages(text: str, cache: dict | None = None) -> dict[str, str]:
    """Index a prior-art reference's captured text.

    The cache's structured paragraph list and claims are used when present;
    each entry is kept only if its words are in the text file, so the index
    never holds words the copied text does not.
    """
    from ..model import normalize

    flat = normalize(text)
    out: dict[str, str] = {}
    out.update(abstract(text))
    paras = paragraphs(text)
    if cache and cache.get("description"):
        for p in cache["description"]:
            label, words = p.get("label"), p.get("text", "")
            if label and words and normalize(words) in flat:
                paras.setdefault(label, words)
    out.update(paras)
    cl = claims_block(text)
    if cache and cache.get("claims"):
        for c in cache["claims"]:
            key = f"claim {c['num']}"
            if key not in cl and normalize(c.get("text", "")) in flat:
                cl[key] = c["text"]
    out.update(cl)
    return out


_PL = re.compile(r"^p\.(\d+) l\.(\d+) \| ?(.*)$")


def spec_passages(spec_text: str, pageline: str | None) -> dict[str, str]:
    """The specification: printed paragraph numbers (if any), pages and lines as filed."""
    out = paragraphs(spec_text)
    if pageline:
        pages: dict[str, list[str]] = {}
        for line in pageline.splitlines():
            m = _PL.match(line)
            if m:
                out[f"p. {m[1]}, l. {m[2]}"] = m[3].strip()
                pages.setdefault(m[1], []).append(m[3].strip())
        for pg, lines in pages.items():
            out[f"p. {pg}"] = " ".join(lines)
    return out
