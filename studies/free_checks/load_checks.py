"""Free checks (no model, no person) on the LOAD lane's three built examples.

Run:  set PYTHONPATH=C:\\dev\\patents\\src  &&  python -B load_checks.py
Reads only C:\\dev\\patents\\examples\\...; writes results_load.json next to this script.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "snap"
OUT = Path(__file__).resolve().parent
# code, examples and lanes are read from snap/, a copy of C:\dev\patents taken at snap/TAKEN_AT.txt
# (other lanes were editing the repository during this run)
sys.path.insert(0, str(OUT / "snap" / "src"))

from patents import judge as J  # noqa: E402
from patents.load import build as B  # noqa: E402
from patents.load import reading as RD  # noqa: E402
from patents.model import Matter, locator, normalize  # noqa: E402

assert J.config.judge is None  # no judge installed: nothing here can call a model

CASES = ["real_19082775", "real_19658292", "real_18411942"]
ART = {"102", "103", "odp"}


def where_form(w: str) -> str:
    """Mechanical class of a pinpoint string (form only, not meaning)."""
    s = (w or "").strip()
    if not s:
        return "empty"
    if re.fullmatch(r"\[\d{3,5}\]", s):
        return "[NNNN]"
    if re.fullmatch(r"\[\d{3,5}\]\s*[-–]\s*\[\d{3,5}\]", s):
        return "[NNNN]-[NNNN] range"
    if re.fullmatch(r"P\d{3,5}", s):
        return "PNNNN (examiner form)"
    if re.fullmatch(r"P\d{3,5}\s*[-–]\s*P?\d{3,5}", s):
        return "PNNNN-PNNNN range"
    if re.fullmatch(r"(?:Fig(?:ure|s?\.)?|FIGS?\.?)\s*\w+", s, re.I):
        return "single figure"
    if re.fullmatch(r"claim \d+", s, re.I):
        return "claim N"
    if re.fullmatch(r"p\. ?\d+", s):
        return "p. N"
    if re.fullmatch(r"p\. ?\d+, ll?\. ?\d+\s*[-–]\s*\d+", s):
        return "p. N, ll. a-b range"
    if re.fullmatch(r"p\. ?\d+, l\. ?\d+", s):
        return "p. N, l. M"
    if re.search(r"para(?:graph)?s?\.?\s*\d", s, re.I):
        return "paragraph NNNN (words)"
    if "," in s or ";" in s or " and " in s:
        return "compound (several pinpoints)"
    if re.search(r"\babstract\b", s, re.I):
        return "abstract"
    return "other"


def is_bare_numeral(f: str) -> bool:
    return bool(re.fullmatch(r"\(?\s*\d+[A-Za-z']?\s*\)?", f.strip()))


def word_count(hay: str, needle: str) -> int:
    """Occurrences of needle in hay as whole tokens (normalized)."""
    if not needle:
        return 0
    return len(re.findall(r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])", hay))


def pct(a, b):
    return None if not b else round(100.0 * a / b, 1)


def dist(xs):
    if not xs:
        return {}
    xs = sorted(xs)
    q = lambda p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]  # noqa: E731
    return {"n": len(xs), "min": xs[0], "p10": q(.1), "p25": q(.25), "median": q(.5), "p75": q(.75),
            "p90": q(.9), "max": xs[-1], "mean": round(statistics.mean(xs), 1)}


def one_case(case: str) -> dict:
    d = ROOT / "examples" / case
    raw = json.loads((d / "matter.json").read_text(encoding="utf-8"))
    rdg = json.loads((d / "action.reading.json").read_text(encoding="utf-8"))
    action = (d / "action.txt").read_text(encoding="utf-8")
    flat = normalize(action)
    m = Matter.from_json(d / "matter.json")
    res: dict = {"case": case}

    # ---------------------------------------------------------------- counts
    claims = raw["claims"]
    rejs = raw["rejections"]
    maps = [(r, mp) for r in rejs for mp in r.get("mappings", [])]
    res["counts"] = {
        "claims": len(claims),
        "claim_numbers_contiguous_1_to_N": [c["number"] for c in claims] == list(range(1, len(claims) + 1)),
        "elements": sum(len(c["elements"]) for c in claims),
        "rejections": len(rejs),
        "rejections_by_ground": dict(Counter(r["ground"] for r in rejs)),
        "mappings": len(maps),
        "mappings_by_rejection": {r["id"]: len(r.get("mappings", [])) for r in rejs},
        "mappings_with_et_row": sum(1 for _, mp in maps if mp.get("et_row")),
        "mappings_conceded_extra (no et_row features, acknowledged_missing)": sum(
            1 for _, mp in maps if mp.get("acknowledged_missing") and not mp.get("features") and not mp.get("feature")),
        "items": sum(len(r.get("items", [])) for r in rejs),
        "items_by_rejection": {r["id"]: len(r.get("items", [])) for r in rejs if r.get("items")},
        "by_reference_pairs": sum(len(r.get("by_reference", {})) for r in rejs),
        "acknowledged_unattached": sum(len(r.get("acknowledged", [])) for r in rejs),
        "rationales": sum(1 for r in rejs if r.get("rationale")),
        "builds_on": {r["id"]: r["builds_on"] for r in rejs if r.get("builds_on")},
        "interpretations": len(raw.get("interpretations", [])),
        "prior_rounds": len(raw.get("prior_rounds", [])),
        "not_expressible": len(raw.get("not_expressible", [])),
        "claim_status": dict(Counter(c.get("status") for c in claims)),
        "references_with_text": [r["id"] for r in raw["references"] if r.get("text_file")],
    }
    res["read_by"] = raw.get("read_by")
    src = raw.get("source") or {}
    rd_src = src.get("reading") or {}
    res["source"] = {"files_hashed": sorted((src.get("files") or {}).keys()),
                     "dropped_by_code": rd_src.get("dropped_by_code"),
                     "dropped_count": len(rd_src.get("dropped_by_code") or []),
                     "reading_read_by": rd_src.get("read_by")}
    res["left_out_or_changed"] = [c for c in raw.get("caveats", []) if c.startswith("LEFT OUT")]

    # ---------------------------------------------------------------- unconfirmed / null fields
    res["null_or_unconfirmed"] = {
        "parse_confirmed_by": raw.get("parse_confirmed_by"),
        "effective_filing_date": raw.get("effective_filing_date"),
        "final": raw.get("final"), "final_quote_in_reading": rdg.get("final_quote"),
        "references_language_null": [r["id"] for r in raw["references"] if "language" in r and r["language"] is None],
        "references_translation_null": [r["id"] for r in raw["references"] if "translation" in r and r["translation"] is None],
        "read_by_values_saying_not_confirmed": sum(1 for v in (raw.get("read_by") or {}).values()
                                                   if v and "not confirmed" in v),
        "read_by_values_null": [k for k, v in (raw.get("read_by") or {}).items() if v is None],
    }

    # ---------------------------------------------------------------- code checks re-run
    el_text = {f"{c['number']}.{k}": v for c in claims for k, v in c["elements"].items()}
    claim_text = {c["number"]: c["text"] for c in claims}
    chk = {}
    chk["element_in_claim (element-not-in-claim)"] = {
        "n": len(el_text), "fail": [e for e, t in el_text.items()
                                    if normalize(t) not in normalize(claim_text[int(e.split('.')[0])])]}
    chk["examiner_words_in_action"] = {
        "n": sum(1 for _, mp in maps if mp.get("examiner_words")),
        "fail": [f"{r['id']} {mp['element']}" for r, mp in maps
                 if mp.get("examiner_words") and normalize(mp["examiner_words"]) not in flat]}
    ups = [(r, mp) for r, mp in maps if mp.get("unmapped_part")]
    chk["unmapped_part_slice_of_element"] = {
        "n": len(ups), "fail": [f"{r['id']} {mp['element']}" for r, mp in ups
                                if normalize(mp["unmapped_part"]) not in normalize(el_text.get(mp["element"], ""))]}
    chk["unmapped_part_equals_whole_element"] = sum(
        1 for _, mp in ups if normalize(mp["unmapped_part"]) == normalize(el_text.get(mp["element"], "")))
    # quotes of every reading entry against the action (what hold() checks), counted per field
    q_fields = []
    for r in rejs:
        if r.get("statement"):
            q_fields.append(("statement", r["statement"]))
        if r.get("rationale"):
            q_fields.append(("rationale.examiner_words", r["rationale"].get("examiner_words")))
        for it in r.get("items", []):
            q_fields.append(("items.examiner_words", it.get("examiner_words")))
        for a in r.get("acknowledged", []):
            q_fields.append(("acknowledged.text", a.get("text")))
    for i in raw.get("interpretations", []):
        q_fields.append(("interpretations.examiner_words", i.get("examiner_words")))
    chk["quotes_verbatim_in_action"] = {k: {"n": sum(1 for f, _ in q_fields if f == k),
                                            "fail": sum(1 for f, q in q_fields if f == k and normalize(q or "") not in flat)}
                                        for k in sorted({f for f, _ in q_fields})}
    # re-run hold() on the saved reading with the example's own action text and claim text
    rows = {}
    for r, mp in maps:
        if mp.get("et_row"):
            rows[mp["et_row"]] = {"id": mp["et_row"], "element": el_text[mp["element"]],
                                  "claim": int(mp["element"].split(".")[0]), "kind": "element",
                                  "examiner_cite": mp.get("examiner_words", "")}
    kept, dropped = RD.hold(rdg, action, {c["number"]: c["text"] for c in claims}, rows,
                            {r["id"] for r in rdg.get("rejections", [])})
    chk["hold_rerun_on_example_files"] = {"dropped": len(dropped), "entries": dropped[:20],
                                          "note": "rows reconstructed from matter mappings' et_row; a row_notes id "
                                                  "with no mapping shows up as 'not an element-table row'"}
    res["code_checks"] = chk

    # rows the reading has notes for but that produced no mapping (build.py skips them without a caveat)
    note_ids = set(rdg.get("row_notes", {}))
    mapped_rows = {mp.get("et_row") for _, mp in maps if mp.get("et_row")}
    res["row_notes_without_mapping"] = sorted(note_ids - mapped_rows, key=lambda x: (len(x), x))

    # ---------------------------------------------------------------- row 3: feature strings
    feats = []
    for r, mp in maps:
        fl = mp.get("features") or ([{"feature": mp["feature"], "where": mp.get("where", ""), "kind": "?"}]
                                    if mp.get("feature") else [])
        for f in fl:
            feats.append((r, mp, f))
    lens = [len(f["feature"]) for _, _, f in feats]
    toks = [len(f["feature"].split()) for _, _, f in feats]
    bare = [f["feature"] for _, _, f in feats if is_bare_numeral(f["feature"])]
    occ = [word_count(flat, normalize(f["feature"])) for _, _, f in feats]
    sub_occ = [flat.count(normalize(f["feature"])) for _, _, f in feats]
    in_row = [normalize(f["feature"]) in normalize(mp.get("examiner_words") or "") for _, mp, f in feats]
    res["row3_features"] = {
        "n_feature_strings": len(feats),
        "kind": dict(Counter(f.get("kind") for _, _, f in feats)),
        "chars": dist(lens), "tokens": dist(toks),
        "bare_numerals": len(bare), "bare_numerals_pct": pct(len(bare), len(feats)),
        "bare_numeral_examples": sorted(set(bare))[:25],
        "le_3_chars": sum(1 for x in lens if x <= 3), "le_3_chars_pct": pct(sum(1 for x in lens if x <= 3), len(feats)),
        "one_token": sum(1 for x in toks if x == 1), "one_token_pct": pct(sum(1 for x in toks if x == 1), len(feats)),
        "occurrences_in_action_wholeword": dist(occ),
        "found_more_than_once_wholeword": sum(1 for x in occ if x > 1),
        "found_more_than_once_pct": pct(sum(1 for x in occ if x > 1), len(feats)),
        "found_5plus_times": sum(1 for x in occ if x >= 5),
        "substring_occurrences_ge_wholeword": sum(1 for a, b in zip(sub_occ, occ) if a > b),
        "feature_not_in_own_row_examiner_words": sum(1 for x in in_row if not x),
        "feature_not_in_own_row_examples": [f"{mp['element']} {f['feature']!r}" for (_, mp, f), ok in zip(feats, in_row)
                                            if not ok][:15],
        "feature_strings_shaped_like_a_pinpoint": [f["feature"] for _, _, f in feats
                                                   if re.fullmatch(r"(?:P\d{3,5}[-, ]*)+|\[\d{3,5}\]", f["feature"].strip())],
        "mappings_no_feature_and_whole_element_unmapped": sum(
            1 for _, mp in maps if not mp.get("features") and not mp.get("feature") and mp.get("unmapped_part")
            and normalize(mp["unmapped_part"]) == normalize(el_text.get(mp["element"], ""))),
        "adjacent_rows_same_claim_identical_features": sum(
            1 for (r1, a), (r2, b) in zip(maps, maps[1:])
            if r1 is r2 and a.get("features") and a.get("features") == b.get("features")
            and a["element"].split(".")[0] == b["element"].split(".")[0]),
        "mappings_with_no_feature": sum(1 for _, mp in maps if not mp.get("features") and not mp.get("feature")),
        "mappings_with_empty_where": sum(1 for _, mp in maps if not mp.get("where")),
    }

    # ---------------------------------------------------------------- claims: numbering, depends_on
    dep = []
    for c in claims:
        first = re.search(r"\bclaim\s+(\d+)", c["text"], re.I)
        fc = int(first[1]) if first else None
        d_on = c.get("depends_on")
        if fc != d_on:
            dep.append({"claim": c["number"], "depends_on": d_on, "first_claim_N_in_text": fc,
                        "head": c["text"][:90]})
    res["claims_check"] = {
        "n_claims": len(claims), "n_dependent": sum(1 for c in claims if c.get("depends_on")),
        "depends_on_vs_first_claim_N_disagree": dep,
        "depends_on_not_lower_number": [c["number"] for c in claims if c.get("depends_on") and c["depends_on"] >= c["number"]],
        "claims_in_no_rejection": sorted(set(claim_text) - {n for r in rejs for n in r["claims"]}),
        "claims_in_art_rejection": sorted({n for r in rejs if r["ground"] in ART for n in r["claims"]}),
        "pending_sentences_in_action": [s.strip()[:200] for s in re.split(r"(?<=\.)\s+", action)
                                        if re.search(r"\bpending\b", s, re.I)][:5],
    }

    # ---------------------------------------------------------------- leftover elements
    mapped = defaultdict(set)
    for r, mp in maps:
        mapped[mp["element"]].add(r["id"])
    art_claims = {n for r in rejs if r["ground"] in ART for n in r["claims"]}
    unm, pre = [], []
    for c in claims:
        if c["number"] not in art_claims:
            continue
        low = normalize(c["text"])
        for k, t in c["elements"].items():
            eid = f"{c['number']}.{k}"
            if eid in mapped:
                continue
            unm.append(eid)
            if low.startswith(normalize(t)) and not c.get("depends_on"):
                pre.append(eid)
    lens_unm = [len(el_text[e].split()) for e in unm]
    # elements code cannot place with the plain lower().find that parse.coverage uses
    nofind = [e for e, t in el_text.items() if claim_text[int(e.split('.')[0])].lower().find(t.lower()) < 0]
    overlap = []
    for c in claims:
        items = list(c["elements"].items())
        for i, (k1, t1) in enumerate(items):
            for k2, t2 in items[i + 1:]:
                a, b = normalize(t1), normalize(t2)
                if a in b or b in a:
                    overlap.append(f"{c['number']}.{k1}~{c['number']}.{k2}")
    res["leftover_elements"] = {
        "elements_in_art_rejected_claims": sum(len(c["elements"]) for c in claims if c["number"] in art_claims),
        "unmapped_elements": len(unm), "unmapped_ids": unm,
        "of_which_preamble_of_independent_claim": len(pre), "preamble_ids": pre,
        "unmapped_token_lengths": dist(lens_unm),
        "elements_not_found_by_plain_find (coverage blind spot)": nofind,
        "element_pairs_one_inside_other": overlap[:30], "element_pairs_one_inside_other_n": len(overlap),
    }

    # ---------------------------------------------------------------- two sources, same field
    two = {}
    rd_by = {r["id"]: r for r in rdg.get("rejections", [])}
    two["rejection_claims_reading_vs_matter(union)"] = [
        {"id": r["id"], "reading": rd_by[r["id"]].get("claims"), "matter": r["claims"],
         "extra_in_matter": sorted(set(r["claims"]) - set(rd_by[r["id"]].get("claims") or []))}
        for r in rejs if r["id"] in rd_by and set(r["claims"]) != set(rd_by[r["id"]].get("claims") or [])]
    mc = []
    for r in rejs:
        mclaims = {int(mp["element"].split(".")[0]) for mp in r.get("mappings", [])}
        if r.get("mappings"):
            mc.append({"id": r["id"], "claims_mapped_not_in_rejection": sorted(mclaims - set(r["claims"])),
                       "rejection_claims_with_no_mapping": sorted(set(r["claims"]) - mclaims),
                       "of_those_reached_by_reference_or_builds_on": sorted(
                           (set(r["claims"]) - mclaims) & ({int(k) for k in r.get("by_reference", {})}))})
    two["rejection_claims_vs_claims_it_maps"] = mc
    st = []
    rejected_any = {n for r in rejs if r["ground"] not in ("objection",) for n in r["claims"]}
    for c in claims:
        s = c.get("status")
        if s == "rejected" and c["number"] not in rejected_any:
            st.append(f"claim {c['number']}: status rejected, in no rejection")
        if s != "rejected" and c["number"] in rejected_any:
            st.append(f"claim {c['number']}: status {s}, but in rejection(s) "
                      f"{[r['id'] for r in rejs if c['number'] in r['claims'] and r['ground'] != 'objection']}")
    two["claim_status_vs_rejection_membership"] = st
    br = []
    for r in rejs:
        for k, v in (r.get("by_reference") or {}).items():
            if int(k) not in r["claims"] or v not in claim_text:
                br.append(f"{r['id']}: {k}->{v} (claim {k} in rejection: {int(k) in r['claims']})")
    two["by_reference_claims_outside_rejection"] = br
    mid = []
    for r in rejs:
        for it in r.get("items", []):
            bad = [n for n in it.get("claims", []) if n not in r["claims"]]
            if bad:
                mid.append(f"{r['id']} item {it.get('id')}: claims {bad} not in the rejection")
    two["item_claims_outside_rejection"] = mid
    two["reading_reference_names_vs_matter_ids"] = [
        f"{r['id']}: reading {rd_by[r['id']].get('references')} -> matter {r['references']}"
        for r in rejs if r["id"] in rd_by and len(rd_by[r["id"]].get("references") or []) != len(r["references"])]
    res["two_sources"] = two

    # ---------------------------------------------------------------- row 5: six-word tie
    rows_by_rej = defaultdict(list)
    for r, mp in maps:
        if mp.get("et_row"):
            rows_by_rej[r["id"]].append({"id": mp["et_row"], "claim": int(mp["element"].split(".")[0]),
                                         "kind": "element", "element": el_text[mp["element"]]})
    tie = {"concessions": 0, "with_row_id": 0, "tied_by_six_words": 0, "tied_to_2plus_rows": 0,
           "untied": 0, "untied_quotes": [], "multi_tied": []}
    for rr in rdg.get("rejections", []):
        uniq = {x["id"]: x for x in rows_by_rej.get(rr["id"], [])}.values()
        for a in rr.get("acknowledged_missing", []) or []:
            tie["concessions"] += 1
            if a.get("row"):
                tie["with_row_id"] += 1
                continue
            hits = [x["id"] for x in uniq if B._concedes(a, x)]
            if hits:
                tie["tied_by_six_words"] += 1
                if len(hits) > 1:
                    tie["tied_to_2plus_rows"] += 1
                    tie["multi_tied"].append({"rej": rr["id"], "claim": a.get("claim"), "rows": hits})
            else:
                tie["untied"] += 1
                tie["untied_quotes"].append(f"{rr['id']} claim {a.get('claim')}: {(a.get('quote') or '')[:110]}")
    tie["matter_mappings_acknowledged_missing_true"] = sum(1 for _, mp in maps if mp.get("acknowledged_missing"))
    tie["matter_acknowledged_unattached"] = sum(len(r.get("acknowledged", [])) for r in rejs)
    res["row5_six_word_tie"] = tie

    # ---------------------------------------------------------------- pinpoints: examiner wheres
    refs = m.references
    wf = Counter()
    keyed = Counter()
    unkeyed_examples = []
    for r, mp in maps:
        ref = refs.get(mp["reference"])
        ws = [f.get("where") for f in (mp.get("features") or [])] + [mp.get("where")]
        for w in {x for x in ws if x}:
            form = where_form(w)
            wf[form] += 1
            hit = ref.passage(w) is not None if ref else False
            keyed[(form, hit)] += 1
            if not hit and len(unkeyed_examples) < 12:
                unkeyed_examples.append(f"{mp['reference']} {w!r}")
    res["mapping_pinpoints"] = {
        "distinct_where_per_mapping_total": sum(wf.values()),
        "by_form": dict(wf),
        "resolve_to_a_passage": {f"{k[0]} | {'keyed' if k[1] else 'NOT keyed'}": v for k, v in keyed.items()},
        "keyed_total": sum(v for k, v in keyed.items() if k[1]),
        "not_keyed_examples": unkeyed_examples,
        "note": "a not-keyed examiner pinpoint means the same-passage question shows '(text not loaded)' for the "
                "examiner side and same_place() can never match a response's [NNNN] form",
    }

    # ---------------------------------------------------------------- oa_page
    pages = []

    def addp(where, v):
        pages.append((where, v))
    for r in rejs:
        addp("rejection", r.get("oa_page"))
        for mp in r.get("mappings", []):
            addp("mapping", mp.get("oa_page"))
        for it in r.get("items", []):
            addp("item", it.get("oa_page"))
        for a in r.get("acknowledged", []):
            addp("acknowledged", a.get("oa_page"))
        if r.get("rationale"):
            addp("rationale", r["rationale"].get("oa_page"))
    for i in raw.get("interpretations", []):
        addp("interpretation", i.get("oa_page"))
    for c in claims:
        if "oa_page" in c:
            addp("claim", c.get("oa_page"))
    valform = Counter()
    for _, v in pages:
        s = str(v or "")
        valform["empty (not placed)" if not s else "N" if re.fullmatch(r"\d+", s) else "N-M" if re.fullmatch(r"\d+-\d+", s)
                 else "form page" if "form" in s else "duplicate page key (pdf)" if "pdf" in s else "other:" + s] += 1
    act_pages = sorted((k for k in refs["action"].passages), key=lambda k: int(re.findall(r"\d+", k)[0]))
    res["oa_page"] = {"n": len(pages), "value_forms": dict(valform),
                      "empty_by_field": dict(Counter(w for w, v in pages if not v)),
                      "non_plain_values": sorted({str(v) for _, v in pages if v and not re.fullmatch(r"\d+(-\d+)?", str(v))}),
                      "action_page_keys": act_pages}

    # ---------------------------------------------------------------- passage index boundary anomalies
    pidx = {}
    for rid, ref in list(refs.items()) + [("spec", m.spec)]:
        if ref is None:
            continue
        ps = ref.passages
        paras = sorted(int(k[1:-1]) for k in ps if re.fullmatch(r"\[\d+\]", k))
        gaps = [(a, b) for a, b in zip(paras, paras[1:]) if b - a > 1]
        missing = sum(b - a - 1 for a, b in gaps)
        para_txt = {k: v for k, v in ps if False} if False else {k: v for k, v in ps.items() if re.fullmatch(r"\[\d+\]", k)}
        no_end = [k for k, v in para_txt.items() if v and v.rstrip()[-1:] not in '.;:)"\u201d!?']
        short = [k for k, v in para_txt.items() if len(v) < 40]
        inner = [k for k, v in para_txt.items() if re.search(r"\[\d{4,5}\]", v)]
        lines = defaultdict(list)
        for k in ps:
            mm = re.fullmatch(r"p\. (\d+), l\. (\d+)", k)
            if mm:
                lines[int(mm[1])].append(int(mm[2]))
        line_gaps = sum(1 for pg, ls in lines.items() for a, b in zip(sorted(ls), sorted(ls)[1:]) if b - a > 1)
        kinds = Counter("[NNNN]" if re.fullmatch(r"\[\d+\]", k) else "claim N" if k.startswith("claim ")
                        else "p. N, l. M" if re.fullmatch(r"p\. \d+, l\. \d+", k) else "p. N" if re.fullmatch(r"p\. \d+", k)
                        else k for k in ps)
        pidx[rid] = {"keys": dict(kinds), "paragraphs": len(paras),
                     "first_last": [paras[0], paras[-1]] if paras else None,
                     "numbering_gaps": len(gaps), "paragraph_numbers_missing": missing,
                     "gap_examples": gaps[:8],
                     "paragraphs_not_ending_in_sentence_punctuation": len(no_end),
                     "no_end_examples": no_end[:8],
                     "paragraphs_under_40_chars": len(short), "short_examples": short[:8],
                     "paragraphs_containing_another_marker": len(inner),
                     "spec_page_line_gaps": line_gaps if lines else None,
                     "spec_pages": len(lines) if lines else None}
    res["passage_index"] = pidx

    # ---------------------------------------------------------------- the file history ("record", LOAD section D)
    rec = raw.get("record") or []
    mailed = raw.get("mailed") or ""
    res["record"] = {
        "entries": len(rec),
        "text_status": dict(Counter(str(r.get("text_status")) for r in rec)),
        "with_passages": sum(1 for r in rec if r.get("passages")),
        "kinds": dict(Counter(str(r.get("kind")) for r in rec)),
        "codes_without_kind": sorted({str(r.get("code")) for r in rec if not r.get("kind") or r.get("kind") in ("other", "unknown")}),
        "dated_after_mailed": [f"{r.get('code')} {r.get('date')}" for r in rec if r.get("date") and mailed and r["date"] > mailed],
        "dated_same_day_as_mailed": [f"{r.get('code') or r.get('id')} {r.get('date')}" for r in rec if r.get("date") == mailed],
        "no_date": [str(r.get("code") or r.get("id")) for r in rec if not r.get("date")],
        "record_notes": raw.get("record_notes"),
    }

    # ---------------------------------------------------------------- figures of record (for figure-not-of-record)
    res["figures"] = {rid: {"figure_entries": len(ref.figures), "figure_names": len(ref.figure_names),
                            "figure_keys_in_passages": sum(1 for k in ref.passages if re.match(r"fig", k, re.I))}
                      for rid, ref in refs.items() if ref.kind != "office_action"}
    return res


def main():
    out = {"cases": {c: one_case(c) for c in CASES}}
    (OUT / "results_load.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print("ok", list(out["cases"]))


if __name__ == "__main__":
    main()
