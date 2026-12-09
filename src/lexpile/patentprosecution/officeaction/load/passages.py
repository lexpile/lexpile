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
_CAPS_TAIL = re.compile(r"(?:(?<=\s)|^)(?:[A-Z][A-Z0-9-]+\s+){1,7}[A-Z][A-Z0-9-]+$")
_HEADING = re.compile(r"\n\s*(?:[A-Z][A-Z0-9 ,;:()/&'-]{3,}|=== .* ===|Claims \( ?\d+ ?\)[^\n]*)\s*(?:\n|$)")


def paragraphs(text: str) -> dict[str, str]:
    """Paragraph markers in order -> the paragraph's text.

    Markers must rise; one that does not (a cross-reference such as "see [0012]"
    inside a later paragraph) is treated as text. Lane RECFIX (real_18792139: the filed text runs [0035], [0054] ...
    [00121], [0036] ... [00121], so [0035] swallowed 57,475 characters): a marker that jumps is still a paragraph
    mark when it starts a paragraph (after a sentence end or a line break) and the next two markers, each also starting
    a paragraph, are its next two numbers. A number met twice keeps its first paragraph.
    """
    every = [m for m in _MARK.finditer(text) if m.start() == 0 or text[m.start() - 1] in "\n "]

    def at_start(m) -> bool:
        before = text[:m.start()].rstrip(" \t")
        before = _CAPS_TAIL.sub("", before).rstrip(" \t")  # a run-in heading ("DESCRIPTION OF DRAWINGS [0036]")
        return not before or before[-1] in "\n.:;!?)\"\u201d"

    def starts_run(i: int) -> bool:
        n = int(every[i][1])
        nxt = every[i + 1:i + 3]
        return len(nxt) == 2 and all(at_start(x) and int(x[1]) == n + k + 1 for k, x in enumerate(nxt)) \
            and at_start(every[i])

    marks, last, restarts = [], None, set()
    for i, m in enumerate(every):
        n = int(m[1])
        # paragraphs run in sequence; a marker far ahead or behind is a cross-reference, unless a run starts there
        if last is None or last < n <= last + 3:
            marks.append(m)
            last = n
        elif starts_run(i):
            marks.append(m)
            restarts.add(len(marks) - 1)
            last = n
    out: dict[str, str] = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        seg = text[m.end():end]
        h = _HEADING.search(seg)
        if h:
            seg = seg[:h.start()]
        seg = re.sub(r"\s+", " ", seg).strip()
        if i + 1 in restarts:  # the run-in heading before a restarted run is not this paragraph's text
            seg = _CAPS_TAIL.sub("", seg).strip()
        if seg:
            out.setdefault(f"[{m[1]}]", seg)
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
