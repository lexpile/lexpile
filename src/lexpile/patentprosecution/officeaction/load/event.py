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
import re
import shutil
import subprocess
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from ..model import normalize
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
    cache_f.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    if unassigned:
        notes.append(f"drawing sheets {unassigned} of {n_sheets}: no figure label found by OCR; not indexed")
    return index, {"sheets": n_sheets, "figures": len(index), "unassigned": unassigned}, notes


# ------------------------------------------------------------------ the record
def _text_sha(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def _pages(text: str) -> dict[str, str]:
    parts = re.split(r"=== PAGE (\d+) ===", text)
    out = {f"p. {parts[i]}": re.sub(r"\s+", " ", parts[i + 1]).strip() for i in range(1, len(parts) - 1, 2)
           if parts[i + 1].strip()}
    return out


def event_record(ev: Event, out: Path | None, claims_clean: dict[int, str], ref_ids: dict[str, str]) \
        -> tuple[list[dict], list[str], dict]:
    """Record entries: the members already loaded, the claims as examined, earlier papers, docket entries
    without text, and, dated after the action and flagged ``postdates_action``, the as-filed reply (each paper,
    and the claims as amended) and the examiner's next action. Returns (entries, notes, summary)."""
    entries: list[dict] = []
    notes: list[str] = []

    def write(rid: str, text: str) -> str:
        rel = f"record/{rid}.txt"
        if out:
            (out / "record").mkdir(exist_ok=True)
            (out / rel).write_text(text, encoding="utf-8")
        return rel

    entries.append({"id": "action", "kind": "office_action", "date": ev.action_date, "code": ev.action_code,
                    "title": ev.action_label, "same_as": "action"})
    entries.append({"id": "app", "kind": "specification", "date": ev.metadata.get("filingDate"),
                    "title": "Specification (as filed)", "same_as": "app"})
    for name, rid in ref_ids.items():
        entries.append({"id": f"ref-{rid}", "kind": "reference", "date": None, "title": name, "same_as": rid})
    raw = (ev.inputs / "02a_claims_as_examined.txt").read_text(encoding="utf-8")
    cdate = (re.search(r"\d{4}-\d{2}-\d{2}", raw[:120]) or [None])[0]
    clean = "\n\n".join(f"{n}. {t}" for n, t in sorted(claims_clean.items()))
    entries.append({"id": "claims-examined", "kind": "claims_version", "date": cdate,
                    "title": "Claims as examined in the action", "text_file": write("claims-examined", clean),
                    "passages": {f"claim {n}": t for n, t in claims_clean.items()},
                    "sha256": sha256(ev.inputs / "02a_claims_as_examined.txt"),
                    "source": str(ev.inputs / "02a_claims_as_examined.txt"),
                    "note": "the CLM listing the action examined (USPTO XML text), split and cleaned by code "
                            "(status labels and page furniture removed; see source.claims_cleaning)"})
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
    built = load_pack(p, out, reading=raw if raw is not None else None)
    m = built.matter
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
    record, rec_notes, summary = event_record(ev, out, claims, ref_ids)
    m["record"], m["record_notes"] = record, rec_notes
    m["as_filed"], m["next_action"] = summary["reply"], summary["next_action"]
    reply_text = as_filed_text(ev)
    (out / "as_filed_reply.txt").write_text(reply_text, encoding="utf-8")
    m["as_filed"]["sha256"] = _text_sha(reply_text)
    if ev.next_action_file:
        shutil.copyfile(ev.next_action_file, out / "next_action.txt")
    # ---- provenance, who read what, caveats
    files = {"action": ev.inputs / "01_office_action_N.txt", "claims_examined": ev.inputs / "02a_claims_as_examined.txt",
             "spec": ev.inputs / "08_specification.txt", "drawings": ev.inputs / "09_drawings.pdf",
             "metadata": ev.inputs / "07_metadata.json", "applied_references": ev.inputs / "applied_references.json"}
    files.update({f"ref:{r['name']}": ev.inputs / r["text"] for r in refs if r["text"]})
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
                   "claims_cleaning": {str(k): v for k, v in clean_log.items()}}
    m["note"] = (f"A real office action ({ev.action_label}, mailed {ev.action_date}, art unit "
                 f"{ev.metadata.get('groupArtUnitNumber')}) with the reply actually filed and the examiner's next action, "
                 f"loaded by {LOADER} from public USPTO file-wrapper material (empirics event {ev.dir.parent.name}/{ev.id}).")
    m["read_by"] = event_read_by(ev, st, raw)
    cross = r0_cross_check(ev, rejections)
    keep = [c for c in m["caveats"] if not c.startswith(("SOURCE:", "CLAIMS:", "MAPPINGS:", "PASSAGES:", "DATES:",
                                                          "NO ELEMENT TABLE"))]
    m["caveats"] = event_caveats(ev, st, raw, clean_log, fig_stats) + keep + \
        [f"STATEMENTS: {x}" for x in st_dropped] + [f"READING: {x}" for x in patch_notes] + \
        [f"REFERENCES: {x}" for x in ref_notes] + [f"FIGURES: {x}" for x in fig_notes] + \
        [f"CROSS-CHECK: {x}" for x in cross]
    if raw is not None and reading_final is not None and bool(reading_final) != m["final"]:
        m["caveats"].append(f"FINAL: the document code is {ev.action_code}; the reading said final={reading_final}. "
                            f"The code is used.")
    built.stats["passages"] = {e["id"]: len(e.get("passages", {})) for e in m["references"]} | \
        {"spec": len(m["spec"]["passages"])}
    built.stats["figures"] = fig_stats
    built.stats["cross_check"] = cross
    built.stats["statements_dropped"] = st_dropped
    (out / "matter.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "matter.drafter.json").write_text(json.dumps(drafter_view(m), indent=1, ensure_ascii=False), encoding="utf-8")
    return built


def event_read_by(ev: Event, st, raw) -> dict:
    rdg = f"{raw.get('read_by')} ({READING_FILE})" if raw else None
    stm = f"{st.get('read_by')} ({STATEMENTS_FILE}, {STATEMENTS_VERSION}), held by code" if st else None
    r0 = ("model read: nx_expred R0 read of the action (data/baseline_inputs/<id>/r0.json), not confirmed by a "
          "person") if ev.r0 else None
    return {
        "claims.text": "code: 02a_claims_as_examined.txt (USPTO XML), split and cleaned by code",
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
        f"CLAIMS: the CLM listing the action examined (02a, USPTO XML), split by code. Status labels and page furniture "
        f"were removed by code from {len(clean_log)} claims (listed in source.claims_cleaning); a running header the "
        f"patterns do not know would remain inside a claim's text.",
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
