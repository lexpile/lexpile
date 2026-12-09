"""Resolvers: run the mechanical checks on support links (SPEC §5.3).

A resolver looks at one support link and answers up to four questions, each
pass | fail | na | unresolved:

    exists     does the source exist?
    identity   does the citation name the source it points to?
    locator    does the pinpoint exist in the source?
    quote      do the quoted words appear there?

Resolvers never judge whether a source *supports* a sentence. That is the judgment tier.

Two resolvers ship here:

- TextResolver: checks quotes and page pinpoints against a plain-text copy of the source that
  you supply. It works for any kind of source in any domain.
- CaseLawResolver: parses a US case citation with eyecite and looks it up on CourtListener.
"""

from __future__ import annotations

import copy
import json
import os
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

CHECKS = ("exists", "identity", "locator", "quote")
MECHANICAL = {"unchecked", "unresolved", "verified", "failed"}
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


@dataclass
class Result:
    checks: dict = field(default_factory=dict)
    note: str = ""
    quote_context: dict | None = None

    @property
    def status(self) -> str:
        values = set(self.checks.values())
        return "failed" if "fail" in values else "unresolved" if "unresolved" in values else "verified"


class Resolver:
    """Base class. `check` returns a Result, or None if this resolver has nothing to say
    about the source (so the next resolver is tried)."""

    name = "resolver"

    def check(self, source: dict, link: dict, sentence: dict) -> Result | None:  # pragma: no cover
        raise NotImplementedError


# --- text matching ------------------------------------------------------------

_QUOTES = {"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "′": "'", "″": '"'}
_DASHES = {"‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-"}
_TRANSLATE = str.maketrans({**_QUOTES, **_DASHES, "­": None, " ": " "})
_ELLIPSIS = re.compile(r"\s*(?:…|\.\s?\.\s?\.(?:\s?\.)?)\s*")
_BRACKET = re.compile(r"\[[^\]]*\]")


def normalize(text: str) -> str:
    """Fold differences that are typographic, not textual: curly quotes, dash variants,
    soft hyphens, non-breaking spaces, runs of whitespace."""
    text = unicodedata.normalize("NFKC", text).translate(_TRANSLATE)
    return re.sub(r"\s+", " ", text).strip()


def find_quote(quote: str, text: str) -> tuple[int, int] | None:
    """Find `quote` in `text`, both normalized. Returns (start, end) in the normalized text.

    Draft quotation rules (QUESTIONS Q9):
    - an ellipsis splits the quote into fragments that must appear in order;
    - a bracketed alteration such as [the] or [A] stands for up to 80 characters of the source;
    - everything else must match exactly, including capitalization and final punctuation.
    """
    hay = normalize(text)
    fragments = [f for f in _ELLIPSIS.split(normalize(quote)) if f]
    if not fragments:
        return None
    start, pos = None, 0
    for frag in fragments:
        parts = [re.escape(p) for p in _BRACKET.split(frag)]
        if not any(parts):
            continue
        pattern = r".{0,80}?".join(parts)
        m = re.compile(pattern, re.S).search(hay, pos)
        if m is None:
            return None
        if start is None:
            start = m.start()
        pos = m.end()
    return None if start is None else (start, pos)


_PAGE_MARK = re.compile(r"\[?\*{1,2}(\d{1,5})\]?|\[(?:Page|p\.)\s*(\d{1,5})\]", re.I)
_PARA_MARK = re.compile(r"\[(\d{4})\]")


def page_spans(norm_text: str) -> dict[str, tuple[int, int]]:
    """Map page number -> (start, end) in normalized text, from star pagination (*631, [*631])
    or [Page 631] markers. Empty if the text carries no page markers."""
    marks = [(m.start(), m.end(), m.group(1) or m.group(2)) for m in _PAGE_MARK.finditer(norm_text)]
    spans: dict[str, tuple[int, int]] = {}
    for i, (_, end, page) in enumerate(marks):
        nxt = marks[i + 1][0] if i + 1 < len(marks) else len(norm_text)
        spans.setdefault(page, (end, nxt))
    return spans


class TextResolver(Resolver):
    """Check links against plain-text copies of sources, one file per source:
    `<directory>/<source id>.txt`. Only that directory is ever read."""

    name = "text-resolver"

    def __init__(self, directory: str | Path | None = None, texts: dict | None = None):
        self.directory = Path(directory) if directory else None
        self.texts = dict(texts or {})

    def text_for(self, source_id: str) -> str | None:
        if source_id in self.texts:
            return self.texts[source_id]
        if self.directory and _SAFE_ID.match(source_id):
            path = self.directory / f"{source_id}.txt"
            if path.is_file():
                return path.read_text("utf-8", errors="replace")
        return None

    def check(self, source: dict, link: dict, sentence: dict) -> Result | None:
        raw = self.text_for(source["id"])
        if raw is None:
            return None
        text = normalize(raw)
        checks = {"exists": "pass" if text else "fail", "identity": "na", "locator": "na", "quote": "na"}
        notes, context = [], None
        if link.get("whole_source"):
            return Result(checks, "source text is present; a whole-source claim has no pinpoint to check")

        found = None
        if "quote" in link:
            found = find_quote(link["quote"], text)
            checks["quote"] = "pass" if found else "fail"
            if found:
                context = {"prefix": text[max(0, found[0] - 40):found[0]], "suffix": text[found[1]:found[1] + 40]}
            else:
                notes.append("the quoted words were not found in the source text")

        locator = link.get("locator")
        if locator:
            scheme = locator["scheme"]
            if scheme == "page":
                spans = page_spans(text)
                page = str(locator["page"]).split("-")[0].split("–")[0].strip()
                if not spans:
                    checks["locator"] = "unresolved"
                    notes.append("the source text has no page markers, so the page pinpoint cannot be checked")
                elif page not in spans:
                    checks["locator"] = "fail"
                    notes.append(f"page {page} is not among the pages marked in the source text")
                elif found and not (spans[page][0] <= found[0] < spans[page][1]):
                    checks["locator"] = "fail"
                    actual = next((p for p, (a, b) in spans.items() if a <= found[0] < b), "an unmarked page")
                    notes.append(f"the quote is on page {actual}, not page {page}")
                else:
                    checks["locator"] = "pass"
            elif scheme == "paragraph":
                paras = set(_PARA_MARK.findall(text))
                want = re.sub(r"\D", "", str(locator["para"])).zfill(4)
                if not paras:
                    checks["locator"] = "unresolved"
                    notes.append("the source text has no [0000]-style paragraph numbers")
                else:
                    checks["locator"] = "pass" if want in paras else "fail"
            elif scheme in ("col-line", "section"):
                checks["locator"] = "unresolved"
                notes.append(f"a {scheme} pinpoint cannot be checked from plain text")
        return Result(checks, "; ".join(notes), context)


# --- case law -----------------------------------------------------------------

_NAME_NOISE = {"v", "vs", "the", "of", "and", "in", "re", "ex", "rel", "inc", "co", "corp", "ltd", "llc",
               "company", "corporation", "incorporated", "et", "al"}


def _name_tokens(name: str | None) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", (name or "").lower())
    return [t for t in tokens if t not in _NAME_NOISE and len(t) > 1]


def names_match(cited_party: str | None, case_name: str) -> bool | None:
    """Does the first distinctive word of a cited party appear in the case name?
    Abbreviations match their expansions by prefix (Bros. ~ Brothers, Cal. ~ California).
    None if the citation carried no party name to compare."""
    cited = _name_tokens(cited_party)
    if not cited:
        return None
    actual = _name_tokens(case_name)
    first = cited[0]
    return any(a.startswith(first) or first.startswith(a) for a in actual if min(len(a), len(first)) >= 3)


class CourtListenerClient:
    """Minimal client for CourtListener's citation-lookup API (v4).

    POST https://www.courtlistener.com/api/rest/v4/citation-lookup/ with form fields
    volume, reporter, page and header `Authorization: Token <token>`. The response is a list;
    each item has `status` (200 found, 404 valid but not in CourtListener, 400 reporter not
    recognized, 300 more than one match, 429 not looked up) and `clusters` (each with at
    least `case_name`). See https://wiki.free.law/c/courtlistener/help/api/rest/v4/citation-lookup
    """

    URL = "https://www.courtlistener.com/api/rest/v4/citation-lookup/"

    def __init__(self, token: str | None = None, post=None, timeout: float = 20.0):
        self.token = token or os.environ.get("COURTLISTENER_API_TOKEN")
        self._post = post or self._http_post
        self.timeout = timeout

    def _http_post(self, url: str, fields: dict, headers: dict) -> list:
        data = urllib.parse.urlencode(fields).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310 (fixed https URL)
            return json.loads(resp.read().decode("utf-8"))

    def lookup(self, volume: str, reporter: str, page: str) -> dict | None:
        """One citation's lookup item, or None if the service could not be reached."""
        headers = {"Authorization": f"Token {self.token}"} if self.token else {}
        try:
            items = self._post(self.URL, {"volume": volume, "reporter": reporter, "page": page}, headers)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            return None
        if isinstance(items, list) and items:
            return items[0]
        return None


class CaseLawResolver(Resolver):
    """US case citations: parse with eyecite, look up on CourtListener.

    Without a plain-text copy of the opinion, the pinpoint and the quote cannot be checked,
    so they are reported `unresolved` and the link does not reach `verified`. Pass a
    TextResolver as `texts` to check them against opinion text you supply.
    """

    name = "caselaw-resolver"

    def __init__(self, client: CourtListenerClient | None = None, texts: TextResolver | None = None,
                 kinds=("case",)):
        self.client = client
        self.texts = texts
        self.kinds = set(kinds)

    @staticmethod
    def parse(citation: str):
        try:
            from eyecite import get_citations
            from eyecite.models import FullCaseCitation
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("the case-law resolver needs eyecite: pip install 'lexpile[caselaw]'") from e
        clean = citation.replace(", {pin}", "").replace(" at {pin}", "").replace("{pin}", "")
        return next((c for c in get_citations(clean) if isinstance(c, FullCaseCitation)), None)

    def check(self, source: dict, link: dict, sentence: dict) -> Result | None:
        if source.get("kind") not in self.kinds:
            return None
        checks = {"exists": "unresolved", "identity": "na", "locator": "na", "quote": "na"}
        notes = []
        cite = self.parse(source["citation"])
        if cite is None:
            return Result(checks, "the citation could not be parsed as a reported case citation")
        g = cite.groups

        if self.client is None:
            notes.append("citation parsed; no lookup service configured")
        else:
            item = self.client.lookup(g["volume"], g["reporter"], g["page"])
            status = (item or {}).get("status")
            clusters = (item or {}).get("clusters") or []
            if item is None:
                notes.append("CourtListener could not be reached")
            elif status == 404:
                notes.append("a valid citation, but not in CourtListener; this is not evidence that it is wrong")
            elif status == 400:
                checks["exists"] = "fail"
                notes.append(item.get("error_message") or "the reporter is not recognized")
            elif status in (200, 300) and clusters:
                checks["exists"] = "pass"
                names = [c.get("case_name", "") for c in clusters]
                verdicts = []
                for name in names:
                    p = names_match(cite.metadata.plaintiff, name)
                    d = names_match(cite.metadata.defendant, name)
                    parts = [x for x in (p, d) if x is not None]
                    verdicts.append(None if not parts else all(parts))
                if any(v is True for v in verdicts):
                    checks["identity"] = "pass"
                elif any(v is False for v in verdicts):
                    checks["identity"] = "fail"
                    notes.append(f"{g['volume']} {g['reporter']} {g['page']} is {names[0]!r}, not the case named")
                if status == 300:
                    notes.append("the citation matches more than one case")
            else:
                notes.append(f"lookup was not completed (status {status})")

        pin = (link.get("locator") or {}).get("page") if (link.get("locator") or {}).get("scheme") == "page" else None
        if pin is not None:
            first = re.match(r"\d+", str(pin))
            if first and g["page"].isdigit() and int(first.group()) < int(g["page"]):
                checks["locator"] = "fail"
                notes.append(f"pinpoint page {pin} comes before the case's first page, {g['page']}")
            else:
                checks["locator"] = "unresolved"
        if "quote" in link:
            checks["quote"] = "unresolved"

        context = None
        from_text = self.texts.check(source, link, sentence) if self.texts else None
        if from_text is not None:
            for key in ("locator", "quote"):
                if checks[key] != "fail" and from_text.checks.get(key) not in (None, "na"):
                    checks[key] = from_text.checks[key]
            if from_text.note:
                notes.append(from_text.note)
            context = from_text.quote_context
        elif "unresolved" in (checks["locator"], checks["quote"]):
            notes.append("no opinion text supplied, so the pinpoint and quote were not checked")
        return Result(checks, "; ".join(notes), context)


# --- running resolvers over a document ----------------------------------------

def run_resolvers(doc: dict, resolvers: list[Resolver], recheck: bool = False, now: str | None = None):
    """Run resolvers over every support link. Returns (new document, list of results).

    By default only links still in the mechanical tier are touched. A link a model or human
    has already judged (hunch, confirmed, rejected) is left alone unless `recheck` is set;
    then its checks are refreshed, and it is marked failed if a mechanical check now fails.
    Otherwise its judgment status is kept.
    """
    out = copy.deepcopy(doc)
    sources = {s["id"]: s for s in out["sources"]}
    stamp = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    results = []
    for s in out["sentences"]:
        for n, link in enumerate(s.get("support", [])):
            source = sources.get(link["source"])
            before = link.get("verification", {}).get("status", "unchecked")
            entry = {"sentence": s["id"], "index": n, "source": link["source"], "before": before}
            if source is None:
                results.append({**entry, "skipped": "unknown source"})
                continue
            if before not in MECHANICAL and not recheck:
                results.append({**entry, "skipped": f"already {before}"})
                continue
            result, used = None, None
            for r in resolvers:
                result = r.check(source, link, s)
                if result is not None:
                    used = r
                    break
            if result is None:
                results.append({**entry, "skipped": "no resolver handles this source"})
                continue
            status = result.status
            if before not in MECHANICAL and status != "failed":
                status = before  # mechanical checks passing never upgrades or downgrades a judgment
            v = {"status": status, "checks": result.checks, "by": used.name, "at": stamp}
            if result.note:
                v["note"] = result.note
            link["verification"] = v
            if result.quote_context and "quote_context" not in link:
                link["quote_context"] = result.quote_context
            results.append({**entry, "after": status, "checks": result.checks, "by": used.name,
                            **({"note": result.note} if result.note else {})})
    return out, results
