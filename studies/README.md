# Empirical tests of the `lexpile` library

This folder is the full record of the measurements reported in Part II of the working paper
`papers/what-can-be-checked.pdf`, and the source of the figures in the library's `data/measured-rates.json`:
how often the code checks and the model checks of the `lexpile` library (called `patents` when it was measured) let a planted fault through, and how
often they refuse a sound item. Each run carries the library's source as it was measured.

## Results in one table

Sonnet 5.5, one read, unless stated. k/n, then the one-sided 95% upper bound.

| Check | Planted fault passed | Sound item refused | Run |
|---|---|---|---|
| Citation code checks, 6,472 planted faults | 99–100% caught, except 147 of 972 wrong pinpoints in forms the index cannot key | 0 after Unicode folding; 13/202 sound ellipsis quotes refused by the negation rule | `mech_faults`, `mech_faults2` |
| `supports` | 1/600 (0.79%) | 1/200 (2.35%) | `judge_expand`, `judge_expand2` |
| `absent` | 0/300 (0.99%) | 0/60 (4.87%) | `judge_expand` |
| `supports`, `absent` with the labelled-reason answer format | same counts; 0 harmful flips in 1,160 | 0/200, 0/60 | `judge_recheck` |
| `guard` | 8/300 (4.76%) | 10/150 (11.05%); 4/144 after a later ruling (post hoc) | `judge_guard` |
| `supports` on Haiku 5.5 (two reads) | 9/300, 10/300 | 0/100 | `judge_expand` |

## Runs

| Folder | What | Library copy | Outside timestamp before the first model call |
|---|---|---|---|
| `free_checks` | Census of the library's saved readings and verdicts; no model | copy of 12:10, 8 Dec 2026 | no |
| `pilot_miss` | Judge pilot on Haiku, Sonnet, Opus; 291 items per model | copy of 15:32 | no |
| `mech_faults` | Planted citation faults, first run; no model | copy of 15:29 | no |
| `judge_expand` | 760 items; Sonnet, Haiku twice | commit 08c29f4 | yes |
| `judge_expand2` | 400 more `supports` items; Sonnet | commit 08c29f4 | yes |
| `judge_recheck` | The 1,160 items re-read with the answer format on | commit 59e5288 | yes |
| `mech_faults2` | Planted citation faults, re-run; no model | commit 59e5288 | no |
| `judge_guard` | 450 guard items; Sonnet | commit 59e5288 | yes |

## What is in a run folder

- `PLAN.md`: the question, the claim set in advance, and the bound for each possible count.
- `ITEMS.json`: every test item with its truth and fault type.
- `FREEZE.txt`: SHA-256 of the plan, the items and every script, the library commit, and the time.
- `stamps/`: RFC 3161 timestamp tokens for `FREEZE.txt` from DigiCert and Sectigo, taken before the first model
  call, and tokens for the result tables taken after. `stamps/README.md` gives the commands to verify them.
- `scripts/`: the code that built the items, ran the judge and made the tables.
- `TABLES.md`, `RESULTS.json`, `MISSES.md`: made by script from the stored answers.
- `REPORT.md`: the written result, its limits, and the commands to re-run on the frozen items.
- `answers.zip`: every model answer with its call time (`raw/`, `verdicts/`, `calls/`, `logs/`), the working
  files of the item build (`work/`), and any result file over 2 MB. Unzip it in the run folder.
- `library-as-measured.zip`: the library's source at the commit or copy that was measured. Unzip it in the run
  folder to get `snap/src`, which the re-run commands expect. The library was then named `patents`.

Every file is a byte-for-byte copy of the working record, so the hashes in `FREEZE.txt` and the timestamp tokens
still verify. `MANIFEST.sha256` lists the SHA-256 of every file in this folder and in `papers/`. Check it from the repository root with `sha256sum -c studies/MANIFEST.sha256`.

## How to check a result

1. Verify the timestamp tokens in `stamps/` against `FREEZE.txt` (commands in `stamps/README.md`).
2. Recompute the SHA-256 of `PLAN.md`, `ITEMS.json` and the scripts and compare with `FREEZE.txt`.
3. Unzip `answers.zip` and run `scripts/analyze.py` on the stored verdicts to rebuild `TABLES.md`.
4. To re-read the frozen items with a model, unzip `library-as-measured.zip` and use the commands at the end of
   the run's `REPORT.md`.

What cannot be redone from this folder alone: building the items from scratch. The item scripts read the example
matters as they stood at the measured commit, and those are not included here. The frozen items and the stored
answers, which are what the results rest on, are included.

## Limits

All faults are planted, on three public US applications (19/082,775, 19/658,292, 18/411,942). Rates bind to one
prompt version and one model version. The rate at which a drafter makes such errors, and whether a response
persuades an examiner, are not measured. See the paper, sections 8 and 9.

## Vocabulary of the working files

The reports were written during the work and are published unedited, because they are hashed and timestamped.
"Operator" is the library's author, Benjamin Van Adrichem, who directed the study and whose rulings are quoted.
"ET1" is the testing session that ran the measurements. "The lead" is the session that maintains the library.
"Bus" numbers refer to an internal task list. Paths such as `C:\dev\patents` are the working copy of the library.
