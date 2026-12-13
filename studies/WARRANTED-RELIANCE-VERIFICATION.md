# Verification appendix: the three studies cited in Warranted Reliance, draft 0.5

*Warranted Reliance: Toward Empirical Certification of AI-Generated Legal Work Products*, working manuscript,
draft 0.5 of 11 December 2026.

This page is for the author and editor of the paper. It covers footnotes 10, 11 and 12: study A
(`ordered_reader/`), study B (`judge_openai/`) and the Astra retrospective pilot (`panel_astra_pilot/`). Every
entry below comes from a file in those folders or in the earlier public studies, or from a command run on
2026-12-13 on a copy of this tree. Where a value could not be read from a file it says UNKNOWN.

## 1. Models and calls

All Sol and Astra calls went through the Codex CLI (`codex exec`) with the command recorded in the runner:
shell tool and hooks disabled, approvals `never`, web search disabled, `--ignore-user-config`,
`--sandbox read-only`, `--ephemeral`, `--json`, prompt on stdin, environment variables `OPENAI_API_KEY`,
`CODEX_API_KEY` and `CODEX_ACCESS_TOKEN` removed. None of the Codex event logs carries a model field, so the
provider-reported model is UNKNOWN for every Sol and Astra call. Both A reader comparison arms used Sol through
Codex; they differ in prompt and extraction behavior, not in model.

| Study / arm | Requested model | Provider-reported model | Calling path, auth, CLI version | Effort | Reads | Prompt and per-prompt hashes | Dates (UTC) | Provenance |
|---|---|---|---|---|---|---|---|---|
| A, annotation (2 passes + 1 reconciliation per reply) | `gpt-6.2-sol` | UNKNOWN | `codex exec` (command in `run_reader_annotations.py`); auth UNKNOWN (not recorded for A); CLI version UNKNOWN | medium | 15 calls, 5 replies x 3 | rubric `RUBRIC` in `run_reader_annotations.py`; no version label; prompt hashes not frozen before the calls, recomputed by `verify/provenance.py` | 2026-12-10 18:03:06 to 18:24:07 | `reader-pilot-run/annotation-manifest.json`, `calls.jsonl`, event logs |
| A, baseline reader arm | `gpt-6.2-sol` | UNKNOWN | same; auth UNKNOWN; CLI UNKNOWN | medium | 10 sections, 1 read each | library reader system text (byte-equal to `READER_SYSTEM` in release 0.3.1) + section prompt from `review()`; version label not recorded; 10 hashes in `reader-arm/freeze.json` (without the system text) and as sent in `verify/provenance.py` | 19:01:33 to 19:11:01 | `reader-pilot-run/reader-arm/freeze.json`, `calls.jsonl` |
| A, ordered reader arm | `gpt-6.2-sol` | UNKNOWN | same; auth UNKNOWN; CLI UNKNOWN | medium | 10 sections, 1 read each | `SYSTEM` in `run_ordered_reader.py` + `INSTRUCTIONS` in `ordered_reader.py` + sentence list; 10 hashes in `ordered-reader-arm/freeze.json` | 20:39:42 to 20:41:26 | `reader-pilot-run/ordered-reader-arm/freeze.json`, `calls.jsonl` |
| A, paired semantic scoring | `gpt-6.2-sol` | UNKNOWN | same; auth UNKNOWN; CLI UNKNOWN | medium | 10 calls, 1 per reply and arm | `RUBRIC` in `score_ordered_comparison.py`; 10 hashes in `paired-scoring/freeze.json` | 20:47:37 to 20:49:38 | `reader-pilot-run/paired-scoring/freeze.json`, `calls.jsonl` |
| B, Sol | `gpt-6.2-sol` | UNKNOWN | `codex exec`; "Logged in using ChatGPT"; `codex-cli 0.175.0` (all as recorded in the freeze) | medium | 1,160 items, 1 read each, no retries | judge system text SHA-256 `c64b4504…fbc` + question, sent together on stdin; 1,160 question hashes in `judge-openai-run/attempts.jsonl`; version label not recorded | 18:34:30 to 19:23:29 | `judge-openai-run/freeze.json`, `attempts.jsonl`, event logs |
| B, Sonnet (the original 8 December runs, not rerun) | `claude-sonnet-5-5` (`--model` in all 1,160 records) | `claude-sonnet-5-5` (`modelUsage` key in all 1,160 records) | CLI invoked with `-p --model claude-sonnet-5-5 --output-format json --tools "" ... --no-session-persistence ... --system-prompt` (executable name not in the record); `apiKeySource` None in every record; CLI version UNKNOWN | UNKNOWN (no effort flag in the record) | 1,160 items, 1 read each, no retry prompts | same system text (hash on every record) as system prompt; question stdin hashes on every record | 2026-12-08 18:04:04 to 19:23:35 by the recording clock, zone not stated | `studies/judge_expand*/answers.zip`, `raw/claude-sonnet-5-5.main.jsonl` |
| Astra, blind | `gpt-6.2-astra` | UNKNOWN | `codex exec`; "Logged in using ChatGPT" (freeze); CLI version UNKNOWN | medium | 28 packets (14 disagreements, 14 controls), 1 read each | `RULE` in `run_astra_pilot.py` + B question; all packets bound by `packets_sha256` `580ed057…dff7`; per-prompt hashes printed by `verify/recount.py --prompts` | 2026-12-10 20:14:00.8 to 20:15:19.9 (both arms) | `panel-astra-pilot-run/freeze.json`, `freeze.tsr`, `results.jsonl` |
| Astra, assisted | `gpt-6.2-astra` | UNKNOWN | as blind; separate fresh session per read | medium | 28 packets, 1 read each | as blind + the two archived assessments under labels A and B | as above | as above |

Dates of Codex calls are the start times carried in the UUIDv7 thread identifiers. For A they agree with the
reservation ledgers (`calls.jsonl`) to within one second.

## 2. Numbers recounted from the archived records

Every number below was recomputed by the released scripts `ordered_reader/verify/recount.py`,
`judge_openai/verify/recount.py` and `panel_astra_pilot/verify/recount.py`. Run results: A 146 checks, 0
mismatches, 1 known deviation (a runner hash, see the notes); B 43 checks, 0 mismatches; Astra 39 checks, 0
mismatches. No number stated in the paper or the three reports was found to differ from the records.

### Study A

The structural endpoint and the semantic endpoint are separate. Three different passes produced the semantic
numbers.

| Number (where stated) | Recount | Source of the recount | Result |
|---|---:|---|---|
| Sentence units presented to the ordered reader (paper, REPORT) | 225 | raw ordered rows decoded against the regenerated sentence lists | match |
| Units with a valid disposition | 225 | same | match |
| Mapped / boilerplate / unmapped (paper, REPORT) | 120 / 103 / 2 | same | match |
| Baseline units accounted for by source-text matching (paper, REPORT) | 176 | baseline reader records; lists equal `baseline-coverage.json` | match |
| Review replay: units, unread baseline to ordered, exact, defect sentences (REPORT) | 229; 143 to 117; 11 to 20; 20 to 30 | `ordered-reader-arm/pipeline.json` | match (recount of stored reports; not regenerable, see notes) |
| Reference rows (paper, REPORTs) | 286 | five frozen reference label files | match |
| Original matching: full matches, unmatched predictions, precision, recall (REPORT-READER-PILOT) | 148, 20, 88.1%, 51.7% | `score_reader_pilot.score()` | match |
| Original matching: span-and-proposition recovery | 169 / 286 | same | match |
| Paired Sol scoring, raw: existing / ordered matches (paper, REPORT) | 77 / 109 | raw scorer rows, `score()` | match |
| Paired raw precision denominators | 169 / 209 | same | match |
| Paired raw recall difference, interval | +11.2 pp (-1.3 to +37.0) | same | match |
| Post hoc adjudication: rows reclassified (REPORT) | 109 | `CORRECTIONS` in `audit_ordered_comparison.py`, each asserted to be a citation mismatch against a reference row with no pinpoint | match |
| Post hoc: existing / ordered matches (paper, REPORT) | 125 / 170 | raw rows with the 109 reclassified | match |
| Post hoc recall difference, interval | +15.7 pp (+0.8 to +23.0) | same | match |
| Reference rows left unmatched by the ordered reader after the audit (paper) | 116 | 286 - 170 | match |

Exact reclassification rows (scorer row numbers are 1-based rows of the scorer's JSON output in
`paired-scoring/<packet>.labels.json`; reference rows are 1-based rows of `<case>-reference.labels.json`). All
109 are listed with their reader item and reference source in `ordered_reader/verify/reclassification-rows.tsv`.

| Packet | Reply, arm | Scorer rows reclassified | Count |
|---|---|---|---:|
| `packet-3-1` | 18/695,072, existing reader | 1-5, 24, 25, 37-42, 47-69 | 36 |
| `packet-3-2` | 18/695,072, ordered reader | 19-23, 35-40, 48-97 | 61 |
| `packet-4-2` | 18/746,849, existing reader | 3, 4, 5, 6, 7, 21, 23, 25, 26, 33, 44, 48 | 12 |

### Study B

| Number (where stated) | Recount | Source | Result |
|---|---:|---|---|
| Items, parseable Sol verdicts (paper, REPORT) | 1,160, 1,160 | `results.jsonl`, all 1,160 event logs | match |
| Public applications (paper, REPORT) | 3 (18/411,942, 19/082,775, 19/658,292) | `matter` field of the frozen items | match |
| Sol: faulty support accepted | 2/600 | `results.jsonl`, checked against the event logs | match |
| Sol: sound support refused | 0/200 | same | match |
| Sol: faulty absence accepted | 0/300 | same | match |
| Sol: sound absence refused | 10/60 | same | match |
| Sol one-sided 95% bounds (REPORT) | 1.05%, 1.49%, 0.99%, 26.63% | `judge.upper_bound` | match |
| Sonnet: 1/600, 1/200, 0/300, 0/60 (paper, REPORT) | same | public Sonnet verdict files | match |
| Errors unique to Sol / unique to Sonnet / shared (REPORT) | 12 / 2 / 0 | both | match |
| Disagreements / agreements (paper) | 14 / 1,146 | both | match |
| Agreements that match the benchmark label (plan) | 1,146 | both | match |
| Sol sound-absence refusals on Shinde citing [0001] or incorporation (REPORT, paper) | 10 | item `ref` field, Sol reasons | match |

### Astra retrospective pilot

Observed adjudications (live calls) and the replay over archived agreements are kept apart.

| Number (where stated) | Recount | Kind | Result |
|---|---:|---|---|
| Calls completed, failed (REPORT) | 56, 0 | observed | match |
| Disagreements sent to Astra (paper) | 14 | observed | match |
| Assisted: correct on the 14, unresolved | 13, 0 | observed | match |
| Assisted: faulty rejected, sound accepted (paper, REPORT) | 3 of 3, 10 of 11 | observed | match |
| Blind: correct on the 14; faulty accepted (paper, REPORT) | 12; 2 of 3 | observed | match |
| Controls correct, each arm (REPORT) | 14 of 14 | observed | match |
| The remaining assisted error (REPORT) | `judge_expand-S-sy7-G` | observed | match |
| Archived agreements kept unchanged (paper) | 1,146 | replay | match |
| False accepts among faulty items (paper, REPORT) | 0 of 900 | replay | match |
| False refusals among sound items (paper, REPORT) | 1 of 260 | replay | match |
| Bound for 0 of 900 (REPORT) | 0.33% | replay | match |
| Packets rebuilt from public B records equal the frozen packets | yes | protocol | match |

### Notes for the paper agent (not mismatches, but worth knowing)

- A, runner hash: `ordered-reader-arm/freeze.json` records `run_ordered_reader.py` as `d6d058c4…`; the released
  file is `4188039c…`. The judge stub was edited after extraction for the offline replay; the launch version was
  not kept. The prompts actually sent are verified independently.
- A, review replay: the numbers 229, 143 to 117, 11 to 20 and 20 to 30 recount correctly from the stored replay
  output, but cannot be regenerated from public code. With release 0.3.1 the replay produces different reports and
  fails on two replies because 0.3.1 splits them differently. The paper does not cite these numbers.
- A, "reported defects from 20 to 30" in REPORT: these are sentences with a defect status in the COVERAGE lines.
  The finding counts in the report headers total 21 and 35.
- A, saved prompt files have CRLF line ends; the frozen hashes are of the LF text sent. They match after
  conversion.
- Astra, first attempt: its runner and protocol hashes refer to versions that were edited before the timestamped
  second attempt and were not kept.

## 3. Freezes and timestamps

| Study | Pre-call record | Outside timestamp | What verifies publicly |
|---|---|---|---|
| A (four stages) | local: `annotation-manifest.json`, three `freeze.json` | none | all hashes except the launch version of `run_ordered_reader.py` |
| B | local: `judge-openai-run/freeze.json` | none for the Sol replay (the benchmark items carry their own 8 December RFC 3161 tokens) | all hashes, including `adapters.py` and `judge.py` against release 0.3.1 |
| Astra | `panel-astra-pilot-run/freeze.json` | Sectigo RFC 3161 token, 2026-12-10 20:14:00 GMT, before the first call (20:14:00.838) | the token, against the original byte-exact `freeze.json`, and every hash in it |

The local records of A and B are pre-call records written by the runners, not independent timestamps. The Astra
token timestamps a retrospective protocol: the B outcomes were known.

## 4. Environment of the checks

- Windows 11 Pro, Python 3.14.3 (CPython, MSC v.1944, 64 bit). OpenSSL 3.5.9 and GNU `sha256sum` from Git for
  Windows. CA bundle: Git for Windows `ca-bundle.crt`.
- The library was not installed. The scripts import it from the repository's `src/` (release 0.3.1, commit
  7311028). Its one runtime dependency, `jsonschema`, was present (4.26.0). The extras `mcp` and `caselaw`
  (`eyecite`) were not installed. This is not a full install.
- No test suite was run for this appendix. Test counts: none.

## 5. Footnote links

Footnote order in draft 0.5 was checked: footnote 10 cites the ordered reader report, 11 the OpenAI judge report,
12 the Astra pilot report and the study artifact index. Candidate links, with the final public commit in place of
the placeholder:

| Footnote | Link |
|---|---|
| 10 | `https://github.com/lexpile/lexpile/blob/<FINAL-PUBLIC-SHA>/studies/ordered_reader/REPORT.md` |
| 11 | `https://github.com/lexpile/lexpile/blob/<FINAL-PUBLIC-SHA>/studies/judge_openai/REPORT.md` |
| 12 | `https://github.com/lexpile/lexpile/blob/<FINAL-PUBLIC-SHA>/studies/panel_astra_pilot/REPORT.md` |
| 12, "study artifact index" | `https://github.com/lexpile/lexpile/blob/<FINAL-PUBLIC-SHA>/studies/README.md#development-studies-cited-in-warranted-reliance` (the index section for these three studies, which links each study's INVENTORY and VERIFY and this page) |

The lane's own artifact index (`STUDY-ARTIFACTS.md`) is not published: it also covers internal work and other
experiments. Each `REPORT.md` is a byte copy of the lane report it replaces in the footnote.
