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
        from lexpile.patentprosecution.officeaction.load.event import write_atomic
        write_atomic(case / "refs" / f"{number}{PUBLICATION_SUFFIX}", text)  # lane CLAIMS: never half written
        out.append(row | {"status": "written", "claims": len(claims)})
    return out


def _app_digits(s: str | None) -> str:
    return re.sub(r"\D", "", s or "")


def write_grants(case: Path, cache: Path) -> list[dict]:
    """Lane CLAIMS: for each granted-patent reference of the case, from pages already in the fetch cache (no request):
    the grant's page (its issued claims and its description) and, when one exists, the pre-grant publication of the
    SAME application (its printed [NNNN]). Writes ``refs/<number>.patent.txt`` (paragraphs of the publication, or of the
    application as filed when the patent was granted without one; the claims as issued) and ``refs/<number>.grant.txt``
    (the grant's description, for estimating column:line places). Every document is checked by application number
    against the as-filed text the event holds; a mismatch is refused."""
    from lexpile.patentprosecution.officeaction.load.colline import GRANT_SUFFIX, PATENT_SUFFIX, grant_text
    from lexpile.patentprosecution.officeaction.load.event import (AS_FILED_SUFFIX, patent_text, sections,
                                                                    write_atomic)
    from lexpile.patentprosecution.officeaction.load.passages import paragraphs as split_paragraphs
    m = json.loads((case / "matter.json").read_text(encoding="utf-8"))
    out = []
    for e in m["references"]:
        if e.get("kind") != "prior_art" or e.get("source_kind") != "patent":
            continue
        number = e["number"]
        row = {"case": case.name, "ref": e["short"], "number": number, "kind": "grant"}
        grants = [f for f in sorted((cache / "cache").glob(f"{number}B*.json"))]
        if not grants:
            out.append(row | {"status": "grant page not fetched"})
            continue
        rec = json.loads(grants[-1].read_text(encoding="utf-8"))
        asf_f = case / "refs" / f"{number}{AS_FILED_SUFFIX}"
        asf_f = asf_f if asf_f.is_file() else case / "refs" / f"{number}.txt"
        asf = asf_f.read_text(encoding="utf-8")
        held = re.search(r"(?:ABST|SPEC|CLM)\s+(\d{8})", asf)
        app = _app_digits(rec.get("application_number"))
        row |= {"page": rec["number"], "application": rec.get("application_number")}
        if not held or held[1] != app:
            out.append(row | {"status": f"refused: the grant's application {app} is not the held text's "
                                        f"{held[1] if held else '?'}"})
            continue
        # the pre-grant publication of the same application, if the page lists one and it is in the cache
        pub_rec, pub_paras = None, []
        for fam in rec.get("family") or []:
            if not re.fullmatch(r"US\d{11}A\d", fam):
                continue
            f = cache / "cache" / f"{fam}.json"
            if not f.is_file():
                continue
            r2 = json.loads(f.read_text(encoding="utf-8"))
            if _app_digits(r2.get("application_number")) != app:
                continue  # a continuation's publication: another application
            raw = cache / "cache" / "raw" / "google_patents" / f"{r2['number']}.html.gz"
            if raw.is_file():
                pub_paras, _ = page_paragraphs(gzip.open(raw).read().decode("utf-8", "replace"))
                pub_rec = r2 if pub_paras else None
            break
        appno = rec.get("application_number", "").removeprefix("US")
        if pub_rec:
            paras = pub_paras
            src = f"publication {pub_rec['number']} of the same application {appno}"
        else:
            spec = sections(asf).get("SPEC", "")
            paras = list(split_paragraphs(spec).items())
            src = (f"application {appno} as filed; the patent, kind {rec.get('kind')}, was granted without a pre-grant "
                   f"publication of this application")
        claims = [(c["num"], c["text"]) for c in rec.get("claims") or []]
        text = patent_text(
            label=f"{rec['number']} ({rec.get('title') or 'title not on the page'})", number=rec["number"],
            application=appno, issued=rec.get("grant_date"),
            source=(f"Google Patents pages {rec.get('url')}" + (f" and {pub_rec.get('url')}" if pub_rec else "")
                    + f", fetched {str(rec.get('fetched', ''))[:10]} by patent_fetch.py (raw pages kept in "
                      f"examples/_fetch_cache/cache/raw/google_patents/)"),
            abstract=rec.get("abstract"), paragraphs=paras, paragraph_source=src, claims=claims,
            title=rec.get("title"), inventors=list(rec.get("inventors") or []),
            publication=pub_rec["number"] if pub_rec else None)
        desc = [(d.get("heading"), d.get("text") or "") for d in rec.get("description") or []]
        gtext = grant_text(number=rec["number"], application=appno, issued=rec.get("grant_date"),
                           source=f"Google Patents page {rec.get('url')} (patent_fetch.py record {grants[-1].name})",
                           paragraphs=desc, title=rec.get("title"))
        write_atomic(case / "refs" / f"{number}{PATENT_SUFFIX}", text)
        write_atomic(case / "refs" / f"{number}{GRANT_SUFFIX}", gtext)
        out.append(row | {"status": "written", "paragraphs_from": src, "paragraphs": len(paras), "claims": len(claims),
                          "grant_paragraphs": len(desc)})
    return out


def write_claims_marked(case: Path, claims_cache: Path) -> dict:
    """Lane CLAIMS: the claims document the action examined, with its Del/Ins markings, from the paced USPTO path's
    cache (no request) into ``case/claims_examined.st96.xml``; the loader removes the struck words from it."""
    from lexpile.patentprosecution.officeaction.load.claimmarks import marked_source_from_cache
    m = json.loads((case / "matter.json").read_text(encoding="utf-8"))
    ce = next((e for e in m.get("record", []) if e.get("id") == "claims-examined"), {})
    if not ce.get("date"):
        return {"case": case.name, "claims": "no dated claims-examined listing"}
    return {"case": case.name, "claims": marked_source_from_cache(case, m["application"], ce["date"], claims_cache)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--cache", default=str(Path(__file__).parent / "_fetch_cache"))
    ap.add_argument("--reload", action="store_true", help="re-run load_event on each case (no reader, no network)")
    ap.add_argument("--claims-cache", default=None,
                    help="lane CLAIMS: the response cache of the paced USPTO path the event folders were built through "
                         "(oa-3 loader/netgate, e.g. nx_expred\\netcache); the listing's marked ST.96 claims document is "
                         "taken from it into the case folder (claims_examined.st96.xml). No network.")
    a = ap.parse_args(argv)
    for c in a.cases:
        case = Path(c)
        rows = write_case(case, Path(a.cache)) + write_grants(case, Path(a.cache))
        if a.claims_cache:
            rows.append(write_claims_marked(case, Path(a.claims_cache)))
        for r in rows:
            print(json.dumps(r))
        if a.reload:
            from lexpile.patentprosecution.officeaction.load.event import load_event
            m = json.loads((case / "matter.json").read_text(encoding="utf-8"))

            def no_reader(prompt):
                raise RuntimeError("the reload must not ask a model")
            load_event(m["source"]["event"], case, reader=no_reader)
            print(json.dumps({"case": case.name, "reloaded": True}))


if __name__ == "__main__":
    main()
