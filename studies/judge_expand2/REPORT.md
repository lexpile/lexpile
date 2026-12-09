# Second supports set, Sonnet alone: report

ET1, 2026-12-08. Written by the lead from the sub-session hand-back and checked against TABLES.md (script-made). Bus to-do #96.

## Result

| | planted faults passed | one-sided 95% upper | sound statements refused |
|---|---|---|---|
| This set | 0/300 | 0.99% | 0/100 |
| First set (known before this set was built) | 1/300 | 1.57% | 1/100 |
| Pooled | 1/600 [0.0, 0.9] | 0.79% | 1/200 [0.0, 2.8] |

PLAN.md fixed the pooled bounds before the run (0 in 600: 0.50%; 1: 0.79%; 2: 1.05%; 3: 1.29%). The outcome is the 1-in-600 row. With `absent` at 0/300 from the first set (0.99%), both kinds are now bounded under 1% per item for Sonnet 5.5 alone on these prompts.

By fault type, pooled: added attribute (t3) 1/100; added strength, changed quantity, added purpose, wrong passage, wrong reference named: 0/100 each. Sound items, pooled: hard 1/100 refused, ordinary 0/100.

## What was run

- Order (operator, verbatim): "okay, run another 300 on just sonnet. Then we will have a good idea of rates". Standing: "okay, so sonnet alone".
- Library commit 08c29f4, prompts patents-judge/0.2, supports patents-judge/0.2+supports.2, adapter adapt-judge/0.5; prompt text byte-identical to the first set and the pilot.
- Items: 300 bad (t2 to t7, 50 each, each type on 25 hard and 25 ordinary sound items) and 100 sound (50 hard). 131 distinct passages, 5 references, 2 cases; no passage or statement shared with the pilot or the first set. Every item read once by a checker that did not write it.
- 400 calls to Sonnet 5.5 through `claude -p` on the subscription, 0 failures, 0 retries. First call 19:19:33, last 19:23:35 local.
- Registration: PLAN.md cc6e0f13…, ITEMS.json f1d021fc…, FREEZE.txt a97a7f85… stamped by DigiCert and Sectigo at 00:19 GMT 12-09 (19:19:07 to 19:19:10 local), before the first call; git commit 98a656c before the run, ca290bb after; TABLES.md and RESULTS.json stamped after the run.

## Limits

- The item check failed none of the 400 items; the first set's check failed 6 of 760. A checker that fails nothing may have been lenient, or the writers better briefed; either way this set's faults may be plainer than the first set's.
- Planted faults written by Opus sub-sessions, from two cases and five references (three cases and six references across both sets). Real drafter errors may differ.
- The first set's result was known when this set was planned; the pooled figure is a pre-set combination, not a blind one.
- The bound is per item, for one prompt version. Any change to the judge wording or answer format voids it until re-read.
- The run envelopes have no apiKeySource field in this CLI version; subscription use rests on the login field in every envelope and a key-free environment.
- Not measured: guard, defines, matches, described, absence-hit, figures.

## Files

PLAN.md, ITEMS.json, FREEZE.txt, stamps\, scripts\, raw\, verdicts\, TABLES.md (sha256 22494d69…), RESULTS.json (44726755…), MISSES.md (empty: no miss, no refusal).

Rerun from this folder:

    PYTHONPATH=snap/src python -B scripts/build_items.py
    PYTHONPATH=snap/src python -B scripts/run_judge.py --model claude-sonnet-5-5 --run main
    python -B scripts/analyze.py
