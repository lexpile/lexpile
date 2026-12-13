# Inventory: study B, GPT-6.2 Sol and Sonnet 5.5 on the judge benchmark

Source: the lane `lanes/OPENAI` of the library's working copy, read only. `INVENTORY.tsv` lists every lane file
considered, one line each, with its SHA-256 in the lane, where it went, and the SHA-256 of the released bytes.

## Counts

| Disposition | Files |
|---|---:|
| Released loose, byte copy | 7 |
| Released loose under a new name (`REPORT.md`, byte copy of `REPORT-JUDGE-OPENAI.md`) | 1 |
| Released inside `answers.zip`, byte copy | 2,320 |
| Redacted | 0 |
| Omitted | 0 |
| **Lane files considered** | **2,328** |

Files added for the publication, not from the lane: `INVENTORY.md`, `INVENTORY.tsv`, `VERIFY.md`,
`MANIFEST.sha256`, `verify/recount.py`.

## What is loose and what is zipped

Loose, at the lane's relative paths so that the runner's checks work from this folder:

- `PLAN-JUDGE-OPENAI.md`, `REPORT.md`.
- `run_openai_judge.py` and `run_reader_annotations.py` (the runner imports the Codex command from it; both are
  hashed in the freeze record).
- `judge-openai-run/freeze.json` (pre-call record), `attempts.jsonl` (the 1,160 attempts in launch order with the
  SHA-256 of each question), `results.jsonl` (one parsed verdict per item, with the Sonnet verdict), `summary.json`.

In `answers.zip` (2,320 entries, sorted, fixed timestamp 2026-12-10 00:00:00, deflate): for each of the 1,160
items, `judge-openai-run/<item>.events.jsonl` (the Codex JSON event stream) and `<item>.stderr.txt`. Unzip it in
this folder.

## Inputs not copied because they are already in this repository

- The frozen benchmark items and the original Sonnet records: `studies/judge_expand` and `studies/judge_expand2`
  (`ITEMS.json`, loose in `judge_expand2` and inside `answers.zip` in `judge_expand`; `raw/`, `verdicts/`,
  `calls/` inside both `answers.zip`). The runner reads them from there.
- `adapters.py` and `judge.py`, hashed in the freeze record: the files at
  `src/lexpile/patentprosecution/officeaction/` in release 0.3.1 have exactly the frozen SHA-256.

## Safety scan

Scanned: all 2,328 released lane files, including every entry in `answers.zip`, plus the files added here, with
the same patterns as study A (see `../ordered_reader/INVENTORY.md`).

| Category | Hits | Decision |
|---|---|---|
| Credentials, keys, tokens, auth headers | 0 values. Environment-variable names in the two scripts, which remove them before each call. | Release as is. |
| Local user name, home path, machine name, absolute paths | 0 | None needed. |
| Author's name or company | 0 | None needed. |
| Codex thread identifiers | 1,160, one per event log | Release as is: per-call identifiers of ephemeral sessions, not credentials or account identifiers; they record that every item ran in its own session. |
| Account identifiers | 0. "account" occurs 5 times in prose ("accounting", "take into account"). | Release as is. |
| Email addresses, URLs | 0 | None needed. |
| Client or nonpublic data | 0. The questions come from the published benchmark on three public applications. | None needed. |
| Internal seat wording | 0 | None needed. |

The stderr files hold the same Codex warning about approval prompts (1,159 identical files). The one variant,
`judge_expand-A-de-a2-12.stderr.txt`, adds one line: `ERROR codex_api::endpoint::responses_websocket: failed to
connect to Responses WebSocket` at 19:09:58 UTC; that call still completed and its verdict parsed. No paths.
