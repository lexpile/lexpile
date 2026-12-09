# Re-read of the 1,160 frozen items with the recheck switch on: report

ET1, 2026-12-08. Written by the lead from the sub-session hand-back and checked against TABLES.md (script-made). Bus to-do #97.

## Result

The switch did no harm on these items, and it never fired.

| Sonnet 5.5, same 1,160 items | switch off (on file) | switch on |
|---|---|---|
| supports: planted faults passed | 1/600 (upper 0.79%) | 1/600 (upper 0.79%) |
| supports: sound refused | 1/200 (upper 2.35%) | 0/200 (upper 1.49%) |
| absent: planted faults passed | 0/300 (upper 0.99%) | 0/300 (upper 0.99%) |
| absent: sound refused | 0/60 (upper 4.87%) | 0/60 (upper 4.87%) |

- Harm, defined in PLAN.md before the run as more bad items passed or more sound items refused under the switch: 0 harmful flips in 1,160 pairs.
- One flip, in the helpful direction: S-sy7-G (sound, hard; "screw" for the text's "fastener") was refused with the switch off and passed with it on. One read per arm; this cannot be told apart from read-to-read variation.
- The one miss is unchanged: S-sy4-t3 ("brass nut 90"), passed off and on.
- Escalations: 0. Sonnet's label matched its ok on all 1,160 reads, so Opus was never called and the escalation path was not exercised. Not judged: 0. Answers without a label: 0.

## What was run

- Order (operator, verbatim): "- Re-read the same 1,160 items now to settle whether the switch does any harm. do this".
- Library commit 59e5288b7eb29e8d1446912299c9f57571f61783, `claude_judge(recheck=True)`, adapter tag adapt-judge/0.5+recheck.1. Checked without a model: with the switch off the prompt is byte-identical to commit 08c29f4; with it on only the answer line differs (reason first, beginning "approve:" or "disapprove:", then ok); kind lines unchanged.
- Items: the frozen 760 (judge_expand, sha256 0f350ba0…) and 400 (judge_expand2, f1d021fc…), read as stored.
- 1,160 Sonnet calls through `claude -p` on the subscription, 0 failures, 0 retries; 0 Opus calls. First call 20:09:28, last 20:14:39 local.
- Registration: PLAN.md 1078e516… and FREEZE.txt stamped by DigiCert and Sectigo at 01:08:55 to 01:08:59 GMT 12-09 (20:08 local), before the first call; git 451b1ee before, 31771b0 after; TABLES.md and RESULTS.json stamped after.

## What this does and does not show

- Shows: on Sonnet, asking for a labelled reason before the verdict does not change verdicts on these items; the measured rates carry over to the switched format for supports and absent.
- Does not show: that the recheck works. No mismatch occurred, so the Opus escalation was never tested. The slips it targets were Haiku's (reason says correct, verdict says no); Sonnet made none in 1,160 + 1,160 reads.
- Not an independent rate: same items as before, earlier results known.
- Not measured under either format: guard, defines, matches, described, absence-hit, figures.

## Files

PLAN.md, FREEZE.txt, stamps\, scripts\, raw\, verdicts\, work\prompt_comparison.json, TABLES.md (sha256 a9e909ad…), RESULTS.json (49996063…), FLIPS.md.

Rerun from this folder (the three runners together, then the analysis):

    PYTHONPATH=snap/src python -B scripts/run_recheck.py --part first.supports
    PYTHONPATH=snap/src python -B scripts/run_recheck.py --part first.absent
    PYTHONPATH=snap/src python -B scripts/run_recheck.py --part second.supports
    python -B scripts/analyze.py
