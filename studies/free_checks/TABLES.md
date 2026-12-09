# Free checks on `patents` (script-made from RESULTS.json)

Snapshot of src taken 2026-12-08 12:10:46. Model calls made: 0. Three real actions and one fictional live pass. Every count is a census of these files, not a rate.

## L1. Per matter: counts (RESULTS.load.cases.*.counts)

| field | real_19082775 | real_19658292 | real_18411942 |
|---|---|---|---|
| claims | 20 | 20 | 20 |
| elements | 68 | 60 | 64 |
| rejections | 3 | 6 | 3 |
| rejections_by_ground | {"102": 1, "103": 2} | {"101": 1, "112a": 1, "112b": 1, "102": 1, "103": 2} | {"odp": 1, "objection": 2} |
| mappings | 77 | 56 | 63 |
| mappings_by_rejection | {"R1": 36, "R2": 39, "R3": 2} | {"R1": 0, "R2": 0, "R3": 0, "R4": 44, "R5": 2, "R6": 10} | {"R1": 63, "X1": 0, "X2": 0} |
| items | 0 | 23 | 2 |
| by_reference_pairs | 0 | 27 | 0 |
| rationales | 2 | 2 | 1 |
| builds_on | {"R2": "R1", "R3": "R1"} | {"R5": "R4", "R6": "R4"} | {} |
| interpretations | 0 | 5 | 0 |
| not_expressible | 9 | 14 | 10 |
| claim_status | {"rejected": 20} | {"rejected": 20} | {"rejected": 19, "objected-allowable": 1} |

## L2. Dropped by code, left out, unconfirmed (source, caveats, null fields)

| field | real_19082775 | real_19658292 | real_18411942 |
|---|---|---|---|
| source.reading.dropped_by_code (n) | 0 | 0 | 0 |
| hold() re-run on example files: dropped | 1 | 3 | 0 |
| reading row_notes with no mapping in matter | E61 | E46, E54, E55 | - |
| LEFT OUT OR CHANGED caveats | 0 | 1 | 0 |
| parse_confirmed_by | None | None | None |
| effective_filing_date | None | None | None |
| final / final_quote | False / None | False / None | False / None |
| read_by groups saying 'not confirmed' | 6 | 6 | 8 |

## L3. Code checks re-run (pass = no failures)

| check | real_19082775 | real_19658292 | real_18411942 |
|---|---|---|---|
| element in claim (n / fail) | 68 / 0 | 60 / 0 | 64 / 0 |
| examiner_words in action (n / fail) | 77 / 0 | 56 / 0 | 63 / 0 |
| unmapped_part slice of element (n / fail) | 23 / 0 | 1 / 0 | 3 / 0 |
|   of which unmapped_part = whole element | 22 | 1 | 3 |
| depends_on vs first 'claim N' (dependents / disagree) | 19 / 0 | 17 / 0 | 19 / 0 |
| claim numbers contiguous 1..N | True | True | True |
| 'pending' sentence in action body | none | Claims 1-20 are currently pending and have been examined. | none |

## L4. Row 3: feature strings (RESULTS.load.cases.*.row3_features)

| measure | real_19082775 | real_19658292 | real_18411942 |
|---|---|---|---|
| feature strings (n) | 38 | 111 | 60 |
| kind | {"figure": 32, "text": 6} | {"figure": 59, "text": 52} | {"text": 60} |
| chars: median (p10-p90) | 2 (1-36) | 36 (11-102) | 77 (39-149) |
| bare numerals n (%) | 27 (71.1%) | 0 (0.0%) | 0 (0.0%) |
| <= 3 characters n (%) | 27 (71.1%) | 0 (0.0%) | 0 (0.0%) |
| one token n (%) | 27 (71.1%) | 10 (9.0%) | 0 (0.0%) |
| found more than once in action (whole word) n (%) | 23 (60.5%) | 80 (72.1%) | 52 (86.7%) |
| substring hits > whole-word hits (n) | 15 | 0 | 2 |
| feature NOT in its own row's examiner words | 0 | 32 | 20 |
| feature string shaped like a pinpoint | 0 | 9 | 0 |
| mappings with no feature / of which whole element unmapped | 47 / 22 | 5 / 1 | 3 / 3 |
| adjacent rows (same claim) with identical features | 0 | 7 | 0 |

## L5. Leftover (unmapped) elements in art-rejected claims

| measure | real_19082775 | real_19658292 | real_18411942 |
|---|---|---|---|
| elements in art-rejected claims | 68 | 60 | 63 |
| unmapped | 6 (1.a, 6.d, 7.d, 8.d, 9.d, 10.d) | 8 (1.a, 2.b, 11.b, 16.d, 16.f, 16.h, 19.c, 20.b) | 0 () |
| of which preamble of an independent claim | 1 | 1 | 0 |
| elements overlapping another element | 0 | 0 | 0 |

## L6. Two sources for one field (row 10 and others)

| comparison | real_19082775 | real_19658292 | real_18411942 |
|---|---|---|---|
| rejection claims: reading vs matter (union) | [] | [{"id": "R4", "reading": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13], "matter": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 19, 20], "extra_in_matter": [15, 16, 19, 20]}] | [] |
| claims mapped but not in rejection / rejection claims never mapped | R1: []/[]; R2: []/[]; R3: []/[] | R4: []/[]; R5: []/[]; R6: []/[] | R1: []/[] |
| claim status vs rejection membership | 0 | 0 | 0 |
| by_reference claim outside its rejection | 0 | 0 | 0 |
| item claims outside its rejection | 0 | 0 | 0 |

## L7. Row 5: concessions and the six-word tie

| measure | real_19082775 | real_19658292 | real_18411942 |
|---|---|---|---|
| concessions | 17 | 4 | 0 |
| with_row_id | 17 | 4 | 0 |
| tied_by_six_words | 0 | 0 | 0 |
| tied_to_2plus_rows | 0 | 0 | 0 |
| untied | 0 | 0 | 0 |
| matter_mappings_acknowledged_missing_true | 17 | 4 | 0 |
| matter_acknowledged_unattached | 0 | 0 | 0 |

## L8. Examiner pinpoints on mappings: do they key into the passage index?

| measure | real_19082775 | real_19658292 | real_18411942 |
|---|---|---|---|
| distinct where strings (per mapping) | 28 | 105 | 63 |
| by form | {"single figure": 26, "paragraph NNNN (words)": 1, "abstract": 1} | {"compound (several pinpoints)": 67, "PNNNN-PNNNN range": 14, "single figure": 5, "other": 17, "PNNNN (examiner form)": 2} | {"claim N": 63} |
| keyed to a passage | 1 | 0 | 63 |

## L9. oa_page placement

| measure | real_19082775 | real_19658292 | real_18411942 |
|---|---|---|---|
| oa_page fields | 82 | 92 | 70 |
| value forms | {"N": 63, "N-M": 19} | {"N": 79, "N-M": 11, "empty (not placed)": 2} | {"N": 67, "N-M": 1, "empty (not placed)": 2} |
| empty by field | {} | {"mapping": 2} | {"mapping": 2} |

## L10. Passage index boundary signals (RESULTS.load.cases.*.passage_index, RESULTS.passage_cuts)

| case | source | keys | para number gaps | para not ending . ; : ) | para < 40 chars | cut at heading | cut dropping > 20 words | markers treated as text | spec page:line gaps |
|---|---|---|---|---|---|---|---|---|---|
| real_19082775 | strempke | {"abstract": 1, "[NNNN]": 176, "claim N": 42} | 0 | 0 | 0 | 11 | 0 | 0 | - |
| real_19082775 | friedebach | {"abstract": 1, "[NNNN]": 32, "claim N": 17} | 0 | 1 | 0 | 4 | 0 | 0 | - |
| real_19082775 | action | {"p. N": 8} | 0 | 0 | 0 | - | - | - | - |
| real_19082775 | spec | {"p. N, l. M": 257, "p. N": 11} | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| real_19658292 | vladimirova | {"abstract": 1, "[NNNN]": 109, "claim N": 20} | 0 | 13 | 2 | 4 | 0 | 0 | - |
| real_19658292 | denton | {"abstract": 1, "[NNNN]": 150, "claim N": 20} | 0 | 4 | 0 | 3 | 0 | 0 | - |
| real_19658292 | shinde | {"abstract": 1, "[NNNN]": 191, "claim N": 20} | 0 | 19 | 16 | 5 | 1 | 1 | - |
| real_19658292 | action | {"p. N": 23} | 0 | 0 | 0 | - | - | - | - |
| real_19658292 | spec | {"p. N, l. M": 4099, "p. N": 135} | 0 | 0 | 0 | 0 | 0 | 0 | 12 |
| real_18411942 | wang | {"abstract": 1, "claim N": 19} | 0 | 0 | 0 | 0 | 0 | 0 | - |
| real_18411942 | action | {"p. N": 13} | 0 | 0 | 0 | - | - | - | - |
| real_18411942 | spec | {"[NNNN]": 1148} | 0 | 32 | 23 | 0 | 0 | 0 | - |

## L11. Figures of record (feed figure-not-of-record and Depicts captions)

| case | ref | figure entries | figure_names | figure keys in passages |
|---|---|---|---|---|
| real_19082775 | strempke | 24 | 0 | 0 |
| real_19082775 | friedebach | 5 | 0 | 0 |
| real_19658292 | vladimirova | 16 | 0 | 0 |
| real_19658292 | denton | 0 | 0 | 0 |
| real_19658292 | shinde | 0 | 0 | 0 |
| real_18411942 | wang | 0 | 0 | 0 |

## L12. File history ('record', LOAD section D)

| measure | real_19082775 | real_19658292 | real_18411942 |
|---|---|---|---|
| entries | 29 | 31 | 34 |
| text status | {"None": 4, "page images only, no text layer; not OCR'd here": 24, "the PDF's own text layer (not OCR); pages keyed 'p. N' by PDF page": 1} | {"None": 5, "page images only, no text layer; not OCR'd here": 24, "the PDF's own text layer (not OCR); pages keyed 'p. N' by PDF page": 2} | {"None": 4, "page images only, no text layer; not OCR'd here": 1, "listed in the capture's wrapper index only; not captured": 27, "captured as the specification (spec.txt)": 1, "captured as the claims as examined (record/claims-examined.txt)": 1} |
| entries with passages | 2 | 3 | 1 |
| codes with kind 'other' | ADS, BIB, N417.PYMT, OATH, PA.., SCORE, SRFW, SRNT, WFEE | ADS, BIB, FWCLM, N417.PYMT, PA.., SCORE, SRFW, SRNT, TRNA, TRNA.FEE, WFEE | ADS, BIB, ECOMM.AUTH, FWCLM, N417.PYMT, OATH, PA.., SCORE, SRFW, SRNT, TRAN.LET, TRNA, WFEE |
| dated after the action | 0 | 0 | 0 |
| dated the same day as the action (incl. the action) | 892 2026-10-30, BIB 2026-10-30, CTNF 2026-10-30, SRFW 2026-10-30, SRNT 2026-10-30 | 892 2026-10-29, BIB 2026-10-29, CTNF 2026-10-29, FWCLM 2026-10-29, NTC.PUB 2026-10-29, SRFW 2026-10-29, SRNT 2026-10-29, SRNT 2026-10-29, SRNT 2026-10-29 | CTNF 2024-12-17, 892 2024-12-17, FWCLM 2024-12-17, SRFW 2024-12-17, SRNT 2024-12-17, BIB 2024-12-17, 1449 2024-12-17 |

## A1. Model calls by file (RESULTS.adapt.calls)

| file | calls | by role:kind | by model | errors | timed out | secs |
|---|---|---|---|---|---|---|
| live (top: calls.json, 15 calls) | 15 | {"writer": 6, "reader": 1, "judge:supports": 4, "judge:matches": 4} | {"claude-sonnet-5-5": 10, "claude-opus-5-5": 5} | 0 | 0 | 51.4 |
| run1-judge0.2 | 23 | {"judge:supports": 10, "judge:absent": 2, "judge:sufficient": 4, "reader": 1, "judge:matches": 6} | {"claude-sonnet-5-5": 11, "claude-opus-5-5": 12} | 0 | 0 | 96.9 |
| run2-judge0.3 | 25 | {"judge:absent": 2, "judge:supports": 12, "judge:sufficient": 4, "reader": 1, "judge:matches": 6} | {"claude-sonnet-5-5": 12, "claude-opus-5-5": 13} | 0 | 0 | 79.8 |
| run3 (lanes/ADAPT/calls.run3.json) | 28 | {"writer": 12, "reader": 2, "judge:supports": 4, "judge:absent": 2, "judge:matches": 4, "judge:sufficient": 4} | {"claude-sonnet-5-5": 19, "claude-opus-5-5": 9} | 0 | 0 | 107.6 |

## A2. Verdict caches (RESULTS.adapt.verdict_caches)

| cache | verdicts | ok by kind | SPLIT | (retried) | person labels | shown starts with [source] label |
|---|---|---|---|---|---|---|
| run1-judge0.2\verdicts.adapt-judge-0.2.json | 11 | {"absent": "1/1", "matches": "0/3", "sufficient": "1/2", "supports": "0/5"} | 2 | 0 | 0 | 0 |
| run2-judge0.3\verdicts.adapt-judge-0.3.json | 12 | {"absent": "1/1", "matches": "0/3", "sufficient": "1/2", "supports": "6/6"} | 0 | 0 | 0 | 0 |
| verdicts.adapt-judge-0.3.json | 23 | {"absent": "2/2", "matches": "3/7", "sufficient": "2/4", "supports": "9/10"} | 1 | 0 | 0 | 0 |

## A3. Cache key: which config.name reproduces the stored keys

| cache | result |
|---|---|
| run1-judge0.2\verdicts.adapt-judge-0.2.json | {"no name": 11} |
| run2-judge0.3\verdicts.adapt-judge-0.3.json | {"no name": 12} |
| verdicts.adapt-judge-0.3.json | {"no name": 23} |
| keys shared by the 0.2 and 0.3 caches | 10 of 11 / 12 |
| shared keys whose ok differs between 0.2 and 0.3 | 4 |

## A4. Reader stability (3 saved runs + hand reading)

| pair | kind+source common / only-a / only-b (Jaccard) | structured fields common / only-a / only-b (Jaccard) |
|---|---|---|
| run1 vs run2 | 9 / 0 / 0 (1.0) | 9 / 0 / 0 (1.0) |
| run1 vs run3 | 9 / 0 / 0 (1.0) | 9 / 0 / 0 (1.0) |
| run1 vs hand | 7 / 2 / 3 (0.583) | 7 / 2 / 3 (0.583) |
| run2 vs run3 | 9 / 0 / 0 (1.0) | 9 / 0 / 0 (1.0) |
| run2 vs hand | 7 / 2 / 3 (0.583) | 7 / 2 / 3 (0.583) |
| run3 vs hand | 7 / 2 / 3 (0.583) | 7 / 2 / 3 (0.583) |
| attack -> fact kinds | {"run1": [["rej-102", "MissingElement", ["absent", "teaches"]], ["rej-103", "DefeatsReference", ["asserted", "teaches", "teaches"]]], "run2": [["rej-102", "MissingElement", ["absent", "teaches"]], ["rej-103", "DefeatsReference", ["asserted", "teaches", "teaches"]]], "run3": [["rej-102", "MissingElement", ["absent", "teaches"]], ["rej-103", "DefeatsReference", ["teaches", "teaches"]]], "hand": [["rej-102", "MissingElement", ["absent"]], ["rej-103", "DefeatsReference", ["teaches", "teaches"]]]} |  |

## A5. Citation reader outputs (RESULTS.adapt.citations)

| case | citations | calls | failed (first run) | failed (saved recheck) | failed (snapshot code now) | recheck failures by note | pinpoint keyed? | quotes holding inner quote marks | one quote on several pinpoints | regex path |
|---|---|---|---|---|---|---|---|---|---|---|
| 19082775 | 118 | 21 | 6 | 6 | 5 | {"not in ref | Action": 2, "not in ref | Strempke": 3, "in ref, not at pinpoint | Strempke": 1} | {"range | keyed": 2, "range | NOT keyed": 5, "single | keyed": 102, "single | NOT keyed": 9} | 4 | 2 | 0 on 15 chunks |
| 19658292 | 159 | 25 | 13 | 14 | 11 | {"in ref, not at pinpoint | Spec.": 2, "not in ref | Action": 1, "not in ref | Spec.": 2, "not in ref | Vladimirova": 4, "in ref, not at pinpoint | Action": 5} | {"range | NOT keyed": 8, "single | keyed": 101, "range | keyed": 24, "single | NOT keyed": 26} | 1 | 3 | 0 on 21 chunks |
| 18411942 | 41 | 9 | 5 | 5 | 2 | {"not in ref | Action": 3, "in ref, not at pinpoint | Action": 1, "not in ref | Wang": 1} | {"single | keyed": 33, "range | NOT keyed": 8} | 2 | 0 | 0 on 6 chunks |

Totals: {"citations_found_first_run": 318, "failed_first_run": 24, "failed_recheck": 25, "failed_snapshot_recheck": 18, "regex_path_citations_on_saved_chunks": 0}. failures.md class letters: {"rows": 25, "by_class_letter": {"A": 6, "B": 5, "C": 2, "E": 8, "F": 1, "D": 3}, "legend_for_classes_present_in_file": false}

## A6. Sentence splitter (exegize.sentences)

| text | sentences | quotes | quotes split across sentences | cites checked | cites split | sentences < 15 chars |
|---|---|---|---|---|---|---|
| hinge/draft.txt | 10 | 4 | 0 | 0 | 0 | 0 |
| live/argue.template.txt | 17 | 3 | 0 | 0 | 0 | 0 |
| live/argue.written.txt | 16 | 3 | 0 | 0 | 0 | 0 |
| live/roundtrip.json text | 16 | 3 | 0 | 0 | 0 | 0 |
| real_19082775 draft chunks (saved paragraphs only) | 154 | 126 | 1 | 80 | 0 | 5 |
| real_19658292 draft chunks (saved paragraphs only) | 220 | 178 | 2 | 132 | 0 | 10 |
| real_18411942 draft chunks (saved paragraphs only) | 68 | 40 | 5 | 34 | 0 | 1 |

## A7. exegize._QUOTE pairing on real draft chunks

| case | quote matches | plainly mis-paired | examples |
|---|---|---|---|
| real_19082775 | 126 | 0 |  |
| real_19658292 | 178 | 0 |  |
| real_18411942 | 40 | 4 | , so that the clause reads  / . The amendment is shown with double brackets, which 37 CFR 1.121(c)(2) permits  /  This amendment corrects a typographical error only. It adds no limitation, does / ), stating that  |

## A8. Judge look-up passes (rows 14-16; two saved logs)

| log | case | mode | model | ok | look-ups | n |
|---|---|---|
| lookup_live.log | needs-lookup | without look-ups | claude-sonnet-5-5 | ok=false | lookups=0 seen in the (cut) line | 1 |
| lookup_live.log | needs-lookup | with look-ups | claude-sonnet-5-5 | ok=false | lookups=0 seen in the (cut) line | 1 |
| lookup_live.log | no-lookup-needed | with look-ups | claude-sonnet-5-5 | ok=true | lookups=0 seen in the (cut) line | 1 |
| lookup_live.log | needs-lookup | without look-ups | claude-opus-5-5 | ok=false | lookups=0 seen in the (cut) line | 1 |
| lookup_live.log | needs-lookup | with look-ups | claude-opus-5-5 | ok=false | lookups=0 seen in the (cut) line | 1 |
| lookup_live.log | no-lookup-needed | with look-ups | claude-opus-5-5 | ok=true | lookups=0 seen in the (cut) line | 1 |
| lookup_live.second.log | needs-lookup | without look-ups | claude-sonnet-5-5 | ok=false | lookups=0 seen in the (cut) line | 1 |
| lookup_live.second.log | needs-lookup | with look-ups | claude-sonnet-5-5 | ok=true | lookups=1 | 1 |
| lookup_live.second.log | no-lookup-needed | with look-ups | claude-sonnet-5-5 | ok=true | lookups=0 seen in the (cut) line | 1 |
| lookup_live.second.log | needs-lookup | without look-ups | claude-opus-5-5 | ok=false | lookups=0 seen in the (cut) line | 1 |
| lookup_live.second.log | needs-lookup | with look-ups | claude-opus-5-5 | ok=false | lookups=0 seen in the (cut) line | 1 |
| lookup_live.second.log | no-lookup-needed | with look-ups | claude-opus-5-5 | ok=true | lookups=0 seen in the (cut) line | 1 |
| lookup_live.log | {'total': 6, 'errors': 0, 'by': {'judge claude-sonnet-5-5': 3, 'judge claude-opus-5-5': 3}, 'secs': 31.2, 'lookups': 0, 'lookups_not_found': 0} |  |
| lookup_live.second.log | {'total': 7, 'errors': 0, 'by': {'judge claude-sonnet-5-5': 4, 'judge claude-opus-5-5': 3}, 'secs': 18.8, 'lookups': 1, 'lookups_not_found': 0} |  |

Writer: 6 paragraphs, attempts {'1': 6}, refused by guard 0, length ratio out/in [1.05, 1.01, 1.07, 1.12, 1.01, 1.19]. Round trip: {"live/roundtrip.json": {"same": false, "differences": 1, "wording": 2, "refused": 0}, "lanes/ADAPT/roundtrip.run3.json": {"same": false, "differences": 2, "wording": 1, "refused_paragraphs": 0}}

