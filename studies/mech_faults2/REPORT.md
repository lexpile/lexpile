# Planted mechanical faults, re-run at commit 59e5288: report

ET1, 2026-12-08. Written by the lead from the sub-session hand-back and checked against TABLES.md (script-made). Code only: no model call, no network. First run: ..\mech_faults\REPORT.md (library copy of 15:29).

## Result

The same 6,472 planted faults on the same 202 verified citations (reference text identical in both copies, checked by hash). Most holes are closed; two regressions.

### Holes from the first run (caught, old → new)

| Fault | Old | New | Status |
|---|---|---|---|
| Quote cited to the next paragraph (b_next) | 18/194 | 194/194 | closed |
| Quote cited to the previous paragraph (b_prev) | 18/188 | 187/188 | closed; the one left is a doubtful label (the words are also on the cited page) |
| Numeral cut short (e2) | 0/49 | 49/49 | closed |
| Quote starting mid-word (k7) | 0/84 | 84/84 | closed |
| Negative prefix dropped (k8) | 0/151 | 151/151 | closed |
| Ellipsis dropping "not" (f5) | 0/21 | 20/21 | closed; the one left is a doubtful label (a positive sentence with the same words is on the page) |
| Wrong place in an examiner pinpoint form (h2) | 189/972 | 824/972 | partly closed |

Still open in h2: 147 pass by whole-document fallback because no passage resolves for the pinpoint: "col. 3, ll. 1-5" on paragraph-keyed references 142, "pp. N-N+1" past the indexed pages 4, a claim range past the indexed claims 1 (Reference.resolve model.py:559, cited_parts model.py:383, fallback model.py:913-923). Sound citations passing only by that fallback (h1): 771/964 → 142/964.

### Wrong refusals from the first run (refused, old → new)

Ligature 51/51 → 0/51; soft hyphen 179/179 → 0/179; line-break hyphen 179/179 → 0/179. Real unchanged citations: 165 verified / 7 fallback / 18 failed → 170 / 3 / 17.

### Regressions

1. **Sound ellipsis quotes newly refused (f2): 0/202 → 13/202.** All refused as `elision-drops-negation`: the omitted words contain a word from a closed list ("not", "no", "without", "unless", "except", "fails", "neither", "nor"; ELISION_NEGATIONS model.py:183, gap check :299). In some the negation in the gap does not bear on the quoted words (Strempke [0100], gap holds "unless"); in others it does (Vladimirova [0083], "administer (or not to administer) the"). This is the rule as designed: it refuses any elision over a negation word, whether or not the meaning changes.
2. **Verbatim quote containing a bracketed label newly refused: 6/6 verified → 6/6 failed** (probe added after the run, not in PLAN.md). Example: action p. 16, "codes. Also, see [P0090] The molecular data can be". `_quote_parts` (model.py:244-245) rewrites short brackets in the quote before any verbatim match is tried. Office actions quote paragraph labels in brackets routinely. None of the 190 real citations had this form.

No other class is caught less often or refused more often at any entry point.

### Ellipsis dropping a modal (numbers only; passing is by design after the operator's ruling)

96 items ("may" 43, "can" 52, "could" 1): 94 pass at the pinpoint with an elision allowance, none counted exact; the 2 errors are the bracket regression.

## Limits

- Three public matters, 15 references; faults made by rule. The three "doubtful label" items were judged by the sub-session reading the source, not by script.
- The bracket probe and the modal probe were added in this run and have no first-run plan.

## Files

PLAN.md (sha256 890a0c97…), TABLES.md (33d47339…), RESULTS.json (3bf8a339…), TABLES_full.md, RESULTS_full.json, bracket_probe_old.json, bracket_probe_new.json, scripts, snap\.

Rerun from this folder: `python -B collect_base.py`, `python -B faults.py`, `python -B make_tables.py`, `python -B replay.py`, `python -B bracket_probe.py ..\mech_faults\snap bracket_probe_old.json`, `python -B bracket_probe.py snap bracket_probe_new.json`, `python -B compare.py` (about 30 minutes).
