"""Build a matter.json from one composite pipeline run.

Code takes what the pack gives as structured fields. What only the action's
prose holds comes from a reading (``reading.py``), held to the action's words.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Callable

from ..model import normalize
from ..parse import NotClaimWording, coverage, parse
from . import reading as rd
from .pack import Pack, pack_rejections, read_pack, sha256
from .pages import PageFinder, split_pages
from .passages import reference_passages, spec_passages

READING_FILE = "action.reading.json"
_LABELS = "abcdefghijklmnopqrstuvwxyz"
_CONNECTORS = {"a", "an", "and", "the", "wherein", "further", "comprising", "including", "or", "having", "with"}


def _label(i: int) -> str:
    return _LABELS[i] if i < 26 else _LABELS[i // 26 - 1] + _LABELS[i % 26]


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "ref"


def _where_from_figures(figs) -> str:
    figs = [str(f) for f in (figs or []) if f]
    if not figs:
        return ""
    return ("Fig. " if len(figs) == 1 else "Figs. ") + ", ".join(figs)


def _concedes(ack: dict, row: dict) -> bool:
    """A concession with no row id belongs to a row of the same claim whose first words it quotes."""
    if ack.get("claim") not in (None, row.get("claim")) or row.get("kind") != "element":
        return False
    head = " ".join(normalize(row["element"]).split()[:6])
    return bool(head) and head in normalize(ack.get("quote", ""))


class Built:
    """The result of a load: the matter dict plus what the loader noticed."""

    def __init__(self, matter: dict, pack: Pack, dropped: list[str], left_out: list[str], stats: dict):
        self.matter, self.pack, self.dropped, self.left_out, self.stats = matter, pack, dropped, left_out, stats


def load_run(run: str | Path, out_dir: str | Path | None = None, *,
             reader: Callable[[str], dict | str] | None = None, reader_name: str = "",
             reading: str | Path | dict | None = None) -> Built:
    """Turn one pipeline run into a matter.json (written to ``out_dir`` if given).

    ``reading``: a saved action reading (path or dict). If not given and
    ``out_dir/action.reading.json`` exists, that is used. Otherwise, if
    ``reader`` is given, it is asked (prompt in, JSON out) and its reading is
    saved next to matter.json. With neither, the matter is built from the
    pack's structured fields only and the caveats say what is missing.
    """
    return load_pack(read_pack(run), out_dir, reader=reader, reader_name=reader_name, reading=reading)


def load_pack(p: Pack, out_dir: str | Path | None = None, *,
              reader: Callable[[str], dict | str] | None = None, reader_name: str = "",
              reading: str | Path | dict | None = None) -> Built:
    """``load_run`` for a ``Pack`` already read (lane REALSET: other sources build a Pack by code and reuse this)."""
    out = Path(out_dir) if out_dir else None
    if out:
        out.mkdir(parents=True, exist_ok=True)

    pack_rj = pack_rejections(p)
    rows = {r["id"]: r for r in p.rows}
    raw = None
    if isinstance(reading, dict):
        raw = reading
    elif reading:
        raw = json.loads(Path(reading).read_text(encoding="utf-8"))
    elif out and (out / READING_FILE).is_file():
        raw = json.loads((out / READING_FILE).read_text(encoding="utf-8"))
    elif reader:
        raw = rd.read_action(reader, p.action_text, p.claims, pack_rj, p.rows, tail=p.tail)
        raw.setdefault("read_by", reader_name or getattr(reader, "__name__", "reader") + ", not confirmed by a person")
        if out:
            (out / READING_FILE).write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
    dropped: list[str] = []
    kept = None
    if raw is not None:
        kept, dropped = rd.hold(raw, p.action_text, p.claims, rows, {r["id"] for r in pack_rj})

    pages = PageFinder(p.files["action_pages"].read_text(encoding="utf-8") if "action_pages" in p.files else None)
    left_out: list[str] = []

    # ------------------------------------------------------------ references
    refs_out, ref_id = [], {}
    for r in p.refs:
        rid = _slug(r["name"])
        ref_id[r["name"]] = rid
        entry: dict = {"id": rid, "citation": r.get("label") or r["number"], "short": r["name"],
                       "number": r["number"], "kind": "prior_art"}
        tf = p.files.get(f"ref:{r['name']}:text")
        cf = p.files.get(f"ref:{r['name']}:cache")
        cache = json.loads(cf.read_text(encoding="utf-8")) if cf else None
        if tf:
            text = tf.read_text(encoding="utf-8")
            entry["text_file"] = f"refs/{r['number']}.txt"
            if out:
                (out / "refs").mkdir(exist_ok=True)
                shutil.copyfile(tf, out / entry["text_file"])
            entry["passages"] = reference_passages(text, cache)
        else:
            left_out.append(f"reference {r['name']}: no text in the pack; nothing about it can be checked")
        country = (cache or {}).get("country") or r["number"][:2]
        entry["language"] = "en" if country == "US" else None
        entry["translation"] = None
        sheets = sorted((p.matter / "record" / "drw" / r["name"]).glob("*.png")) if r.get("sheets") else []
        entry["figures"] = [{"sheet": int(re.search(r"SHEET_(\d+)", s.name)[1]) if re.search(r"SHEET_(\d+)", s.name) else None,
                             "file": str(s.relative_to(p.run)).replace("\\", "/"), "sha256": sha256(s)} for s in sheets]
        entry["figures"].sort(key=lambda f: f["sheet"] or 0)
        refs_out.append(entry)
    # the office action itself, so quotations of it can be checked too
    act = {"id": "action", "citation": f"Office Action mailed {p.biblio.get('oa_mailed') or p.inventory.get('mailed') or '?'}",
           "short": "Action", "kind": "office_action", "text_file": "action.txt", "passages": {}}
    if out:
        shutil.copyfile(p.files["action"], out / "action.txt")
    if "action_pages" in p.files:
        act["passages"] = {f"p. {k}": re.sub(r"\s+", " ", v) for k, v in
                           split_pages(p.files["action_pages"].read_text(encoding="utf-8")).items()
                           if not k.startswith("form")}
    refs_out.append(act)

    def rid_of(name):
        if name in ref_id:
            return ref_id[name]
        for k, v in ref_id.items():
            if name and name.lower() == k.lower():
                return v
        return None

    # ------------------------------------------------------------ elements
    want: dict[int, list[str]] = {n: [] for n in p.claims}

    def add(n, words, why):
        if n not in p.claims:
            left_out.append(f"{why}: claim {n} is not in the claim set")
            return
        flat = re.sub(r"\s+", " ", words or "").strip()
        if not flat or normalize(flat) not in normalize(p.claims[n]):
            left_out.append(f"{why}: not the wording of claim {n}, left out: {flat[:90]!r}")
            return
        if all(normalize(flat) != normalize(w) for w in want[n]):
            want[n].append(flat)

    for r in p.rows:
        if r.get("kind") == "element":
            add(r["claim"], r["element"], f"element-table row {r['id']}")
    for rj in (kept or {}).get("rejections", []):
        for mp in rj.get("mappings", []):
            add(mp["claim"], mp["element"], f"reading mapping ({rj['id']})")

    claims_out, el_id = [], {}
    mechanical = []
    for n, text in sorted(p.claims.items()):
        flat = re.sub(r"\s+", " ", text).strip()
        pieces = list(want[n])
        if not pieces and n not in p.cancelled:
            try:
                pieces = [e.text for e in parse(flat, n)]
                mechanical.append(n)
            except NotClaimWording:
                pieces = []
        from ..model import Element
        rest = coverage(flat, [Element(n, "x", t) for t in pieces])
        opening = True
        for piece in rest:
            words = [w for w in re.findall(r"[a-z0-9]+", piece.lower())]
            starts = normalize(flat).startswith(normalize(piece))
            if starts and re.search(r"\bclaim\s+\d+", piece, re.I):
                continue  # "The device as claimed in claim 1, wherein": the dependency, not a limitation
            if len([w for w in words if w not in _CONNECTORS]) < 2 and not (starts and opening):
                continue
            pieces.append(piece)
            opening = False
        low = normalize(flat)
        pieces.sort(key=lambda t: low.find(normalize(t)))
        elements = {}
        for i, t in enumerate(pieces):
            lab = _label(i)
            elements[lab] = t
            el_id[(n, normalize(t))] = f"{n}.{lab}"
        c = {"number": n, "text": flat, "elements": elements}
        from ..parse import depends_on
        d = depends_on(flat)
        if d is not None:
            c["depends_on"] = d
        claims_out.append(c)
    by_num = {c["number"]: c for c in claims_out}

    # ------------------------------------------------------------ claim status
    inv_claims = p.inventory.get("claims", {})
    allowable = set()
    for o in p.inventory.get("objections", []):
        if "allowable" in (o.get("subtype") or ""):
            allowable |= set(o.get("claims", []))
    objected_note = {}
    for o in p.inventory.get("objections", []):
        if "allowable" not in (o.get("subtype") or ""):
            for c in o.get("claims", []):
                objected_note[c] = f"also objected to ({o.get('subtype') or o.get('type')})"
    for n, c in by_num.items():
        if n in p.cancelled:
            c["status"] = "cancelled"
        elif n in inv_claims.get("withdrawn", []):
            c["status"] = "withdrawn"
        elif n in inv_claims.get("rejected", []):
            c["status"] = "rejected"
        elif n in allowable:
            c["status"] = "objected-allowable"
        elif n in inv_claims.get("allowed", []):
            c["status"] = "allowed"
        else:
            c["status"] = "pending"
        if n in objected_note:
            c["status_note"] = objected_note[n]
    for s in (kept or {}).get("claim_status", []):
        for n in s.get("claims", []):
            if n in by_num:
                c = by_num[n]
                if c["status"] == "rejected" and s["status"] == "objected-allowable":
                    c["status_note"] = (c.get("status_note", "") + "; " if c.get("status_note") else "") + \
                        "the action also calls it allowable if rewritten, while rejecting it"
                else:
                    c["status"] = s["status"]
                    c["status_note"] = s.get("note", "")
                c["oa_page"] = pages.find(s["quote"])

    # ------------------------------------------------------------ rejections
    def et_ground_to_rejection(g: dict) -> str | None:
        from .pack import ground_of, statute_of
        gr = ground_of(statute_of(g.get("statute", "")).split("(")[0])
        names = g.get("references", [])
        names = [x["name"] if isinstance(x, dict) else x for x in names]
        best = None
        for r in pack_rj:
            if r["ground"] == gr and set(g["claims"]) <= set(r["claims"]) and set(names) <= set(r["references"]):
                if best is None or len(r["claims"]) < len(best["claims"]):
                    best = r
        return best["id"] if best else None

    ground_rej = {g["gid"]: et_ground_to_rejection(g) for g in (p.et or {}).get("grounds", [])}
    for g, r in ground_rej.items():
        if r is None:
            left_out.append(f"element-table ground {g} matches no rejection in the pack; its rows are left out")

    read_rj = {r["id"]: r for r in (kept or {}).get("rejections", [])}
    order = [r["id"] for r in pack_rj] + [i for i in read_rj if i not in {r["id"] for r in pack_rj}]
    pack_by = {r["id"]: r for r in pack_rj}
    notes = (kept or {}).get("row_notes", {})
    rej_out = []
    for rid in order:
        pr, rr = pack_by.get(rid, {}), read_rj.get(rid, {})
        ground = rr.get("ground") or pr.get("ground") or "other"
        claims = sorted(set(pr.get("claims", [])) | set(rr.get("claims", [])))
        if pr and rr and set(pr.get("claims", [])) != set(rr.get("claims", [])):
            left_out.append(f"{rid}: the pipeline lists claims {pr.get('claims')}, the reading {rr.get('claims')}; "
                            f"the union is used")
        names = rr.get("references") or pr.get("references") or []
        refs = [rid_of(nm) for nm in names]
        for nm, x in zip(names, refs):
            if x is None:
                left_out.append(f"{rid}: reference {nm!r} has no text in the pack; not entered as a reference")
        refs = [x for x in refs if x]
        rec: dict = {"id": rid, "ground": ground,
                     "statute": rr.get("statute") or pr.get("statute") or ground,
                     "claims": claims, "references": refs}
        rec["oa_page"] = pages.find(rr["quote"]) if rr.get("quote") else ""
        if not rec["oa_page"] and pr.get("action_pages"):
            rec["oa_page"] = re.sub(r"^Action\s*", "", str(pr["action_pages"]))
        if rr.get("quote"):
            rec["statement"] = rr["quote"]
        elif pr.get("text"):
            rec["statement"] = pr["text"]
        mappings = []
        ack_rows = {a.get("row") for a in rr.get("acknowledged_missing", []) if a.get("row")}
        for row in p.rows:
            if row.get("kind") != "element" or ground_rej.get(row["ground"]) != rid:
                continue
            eid = el_id.get((row["claim"], normalize(re.sub(r"\s+", " ", row["element"]).strip())))
            ref = rid_of(row["reference"])
            if eid is None or ref is None:  # listed, never skipped silently (REAL, ET1 #6)
                dropped.append(f"element-table row {row['id']} skipped: "
                               + ("its element is not a slice of claim " + str(row['claim']) if eid is None else
                                  f"reference {row['reference']!r} is not one of the rejection's references"))
                continue
            note = notes.get(row["id"], {})
            feats = note.get("features", [])
            m = {"element": eid, "reference": ref,
                 "where": note.get("where") if note.get("where") is not None and kept else _where_from_figures(row.get("figures")),
                 "feature": feats[0]["feature"] if feats else "",
                 "oa_page": pages.find(row["examiner_cite"]),
                 "examiner_words": row["examiner_cite"], "et_row": row["id"]}
            if not kept:
                m["where"] = _where_from_figures(row.get("figures"))
            if feats:
                m["features"] = feats
            if note.get("unmapped_part"):
                m["unmapped_part"] = note["unmapped_part"]
            conceded = [a for a in rr.get("acknowledged_missing", []) if a.get("row") == row["id"]
                        or (not a.get("row") and _concedes(a, row))]
            own = [a for a in conceded if rid_of(a.get("reference")) in (None, ref)]
            if own or (note.get("acknowledged_missing") and not conceded):
                m["acknowledged_missing"] = True
            mappings.append(m)
            # a concession about another reference (normally the primary) is its own mapping
            for a in conceded:
                other = rid_of(a.get("reference"))
                if other and other != ref:
                    mappings.append({"element": eid, "reference": other, "where": "", "feature": "",
                                     "oa_page": pages.find(a["quote"]), "examiner_words": a["quote"],
                                     "acknowledged_missing": True, "et_row": row["id"]})
        def _pointed(x):
            return bool((x.get("where") or "").strip() or any(
                (f.get("feature") or "").strip() or (f.get("where") or "").strip() for f in x.get("features") or []))

        def _key(x):
            return x["claim"], normalize(re.sub(r"\s+", " ", x["element"]).strip())
        pointed_refs: dict = {}  # (claim, element) -> references the examiner cited something in for it
        for x in rr.get("mappings", []):
            if _pointed(x) and rid_of(x.get("reference")):
                pointed_refs.setdefault(_key(x), set()).add(rid_of(x.get("reference")))
        for mp in rr.get("mappings", []):
            eid = el_id.get((mp["claim"], normalize(re.sub(r"\s+", " ", mp["element"]).strip())))
            ref = rid_of(mp.get("reference"))
            if eid is None or ref is None:
                left_out.append(f"{rid}: reading mapping for claim {mp['claim']} not entered (element or reference unknown)")
                continue
            others = pointed_refs.get(_key(mp), set()) - {ref}
            if not _pointed(mp) and others:
                # lane PRINTFIX (real_18449618 18.n, 18.o, 18.v, 19.b): the action lists the limitation under one
                # reference with nothing cited there, then cites another reference for it. The examiner relied on the
                # other one; a pinpoint-less mapping to the first would print as "asserts that <first> discloses".
                # A concession of record for this reference makes it an acknowledged-missing mapping instead.
                head = normalize(mp["element"]).split()[:6]
                conc = [a for a in rr.get("acknowledged_missing", []) or [] if not a.get("row")
                        and rid_of(a.get("reference")) == ref and a.get("claim") in (None, mp["claim"])
                        # the concession quotes the element's opening words (4 of its first 6: a claim typo or a
                        # leading "wherein" the examiner dropped does not hide it)
                        and sum(w in normalize(a.get("quote", "")).split() for w in head) >= min(4, len(head))]
                names = ", ".join(sorted(others))
                if conc:
                    mappings.append({"element": eid, "reference": ref, "where": "", "feature": "",
                                     "oa_page": pages.find(conc[0]["quote"]), "examiner_words": conc[0]["quote"],
                                     "acknowledged_missing": True})
                    left_out.append(f"{rid}: claim {mp['claim']} element {eid}: the {ref} mapping cites nothing and "
                                    f"the action concedes {ref} lacks it; entered as acknowledged missing (the "
                                    f"examiner cited {names} for it)")
                else:
                    left_out.append(f"{rid}: claim {mp['claim']} element {eid}: reading mapping to {ref} not entered: "
                                    f"it cites no place or feature in {ref}, and the action cites {names} for the "
                                    f"same limitation (the examiner's words: {str(mp.get('quote'))[:90]!r})")
                continue
            feats = mp.get("features", [])
            m = {"element": eid, "reference": ref, "where": mp.get("where", ""),
                 "feature": feats[0]["feature"] if feats else "", "features": feats,
                 "oa_page": pages.find(mp["quote"]), "examiner_words": mp["quote"]}
            if not feats:
                m["unmapped_part"] = by_num[mp["claim"]]["elements"][eid.split(".", 1)[1]]
            mappings.append(m)
        if mappings:
            rec["mappings"] = mappings
        acks = [a for a in rr.get("acknowledged_missing", []) if not a.get("row")
                and not any(_concedes(a, row) for row in p.rows if ground_rej.get(row["ground"]) == rid)]
        if acks:
            rec["acknowledged"] = [{"claim": a.get("claim"), "reference": rid_of(a.get("reference")),
                                    "text": a["quote"], "oa_page": pages.find(a["quote"])} for a in acks]
        if rr.get("rationale"):
            rec["rationale"] = {"text": rr["rationale"]["text"], "oa_page": pages.find(rr["rationale"]["quote"]),
                                "examiner_words": rr["rationale"]["quote"]}
        if rr.get("builds_on"):
            rec["builds_on"] = rr["builds_on"]
        if rr.get("by_reference"):
            rec["by_reference"] = {str(b["claim"]): b["to"] for b in rr["by_reference"]}
        if rr.get("items"):
            rec["items"] = [{"id": it.get("id"), "text": it["text"], "claims": it.get("claims", []),
                             "oa_page": pages.find(it["quote"]), "examiner_words": it["quote"],
                             # lane OBJ: an objection item's fields, already held to the action (reading.hold)
                             **{k: it[k] for k in ("cited", "target", "quoted") if it.get(k)}} for it in rr["items"]]
        if pr and not rr and kept is not None:
            left_out.append(f"{rid}: in the pipeline's list but not in the reading; entered from the pipeline alone")
        rej_out.append(rec)
    # builds_on must point at an earlier rejection for Matter.from_dict
    seen = set()
    for r in rej_out:
        if r.get("builds_on") and r["builds_on"] not in seen:
            left_out.append(f"{r['id']}: builds_on {r['builds_on']} is not an earlier rejection; dropped")
            r.pop("builds_on")
        seen.add(r["id"])

    # ------------------------------------------------------------ spec
    spec_text = p.files["spec"].read_text(encoding="utf-8")
    pl = p.files["spec_pageline"].read_text(encoding="utf-8") if "spec_pageline" in p.files else None
    if out:
        shutil.copyfile(p.files["spec"], out / "spec.txt")
    spec = {"citation": f"Specification of {p.biblio.get('application') or ''} as filed".replace("  ", " "),
            "short": "Spec.", "text_file": "spec.txt", "passages": spec_passages(spec_text, pl),
            "figures": [{"sheet": int(m[1]) if (m := re.search(r"SHEET_(\d+)", f.name)) else None,
                         "file": str(f.relative_to(p.run)).replace("\\", "/"), "sha256": sha256(f)}
                        for f in sorted((p.matter / "record" / "drw" / "application").glob("*.png"),
                                        key=lambda f: int(re.search(r"(\d+)\D*$", f.stem)[1]))]}

    # ------------------------------------------------------------ the matter
    final = bool(kept.get("final")) if kept else p.inventory.get("type") == "final"
    app = p.biblio.get("application") or p.inventory.get("app_no") or p.run.name.split("-")[0]
    matter = {
        "application": app,
        "title": p.biblio.get("title"),
        "note": f"A real office action (mailed {p.biblio.get('oa_mailed') or p.inventory.get('mailed')}, "
                f"art unit {p.biblio.get('art_unit') or p.inventory.get('art_unit')}), loaded by lexpile.patentprosecution.officeaction.load "
                f"from a composite pipeline run.",
        "mailed": p.biblio.get("oa_mailed") or p.inventory.get("mailed"),
        "action_type": p.inventory.get("type_label"),
        "final": final,
        "filing_date": p.biblio.get("filing_date"),
        "effective_filing_date": None,
        "parse_confirmed_by": None,
        "spec": spec,
        "claims": claims_out,
        "references": refs_out,
        "rejections": rej_out,
        "prior_rounds": (kept or {}).get("prior_rounds", []),
    }
    if kept and kept.get("interpretations"):
        matter["interpretations"] = [{"kind": i.get("kind"), "claims": i.get("claims", []),
                                      "limitation": i.get("limitation"), "oa_page": pages.find(i["quote"]),
                                      "examiner_words": i["quote"]} for i in kept["interpretations"]]
    if kept and kept.get("not_expressible"):
        matter["not_expressible"] = kept["not_expressible"]

    from .record import build_record
    record, rec_files, rec_notes = build_record(
        p, out, matter["mailed"] or "", matter["filing_date"], {r["short"]: r["id"] for r in refs_out
                                                                  if r["kind"] == "prior_art"})
    matter["record"] = record
    matter["record_notes"] = rec_notes
    matter["read_by"] = read_by(p, raw)
    files = p.provenance()
    for role, f in rec_files.items():
        try:
            path = str(f.relative_to(p.run)).replace("\\", "/")
        except ValueError:
            path = str(f)
        files[role] = {"path": path, "sha256": sha256(f)}
    matter["source"] = {
        "run": str(p.run), "loader": "lexpile.patentprosecution.officeaction.load",
        "files": files,
        "reading": ({"file": READING_FILE, "read_by": raw.get("read_by"),
                     "sha256": __import__("hashlib").sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest(),
                     "dropped_by_code": dropped} if raw is not None else None),
    }
    stats = {"claims": len(claims_out),
             "elements": sum(len(c["elements"]) for c in claims_out),
             "rejections": len(rej_out),
             "mappings": sum(len(r.get("mappings", [])) for r in rej_out),
             "passages": {r["id"]: len(r.get("passages", {})) for r in refs_out} | {"spec": len(spec["passages"])},
             "mechanically_cut_claims": mechanical}
    matter["caveats"] = caveats(p, kept, raw, dropped, left_out, mechanical, final)
    if out:
        (out / "matter.json").write_text(json.dumps(matter, indent=1, ensure_ascii=False), encoding="utf-8")
    return Built(matter, p, dropped, left_out, stats)


def read_by(p: Pack, raw) -> dict:
    """Who read each group of fields: code, the pipeline's models, or the action reading.

    The certificate can list every field group that rests on a model or hand reading.
    """
    et = p.et or {}
    et_by = (f"model reading: pipeline element table ({(et.get('model') or {}).get('model', '?')}, "
             f"{et.get('prompt_version', '?')}), 02-et/ELEMENT-TABLE.json") if p.et else None
    inv = (f"pipeline inventory ({p.inventory.get('parser', '?')}, code over the action and PTOL-326 OCR), "
           f"03-b/matter/OUT/inventory.json") if p.inventory else None
    rdg = f"{raw.get('read_by')} ({READING_FILE})" if raw else None
    code = "code (lexpile.patentprosecution.officeaction.load) over the pipeline's text captures"
    return {
        "claims.text": "code: record/app/claims.md as captured",
        "claims.depends_on": "code: lexpile.patentprosecution.officeaction.parse.depends_on",
        "claims.elements": ("code: verbatim slices cut where " + (et_by or "the reading's mappings")
                            + " cut them; leftover claim words cut by code"),
        "claims.status": " + ".join(x for x in (inv, rdg) if x) or "none",
        "rejections.ground/statute/claims/references": " + ".join(x for x in (inv, rdg) if x) or "none",
        "rejections.statement": rdg or inv,
        "rejections.mappings.element/reference/examiner_words": et_by or rdg,
        "rejections.mappings.where/feature/features/unmapped_part/acknowledged_missing": rdg,
        "rejections.mappings (no element table)": rdg if not p.et else None,
        "rejections.rationale/builds_on/by_reference/items/acknowledged": rdg,
        "final/interpretations/prior_rounds/not_expressible": rdg,
        "oa_page": code + " (OCR of the action's PDF, oa-pages.txt)",
        "references.passages/spec.passages": code + " (reference text as cached; OCR for some captures)",
        "record": code + ": wrapper document list, dates and codes from file names or the capture's index; "
                  "text only from a PDF's own text layer (nothing OCR'd)",
    }


def caveats(p: Pack, kept, raw, dropped, left_out, mechanical, final) -> list[str]:
    run = p.run.name
    out = [
        f"SOURCE: composite pipeline run {run} (<pipeline>\\runs). The action text is the pipeline's "
        f"capture (oa.txt); page numbers come from OCR of the action's PDF (oa-pages.txt) and are the action's own "
        f"'Page N'. Nothing here was checked against the file wrapper itself.",
        "CLAIMS: claim text is the pack's claims.md ('claims as pending'). Every element is a verbatim slice of it, "
        "cut as the pipeline's element table cut the examiner's mappings; claim words no row covers are entered "
        "as further elements with no mapping, so the audit lists them as unmapped.",
        "MAPPINGS: element, reference and the examiner's words come from the pipeline's element table "
        "(02-et/ELEMENT-TABLE.json, a model's reading checked there against the action). The pipeline's own "
        "verdict on each mapping is not carried here.",
        "PASSAGES: built from the pipeline's text captures. Paragraph keys '[NNNN]' are the publication's printed "
        "numbers; patents in this pack have no column:line text, so no col:line keys exist. Ranges are not keys.",
        "DATES: reference publication dates are not in the pack, and the record gives a filing date, not an "
        "effective filing date; so the audit cannot check whether a reference qualifies as prior art.",
        "parse_confirmed_by is null: no person has confirmed this reading of the action.",
    ]
    if raw is None:
        out.append("NO READING: rationales, builds_on, same-grounds claims, non-art issues, figure/feature pointers "
                   "and Response to Arguments need a reader and are missing.")
    else:
        out.append(f"READING: prose items (rationale, builds_on, same-grounds claims, 101/112 issues, features, "
                   f"concessions, Response to Arguments) come from {READING_FILE}, read by "
                   f"{raw.get('read_by')!r}. Code held every quotation to the action text; "
                   f"{len(dropped)} entr{'y was' if len(dropped) == 1 else 'ies were'} dropped.")
    if not p.et:
        out.append("NO ELEMENT TABLE in this run: " + "; ".join(p.notes))
    if mechanical:
        out.append(f"Claims {mechanical} have no examiner mapping in the pack or reading and were cut mechanically "
                   f"(lexpile.patentprosecution.officeaction.parse) at semicolons and 'wherein'.")
    for x in left_out:
        out.append("LEFT OUT OR CHANGED: " + x)
    return out
