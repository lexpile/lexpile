# Planted mechanical faults against the code-exact citation checks (2026-12-08)

Written by ET1 (lead) from the sub-session's hand-back; headline rows checked against TABLES.md (script output),
all match. Order: operator 12-08, "1. Okay do this." (bus #92). No model call, no judge installed. Everything is a
property of the copy of `C:\dev\patents` taken at 15:29:47 (`snap\`, library version 0.3.0); other lanes were
editing these same functions during the day.

## Design
- Base: 202 (reference, pinpoint, quotation) triples that the library verifies today: 162 real (from the three
  response programs and lane ADAPT's saved citation readings, cases 19082775, 19658292, 18411942) and 40 built by
  slicing passages (18411942 only, where 10 real ones were usable). Real and built are tabled apart (TABLES 2b, 2c).
- 6,472 planted items, seed 20261208, plan hashed before any fault ran (PLAN.md sha256 bc6b0599...).
- Entry points: `ref.cite` strict (same result as a `Teaches` fact), the regex citation path, and the response
  check at draft and at file level.

## What the exact layer catches (at `ref.cite`; n per type 49 to 202)
| Fault | Caught |
|---|---|
| Far wrong pinpoint | 201/202 |
| Wrong reference | 200/200 |
| One word swapped | 199/199 |
| "not" added or removed | 99/99 |
| Modal added or removed | 78/78 |
| Numeral changed (20 to 22) | 119/119 |
| Two spans joined with no ellipsis | 201/201 |
| Quote from a far passage at the original pinpoint | 198/200 |
| Internal comma added or dropped | 199/199, 94/94 |

## What it lets through
| Fault | Caught | Cause |
|---|---|---|
| Adjacent wrong pinpoint (next / previous passage) | 18/194, 18/188 (about 10%) | the "spans" allowance joins the cited passage with its neighbours (model.py:298-315, 455-460) and reports the quote as verified at the pinpoint |
| Numeral cut short (183 to 18) | 0/49 | substring match with no word boundary (model.py:71) |
| Quote starting mid-word | 0/84 | same |
| Negative prefix dropped ("safe" from "unsafe") | 0/151 | same |
| Ellipsis that drops "not" | 0/21 | an elision accepts any omitted words in order (model.py:79-94); refused only for our own documents, by policy |
| Wrong place written in a form the index cannot key (P0071, para. 71, compound, col./ll., pp. N-M) | 189/972 | falls back to "found somewhere in the document" (model.py:466-474); a right place and a wrong place get the same result. Draft check warns; file check refuses both alike |
The integrity estimate prices the adjacent-passage allowance at an assumed 0.005 (response.py:258-261). Here about
90% of adjacent wrong pinpoints passed through it.

## What it wrongly refuses
- A ligature (51/51), a soft hyphen (179/179), a line-break hyphen inside a word (179/179): the normalizer does no
  Unicode folding (model.py:22-30).
- The right place in an unkeyable form: never refused at `ref.cite`, but 771 of 964 pass only by the whole-document
  fallback, which the file-level check then refuses.
- Unchanged real citations: 165 of 190 verified at the pinpoint, 7 only by fallback, 18 failed. Of the 18: 5 are
  false refusals from two captures of the action that differ ("P0090" against OCR "POO9O"); 9 are merged
  multi-quote strings from the reader; 4 look like real defects in the source material (one wrong pinpoint, two
  misattributions, one paraphrase). The response programs' 42 of 42 is not a refusal rate: they were written to pass.
- Elided or bracketed quotes of our own specification are refused at the response level. That is policy, not error.

## What it means
- The exact layer is close to exact for the words of a quote and for gross misplacement. It is not exact for
  neighbouring passages, word boundaries, elisions, or any pinpoint written the way examiners write them.
- These are code defects with one-line causes, not rates to measure. After they are fixed this same set re-runs in
  minutes: from this folder, `python -B collect_base.py`, `faults.py`, `make_tables.py` against a fresh copy.
- Until then, a citation that passes by the span allowance or by the fallback should count as unverified in the
  integrity estimate, not as exact.

## Limits
Three matters. Planted labels were checked at block level only (one "wrong place" item is not a true fault; one
far-pinpoint item rests on repeated text). Two labels are debatable (line-break hyphen as should-pass; an internal
comma change as a fault). Pooled rates depend on the mix of fault types: use the per-type rows. The harness memoized
one pure function for speed; library behaviour unchanged. The hinge example (fictional) was a smoke test only.

## Files (this folder)
PLAN.md, collect_base.py, faults.py, make_tables.py, base.json, faults_results.json, RESULTS.json (every miss),
TABLES.md, faults_run.log, snap\.
