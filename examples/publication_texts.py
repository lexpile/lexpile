"""Write a published application's own text, with its printed [NNNN] paragraph numbers, into a real case folder
(lane LOADFIX item 1), then re-run the event loader so the matter uses it.

The event folders hold a publication's text AS FILED (the application's USPTO XML), whose paragraph numbers need not
be the ones printed in the publication the examiner cites. This script reads pages already fetched by
C:\\dev\\oa-composite\\cp\\patentassist\\scripts\\patent_fetch.py (Google Patents, keyless) into a fetch cache
(``<cache>/cache/<NUMBER>A1.json`` and the raw page ``<cache>/cache/raw/google_patents/<NUMBER>A1.html.gz``); it makes
NO network request. For each prior-art publication of the case whose page prints a paragraph number on its
paragraphs, it writes ``refs/<number>.publication.txt`` (event.publication_text). A page with no printed numbers is
refused and listed. Lines the page prints without a number (equations, tables, run-in headings) belong to the
paragraph before them. With ``--reload`` it then runs ``load_event`` on the case's own event folder (no reader: the
saved statements and reading are reused; nothing is asked), which keeps the as-filed copy as
``refs/<number>.as_filed.txt``.

    python examples\\publication_texts.py examples\\real_18449618 --cache examples\\_fetch_cache --reload
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
from pathlib import Path

FETCH_SCRIPTS = Path(r"C:\dev\oa-composite\cp\patentassist\scripts")  # read-only: its tiny DOM parser is reused


def page_paragraphs(html: str) -> tuple[list[tuple[str, str]], dict]:
    """(printed label, text) per numbered paragraph, unnumbered lines joined to the paragraph before them."""
    sys.path.insert(0, str(FETCH_SCRIPTS))
    import patent_fetch as pf  # noqa: E402
    root = pf.parse_html(html)
    sec = root.find(lambda n: n.tag == "section" and pf._ip("description")(n))
    if sec is None:
        return [], {"error": "no description section on the page"}
    content = sec.find(pf._ip("content")) or sec
    rows: list[tuple[str | None, str]] = []
    pending = [None]

    def walk(node):
        for c in node.children:
            if not isinstance(c, pf.Node):
                continue
            if c.tag in pf.SKIP_TEXT_TAGS or c.has_class("google-src-text"):
                continue
            if c.tag == "heading":
                continue
            if c.tag == "para-num":
                pending[0] = c.get("num")
                continue
            own = c.get("num") if re.fullmatch(r"\[?\d{4,5}\]?", c.get("num") or "") and \
                re.sub(r"\D", "", c.get("num")).strip("0") else None
            if c.has_class("description-paragraph") or c.has_class("description-line"):
                rows.append((pending[0] or own, pf.clean(c.text())))
                pending[0] = None
                continue
            # a numbered list item (<li num="0059">T(1)=...</li>) is a printed paragraph of its own
            if c.tag == "li" and own and c.find(lambda n: n.has_class("description-line")
                                                or n.has_class("description-paragraph")) is None:
                rows.append((own, pf.clean(c.text())))
                continue
            walk(c)

    walk(content)
    paras: list[list] = []
    before, joined = 0, 0
    for num, text in rows:
        if num:
            lab = num.strip()
            lab = lab if lab.startswith("[") else f"[{lab}]"
            paras.append([lab, text])
        elif paras:
            if text:
                paras[-1][1] += " " + text
                joined += 1
        elif text:
            before += 1
    nums = [int(re.sub(r"\D", "", p[0]) or 0) for p in paras]
    gaps = [(a, b) for a, b in zip(nums, nums[1:]) if b != a + 1]
    stats = {"lines": len(rows), "numbered": len(paras), "unnumbered_joined": joined,
             "unnumbered_before_first": before, "first": paras[0][0] if paras else None,
             "last": paras[-1][0] if paras else None, "gaps": gaps}
    return [(a, b) for a, b in paras], stats


def write_case(case: Path, cache: Path) -> list[dict]:
    from lexpile.patentprosecution.officeaction.load.event import PUBLICATION_SUFFIX, publication_text
    m = json.loads((case / "matter.json").read_text(encoding="utf-8"))
    out = []
    for e in m["references"]:
        if e.get("kind") != "prior_art" or e.get("source_kind") != "publication":
            continue
        number = e["number"]
        rec_f = next(iter(sorted((cache / "cache").glob(f"{number}*.json"))), None)
        row = {"case": case.name, "ref": e["short"], "number": number}
        if rec_f is None:
            out.append(row | {"status": "not fetched"})
            continue
        rec = json.loads(rec_f.read_text(encoding="utf-8"))
        raw = cache / "cache" / "raw" / "google_patents" / f"{rec['number']}.html.gz"
        if not raw.is_file():
            out.append(row | {"status": "no raw page"})
            continue
        paras, stats = page_paragraphs(gzip.open(raw).read().decode("utf-8", "replace"))
        row |= {"page": rec["number"], **stats}
        if not paras:
            out.append(row | {"status": "refused: the page prints no paragraph numbers"})
            continue
        claims = [(c["num"], c["text"]) for c in rec.get("claims") or []]  # canceled ones too (numbering)
        text = publication_text(
            # lane RECFIX: the header names the publication by its own data, not by the action's citation (which may be
            # wrong: real_18792139 cites Boivin under Koga's title); the loader compares the two
            label=f"{rec['number']} ({rec.get('title') or 'title not on the page'})", number=rec["number"],
            published=rec.get("publication_date"),
            source=(f"Google Patents page {rec.get('url')}, fetched {str(rec.get('fetched', ''))[:10]} by "
                    f"patent_fetch.py (raw page kept in examples/_fetch_cache/cache/raw/google_patents/)"),
            abstract=rec.get("abstract"), paragraphs=paras, claims=claims, title=rec.get("title"),
            inventors=list(rec.get("inventors") or []))
        (case / "refs" / f"{number}{PUBLICATION_SUFFIX}").write_text(text, encoding="utf-8")
        out.append(row | {"status": "written", "claims": len(claims)})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--cache", default=str(Path(__file__).parent / "_fetch_cache"))
    ap.add_argument("--reload", action="store_true", help="re-run load_event on each case (no reader, no network)")
    a = ap.parse_args(argv)
    for c in a.cases:
        case = Path(c)
        rows = write_case(case, Path(a.cache))
        for r in rows:
            print(json.dumps(r))
        if a.reload and any(r["status"] == "written" for r in rows):
            from lexpile.patentprosecution.officeaction.load.event import load_event
            m = json.loads((case / "matter.json").read_text(encoding="utf-8"))

            def no_reader(prompt):
                raise RuntimeError("the reload must not ask a model")
            load_event(m["source"]["event"], case, reader=no_reader)
            print(json.dumps({"case": case.name, "reloaded": True}))


if __name__ == "__main__":
    main()
