# How to check study A

Study A has four stages, all on the same five public filed replies (18/449,618, 18/646,573, 18/695,072,
18/746,849, 18/792,139), all with GPT-6.2 Sol at medium effort through the Codex CLI:

1. Annotation: two independent model passes per reply and a third reconciling pass, giving 286 frozen
   statement-citation reference rows (`PLAN-READER-PILOT.md`).
2. Baseline reader arm: the library's existing reader on the ten sections that `review()` sent to it, scored by a
   separate model-assisted matching pass whose decisions are written into `score_reader_pilot.py`
   (`REPORT-READER-PILOT.md`; 148 of 286 rows matched). This is the "original matching".
3. Ordered reader arm: the same ten sections as an ordered list of sentence IDs, one disposition per ID
   (`PLAN-ORDERED-READER.md`; `REPORT.md`, first part).
4. Paired semantic scoring: one fresh Sol call per reply and arm scored both arms against the 286 rows with one
   rubric (`PLAN-ORDERED-READER-SCORING.md`; 77 and 109 matches). After the scores were seen, an audit found rows
   the scorer had rejected for a missing pinpoint where the reference has none; `audit_ordered_comparison.py`
   reclassifies 109 such rows (125 and 170 matches). This is the post hoc adjudication. Original matching, paired
   Sol scoring and post hoc adjudication are three different passes; their numbers are not interchangeable.

The structural endpoint (sentence units given a disposition: 225 of 225 for the ordered reader, 176 of 225 for
the baseline by source-text matching) is separate from the semantic endpoint (citation-bearing reference rows
recovered: 77 and 109 raw, 125 and 170 after the audit).

## Commands

Work in a copy of the repository: two of the commands below rewrite result files. POSIX shell (Git Bash on
Windows works), Python 3.10 or later; only the repository's `src/` is needed, no install and no extras.

    cd studies/ordered_reader
    sha256sum -c MANIFEST.sha256
    unzip -q answers.zip
    python -B verify/recount.py
    python -B verify/provenance.py
    python -B score_reader_pilot.py
    python -B audit_ordered_comparison.py
    sha256sum -c MANIFEST.sha256

What each does:

- `sha256sum -c MANIFEST.sha256` checks every released file in this folder.
- `verify/recount.py` checks the pre-call records against the released files (below), recounts the structural
  units from the raw ordered-reader rows and the baseline reader records, recounts the review replay totals from
  `pipeline.json`, reruns the original matching (`score_reader_pilot.score()`), rescores both arms from the raw
  scorer rows, reapplies the post hoc reclassification, and compares every number with the stored result files
  and with the numbers stated in the reports and the paper. `--rows PATH` writes the reclassification rows; the
  released `verify/reclassification-rows.tsv` was written that way.
- `verify/provenance.py` prints, per stage, the recorded model and effort, the ledger, the Codex threads, any
  provider-reported model field, the call times, and the SHA-256 of every prompt as sent.
- `score_reader_pilot.py` and `audit_ordered_comparison.py` are the study's own public scoring scripts. They
  rewrite `reader-pilot-run/scored-reader-pilot.json` and `reader-pilot-run/paired-scoring/null-pinpoint-sensitivity.json`.
  The second `sha256sum -c` then shows whether the rewritten files are byte-identical. They are on Windows. On
  Linux or macOS Python writes LF line ends and the originals have CRLF, so those two lines will fail there while
  the parsed values (compared by `verify/recount.py`) still agree.

## Results when run on 2026-12-13

Run on a copy of the working tree with these files in place, after unzipping `answers.zip`, on Windows 11 with
Python 3.14.3 and Git Bash `sha256sum`. No model call and no network access.

    $ sha256sum -c MANIFEST.sha256 | grep -vc ': OK$'
    0
    $ python -B verify/recount.py | tail -1
    146 checks, 0 mismatches, 1 known deviations
    $ python -B score_reader_pilot.py > /dev/null && python -B audit_ordered_comparison.py > /dev/null
    $ sha256sum -c MANIFEST.sha256 | grep -E 'scored-reader-pilot|null-pinpoint'
    reader-pilot-run/paired-scoring/null-pinpoint-sensitivity.json: OK
    reader-pilot-run/scored-reader-pilot.json: OK

The known deviation is the runner hash below. `verify/recount.py` printed, among its checks (source column and
row lists cut):

    match     A structural: sentence units presented to ordered reader: recount 225; recorded 225
    match     A structural: mapped: recount 120; recorded 120
    match     A structural: boilerplate: recount 103; recorded 103
    match     A structural: unmapped: recount 2; recorded 2
    match     A structural: baseline units accounted by source-text matching: recount 176; recorded 176
    match     A original matching: full matches: recount 148; recorded 148
    match     A paired raw: existing reader matches / 286: recount 77; recorded 77
    match     A paired raw: ordered reader matches / 286: recount 109; recorded 109
    match     A paired audited: existing reader matches / 286: recount 125; recorded 125
    match     A paired audited: ordered reader matches / 286: recount 170; recorded 170
    match     A post hoc: number of reclassified rows: recount 109; recorded 109
    reclassified packet-3-1 (18695072, baseline): 36 scorer rows
    reclassified packet-3-2 (18695072, ordered): 61 scorer rows
    reclassified packet-4-2 (18746849, baseline): 12 scorer rows

## Pre-call records and what they bind

These are local records written by the runners on the study machine immediately before the first call of each
stage. None of them has an outside timestamp. They show what the runner hashed; they do not prove when.

| Record | Written (UTC, from the record or first ledger entry) | Binds | Checks from released files |
|---|---|---|---|
| `annotation-manifest.json` | 2026-12-10 18:03:06 | plan, model, effort, call cap, SHA-256 of the five replies | plan hash matches; the five reply hashes match `examples/real_<case>/record/reply-rem-3.txt` in this repository |
| `reader-arm/freeze.json` | 19:01:33 | the five reference label files; ten prompt hashes (without the reader system text); model, effort, cap | all match. The saved prompt files are the reader system text of release 0.3.1, a blank line, then the frozen prompt. |
| `ordered-reader-arm/freeze.json` | 20:39:42 | reference hashes; ten request hashes; the plan, `ordered_reader.py`, `run_ordered_reader.py` | reference, plan, `ordered_reader.py` and all ten requests match; the requests are regenerated byte for byte from the baseline prompts with the released `ordered_reader.py` and the 0.3.1 sentence splitter. `run_ordered_reader.py` does **not** match (known deviation, below). |
| `paired-scoring/freeze.json` | 20:47:37 | reference counts and hashes; ten packet hashes; runner; plan | all match; the ten packets are regenerated byte for byte by `score_ordered_comparison.prepare()` from the released reader outputs |

Every saved `prompt.txt` was written with Windows line ends (CRLF) while the hash was taken over the text sent on
stdin (LF). The checks compare after turning CRLF back into LF; `verify/recount.py` says so in each line.

Known deviation: `ordered-reader-arm/freeze.json` records `run_ordered_reader.py` as `d6d058c4…`. The released
file is `4188039c…`. After extraction, the runner's offline judge stub was changed from raising an error to
returning no verdict, and both arms were replayed offline from the saved outputs with no new calls
(`REPORT.md`, second paragraph). The launch version of the runner was not kept, so its hash cannot be checked.
The extraction prompts are unaffected: they are checked independently above.

## What cannot be checked from this folder

- Outside timestamps: none were taken for any A stage. All four records above are local.
- The model calls themselves cannot be repeated with the same result: they need a ChatGPT-signed-in Codex CLI and
  the model may have changed.
- The review replay (`ordered-reader-arm/pipeline.json`; 229 units, unread 143 to 117, exact 11 to 20, defect
  sentences 20 to 30). `verify/recount.py` recounts these totals from the stored reports, and they match. They
  cannot be regenerated from public code. `run_ordered_reader.py --replay-only` was run on the copy with release
  0.3.1: it completed but produced different reports, and for 18/646,573 and 18/746,849 it stopped with
  "Pipeline prompt changed", because 0.3.1 splits those replies into different section prompts. The library
  state used on 10 December (a working copy before 0.3.1) was not hashed for this stage and is not published.
- The offline tests mentioned in `REPORT.md` ("source offsets, many-to-many mapping, missing or duplicate IDs and
  dangling references") are not in the lane and are not released.
- The script that wrote `ordered-reader-arm/baseline-coverage.json` is not in the lane. `verify/recount.py`
  reproduces its per-section lists exactly with the rule "a unit counts as accounted for if its
  whitespace-normalized text occurs in the source field of a baseline reader record".
- The model-assisted matching decisions of the original score (`MATCHES`, `MISMATCHES`, `UNLISTED`,
  `SPAN_ONLY` in `score_reader_pilot.py`) and the post hoc row list (`CORRECTIONS` in
  `audit_ordered_comparison.py`) are judgments written into code. The scripts recompute counts from them; they
  do not re-derive the judgments.
- Provider-reported model identity: the Codex event logs carry no model field, so the model is known only as
  requested.

## Caveats

- Five convenience-sampled replies. Intervals are descriptive reply-cluster bootstraps and omit annotation and
  scoring uncertainty.
- The reference rows come from model passes with model reconciliation, not from human annotators. Every score is
  agreement with a model-annotated reference.
- Both comparison arms used Sol through Codex. They differ in prompt and extraction behavior, not in model.
- The paired scoring was frozen locally after both sets of reader outputs existed. It is a retrospective
  development comparison, and the output shape of the ordered reader can reveal the arm to the scorer.
- The post hoc reclassification was chosen after inspecting scores and covers only rows verified in two replies
  (18/695,072 for both arms, 18/746,849 for the baseline). Other scorer disagreements were not re-adjudicated.
- The ordered-reader comparison reuses the replies and reference of the original pilot.
- Disposition coverage is structural. "Unmapped" or "boilerplate" can be wrong, and a mapped sentence can still
  go unread after conversion.
- No external preregistration or independent timestamp was obtained for any A stage (lane research record).
