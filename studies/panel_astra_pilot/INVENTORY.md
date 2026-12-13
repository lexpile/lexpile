# Inventory: Astra retrospective pilot

Source: the lane `lanes/OPENAI` of the library's working copy, read only. `INVENTORY.tsv` lists every lane file
considered, one line each, with its SHA-256 in the lane, where it went, and the SHA-256 of the released bytes.

## Counts

| Disposition | Files |
|---|---:|
| Released loose, byte copy | 12 |
| Released loose under a new name (`REPORT.md`, byte copy of `REPORT-PANEL-ASTRA-PILOT.md`) | 1 |
| Released inside `answers.zip`, byte copy | 112 |
| Redacted | 0 |
| Omitted | 1 |
| **Lane files considered** | **126** |

Files added for the publication, not from the lane: `INVENTORY.md`, `INVENTORY.tsv`, `VERIFY.md`,
`MANIFEST.sha256`, `verify/recount.py`.

## What is loose and what is zipped

Loose, at the lane's relative paths:

- `PLAN-PANEL-ADJUDICATION.md` (design), `PANEL-PILOT-PROTOCOL.md` (execution protocol), `run_astra_pilot.py`,
  `REPORT.md`.
- `panel-astra-pilot-run/`: `freeze.json` (pre-call record), `freeze.tsq` (the RFC 3161 request),
  `freeze.tsr` (the Sectigo token), `packets.json` (the 28 frozen packets, 2.9 MB), `attempts.jsonl`,
  `results.jsonl`, `status.json`.
- `panel-astra-pilot/`: `freeze.json` and `freeze.tsq` of the first attempt, which got no token and made no model
  call.

In `answers.zip` (112 entries, sorted, fixed timestamp 2026-12-10 00:00:00, deflate): for each of the 56 calls,
`panel-astra-pilot-run/<item>-<arm>.jsonl` (the Codex JSON event stream) and `<item>-<arm>.stderr.txt`.

## Omitted

| File | Why | What remains verifiable |
|---|---|---|
| `panel-astra-pilot/packets.json` | Byte-identical duplicate of `panel-astra-pilot-run/packets.json` (both SHA-256 `580ed057…dff7`). | Everything: the first attempt's `freeze.json` records that same packet hash, and the released copy matches it. |

## Not in the lane, so not released

- The runner version used by the first attempt (`runner_sha256` `e558f7d3…`) and the protocol version it hashed
  (`execution_plan_sha256` `1690f7c6…`). Both files were edited in the 25 seconds between the two attempts, and
  only the edited versions were kept. The edited versions are the ones hashed by the timestamped freeze and are
  released.

## Inputs not copied because they are already in this repository

- The B records the packets are built from: `../judge_openai/judge-openai-run/results.jsonl` (Sol) and the
  Sonnet verdicts in `studies/judge_expand` and `studies/judge_expand2`. `verify/recount.py` rebuilds
  `packets.json` from them byte for byte.
- `../judge_openai/run_openai_judge.py`, imported by the runner and hashed in the freeze as
  `benchmark_runner_sha256`.

## Safety scan

Scanned: all 125 released lane files, including every entry in `answers.zip`, plus the files added here, with the
same patterns as study A (see `../ordered_reader/INVENTORY.md`).

| Category | Hits | Decision |
|---|---|---|
| Credentials, keys, tokens, auth headers | 0 values. Environment-variable names in `run_astra_pilot.py`, which removes them before each call. | Release as is. |
| Local user name, home path, machine name, absolute paths | 0 | None needed. |
| Author's name or company | 0 | None needed. |
| Codex thread identifiers | 56, one per event log | Release as is: per-call identifiers of ephemeral sessions; they show that the blind and assisted reads ran in separate sessions. |
| Account identifiers | 0. "account" occurs in prose of the plan and in public patent text inside `packets.json`. | Release as is. |
| URLs | `https://timestamp.sectigo.com` in the runner; certificate, CRL and OCSP URLs of Sectigo and USERTrust inside `freeze.tsr` | Release as is. They are public endpoints and part of the signed token. |
| Email addresses | 0 | None needed. |
| Client or nonpublic data | 0. The packets hold B questions on public applications and the archived Sol and Sonnet reasons. | None needed. |
| Internal seat wording | 0 | None needed. |

The stderr files hold the same Codex warning about approval prompts; no paths.
