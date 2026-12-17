# Changelog

## Unreleased (draft)

- Three development studies added under `studies/`: `ordered_reader` (reader pilot, ordered sentence reader,
  paired semantic scoring and a post hoc scoring audit), `judge_openai` (GPT-6.2 Sol on the 1,160 frozen judge
  items, compared with the original Sonnet 5.5 answers) and `panel_astra_pilot` (retrospective adjudication of
  the 14 Sol/Sonnet disagreements by GPT-6.2 Astra). Each has its report, plans, pre-call records, raw outputs,
  recount scripts, an inventory with the safety scan, and verification notes.
- Fixed: the review command's reader cache accepted an entry keyed only by rejection id, so a changed reply
  could be reviewed with an old reading. The cache is now keyed by the prompt hash alone
  (`review_cli.CachedReader`); id-keyed entries are ignored.
- Added [Warranted Reliance](papers/warranted-reliance.pdf), working paper version 1.1, with the model table
  and study counts in [the verification notes](studies/WARRANTED-RELIANCE-VERIFICATION.md).
- The study index and `studies/MANIFEST.sha256` cover the new files.
- The library source, judge prompts and measured rates are unchanged.
- Added the `test` extra and expanded `dev` to match. Both install pytest, MCP,
  eyecite, PyMuPDF and pypdf.
- Eight tests now skip with a reason when MCP or eyecite is absent. The existing
  PDF skip also names the test extra.
- `tools/build_patent_pack.py` and `tools/coverage_report.py` now explicitly write LF
  so output bytes on Windows match the shipped LF files for the pack, schema,
  `PATENT-SITUATIONS.md` and `PATENT-COVERAGE.md`. Nothing else in the generators changed.
- Corrected documentation and paths for the core and office-action examples.
  Documented the planted misquotation, the two failing response programs and
  the limits of forced output.
- Added contributor instructions for minimal and full test environments and for checking
  the study and paper hashes.

## 0.3.2 (14 December 2026)

- Fix: 0.3.1 could not be imported on Python 3.10 or 3.11. Four lines used f-string forms that only Python 3.12
  and later accept (a backslash, or a line break, inside a replacement field): `officeaction/exegize.py`,
  `officeaction/response.py`, `officeaction/load/colline.py`, `officeaction/load/event.py` (two places). They are
  rewritten with the same output. The test suite now runs on Python 3.10 and 3.11 as well, and a release test
  refuses a backslash inside an f-string replacement field.
- Fix on one of those lines: `exegize` named every element of a reading `e1` (the pattern that counted the names
  already taken never matched). Elements are now named `e1`, `e2`, ... in order. Only the generated program text
  of a reading with two or more element attacks changes.
- Judge prompts, their version labels and the shipped measured rates are unchanged.

## 0.3.1 (11 December 2026)

Changes since 0.3.0, the first public release (9 December 2026). Judge prompts, their version labels
(`patents-judge/0.2` and the rest) and the shipped measured rates are unchanged, so cached verdicts and the
measured rates still apply.

### The integrity estimate is advisory and is given per rejection

- The integrity estimate no longer decides whether a response compiles. It is reported for each rejection, for
  the matters tied to no rejection (amendment support, new claims, answers to findings) as `other`, and for the
  whole paper. A figure under 0.99 is shown as advice (`integrity-estimate-low`), not as an error.
- What still blocks compiling: structural errors, failed code checks, an integrity judgment the judge refused,
  and at file level a question nobody judged.
- The old rule (the whole-paper figure must reach 0.99) can be turned back on with
  `check(enforce_estimate=True)`.
- The report's status line says whether the rates behind the figure are assumed, partly measured or measured.
- Absence search terms now match at the start of a word, so "duct" no longer hits inside "product". Stems such
  as "calibrat" still match their inflections.

### Statements attributed to the examiner are checked against the action

- Every statement a response attributes to the examiner (`ExaminerSays`, including inside an inference or a
  rebuttal) is looked for, word for word, in the office action's text, on every path. Before, an invented
  examiner statement could compile and print.
- New codes: `examiner-statement-not-in-action` (error), `examiner-page-off` (the words are on another page) and
  `examiner-statement-unchecked` (no action text loaded); the last two are warnings at draft and errors at file.
- The printed sentence giving the examiner's position names the reference the examiner pointed to, and is refused
  when the record has nothing behind it (`position-not-in-record`).

### Claims as examined rebuilt from the marked source; issued claims loaded

- When the claims document of an earlier amendment carries its insertion and strike-through markings, the loader
  removes the struck words and keeps the inserted ones, so claims as examined no longer carry words struck by an
  earlier amendment. Without a marked source it reconstructs the claim only when the action's quotations allow
  exactly one reading, and otherwise flags the claim.
- Claims print as amended by the response, and "Claim N recites “…”" in the printed text is checked against
  claim N as amended (`claim-recites-not-in-claim`).
- For a granted patent cited as prior art, the issued claims and the published description are loaded, so
  pinpoints to its claims resolve. A column:line estimator is included; it is not calibrated on any patent yet
  and offers no passage on its own.
- Publication texts keep their printed paragraph numbers; examiners' pinpoint forms such as "par. 35",
  "para [0014]" and lists of paragraphs resolve.

### Amendment cost and the allowable-claim flag

- `Response.amendment_cost()` and a new report section give, by code: words added and deleted per independent
  claim, where the added words came from (a dependent claim in full or in part, the description, a formal
  correction, or undetermined), claims cancelled, added and re-pointed.
- The same section says whether each rejected independent claim took in, in full, a claim the action called
  allowable.
- Both figures are reported only. They gate nothing, ask the judge nothing and are not a forecast of the
  examiner.

### Reviewing someone else's reply: `review()` and `lexpile oa review`

- `review(reply_text, matter, reader=None)` checks a reply written by someone else against the record. Each
  sentence of the reply gets one disposition: exact, supported, defect, not-checked (with a reason),
  boilerplate or unread.
- Integrity defects are listed with the reply's sentence, the record passage and a reason, most serious first:
  misquotation, examiner statement not in the action, claim words not in the claim, absence contradicted by a
  quoted passage, wrong pinpoint, statement not supported by the cited passage.
- Quotation and pinpoint checks run by code with no model. With a reader, one reading covers every section, and
  only integrity questions are asked; persuasion is never judged.
- House-rule flags (this library's own drafting style) and the library's notes about its own reading are kept
  apart from the defects and never counted as defects.
- `lexpile oa review matter.json reply.(txt|md|pdf|docx)` runs it from the command line. `--no-model` calls no
  model and lists what would have been asked; a live run needs `--max-calls N`.
- `Review.certificate()` gives a review certificate: what was checked, for which reply and record (by sha256),
  with which reader and judge. **Its wording is provisional**: it is marked "proposed" and has not been ruled on.
  **Reader recall is unmeasured**: a statement the reader did not find was not checked, and the certificate says
  so. It never says the reply is correct.

### Certificate judgments scoped to the response

- A response's certificate and its look-up summary count only the judgments of that response. Before, every
  judgment asked in the same session was counted, including those of other responses.

### Fixes

- The review report: the summary and the COVERAGE section now count the same way. A quotation that runs over
  several sentences is one defect, and the summary says how many sentences it covers ("1 integrity defect (in 3
  sentences)"). Counts take the singular when they are 1.
- The review report: debris from USPTO full-text XML (image file-name lines such as
  `SVG <file>.svg 2.177 4.483 Chemistry Black and white`, and the leading `REM <application number> ...`
  header) is cut into units of its own and marked boilerplate with its reason. No text is dropped.
- An authority quotation is found whether its closing period sits inside or outside the quotation mark.
- In a reading split by sections, the reader's MPEP section number is no longer overwritten by the rejection id,
  so authorities in such readings are found.
- Markdown emphasis is ignored when a reading's sources are matched to the draft.
- A restates question left unanswered is recorded as not judged (info at draft, error at file), not dropped.
- Loader headers are not read as reference text; the reader's record repairs (concessions, references,
  mappings) are applied at load; dates are no longer read as page ranges; an art rejection with no reference is
  an error (`art-rejection-no-references`) instead of a heading that prints with none.
- Printed text: "quoted above" only when the words were quoted above; a claim answered by its own item is
  answered in its own right; terminal disclaimer wording; figure ranges; the "no passage identified" form.
- `docs/OFFICEACTION.md` lists every issue code the code can raise; a test keeps it so.

### Examples and documents

- Five drafted responses on prosecuted applications (18/449,618, 18/695,072, 18/646,573, 18/746,849,
  18/792,139), each written by a fresh drafting session from the file wrapper up to the action, with verdict
  caches so they run with no model (`python examples/drafted_run.py <case>`).
- `docs/MEASUREMENTS.md` (why the measured rates decide what "compiles" can mean, what is assumed, which studies
  are needed and when) and `CONTRIBUTING.md`.
