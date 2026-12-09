"""Merge results_load.json, results_passage_cuts.json, results_adapt.json into RESULTS.json and write TABLES.md.

Run after load_checks.py, passage_cuts.py, adapt_checks.py.  python -B make_tables.py
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent


def jl(n):
    return json.loads((OUT / n).read_text(encoding="utf-8"))


L, P, A = jl("results_load.json"), jl("results_passage_cuts.json"), jl("results_adapt.json")
meta = {"snapshot_taken_at": (OUT / "snap" / "TAKEN_AT.txt").read_text().strip(),
        "repo_head": "797373b plus uncommitted edits by other lanes; everything read from snap/ (a copy)",
        "model_calls_made": 0,
        "inputs": "C:\\dev\\patents\\examples\\{real_19082775,real_19658292,real_18411942,hinge}, C:\\dev\\patents\\lanes\\ADAPT",
        "scope_warning": "Three real actions and one fictional live pass. Every count is a census of these files, not a rate."}
R = {"meta": meta, "load": L, "passage_cuts": P, "adapt": A}
(OUT / "RESULTS.json").write_text(json.dumps(R, indent=1, ensure_ascii=False), encoding="utf-8")

C = L["cases"]
cases = list(C)
md = ["# Free checks on `patents` (script-made from RESULTS.json)", "",
      f"Snapshot of src taken {meta['snapshot_taken_at']}. Model calls made: 0. {meta['scope_warning']}", ""]


def table(title, header, rows):
    md.append(f"## {title}")
    md.append("")
    md.append("| " + " | ".join(header) + " |")
    md.append("|" + "---|" * len(header))
    for r in rows:
        md.append("| " + " | ".join(str(x) for x in r) + " |")
    md.append("")


table("L1. Per matter: counts (RESULTS.load.cases.*.counts)", ["field"] + cases, [
    [k] + [json.dumps(C[c]["counts"][k], ensure_ascii=False) for c in cases]
    for k in ("claims", "elements", "rejections", "rejections_by_ground", "mappings", "mappings_by_rejection",
              "items", "by_reference_pairs", "rationales", "builds_on", "interpretations", "not_expressible",
              "claim_status")])
table("L2. Dropped by code, left out, unconfirmed (source, caveats, null fields)", ["field"] + cases, [
    ["source.reading.dropped_by_code (n)"] + [C[c]["source"]["dropped_count"] for c in cases],
    ["hold() re-run on example files: dropped"] + [C[c]["code_checks"]["hold_rerun_on_example_files"]["dropped"] for c in cases],
    ["reading row_notes with no mapping in matter"] + [", ".join(C[c]["row_notes_without_mapping"]) or "-" for c in cases],
    ["LEFT OUT OR CHANGED caveats"] + [len(C[c]["left_out_or_changed"]) for c in cases],
    ["parse_confirmed_by"] + [C[c]["null_or_unconfirmed"]["parse_confirmed_by"] for c in cases],
    ["effective_filing_date"] + [C[c]["null_or_unconfirmed"]["effective_filing_date"] for c in cases],
    ["final / final_quote"] + [f"{C[c]['null_or_unconfirmed']['final']} / {C[c]['null_or_unconfirmed']['final_quote_in_reading']}" for c in cases],
    ["read_by groups saying 'not confirmed'"] + [C[c]["null_or_unconfirmed"]["read_by_values_saying_not_confirmed"] for c in cases],
])
table("L3. Code checks re-run (pass = no failures)", ["check"] + cases, [
    ["element in claim (n / fail)"] + [f"{C[c]['code_checks']['element_in_claim (element-not-in-claim)']['n']} / {len(C[c]['code_checks']['element_in_claim (element-not-in-claim)']['fail'])}" for c in cases],
    ["examiner_words in action (n / fail)"] + [f"{C[c]['code_checks']['examiner_words_in_action']['n']} / {len(C[c]['code_checks']['examiner_words_in_action']['fail'])}" for c in cases],
    ["unmapped_part slice of element (n / fail)"] + [f"{C[c]['code_checks']['unmapped_part_slice_of_element']['n']} / {len(C[c]['code_checks']['unmapped_part_slice_of_element']['fail'])}" for c in cases],
    ["  of which unmapped_part = whole element"] + [C[c]["code_checks"]["unmapped_part_equals_whole_element"] for c in cases],
    ["depends_on vs first 'claim N' (dependents / disagree)"] + [f"{C[c]['claims_check']['n_dependent']} / {len(C[c]['claims_check']['depends_on_vs_first_claim_N_disagree'])}" for c in cases],
    ["claim numbers contiguous 1..N"] + [C[c]["counts"]["claim_numbers_contiguous_1_to_N"] for c in cases],
    ["'pending' sentence in action body"] + [("; ".join(C[c]["claims_check"]["pending_sentences_in_action"]) or "none") for c in cases],
])
f = {c: C[c]["row3_features"] for c in cases}
table("L4. Row 3: feature strings (RESULTS.load.cases.*.row3_features)", ["measure"] + cases, [
    ["feature strings (n)"] + [f[c]["n_feature_strings"] for c in cases],
    ["kind"] + [json.dumps(f[c]["kind"]) for c in cases],
    ["chars: median (p10-p90)"] + [f"{f[c]['chars'].get('median')} ({f[c]['chars'].get('p10')}-{f[c]['chars'].get('p90')})" for c in cases],
    ["bare numerals n (%)"] + [f"{f[c]['bare_numerals']} ({f[c]['bare_numerals_pct']}%)" for c in cases],
    ["<= 3 characters n (%)"] + [f"{f[c]['le_3_chars']} ({f[c]['le_3_chars_pct']}%)" for c in cases],
    ["one token n (%)"] + [f"{f[c]['one_token']} ({f[c]['one_token_pct']}%)" for c in cases],
    ["found more than once in action (whole word) n (%)"] + [f"{f[c]['found_more_than_once_wholeword']} ({f[c]['found_more_than_once_pct']}%)" for c in cases],
    ["substring hits > whole-word hits (n)"] + [f[c]["substring_occurrences_ge_wholeword"] for c in cases],
    ["feature NOT in its own row's examiner words"] + [f[c]["feature_not_in_own_row_examiner_words"] for c in cases],
    ["feature string shaped like a pinpoint"] + [len(f[c]["feature_strings_shaped_like_a_pinpoint"]) for c in cases],
    ["mappings with no feature / of which whole element unmapped"] + [f"{f[c]['mappings_with_no_feature']} / {f[c]['mappings_no_feature_and_whole_element_unmapped']}" for c in cases],
    ["adjacent rows (same claim) with identical features"] + [f[c]["adjacent_rows_same_claim_identical_features"] for c in cases],
])
lo = {c: C[c]["leftover_elements"] for c in cases}
table("L5. Leftover (unmapped) elements in art-rejected claims", ["measure"] + cases, [
    ["elements in art-rejected claims"] + [lo[c]["elements_in_art_rejected_claims"] for c in cases],
    ["unmapped"] + [f"{lo[c]['unmapped_elements']} ({', '.join(lo[c]['unmapped_ids'])})" for c in cases],
    ["of which preamble of an independent claim"] + [lo[c]["of_which_preamble_of_independent_claim"] for c in cases],
    ["elements overlapping another element"] + [lo[c]["element_pairs_one_inside_other_n"] for c in cases],
])
two = {c: C[c]["two_sources"] for c in cases}
table("L6. Two sources for one field (row 10 and others)", ["comparison"] + cases, [
    ["rejection claims: reading vs matter (union)"] + [json.dumps(two[c]["rejection_claims_reading_vs_matter(union)"]) for c in cases],
    ["claims mapped but not in rejection / rejection claims never mapped"] + [
        "; ".join(f"{x['id']}: {x['claims_mapped_not_in_rejection']}/{x['rejection_claims_with_no_mapping']}" for x in two[c]["rejection_claims_vs_claims_it_maps"]) for c in cases],
    ["claim status vs rejection membership"] + [len(two[c]["claim_status_vs_rejection_membership"]) for c in cases],
    ["by_reference claim outside its rejection"] + [len(two[c]["by_reference_claims_outside_rejection"]) for c in cases],
    ["item claims outside its rejection"] + [len(two[c]["item_claims_outside_rejection"]) for c in cases],
])
t = {c: C[c]["row5_six_word_tie"] for c in cases}
table("L7. Row 5: concessions and the six-word tie", ["measure"] + cases, [
    [k] + [t[c][k] for c in cases] for k in ("concessions", "with_row_id", "tied_by_six_words", "tied_to_2plus_rows",
                                              "untied", "matter_mappings_acknowledged_missing_true", "matter_acknowledged_unattached")])
mp = {c: C[c]["mapping_pinpoints"] for c in cases}
table("L8. Examiner pinpoints on mappings: do they key into the passage index?", ["measure"] + cases, [
    ["distinct where strings (per mapping)"] + [mp[c]["distinct_where_per_mapping_total"] for c in cases],
    ["by form"] + [json.dumps(mp[c]["by_form"]) for c in cases],
    ["keyed to a passage"] + [mp[c]["keyed_total"] for c in cases],
])
op = {c: C[c]["oa_page"] for c in cases}
table("L9. oa_page placement", ["measure"] + cases, [
    ["oa_page fields"] + [op[c]["n"] for c in cases],
    ["value forms"] + [json.dumps(op[c]["value_forms"]) for c in cases],
    ["empty by field"] + [json.dumps(op[c]["empty_by_field"]) for c in cases],
])
rows = []
for c in cases:
    for rid, v in C[c]["passage_index"].items():
        cut = P.get(f"{c}:{rid}", {})
        rows.append([c, rid, json.dumps(v["keys"]), v["numbering_gaps"], v["paragraphs_not_ending_in_sentence_punctuation"],
                     v["paragraphs_under_40_chars"], cut.get("paragraphs_cut_at_heading", "-"),
                     cut.get("cut_dropping_over_20_words", "-"), cut.get("markers_treated_as_text", "-"),
                     v["spec_page_line_gaps"] if v["spec_page_line_gaps"] is not None else "-"])
table("L10. Passage index boundary signals (RESULTS.load.cases.*.passage_index, RESULTS.passage_cuts)",
      ["case", "source", "keys", "para number gaps", "para not ending . ; : )", "para < 40 chars", "cut at heading",
       "cut dropping > 20 words", "markers treated as text", "spec page:line gaps"], rows)
fg = []
for c in cases:
    for rid, v in C[c]["figures"].items():
        fg.append([c, rid, v["figure_entries"], v["figure_names"], v["figure_keys_in_passages"]])
table("L11. Figures of record (feed figure-not-of-record and Depicts captions)",
      ["case", "ref", "figure entries", "figure_names", "figure keys in passages"], fg)

rc = {c: C[c].get("record", {}) for c in cases}
table("L12. File history ('record', LOAD section D)", ["measure"] + cases, [
    ["entries"] + [rc[c].get("entries") for c in cases],
    ["text status"] + [json.dumps(rc[c].get("text_status")) for c in cases],
    ["entries with passages"] + [rc[c].get("with_passages") for c in cases],
    ["codes with kind 'other'"] + [", ".join(rc[c].get("codes_without_kind", [])) for c in cases],
    ["dated after the action"] + [len(rc[c].get("dated_after_mailed", [])) for c in cases],
    ["dated the same day as the action (incl. the action)"] + [", ".join(rc[c].get("dated_same_day_as_mailed", [])) for c in cases],
])

# ---------------------------------------------------------------- ADAPT
ca = A["calls"]
table("A1. Model calls by file (RESULTS.adapt.calls)", ["file", "calls", "by role:kind", "by model", "errors", "timed out", "secs"],
      [[k, v["n_calls"], json.dumps(v["by_role_and_kind"]), json.dumps(v["by_model"]), v["errors"], v["timed_out"], v["secs_total"]]
       for k, v in ca.items()])
vc = A["verdict_caches"]
table("A2. Verdict caches (RESULTS.adapt.verdict_caches)", ["cache", "verdicts", "ok by kind", "SPLIT", "(retried)", "person labels", "shown starts with [source] label"],
      [[k, v["n_verdicts"], json.dumps(v["ok_by_kind"]), v["split"], v["retried_in_by_or_reason"], v["labelled_by_person"],
        v["shown_starts_with_source_label"]] for k, v in vc.items()])
ck = A["cache_key"]
table("A3. Cache key: which config.name reproduces the stored keys", ["cache", "result"],
      [[k, json.dumps(v)] for k, v in ck["stored_keys_reproduced_with_config_name"].items()]
      + [["keys shared by the 0.2 and 0.3 caches", f"{ck['keys_shared_by_0.2_and_0.3_caches']} of {ck['n_0.2']} / {ck['n_0.3']}"],
         ["shared keys whose ok differs between 0.2 and 0.3", ck["same_key_different_verdict_ok"]]])
rs = A["reader_stability"]
table("A4. Reader stability (3 saved runs + hand reading)", ["pair", "kind+source common / only-a / only-b (Jaccard)", "structured fields common / only-a / only-b (Jaccard)"],
      [[p, "{common} / {a} / {b} ({jaccard})".format(common=v["kind+source"]["common"], a=list(v["kind+source"].values())[1],
                                                     b=list(v["kind+source"].values())[2], jaccard=v["kind+source"]["jaccard"]),
        "{common} / {a} / {b} ({jaccard})".format(common=list(v.values())[1]["common"], a=list(list(v.values())[1].values())[1],
                                                  b=list(list(v.values())[1].values())[2], jaccard=list(v.values())[1]["jaccard"])]
       for p, v in rs["pairs"].items()]
      + [["attack -> fact kinds", json.dumps(rs["attacks_with_fact_kinds"]), ""]])
ci = A["citations"]
rows = []
for c in ("19082775", "19658292", "18411942"):
    x = ci[c]
    rows.append([c, x["saved"]["summary_saved"]["citations_found"], x["saved"]["summary_saved"]["model_calls"],
                 x["saved"]["failed"], x["saved.recheck"]["failed"], x["recheck_with_snapshot_code"]["results"].get("failed", 0),
                 json.dumps(x["saved.recheck"]["failed_by_note"]), json.dumps(x["pinpoints_keyed"]),
                 x["quote_with_inner_quote_marks"], x["same_quote_several_pinpoints"],
                 f"{x['regex_path_on_saved_chunks']['citations_found']} on {x['regex_path_on_saved_chunks']['chunks_available']} chunks"])
table("A5. Citation reader outputs (RESULTS.adapt.citations)",
      ["case", "citations", "calls", "failed (first run)", "failed (saved recheck)", "failed (snapshot code now)",
       "recheck failures by note", "pinpoint keyed?", "quotes holding inner quote marks", "one quote on several pinpoints",
       "regex path"], rows)
md.append(f"Totals: {json.dumps(ci['totals'])}. failures.md class letters: {json.dumps(ci['failures_md'])}")
md.append("")
sp = A["sentences"]
table("A6. Sentence splitter (exegize.sentences)", ["text", "sentences", "quotes", "quotes split across sentences",
                                                    "cites checked", "cites split", "sentences < 15 chars"],
      [[k, v["sentences"], v["quotes"], v["quote_split_across_sentences"], v["cites_checked"], v["cite_split_across_sentences"],
        v["sentences_under_15_chars"]] for k, v in sp.items()])
table("A7. exegize._QUOTE pairing on real draft chunks", ["case", "quote matches", "plainly mis-paired", "examples"],
      [[k, v["quote_matches"], v["plainly_mispaired"], " / ".join(v["examples"])] for k, v in A["quote_pairing"].items()])
lk = A["lookups"]
table("A8. Judge look-up passes (rows 14-16; two saved logs)", ["log", "case | mode | model | ok | look-ups", "n"],
      [[nm, k, n] for nm, v in lk.items() if isinstance(v, dict) and "by_case_mode_ok" in v for k, n in v["by_case_mode_ok"].items()]
      + [[nm, v["summary_line"], ""] for nm, v in lk.items() if isinstance(v, dict) and "summary_line" in v])
w = A["writer"]
md.append(f"Writer: {w['paragraphs']} paragraphs, attempts {w['attempts']}, refused by guard {w['refused_by_guard_saved']}, "
          f"length ratio out/in {w['char_ratio_out_over_in']}. Round trip: {json.dumps(A['round_trip'])}")
md.append("")
(OUT / "TABLES.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("wrote RESULTS.json and TABLES.md")
