"""Column:line pinpoints of a granted US patent, read as candidate paragraphs of the same application (lane CLAIMS).

An examiner cites a granted patent by its printed column and line ("col. 16, ll. 48-61"); the record holds the
patent's text by paragraph (the pre-grant publication with its printed [NNNN], or for a patent granted without one,
the application as filed). No column-printed text is on hand, so the place is ESTIMATED, by code:

1. The grant's description as Google prints it (``refs/<number>.grant.txt``: headings and paragraphs in printed order,
   no column or line numbers) is laid out on a model of the printed page: the description starts in column 1 under
   the title; each heading takes a few lines; each paragraph takes ceil(characters / characters-per-line) lines;
   a column holds lines-per-column lines.
2. The constants are not known for a given patent, so a GRID of plausible values is used (``PRIOR``). An ANCHOR (the
   examiner's own words, quoted next to a column:line cite, found word for word in the grant) keeps only the grid
   points that put that paragraph at the cited lines: the patent is then CALIBRATED. With no anchor it is not, and its
   pinpoints stay as they were (``offered`` is false); the estimate is kept for a person to read.
3. A paragraph's SUPPORT is the share of grid points under which it overlaps the cited lines; candidates are ranked by
   support, then by distance from the grid's central estimate. The grant's paragraphs are matched to the paragraph
   text by words (8-word runs), not by counting, so the candidates are paragraph keys of the text held.
4. The output is a SHORT RANKED LIST with its window, never one asserted paragraph, unless the examiner's quoted words
   are found verbatim in exactly one candidate ("by the examiner's quoted words").
"""
from __future__ import annotations

import math
import re

GRANT_SUFFIX = ".grant.txt"
PATENT_SUFFIX = ".patent.txt"

# The printed layout of a US grant (two columns a page, line numbers in the gutter every five lines). These are
# ranges, not measurements: lane CLAIMS had no column-printed text to measure them on (see NOTES-CLAIMS.md).
PRIOR = {"lines_per_column": (64, 65, 66, 67, 68), "chars_per_line": tuple(range(50, 67, 2)),
         "heading_lines": (2, 3, 4), "title_lines": (2, 4)}
CENTRE = {"lines_per_column": 66, "chars_per_line": 58, "heading_lines": 3, "title_lines": 3}
MAX_CANDIDATES = 5


# ------------------------------------------------------------------ the grant's description, as a file
def grant_text(*, number: str, application: str, issued: str | None, source: str,
               paragraphs: list[tuple[str | None, str]], title: str | None = None) -> str:
    """The grant's description in printed order, one paragraph a line ("¶ text"), a heading line ("## HEADING") where
    the heading changes. No column or line numbers (Google prints none for a grant)."""
    lines = [f"GRANT DESCRIPTION {number} (application {application}" + (f", issued {issued}" if issued else "") + ")",
             f"Source: {source}. The description as the grant's page prints it, in order; it carries NO column or line "
             f"numbers: column:line places are estimated from it (load.colline), never read.", ""]
    if title:
        lines += [f"TITLE: {title}", ""]
    last = None
    for head, text in paragraphs:
        if head and head != last:
            lines.append(f"## {re.sub(r'\s+', ' ', head).strip()}")
            last = head
        lines.append("¶ " + re.sub(r"\s+", " ", text).strip())
    return "\n".join(lines) + "\n"


def read_grant(text: str) -> tuple[list[dict], str]:
    """[{"heading": bool, "text"}] in order, and the title."""
    items, title = [], ""
    for ln in text.splitlines():
        if ln.startswith("TITLE:"):
            title = ln[6:].strip()
        elif ln.startswith("## "):
            items.append({"heading": True, "text": ln[3:].strip()})
        elif ln.startswith("¶ "):
            items.append({"heading": False, "text": ln[2:].strip()})
    return items, title


# ------------------------------------------------------------------ the page model
def layout(items: list[dict], cpl: int, lpc: int, head: int, title: int) -> list[tuple[float, float]]:
    """(first line, last line + 1) of each item, counted from column 1, line 1 = 0. ``lpc`` is not used here (a line
    index becomes a column and line only on reading); it is kept in the signature for clarity of the grid."""
    pos, out = float(title), []
    for it in items:
        if it["heading"]:
            out.append((pos, pos + head))
            pos += head
        else:
            n = max(1, math.ceil(len(it["text"]) / cpl))
            out.append((pos, pos + n))
            pos += n
    return out


def line_index(col: int, line: int, lpc: int) -> int:
    return (col - 1) * lpc + (line - 1)


def _grid(prior: dict | None = None):
    p = prior or PRIOR
    for lpc in p["lines_per_column"]:
        for cpl in p["chars_per_line"]:
            for head in p["heading_lines"]:
                for title in p["title_lines"]:
                    yield {"lines_per_column": lpc, "chars_per_line": cpl, "heading_lines": head, "title_lines": title}


def parse_colline(where: str) -> tuple[int, int, int] | None:
    """"col. 16, l 48-61", "col. 16, ll. 48-61", "16:48-61", "column 16, lines 48 to 61" -> (16, 48, 61)."""
    w = (where or "").strip()
    m = re.fullmatch(r"(?:col(?:umn|s?\.)?\s*)?(\d{1,3})\s*:\s*(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?", w, re.I) or \
        re.fullmatch(r"col(?:umn|s?\.)?\s*(\d{1,3}),?\s*(?:ll?\.?|lines?)\s*(\d{1,3})(?:\s*(?:[-–]|to)\s*(\d{1,3}))?",
                     w, re.I)
    if not m:
        return None
    a, b = int(m[2]), int(m[3] or m[2])
    return (int(m[1]), min(a, b), max(a, b)) if 1 <= min(a, b) <= 70 else None


# ------------------------------------------------------------------ matching grant paragraphs to the held text
def _w(t: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", (t or "").lower())


def _grams(t: str, n: int = 8) -> set[tuple]:
    w = _w(t)
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)} or ({tuple(w)} if w else set())


def match_paragraphs(items: list[dict], passages: dict[str, str]) -> dict[int, list[str]]:
    """{grant item index: [paragraph keys of the held text sharing its words]}: a key qualifies when at least half
    of the grant paragraph's 8-word runs are in it (or, for a short paragraph, its whole word run). Text, not
    counting: the two texts differ in places (a grant's edits, a publication's numbering)."""
    keys = [k for k in passages if re.fullmatch(r"\[\d{4,5}\]", k)]
    gk = {k: _grams(passages[k]) for k in keys}
    out: dict[int, list[str]] = {}
    for i, it in enumerate(items):
        if it["heading"]:
            continue
        g = _grams(it["text"])
        if not g:
            continue
        hits = [(len(g & gk[k]) / len(g), k) for k in keys if g & gk[k]]
        out[i] = [k for s, k in sorted(hits, key=lambda x: (-x[0], keys.index(x[1]))) if s >= 0.5][:3]
    return out


# ------------------------------------------------------------------ anchors and the estimate
def _quoted_words(words: str) -> str:
    """The examiner's words without the citation parenthetical(s)."""
    return re.sub(r"\([^()]*(?:col|:\d|para|fig|\[\d)[^()]*\)", " ", words or "", flags=re.I)


def find_anchor(items: list[dict], words: str, n: int = 6) -> int | None:
    """The grant paragraph that holds the examiner's words word for word (a run of ``n`` or more words), if exactly
    one does."""
    w = _w(_quoted_words(words))
    if len(w) < n:
        return None
    runs = {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}
    hits = [i for i, it in enumerate(items) if not it["heading"] and runs & _grams(it["text"], n)]
    return hits[0] if len(hits) == 1 else None


def calibrate(items: list[dict], anchors: list[tuple[int, int, int, int]], prior: dict | None = None) -> list[dict]:
    """The grid points under which every anchor (col, first line, last line, grant item) puts its paragraph on the
    cited lines (overlap, one line of slack each side)."""
    keep = []
    for g in _grid(prior):
        lay = layout(items, g["chars_per_line"], g["lines_per_column"], g["heading_lines"], g["title_lines"])
        ok = True
        for col, a, b, i in anchors:
            lo, hi = line_index(col, a, g["lines_per_column"]) - 1, line_index(col, b, g["lines_per_column"]) + 2
            s, e = lay[i]
            if e <= lo or s >= hi:
                ok = False
                break
        if ok:
            keep.append(g)
    return keep


def estimate(items: list[dict], col: int, a: int, b: int, grid: list[dict], margin: float = 0.0) -> dict:
    """Per grant item, the share of ``grid`` under which it overlaps column ``col``, lines ``a``-``b`` (widened by
    ``margin`` lines each side); the central estimate's items; and the window (first and last line index any grid point
    gives, as column:line)."""
    support: dict[int, int] = {}
    lo_all, hi_all = None, None
    for g in grid:
        lpc = g["lines_per_column"]
        lo, hi = line_index(col, a, lpc) - margin, line_index(col, b, lpc) + 1 + margin
        lay = layout(items, g["chars_per_line"], lpc, g["heading_lines"], g["title_lines"])
        for i, (s, e) in enumerate(lay):
            if not items[i]["heading"] and e > lo and s < hi:
                support[i] = support.get(i, 0) + 1
    c = CENTRE if any(all(g[k] == CENTRE[k] for k in CENTRE) for g in grid) else grid[len(grid) // 2]
    lay = layout(items, c["chars_per_line"], c["lines_per_column"], c["heading_lines"], c["title_lines"])
    mid = (line_index(col, a, c["lines_per_column"]) + line_index(col, b, c["lines_per_column"])) / 2
    dist = {i: 0.0 if s <= mid < e else min(abs(s - mid), abs(e - mid)) for i, (s, e) in enumerate(lay)}
    ranked = sorted(support, key=lambda i: (-support[i] / len(grid), dist[i], i))
    return {"support": {i: round(support[i] / len(grid), 3) for i in support}, "ranked": ranked, "distance": dist,
            "grid_points": len(grid), "centre": c}


def _content(words: str) -> set[str]:
    stop = {"the", "and", "with", "that", "from", "into", "which", "wherein", "said", "each", "being", "first",
            "second", "more", "than", "this", "have", "such", "their", "other", "least", "comprising", "further"}
    return {w for w in _w(_quoted_words(words)) if len(w) >= 4 and w not in stop}


def resolve_pinpoints(items: list[dict], passages: dict[str, str], cites: list[dict], *,
                      prior: dict | None = None) -> dict:
    """``cites``: [{"where", "examiner_words", "element"}] for one patent. Returns the reference's ``colline`` record:
    the model, the anchors and whether the patent is calibrated, and per pinpoint the ranked candidate paragraph keys
    of ``passages`` with their support, the window, the share of the examiner's content words found in each, and the
    status."""
    match = match_paragraphs(items, passages)
    parsed = [(c, parse_colline(c["where"])) for c in cites]
    anchors, anchor_notes = [], []
    for c, pc in parsed:
        if not pc:
            continue
        i = find_anchor(items, c.get("examiner_words") or "")
        if i is not None:
            anchors.append((pc[0], pc[1], pc[2], i))
            anchor_notes.append(f"{c['where']!r} ({c.get('element')}): the examiner's words are in grant paragraph {i + 1}")
    grid = list(_grid(prior))
    calibrated = False
    if anchors:
        kept = calibrate(items, anchors, prior)
        if kept:
            grid, calibrated = kept, True
        else:
            anchor_notes.append("no point of the grid satisfies every anchor: not calibrated (the layout model does not fit)")
    out = {"model": {"prior": {k: [min(v), max(v)] for k, v in (prior or PRIOR).items()}, "centre": CENTRE,
                     "grid_points": len(grid)},
           "calibrated": calibrated, "anchors": anchor_notes, "offered": calibrated, "pinpoints": {}}
    for c, pc in parsed:
        w = c["where"]
        if not pc or w in out["pinpoints"]:
            continue
        col, a, b = pc
        est = estimate(items, col, a, b, grid, margin=22.0 if calibrated else 0.0)
        words = _content(c.get("examiner_words") or "")
        cands, seen = [], set()
        for i in est["ranked"]:
            for k in match.get(i, []):
                if k in seen:
                    continue
                seen.add(k)
                share = round(len(words & set(_w(passages[k]))) / len(words), 2) if words else None
                cands.append({"key": k, "grant_paragraph": i + 1, "support": est["support"][i],
                              "examiner_words_found": share})
        unmatched = [i + 1 for i in est["ranked"] if not match.get(i)]
        lpc = est["centre"]["lines_per_column"]
        idx = [i for i in est["support"]]
        lay = layout(items, est["centre"]["chars_per_line"], lpc, est["centre"]["heading_lines"],
                     est["centre"]["title_lines"])
        span = (min(lay[i][0] for i in idx), max(lay[i][1] for i in idx)) if idx else None
        quoted = [x for x in cands if _verbatim(c.get("examiner_words") or "", passages[x["key"]])]
        rec = {"col": col, "lines": [a, b], "elements": [c.get("element")],
               "candidates": cands[:MAX_CANDIDATES], "candidates_in_window": len(cands),
               "window": (f"grant paragraphs {min(est['support']) + 1}-{max(est['support']) + 1} under the "
                          f"{'calibrated' if calibrated else 'uncalibrated'} grid ({est['grid_points']} points"
                          + (", widened by 22 lines (a third of a column) each side" if calibrated else "") + ")"
                          + (f"; about col. {int(span[0] // lpc) + 1}, l. {int(span[0] % lpc) + 1} to col. "
                             f"{int(span[1] // lpc) + 1}, l. {int(span[1] % lpc) + 1} at the central constants"
                             if span else "")) if est["support"] else "no paragraph falls on these lines",
               "grant_paragraphs_not_matched": unmatched[:5]}
        if len(quoted) == 1:
            rec["by_examiner_quoted_words"] = quoted[0]["key"]
        rec["status"] = (("by the examiner's quoted words" if len(quoted) == 1 else
                          "same-passage candidates (estimated from column and line; never verified at the place)")
                         if calibrated else
                         "not calibrated (no anchor): offered to no check; for a person to read only")
        out["pinpoints"][w] = rec
    for c, pc in parsed:  # every element citing the same place
        if pc and c["where"] in out["pinpoints"] and c.get("element") not in out["pinpoints"][c["where"]]["elements"]:
            out["pinpoints"][c["where"]]["elements"].append(c.get("element"))
    return out


def _verbatim(words: str, text: str, n: int = 6) -> bool:
    w, t = _w(_quoted_words(words)), " " + " ".join(_w(text)) + " "
    return len(w) >= n and any(" " + " ".join(w[i:i + n]) + " " in t for i in range(len(w) - n + 1))
