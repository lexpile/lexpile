"""Split claim text into elements.

``parse(text)`` cuts one claim at its semicolons and "wherein" clauses. Every
element it returns is a verbatim slice of the claim, so nothing is invented.
The cut is mechanical: it does not know which words the examiner will treat as
one limitation, and a long clause may need cutting further by hand.

A model can do the cutting instead: pass ``splitter``, a function that takes
the claim text and returns a list of strings. Code then checks that each string
is the claim's exact wording, and ``coverage`` reports what was left out.
"""
from __future__ import annotations

import re
from typing import Callable

from .errors import PatentsError
from .model import Claim, Element

_DEPENDS = re.compile(r"\b(?:of|in|to|according to|as claimed in|as recited in|as in)\s+claim\s+(\d+)", re.I)
_TRANSITION = re.compile(r"\b(?:comprising|comprises|consisting essentially of|consisting of|including|"
                         r"characterized in that|the steps of)\s*:?", re.I)
_LABELS = "abcdefghijklmnopqrstuvwxyz"


class NotClaimWording(PatentsError):
    """An element is not the exact words of the claim."""


def depends_on(text: str) -> int | None:
    """The claim a dependent claim refers to, read from its opening words."""
    head = text.split(",")[0] if "," in text else text[:120]
    m = _DEPENDS.search(head)
    return int(m[1]) if m else None


def _label(i: int) -> str:
    return _LABELS[i] if i < 26 else _LABELS[i // 26 - 1] + _LABELS[i % 26]


def _split(text: str) -> list[str]:
    body = text.strip().rstrip(".").strip()
    parent = depends_on(body)
    if parent is not None and "," in body:
        body = body.split(",", 1)[1]  # drop "The container of claim 1,"
    else:
        m = _TRANSITION.search(body)
        if m:
            body = body[m.end():]  # drop the preamble and transition
    parts = re.split(r";", body)
    out: list[str] = []
    for part in parts:
        # a dependent claim may add several things: "wherein A, and wherein B"
        for piece in re.split(r",?\s+and\s+(?=wherein\b|further\b)", part):
            piece = piece.strip()
            piece = re.sub(r"^(?:and|wherein|further comprising|further including|further)\s+", "", piece, flags=re.I)
            piece = re.sub(r"^(?:wherein|comprising)\s+", "", piece, flags=re.I).strip(" ,:")
            if piece:
                out.append(piece)
    return out


def parse(text: str, number: int = 0, splitter: Callable[[str], list[str]] | None = None) -> list[Element]:
    """Elements of one claim. Each must be the claim's exact wording."""
    pieces = splitter(text) if splitter else _split(text)
    flat = re.sub(r"\s+", " ", text).lower()
    elements = []
    for i, piece in enumerate(pieces):
        piece = re.sub(r"\s+", " ", piece).strip()
        if piece.lower() not in flat:
            raise NotClaimWording(f"claim {number or '?'}: “{piece}” is not the wording of the claim")
        elements.append(Element(number, _label(i), piece))
    return elements


def coverage(text: str, elements: list[Element]) -> list[str]:
    """The stretches of claim text that no element covers (preamble included)."""
    flat = re.sub(r"\s+", " ", text).strip()
    taken = [False] * len(flat)
    low = flat.lower()
    for e in elements:
        at = low.find(e.text.lower())
        if at >= 0:
            taken[at:at + len(e.text)] = [True] * len(e.text)
    out, cur = [], ""
    for ch, used in zip(flat, taken):
        if used:
            if cur.strip(" ;,.:"):
                out.append(cur.strip(" ;,.:"))
            cur = ""
        else:
            cur += ch
    if cur.strip(" ;,.:"):
        out.append(cur.strip(" ;,.:"))
    return [o for o in out if o.lower() not in ("and", "wherein")]


def parse_claims(text: str, splitter: Callable[[str], list[str]] | None = None) -> dict[int, Claim]:
    """A numbered claim set ("1. A container ... 2. The container of claim 1 ...")."""
    chunks = re.split(r"(?m)^\s*(\d+)\s*[.)]\s+", text.strip())
    claims: dict[int, Claim] = {}
    for num, body in zip(chunks[1::2], chunks[2::2]):
        n = int(num)
        body = re.sub(r"\s+", " ", body).strip()
        c = Claim(n, body, depends_on(body))
        c.elements = parse(body, n, splitter)
        claims[n] = c
    return claims
