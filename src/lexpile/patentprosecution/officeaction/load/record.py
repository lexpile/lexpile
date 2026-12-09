"""The matter's file history as a document store: matter.json "record".

Each entry is one document of the file wrapper: {"id", "kind", "date", "title",
"code", "text_file" or no text, "passages", "pages", "file", "sha256", ...}.
Documents already loaded elsewhere (the action, the specification, the
references) are listed with "same_as" and no text of their own.

Where documents come from, all read-only:
- ``01-pack/matter/record/wrapper/*.pdf``: the public file wrapper as PDFs,
  named ``<date>_<code>_<id>.pdf``. Only some have a text layer (APP.TEXT,
  some drawings); the rest are page images and are listed with no text.
  Nothing is OCR'd here.
- the capture the pack was built from, when pack-info points to one under
  <pipeline> (``capture/json/documents.json`` lists the wrapper;
  ``capture/text`` holds captured text).

Only documents dated on or before the action are entered: the record is the
file history as it stood when the action was answered. Later papers are
counted, not entered.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .pack import Pack, sha256
from .passages import paragraphs

KIND = {
    "CTNF": "office_action", "CTFR": "office_action", "CTRS": "office_action", "CTEQ": "office_action",
    "CTAV": "office_action", "NOA": "notice", "REM": "response", "A...": "amendment", "A.NE": "amendment",
    "AMSB": "amendment", "A.PE": "amendment", "CLM": "claims_version", "SPEC": "specification",
    "ABST": "specification", "APP.TEXT": "specification", "DRW": "drawings", "DRW.SUPP": "drawings",
    "DRW.NONBW": "drawings", "IDS": "ids", "1449": "ids", "892": "ids", "NTC.PUB": "notice",
    "APP.FILE.REC": "notice", "WELCOME.LET": "notice", "N417": "notice", "M327": "notice",
}
ROUND_KINDS = ("office_action", "response", "amendment")
# What a fuller capture would fetch for each kind of gap (USPTO document codes).
FETCH = {
    "earlier rounds": "CTNF/CTFR/CTRS (earlier actions, XML archive or DOCX), REM (remarks), A.../A.NE/AMSB "
                      "(amendments), CLM (each claim listing with its date), EXIN (interview summaries)",
    "image-only documents": "the XML archive where the wrapper offers one (CLM, SPEC, ABST, IDS, CTNF), "
                            "otherwise OCR of the PDF pages (892, 1449, FWCLM, BIB, SRNT, ADS, notices)",
}


def _title(code: str, desc: str = "") -> str:
    return desc or {"CTNF": "Non-Final Rejection", "CTFR": "Final Rejection", "892": "List of references cited "
                    "by examiner", "IDS": "Information Disclosure Statement", "CLM": "Claims", "SPEC":
                    "Specification", "ABST": "Abstract", "APP.TEXT": "Application body structured text document",
                    "NTC.PUB": "Notice of Publication", "FWCLM": "Index of Claims", "BIB": "Bibliographic Data "
                    "Sheet"}.get(code, code)


def _pdf_pages(path: Path) -> list[str] | None:
    """Text of each page, from the PDF's own text layer; None if no PDF reader is installed."""
    try:
        import fitz  # PyMuPDF
        with fitz.open(path) as doc:
            return [p.get_text() for p in doc]
    except ImportError:
        pass
    try:
        from pypdf import PdfReader
        return [p.extract_text() or "" for p in PdfReader(str(path)).pages]
    except ImportError:
        return None


def _page_passages(pages: list[str]) -> dict[str, str]:
    out = {f"p. {i}": re.sub(r"\s+", " ", t).strip() for i, t in enumerate(pages, 1) if t.strip()}
    out.update(paragraphs("\n".join(pages)))
    return out


def capture_dir(p: Pack) -> Path | None:
    """The capture the pack was built from, if pack-info names one under <pipeline>."""
    info = p.files.get("pack_info")
    if not info:
        return None
    d = json.loads(info.read_text(encoding="utf-8"))
    for s in (d.get("pack"), d.get("pack_source")):
        for m in re.finditer(r"([A-Za-z]:\\dev\\oa-composite\\[^\s;,()]+)", s or ""):
            cand = Path(m[1])
            cap = cand if cand.name == "capture" else (cand.parent if cand.suffix else cand) / "capture"
            if cap.is_dir():
                return cap
    return None


def build_record(p: Pack, out: Path | None, action_date: str, filing_date: str | None,
                 ref_ids: dict[str, str]) -> tuple[list[dict], dict, list[str]]:
    """Record entries, the files they came from ({role: path}), and notes on what is missing."""
    entries: list[dict] = []
    files: dict[str, Path] = {}
    notes: list[str] = []
    later: list[str] = []

    def write_text(rid: str, text: str) -> str:
        rel = f"record/{rid}.txt"
        if out:
            (out / "record").mkdir(exist_ok=True)
            (out / rel).write_text(text, encoding="utf-8")
        return rel

    # members already loaded elsewhere
    entries.append({"id": "action", "kind": "office_action", "date": action_date, "code": "CTNF" if
                    (p.inventory.get("type") == "nonfinal") else (p.inventory.get("type") or ""),
                    "title": p.inventory.get("type_label") or "Office Action", "same_as": "action"})
    entries.append({"id": "app", "kind": "specification", "date": filing_date, "title": "Specification (as filed)",
                    "same_as": "app"})
    for name, rid in ref_ids.items():
        entries.append({"id": f"ref-{rid}", "kind": "reference", "date": None, "title": name, "same_as": rid})
    # the claims as examined
    claims_text = p.files["claims"].read_text(encoding="utf-8")
    cap = capture_dir(p)
    cdate = filing_date
    if cap and (cap / "CAPTURE.json").is_file():
        cj = json.loads((cap / "CAPTURE.json").read_text(encoding="utf-8"))
        cdate = cj.get("claims_doc_date") or cdate
        files["record:capture"] = cap / "CAPTURE.json"
    from .pack import split_claims
    entries.append({"id": "claims-examined", "kind": "claims_version", "date": cdate,
                    "title": "Claims as examined in the action", "text_file": write_text("claims-examined", claims_text),
                    "passages": {f"claim {n}": t for n, t in split_claims(claims_text).items()},
                    "note": "the pipeline's capture of the claims the action examined (record/app/claims.md)"})
    files["record:claims-examined"] = p.files["claims"]

    # the wrapper PDFs in the pack
    wrapper = p.matter / "record" / "wrapper"
    pdfs = sorted(wrapper.glob("*.pdf")) if wrapper.is_dir() else []
    for f in pdfs:
        m = re.match(r"(\d{4}-\d{2}-\d{2})_(.+?)_([^_]+)\.pdf$", f.name)
        date, code, docid = (m[1], m[2], m[3]) if m else (None, f.stem, f.stem)
        if date and action_date and date > action_date:
            later.append(f"{date} {code}")
            continue
        rid = f"{code.lower().rstrip('.')}-{docid[:10].lower()}"
        e = {"id": rid, "kind": KIND.get(code, "other"), "date": date, "code": code, "title": _title(code),
             "file": str(f.relative_to(p.run)).replace("\\", "/"), "sha256": sha256(f)}
        files[f"record:{rid}"] = f
        pages = _pdf_pages(f)
        if pages is None:
            e["pages"], e["text"] = None, None
            e["text_status"] = "no PDF reader installed (PyMuPDF or pypdf); not read"
        else:
            e["pages"] = len(pages)
            if sum(len(t.strip()) for t in pages) >= 20:
                e["text_file"] = write_text(rid, "\n\f".join(pages))
                e["passages"] = _page_passages(pages)
                e["text_status"] = "the PDF's own text layer (not OCR); pages keyed 'p. N' by PDF page"
            else:
                e["text"] = None
                e["text_status"] = "page images only, no text layer; not OCR'd here"
        if code == "CTNF" and date == action_date:
            e["same_as"] = "action"
        entries.append(e)

    # the capture's wrapper listing (metadata only), when there are no PDFs in the pack
    if cap and (cap / "json" / "documents.json").is_file():
        files["record:documents.json"] = cap / "json" / "documents.json"
        docs = json.loads((cap / "json" / "documents.json").read_text(encoding="utf-8")).get("documentBag", [])
        have = {(e.get("code") or "") + (e.get("date") or "") for e in entries}
        texts = {t.name: t for t in (cap / "text").glob("*.txt")} if (cap / "text").is_dir() else {}
        for d in docs:
            date, code = (d.get("officialDate") or "")[:10], d.get("documentCode", "")
            if action_date and date > action_date:
                later.append(f"{date} {code}")
                continue
            if code + date in have:
                continue
            rid = f"{code.lower().rstrip('.')}-{d.get('documentIdentifier', '')[:10].lower()}"
            pages = next((o.get("pageTotalQuantity") for o in d.get("downloadOptionBag", []) if o.get("pageTotalQuantity")), None)
            e = {"id": rid, "kind": KIND.get(code, "other"), "date": date, "code": code,
                 "title": _title(code, d.get("documentCodeDescriptionText", "")), "pages": pages,
                 "direction": d.get("directionCategory"), "text": None,
                 "formats_offered": [o.get("mimeTypeIdentifier") for o in d.get("downloadOptionBag", [])],
                 "text_status": "listed in the capture's wrapper index only; not captured"}
            orig = cap / "originals" / f"{code}_{d.get('documentIdentifier')}.pdf"
            if orig.is_file():
                e["file"], e["sha256"] = str(orig), sha256(orig)
                files[f"record:{rid}"] = orig
                pg = _pdf_pages(orig)
                if pg is not None:
                    e["pages"] = len(pg)
                    e["text_status"] = ("page images only, no text layer; not OCR'd here"
                                        if sum(len(t.strip()) for t in pg) < 50 else "text layer present")
            if code == "CTNF" and date == action_date:
                e["same_as"] = "action"
                e["text_status"] = "captured: the action (see reference 'action')"
            if code == "SPEC":
                e["same_as"] = "app"
                e["text_status"] = "captured as the specification (spec.txt)"
            if code == "CLM" and date == cdate:
                e["same_as_text"] = "claims-examined"
                e["text_status"] = "captured as the claims as examined (record/claims-examined.txt)"
            entries.append(e)

    rounds = [e for e in entries if e["kind"] in ROUND_KINDS and e.get("same_as") != "action"
              and e["id"] != "action"]
    if not rounds:
        notes.append("The file history holds only the current round: no earlier office action, response or "
                     "amendment is dated on or before the action, so this is the first action on the merits.")
    images = [e["code"] for e in entries if not e.get("same_as") and not e.get("same_as_text")
              and e.get("text_status", "").startswith(("page images", "listed"))]
    if images:
        notes.append(f"{len(images)} documents have no text here (image-only PDFs, or listed but not captured): "
                     f"{', '.join(sorted(set(images)))}. A fuller capture would fetch: {FETCH['image-only documents']}.")
    if sum(1 for e in entries if e.get("same_as") == "action") > 1:
        entries = [e for e in entries if e["id"] != "action"]
    if later:
        notes.append(f"{len(later)} wrapper documents dated after the action exist in the capture and were not "
                     f"entered (they postdate the action): {', '.join(sorted(set(c.split()[1] for c in later)))}.")
    if not pdfs and not cap:
        notes.append("No wrapper documents in the pack or a capture.")
    return entries, files, notes
