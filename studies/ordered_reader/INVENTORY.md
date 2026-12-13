# Inventory: study A, reader pilot and ordered reader

Source: the lane `lanes/OPENAI` of the library's working copy, read only. Every lane file of this study that was
considered is listed, one line each, in `INVENTORY.tsv` with its SHA-256 in the lane, where it went, and the
SHA-256 of the released bytes. This page summarizes that table and gives the reasons.

## Counts

| Disposition | Files |
|---|---:|
| Released loose, byte copy | 30 |
| Released loose under a new name (`REPORT.md`, byte copy of `REPORT-ORDERED-READER.md`) | 1 |
| Released inside `answers.zip`, byte copy | 184 |
| Released inside `answers.zip`, redacted | 1 |
| Omitted | 0 |
| **Lane files considered** | **216** |

Files added for the publication, not from the lane: `INVENTORY.md`, `INVENTORY.tsv`, `VERIFY.md`,
`MANIFEST.sha256`, `verify/recount.py`, `verify/provenance.py`, and `verify/reclassification-rows.tsv` (written
by `verify/recount.py --rows`).

## What is loose and what is zipped

Loose, at the same relative paths as in the lane, so that the scripts run unchanged from this folder:

- Plans: `PLAN-READER-PILOT.md`, `PLAN-ORDERED-READER.md`, `PLAN-ORDERED-READER-SCORING.md`.
- Reports: `REPORT.md` (the ordered reader report) and `REPORT-READER-PILOT.md` (the original reader pilot).
- Scripts: `run_reader_annotations.py`, `run_reader_arm.py`, `ordered_reader.py`, `run_ordered_reader.py`,
  `score_reader_pilot.py`, `score_ordered_comparison.py`, `audit_ordered_comparison.py`.
- Pre-call records: `reader-pilot-run/annotation-manifest.json`, `reader-pilot-run/reader-arm/freeze.json`,
  `reader-pilot-run/ordered-reader-arm/freeze.json`, `reader-pilot-run/paired-scoring/freeze.json`.
- Reservation ledgers: the four `calls.jsonl` files.
- The frozen reference labels: `reader-pilot-run/<case>-reference.labels.json` (five files, 286 rows).
- Result tables: `reader-pilot-run/scored-reader-pilot.json`, `ordered-reader-arm/coverage.json`,
  `ordered-reader-arm/baseline-coverage.json`, `ordered-reader-arm/pipeline.json`, `paired-scoring/summary.json`,
  `paired-scoring/null-pinpoint-sensitivity.json`.

In `answers.zip` (185 entries, sorted, fixed timestamp 2026-12-10 00:00:00, deflate): every per-call file, at
its lane path. Unzip it in this folder.

| Stage | Calls | Files per call | Entries |
|---|---:|---|---:|
| Annotation: two passes and a reconciliation per reply | 15 | prompt, events, stderr; labels for the two passes (the reconciled labels are loose) | 55 |
| Baseline reader arm (`reader-arm/`) | 10 | prompt, events, stderr, labels | 40 |
| Ordered reader arm (`ordered-reader-arm/`) | 10 | prompt, events, stderr, labels (raw rows), items (decoded) | 50 |
| Paired semantic scoring (`paired-scoring/`) | 10 | prompt, events, stderr, labels (scorer rows) | 40 |

## Inputs not copied because they are already in this repository

- The five filed replies, `examples/real_<case>/record/reply-rem-3.txt`, and their `matter.json`. Their SHA-256
  equal the hashes in `annotation-manifest.json` (checked by `verify/recount.py`).
- The library code the runners import (`src/lexpile/...`). The reader prompts were built by the working copy of
  the library on 10 December 2026, before release 0.3.1. `verify/recount.py` checks that the 0.3.1 reader system
  text is the prefix of every saved baseline prompt and that the 0.3.1 sentence splitter regenerates all ten
  ordered prompts byte for byte. Whether the rest of the 0.3.1 review path behaves as the working copy did was
  not checked (see VERIFY.md).

## Redacted

| File | Rule | Effect on hashes |
|---|---|---|
| `reader-pilot-run/paired-scoring/packet-2-1.stderr.txt` (in `answers.zip`) | The 7 occurrences of `file:///C:/Users/<local user name>/.codex/` in Codex CLI error lines were replaced by `file:///<CODEX_HOME>/`. Nothing else changed. | No freeze or timestamp covers stderr files. The lane original (SHA-256 `412a7eec…ad54`) is kept unchanged in the lane and is not in this repository. The released bytes are hashed in `INVENTORY.tsv` and `MANIFEST.sha256`. |

What remains verifiable: everything. The redacted lines are Codex start-up warnings about its own skills folder;
they carry no model output.

## Safety scan

Scanned: all 216 released lane files, including every entry inside `answers.zip`, plus the files added here.
Patterns: credentials and keys (`sk-`, `AKIA`, `ghp_`, JWTs, bearer and authorization headers, `api_key`,
`access_token`), session, thread, account and organization identifiers, email addresses, the local user name, the
machine name, the author's name and company, home-folder and absolute paths (`C:\`, `C:/`, `/c/`, `\Users\`),
URLs, and internal seat wording.

| Category | Hits | Decision |
|---|---|---|
| Credentials, keys, tokens, auth headers | 0 values. The names `OPENAI_API_KEY`, `CODEX_API_KEY`, `CODEX_ACCESS_TOKEN` occur in `run_reader_annotations.py`, which removes them from the environment before each call. | Release as is. |
| Local user name, home path | 7, all in `packet-2-1.stderr.txt` | Redacted (above). |
| Machine name, author's name or company | 0 | None needed. |
| Absolute paths `C:\dev\patents\examples\real_<case>\record\reply-rem-3.txt` | 5, in `annotation-manifest.json` | Release as is. They name the library's working copy, not a person; the file is a pre-call record whose keys the runner reads; `studies/README.md` already explains `C:\dev\patents`. |
| Codex thread identifiers (`thread_id`) | 45, one per call, in the event logs | Release as is. They are per-call identifiers of ephemeral Codex sessions, not credentials or account identifiers, and they are the record that each call ran in its own session. |
| Account identifiers | 0. The word "account" occurs 104 times in field names and public reply text (`"accounted"`, "Deposit Account 06-1050" in a filed reply). | Release as is. |
| Email addresses | 16 hits, two addresses: the law-firm contact addresses printed in the headers of the filed replies for 18/449,618 and 18/792,139 | Release as is. They are part of public USPTO file-wrapper documents already published in this repository under `examples/`. |
| Client or nonpublic data | 0. All inputs are the five public filed replies listed above. | None needed. |
| Internal seat wording | `REPORT.md`: "an independent subsession audit" and "a parent review" | Release as is. "Subsession" means a separate model session started by the session that ran the study ("the parent"). |
