# Judge expansion on Haiku and Sonnet: report

ET1, 2026-12-08. Written by the lead from the sub-session hand-back and checked against TABLES.md (script-made). Bus to-do #94.

## Result

The pre-set claim (PLAN.md: zero misses in 300 gives a one-sided 95% upper bound of 1.0%) was met for `absent` on Sonnet and on Haiku read 1, and was NOT met for `supports` on either model.

| Arm | supports: bad passed | one-sided 95% upper | supports: sound refused | absent: bad passed | one-sided 95% upper | absent: sound refused |
|---|---|---|---|---|---|---|
| Sonnet 5.5 | 1/300 | 1.57% | 1/100 | 0/300 | 0.99% | 0/60 |
| Haiku 5.5 read 1 | 9/300 | 5.18% | 0/100 | 0/300 | 0.99% | 5/60 |
| Haiku 5.5 read 2 | 10/300 | 5.59% | 0/100 | 1/300 | 1.57% | 3/60 |

Pooled with the pilot (allowed: prompt byte-identical; pilot without dropped qualifiers; an extra, not the pre-set claim): Sonnet supports 1/385 [0.0, 1.4], absent 0/360 [0.0, 1.0]; Haiku supports 11/385 [1.4, 5.1], absent 0/360.

## What was run

- Orders (operator, verbatim): "Well instead of going all the way, lets just double up from where we are." then "get the outside stamp. Make the run big enough to get to 1% assuming no errors on the sonnet arm." Dropped qualifiers not planted: "Good work, dropping may or in some embodiments is not a defect."
- Library: commit 08c29f4ef3ebfa2662d3fdea94f0d04a539ecefc (copy in snap\). Prompts: patents-judge/0.2, supports patents-judge/0.2+supports.2, adapter adapt-judge/0.5. Results bind to these prompts.
- Items: 760. supports 300 bad (t2 added strength, t3 added attribute, t4 changed quantity/numeral/relation, t5 added purpose/reason, t6 shown with another passage of the same reference, t7 attributed to another reference; 50 each) and 100 sound (50 hard). absent 300 bad (a1 to a3, 100 each) and 60 sound. 3 public cases, 6 references, 327 distinct passages; none repeats the pilot. Each item read by a checker that did not write it; 6 replaced, 2 tightened.
- Calls: 2,282 through `claude -p` on the subscription (Sonnet 760; Haiku 762 and 760), 0 failures, 2 retried verdicts. First call 18:04:04, last 18:14:28 local.
- Registration: PLAN.md 397b8885…, ITEMS.json 0f350ba0…, FREEZE.txt 14e66037… stamped by DigiCert and Sectigo at 23:03 GMT (18:03 local), before the first call; hashes re-checked before the first call; local git commit 4052069 before the run. See stamps\README.md.

## Findings

1. **`absent` is clean on Sonnet.** 0/300 bad passed, 0/60 sound refused.
2. **Sonnet's one `supports` miss** (S-sy4-t3): "brass nut 90" where the text says "nut 90". Its reason says "brass is not mentioned in the TEXT" and it passed the item. All three reads passed it.
3. **Every `supports` miss is one of two types.** Added attribute (t3): Sonnet 1/50, Haiku 5/50 and 5/50. Wrong reference named (t7): Sonnet 0/50, Haiku 4/50 and 5/50. Added strength, changed quantity, added purpose and wrong passage: 0/50 for every read.
4. **Wrong reference named is checkable by code.** In the t7 items the text shown is labelled with the right reference and the statement names another; in several Haiku passes the reason notes the mismatch and calls it minor. Comparing the reference a statement names with the reference its citation resolves to is a structured-field check.
5. **A second Haiku read helps little; Sonnet covers Haiku.** Both Haiku reads passed 5/300 (1.7%); either passed 14/300. Sonnet missed nothing that either Haiku read caught; Haiku and Sonnet both passed only the "brass" item (1/300).
6. **Haiku refuses sound `absent` items**: 5/60 and 3/60, no item refused by both reads; in most, its reason says the statement is correct while the verdict is ok:false (the sub-session's reading of the quoted reasons). Pooled with the pilot, 7/90 on read 1. Sonnet 0/90.
7. **Hard sound items are not refused.** supports: Haiku 0/50 hard on both reads; Sonnet 1/50 ("screw" for the text's "fastener").

## Limits

- Three cases and six references; items by construction, not from filed responses. Planted faults were written by Opus sub-sessions and may be easier or harder than a drafter's real errors.
- One prompt version, one day. A change to the supports line or the adapter voids the figures.
- Kinds guard, defines, matches, described, absence-hit, and figures were not measured.
- The 1.0% bound is per item; the chance that a whole response carries no passed defect also depends on how often the drafter errs and on the number of items.

## Files

PLAN.md, ITEMS.json, FREEZE.txt, stamps\, scripts\, raw\, calls\, verdicts\, logs\, TABLES.md (sha256 2ed264e0…cea85d05), RESULTS.json (616d487e…a5dd783), MISSES.md.

Rerun (from this folder, the three runners together, then the analysis):

    PYTHONPATH=snap/src python -B scripts/run_judge.py --model claude-sonnet-5-5 --run main
    PYTHONPATH=snap/src python -B scripts/run_judge.py --model claude-haiku-5-5 --run main
    PYTHONPATH=snap/src python -B scripts/run_judge.py --model claude-haiku-5-5 --run repeat
    python -B scripts/analyze.py
