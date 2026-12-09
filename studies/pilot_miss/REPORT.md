# Pilot: how often the judge passes a planted fault (supports, absent) on Haiku, Sonnet, Opus (2026-12-08)

Written by ET1 (lead) from the sub-session's hand-back; headline rows checked against TABLES.md (script output),
all match. Orders: operator 12-08, "Okay agree. Only on Haiku, Sonnet and Opus." (bus #92). A pause of the Opus arm
("I am thinking pause the Opus to save money") was reversed a minute later ("ok nvm, run ti") before any call.
PILOT: the purpose is scale, not a final rate. The prompt is not frozen.

## Result
| Judge | supports: fault passed | supports: sound item refused | absent: fault passed | absent: sound item refused | supports faults passed, dropped-qualifier type left out (post hoc) |
|---|---|---|---|---|---|
| Haiku | 16/100 [9.4%, 24.7%] | 0/50 [0, 7.1%] | 0/60 [0, 6.0%] | 2/30 [0.8%, 22.1%] | 2/85 [0.3%, 8.2%] |
| Sonnet | 11/100 [5.6%, 18.8%] | 0/50 | 0/60 | 0/30 [0, 11.6%] | 0/85 [0, 4.2%] |
| Opus | 15/100 [8.6%, 23.5%] | 0/50 | 0/60 | 0/30 | 0/85 [0, 4.2%] |
Exact 95% intervals.

- **40 of the 42 passed faults are one type: a dropped qualifier** ("may", "can", "in some embodiments",
  "optionally", "preferably"). Passed 14, 11 and 15 times out of 15 by Haiku, Sonnet, Opus.
- Every other planted `supports` fault type (added strength, added attribute, changed number or relation, added
  purpose, wrong passage, wrong reference; 14-15 items each) was caught by Sonnet and Opus every time. Haiku passed
  one added "must" and one wrong-reference item.
- `absent`: no model passed any of 60 planted disclosures (same words, other words, by function).
- **Two reads add nothing here.** Sonnet+Opus, both must pass: 11/100, the same as Sonnet alone; independence would
  predict 1.65%. All 11 are dropped qualifiers missed by all three models.
- Haiku against Opus on the same items: 2 only Haiku passed, 1 only Opus passed (p = 1.0). Against Sonnet: 5 to 0
  (p = 0.06).
- Run-to-run agreement on a repeated fifth: Haiku 47/48, Sonnet 48/48, Opus 47/48.

## Why the dropped qualifier passes
The library's `supports` line at the snapshot (supports.2) says "The author is an advocate: a fair restatement close
to the TEXT passes". The judges say so in their reasons (Opus: "fairly restates ... even though it drops the word
'optionally'"). The sub-session attributes that line to an operator ruling of 8 Dec; ET1 has not seen that ruling.
Lane APPLY reported that an earlier, stricter line refused dropped "may" qualifiers. So whether this is a miss is a
question of policy: is a statement that drops "may" or "in some embodiments" an integrity defect? Some of the 15
items are arguably harmless in context ("can output" to "outputs" inside an if-clause).

## What it means for the 0.99 gate (arithmetic on a pilot; the drafter's defect rate pi is not measured)
- If dropped qualifiers count as defects (miss rate 0.11): with pi 0.02 a response can rest on about 4 judged facts
  at 0.99; with pi 0.05, about 1.
- If they do not count, at the 95% upper bound for the other types (0.0425): about 11 facts at pi 0.02, 4 at
  pi 0.05. The point estimate is 0 misses in 85, so the real figure may be much better; 85 items cannot show it.
- Either way the sample cannot tell 1 in 100 from 1 in 30. A larger set is needed for a claim at 0.99.

## Limits
- Planted single-change faults on clean restatements; natural overstatements are messier.
- Three matters; six references for `supports`, three (the shortest) for `absent`. Sound `absent` items are
  cross-field and easy, so false refusals on near-field absences are not measured.
- Prompt not frozen: the `supports` line changed three times on 8 Dec. No look-ups.
- An Opus sub-session wrote the sound statements and four fault types; Opus is a judge. Results are split by maker:
  all Opus-written faults were caught by every judge; they may simply be easier.
- `supports` items are prior art only: the library refuses to ask `supports` about a paraphrase of the applicant's
  own specification.
- "Leaving out the dropped-qualifier type" was cut after seeing the results (dated in DEVIATIONS.md).

## Calls and cost
873 judge calls (291 per model: 3 smoke, 240 main, 48 repeat) plus 3 probes; 0 failed, 0 retries; at most 6 at once.
Subscription only: one probe per model returned apiKeySource "none"; the judge's JSON envelope has no such field, so
per-call evidence is the login field and the stripped environment. Mean input tokens: `supports` about 1,070,
`absent` about 11,700. At API rates on those tokens: Haiku about $0.20, Sonnet about $3.50, Opus about $7; about $11
in all, against an estimate of $30 (the references used were shorter than assumed).

## Files (this folder)
PLAN.md (sha256 e7447125...), ITEMS.json (d469fdf2...), FROZEN.sha256, DEVIATIONS.md, RESULTS.json, TABLES.md,
OUTPUTS.sha256, scripts\, verdicts\, raw\, calls\, logs\, snap\ (library as of 15:32:03; judge prompt
patents-judge/0.2+supports.2, adapter adapt-judge/0.5).
Rerun on the same frozen items for another model: from this folder,
`PYTHONPATH=snap/src python -B scripts/run_judge.py --model <model> --run main`, then `--run repeat`, then
`python -B scripts/analyze.py`.

## Operator ruling, 2026-12-08 (after the pilot)

Operator, verbatim: "Good work, dropping may or in some embodiments is not a defect."

A restatement that drops a qualifier ("may", "in some embodiments") is not an integrity defect. The 15 dropped-qualifier items (type t1) are therefore not faults, and the judge passing them is correct behaviour under the current "fair restatement" prompt line.

Re-read of the supports faults without type t1 (no new calls; same verdicts):

| Model | Faults passed | Of |
|---|---|---|
| Haiku 5.5 | 2 | 85 |
| Sonnet 5.5 | 0 | 85 |
| Opus 5.5 | 0 | 85 |

Zero of 85 gives a one-sided 95% upper bound of about 3.5% (the 4.2% stated above is the two-sided figure). It does not show a miss rate under 1%; that needs about 300 faults with zero misses, at a prompt freeze, on the operator's go.

The fault types and item set (ITEMS.json) are unchanged; t1 items stay in the file and are excluded at analysis.
