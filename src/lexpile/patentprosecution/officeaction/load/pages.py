"""Which page of the office action a quotation is on.

The pack keeps the action twice: ``oa.txt`` (clean body text, no page breaks)
and ``oa-pages.txt`` (every PDF page, read by OCR, marked "[PDF page N]").
The action's own page number is printed in each body page's running header
("Application/Control Number: 19/082,775 Page 2"). A quotation is placed by
finding runs of its words on an OCR page, so a few OCR errors do not lose it.
"""
from __future__ import annotations

import re

from ..model import normalize

_PDF = re.compile(r"^\[PDF page (\d+)\]\s*$", re.M)
_RUNNING = re.compile(r"Application/Control Number:[^\n]*?Page\s+(\d+)")


def split_pages(text: str) -> dict[str, str]:
    """{action page number: page text}. Pages before the body (forms) are keyed "form N"."""
    parts = _PDF.split(text)
    out: dict[str, str] = {}
    for num, body in zip(parts[1::2], parts[2::2]):
        m = _RUNNING.search(body)
        key = m[1] if m else ("1" if re.search(r"DETAILED ACTION", body) else f"form {num}")
        if key in out:
            key = f"{key} (pdf {num})"
        out[key] = body.strip()
    return out


def _flat(s: str) -> str:
    s = re.sub(r"-\n(?=[a-z])", "", s)  # words broken at the end of an OCR line
    return normalize(s)


class PageFinder:
    def __init__(self, pages_text: str | None):
        self.pages = {k: _flat(v) for k, v in split_pages(pages_text).items()
                      if not k.startswith("form ")} if pages_text else {}  # forms are not the action's pages

    def find(self, quote: str, window: int = 6) -> str:
        """The page (or "2-3") a quotation starts and ends on; "" if it cannot be placed."""
        if not self.pages or not quote:
            return ""
        words = normalize(quote).split()
        if len(words) < window:
            window = max(1, len(words))

        def page_of(seq):
            for i in range(0, max(1, len(seq) - window + 1)):
                probe = " ".join(seq[i:i + window])
                for k, v in self.pages.items():
                    if probe in v:
                        return k
            return ""
        first = page_of(words[:window * 4])
        last = page_of(words[-window * 4:]) if len(words) > window * 4 else first
        if first and last and first != last:
            return f"{first}-{last}"
        return first or last
