# ET1 free checks on the `patents` flags (2026-12-08)

Written by ET1 (lead) from the Opus sub-session's hand-back; headline counts checked against TABLES.md (script
output). Order: operator, 12-08, "start with the free things to solve (use an opus subsession to do it). And figure
out what of this stuff is likely to be rendered un-important if things change on engineering side" (bus #90).

No model call, no person's labels, nothing written to `C:\dev\patents`. Inputs: the three real loaded examples
(19082775, 19658292, 18411942) and the fictional hinge live pass. Every number is a census of those files, not a
rate. The repository was changing during the work; all numbers are from a copy taken at 12:10:46 (`snap\`, hashes
in `snap\SHA256.txt`). Composite run folders were not opened.

## What the free checks showed
1. **The loader's code checks all pass, and several cannot fail in practice.**
   - 192 elements are claim wording; 196 examiner quotes are verbatim; 27 unmapped parts are slices (26 are the whole element).
   - Feature strings "found in the action": in 19082775, 27 of 38 (71%) are bare numerals such as "20". The check is
     by substring over the whole action, though the reader's own prompt says to copy from the row's examiner words.
   - `depends_on` agrees with the first "claim N" in 55 of 55 dependents; both sides are the same heuristic.
   - The six-word concession tie decided 0 of 21 concessions: all carry a row id. It is unexercised.
2. **The examiner's pinpoints do not key into the passage index.** In the two art cases 1 of 133 resolves (the one is
   "abstract"). The examiner writes "P0071", "Figure 4", compound pinpoints; the index holds "[0071]". So the
   `same-passage` question always fires and shows the examiner's side as "(text not loaded)". The double patenting
   case resolves 63 of 63 ("claim N").
3. **Figures.** 45 figure entries, 0 figure names, 0 figure keys in any index. The `figure` judgment cannot pass:
   its prompt says to answer false if the figure cannot be seen, and the adapter sends text only. The
   `figure-not-of-record` check cannot fire on loaded matters.
4. **Two sources, one field.** One disagreement in three cases: 19658292 R4 (claims 15, 16, 19, 20). Action page
   unplaced 4 of 244. No status conflicts.
5. **Live pass.** 104 calls, 0 errors, 0 retries, 0 parse failures. Only 4 of 19 judge kinds were ever asked
   (supports, absent, sufficient, matches). 3 of 46 cached verdicts are SPLIT. 0 verdicts labelled by a person.
6. **One added line in the judge's system text flipped every `supports` verdict:** 0 of 5 passing under prompt 0.2,
   6 of 6 under 0.3. Four identical questions have opposite answers in the two caches.
7. **Cache key.** Both lanes are partly right: the judge's name enters the key only when the caller sets one
   (judge.py:79-81). All 46 saved keys were made with no name; the 0.2 and 0.3 caches share 10 keys. The live script
   now sets a name.
8. **Reader stability.** Three runs of one draft: identical items on every structured field (9 of 9). They differ in
   which facts the 103 attack uses. Against the hand reading: 7 shared, 2 only the reader's, 3 only the hand's.
9. **Citation reader.** 318 citations reproduced. Failures 24 (first run), 25 (saved recheck), 18 with the day's
   current code: the count moved with code changes. 7 quotations merge several quotes; all 7 failed. The regex path
   finds 0 citations in the 42 saved paragraphs.
10. **Sentence splitter.** No citation string split (0 of 246); 8 of 344 quotations cross a sentence boundary, 4 of
    them from quote-mark mis-pairing in 18411942.

## Classification of the flags (full table: sub-session's Table A, kept in RESULTS.json and below in brief)
- **Settled for free:** six-word tie (unexercised), leftover elements (6 / 8 / 0; one preamble each in two cases),
  range pinpoints (now joined in code), reference-name caveats (0), retries (0), attribution (fixed in code),
  reader "where" form (9 of 9 in record form), writer sees one paragraph (confirmed).
- **Needs a person's labels:** every reading row of LOAD (A1-A10, A14, A16, A17), judge kinds, reader, writer,
  round trip, citation recall, sentence boundaries.
- **Needs model runs as well:** judge kinds, routing, the narrow-question reader (never run against a model).
- **Needs data not in the repository:** summary sheet and cover form (A11-A13, claim count), PDFs (text identity,
  page and line, the double patenting table's bold), later-round actions (A15), the upstream element table.

## What engineering changes make unimportant (evidence, with the lead's reading)
| Flag | Depends on | Evidence |
|---|---|---|
| Any rate for today's hand readings | prompt that is being replaced | LOAD flags: readings predate "the ruling to use narrow questions"; the narrow reader has never run on a model |
| Judge rates at prompt 0.2 / 0.3 | prompt text | item 6 above |
| Attribution failures | code, already changed | facts.py:41 passes the labelled citation |
| Cache collisions | code, already changed for the live script | judge.py:76-81; hinge_live.py:67 |
| Range pinpoints | code, already changed | model.py:243-256 |
| Citation failure counts | code, changing during the day | 24, 25, 18 |
| Regex citation path, sentence splitter | code the project means to replace | exegize.py:458-460 "offline fallback"; README:170-173 lists both as code answering meaning |
| Six-word tie | heuristic, unexercised | item 1 |
| Feature check, pinpoint forms | code defects, no stated plan (lead's inference: one-line fixes) | reading.py:251; model.py:123-156 |
| `figure` | not built | ADAPT flags; item 3 |
| Page numbers, action OCR, column and line, spec lines, claim splitting, the double patenting table | capture | LOAD section B |
| Retries | prompt and model | 0 seen |
Stays whatever the implementation: whether a judge passes an unsupported fact or a false absence; whether a
rewrite changes meaning; citation recall; whether the record states the examiner's rejections, claims, mappings,
concessions and allowable claims correctly.

## Defects found on the way (for the owning lanes; not fixed by ET1)
1. judge.py:79-81: prompt version and model enter the cache key only if the caller passes a name.
2. `figure` cannot pass (judge.py:40; adapters send text only; no figure keys in any index).
3. `figure-not-of-record` cannot fire on loaded matters (response.py:1727 needs figure names; build.py:117-118 writes none).
4. Examiner pinpoint forms never match (model.py:123-156); `same-passage` always fires with "(text not loaded)" (response.py:504-512).
5. Feature check weaker than its prompt (reading.py:251 against reading.py:54).
6. build.py:291-292 skips an element-table row with no left-out entry when its element or reference is unknown.
7. exegize.py:50 quote pairing mis-pairs nested and straight marks (4 of 40 in 18411942).
8. pages.py:39 searches form pages too (0 seen).
9. Cosmetic: build.py:192 unused value; build.py:302-305 identical branches.
10. Flag files and README behind the code: judge prompt is 0.3, not 0.2; the round trip exists; "25 failures" is the
    recheck figure; lane REPORT.md files are referenced but absent (the harness refuses that file name to sub-sessions).

## Limits
Three real actions and one fictional draft. Nothing here says how often a model is wrong. The sub-session's
inferences (why four row notes have no mapping; that readings were iterated to zero drops) are unverified.

## Files (this folder)
load_checks.py, passage_cuts.py, adapt_checks.py, make_tables.py; RESULTS.json, TABLES.md, results_*.json; snap\.
