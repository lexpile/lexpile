# How to check study B

GPT-6.2 Sol at medium effort, called through the Codex CLI signed in with ChatGPT, answered each of the 1,160
frozen items of `studies/judge_expand` (760) and `studies/judge_expand2` (400) once, in a fresh tool-disabled
session. The Sonnet 5.5 answers it is compared with are the original runs of those two studies (8 December 2026),
already public; no new Sonnet call was made.

## Commands

POSIX shell (Git Bash on Windows works), Python 3.10 or later; only the repository's `src/` is needed, no install
and no extras. Nothing is written.

    cd studies/judge_openai
    sha256sum -c MANIFEST.sha256
    unzip -q answers.zip
    python -B run_openai_judge.py --preflight
    python -B verify/recount.py

- `run_openai_judge.py --preflight` is the study's own input check, unchanged. It verifies the SHA-256 of both
  item files, renders every question with the library's judge prompt, checks each rendered question against the
  item's stored hash and against the stdin hash of the original Sonnet request, checks the system text hash on
  every Sonnet request, and checks the 1,160 count and the four kind/truth group sizes. It reads
  `studies/judge_expand*/` and `src/` from this repository.
- `verify/recount.py` checks the freeze record, regenerates the launch order and every question hash in
  `attempts.jsonl`, parses all 1,160 event logs and compares each final verdict with `results.jsonl`, recounts
  both models' errors per kind and truth class from the raw records (Sonnet from the public verdict files, not
  from the copy in `results.jsonl`), recomputes the bounds with the library's `judge.upper_bound`, and checks
  every number stated in `REPORT.md` and the paper.

## Results when run on 2026-12-13

Run on a copy of the working tree after unzipping `answers.zip`, Windows 11, Python 3.14.3. No model call, no
network.

    $ sha256sum -c MANIFEST.sha256 | grep -vc ': OK$'
    0
    $ python -B run_openai_judge.py --preflight
    Verified all 1,160 frozen items, prompts, and Sonnet pairings.
    $ python -B verify/recount.py | tail -1
    43 checks, 0 mismatches

Lines printed by `verify/recount.py` (source column cut):

    provider-reported model fields in events: none
    thread start times (UUIDv7): 2026-12-10T18:34:30.510000+00:00 to 2026-12-10T19:23:28.905000+00:00
    Sonnet raw calls (all, incl. retries): requested --model {'claude-sonnet-5-5': 1160}; reported modelUsage {'claude-sonnet-5-5': 1160}; call times 2026-12-08T18:04:04 to 2026-12-08T19:23:35
    match     Sol supports/bad errors/n: recount [2, 600]; recorded [2, 600]
    match     Sol supports/good errors/n: recount [0, 200]; recorded [0, 200]
    match     Sol absent/bad errors/n: recount [0, 300]; recorded [0, 300]
    match     Sol absent/good errors/n: recount [10, 60]; recorded [10, 60]
    match     Sonnet supports/bad errors/n: recount [1, 600]; recorded [1, 600]
    match     Sonnet supports/good errors/n: recount [1, 200]; recorded [1, 200]
    match     public applications in the 1,160 items: recount ["real_18411942", "real_19082775", "real_19658292"]
    match     disagreements: recount 14; recorded 14
    match     agreements matching the benchmark label: recount 1146; recorded 1146

## The pre-call record

`judge-openai-run/freeze.json` was written by the runner at 2026-12-10 18:34:30 UTC, 0.13 s before the first
Codex thread started (thread identifiers are UUIDv7 and carry their start time). It is a local record: no
outside timestamp was taken for this study. It binds:

| Entry | Released file | Status |
|---|---|---|
| `run_openai_judge.py` | `run_openai_judge.py` | matches |
| `PLAN-JUDGE-OPENAI.md` | `PLAN-JUDGE-OPENAI.md` | matches |
| `run_reader_annotations.py` (source of the Codex command) | `run_reader_annotations.py` | matches |
| `adapters.py`, `judge.py` | `src/lexpile/patentprosecution/officeaction/` at release 0.3.1 | both match |
| system text hash | `adapters.JUDGE_SYSTEM` at 0.3.1, and every original Sonnet request | matches |
| item files | `studies/judge_expand` and `studies/judge_expand2` `ITEMS.json` | both match; those files carry their own RFC 3161 tokens from 8 December (see their `stamps/`) |
| command, auth, CLI version | recorded as `codex ... --model gpt-6.2-sol -c model_reasoning_effort="medium" ...`, "Logged in using ChatGPT", `codex-cli 0.175.0` | the command equals the released runner's; auth and version are as recorded, not independently checkable |

## What cannot be checked from this folder

- The time of the freeze, beyond the runner's own clock: there is no outside timestamp for the Sol replay.
- Provider-reported model identity for Sol: the Codex event logs carry no model field. The model is known only as
  requested on the command line. For Sonnet the public raw records carry both the requested `--model` and the
  CLI's reported `modelUsage` key.
- Repeating the calls with the same result.

## Caveats

- The two configurations differ in more than the model: Codex received the system text and the question together
  on stdin, the Sonnet runs received the system text as a system prompt, and the agent wrappers differ. The
  comparison is between complete configurations.
- All ten Sol absence refusals concern the same reference (Shinde) and cite the application it incorporates by
  reference at paragraph [0001]. Item-wise bounds treat them as independent; they are not.
- The 1,160 items carry planted faults on three public applications. Rates bind to these prompts, wrappers,
  sources and truth rules.
- "Both must pass" and "either may pass" are counterfactual rules applied to recorded verdicts. No two-model panel
  was run in this study.
- The plan and runner were hashed locally before launch; the Sol replay itself was not externally registered or
  timestamped (lane research record). The Sonnet runs it is compared with were.
- No shipped rate changed.
