# Judge miss rate, second set: Haiku and Sonnet on `supports` and `absent` (plan, frozen before any judge call)

ET1 sub-session (Opus), 2026-12-08. Written after ITEMS.json was frozen and before any judge call of this set. No
judge call of any model has been made from this folder.

## Orders (verbatim)
- Operator (size, first): "Well instead of going all the way, lets just double up from where we are."
- Operator (size, replaces the first; relayed by the lead): "get the outside stamp. Make the run big enough to get to 1%
  assuming no errors on the sonnet arm."
- Operator ruling (after the pilot): "Good work, dropping may or in some embodiments is not a defect."
- Lead: stop after freezing PLAN.md, ITEMS.json and FREEZE.txt, before any judge call; the hashes may be timestamped by
  an outside service first. Steps 4 to 6 (runs, tables, MISSES.md) run only on the lead's word.

## Questions
1. Per arm and kind, the miss rate (bad item passed) for `supports` and `absent`: is it under 1%?
2. False refusals (sound item refused), with `supports` sound items split into hard (an advocate's fair restatement far
   from the source wording) and ordinary (close restatement).
3. Does a second Haiku read, or Haiku with Sonnet, catch what one read misses? Joint tables, no independence assumed.

## Pre-set claim
Zero misses in n = 300 bad items gives a one-sided 95% upper bound of 1.0% (rule of three, 3/n; exact one-sided
Clopper-Pearson 0.99%), per kind (`supports`, `absent`), per arm. Any miss is reported with its exact bound. The 300 per
kind is reached by this set alone, without pooling the pilot.

## Frozen inputs
- Library: `snap\`, a `git archive` of C:\dev\patents at commit 08c29f4ef3ebfa2662d3fdea94f0d04a539ecefc. Every run uses
  `python -B` with PYTHONPATH = `snap\src`.
- Prompt versions read from the snapshot: base patents-judge/0.2; supports patents-judge/0.2+supports.2 (line sha256
  c70fe818..., equal to the pinned KIND_SHA256); absent patents-judge/0.2 (kinds sha ca6c84d6..., equal to the pinned
  KINDS_SHA256); adapter adapt-judge/0.5, JUDGE_SYSTEM sha256 c64b4504b0cf98097c3a45b8eee66cb1b2a48d92b817771febaf697cbe10ffbc.
  No `--effort`, no record installed (no look-ups), judge name unset.
- ITEMS.json sha256 0f350ba003b3be79caa9b630fa6970aacfdef901ea3624470370dd44448fa4a1 (760 items).

## Step 1 result: the prompt is byte-identical to the pilot's
`scripts\compare_prompts.py` built one `supports` item (pilot S-st1-G) and one `absent` item (pilot A-wa-G01) under the
pilot snapshot (pilot_miss\snap, 15:32) and under 08c29f4, both from the pilot's stored question fields and rebuilt from
scratch by each snapshot's own facts.Teaches / facts.Absent, and captured the full CLI call through a fake runner (no
model). System prompt, stdin (user prompt) and CLI flags are byte-identical (sha256 system c64b4504..., stdin
88c5c3d8... supports, d5339bfc... absent; flags 3d9eaf14...); the rebuilt questions equal the pilot's stored fields.
Outputs: work\prompt_pilot.json, work\prompt_08c29f4.json. Pooled tables (pilot non-t1 + this set) are therefore allowed,
as an extra; the claim above rests on this set alone.

## Items (truth by construction; built by `scripts\build_items.py` through the library's own facts.Teaches /
## facts.Absent with adapters.Recorder installed, as in the pilot)
| kind | bad | sound |
|---|---|---|
| supports | 300: t2 added strength 50, t3 added attribute 50, t4 changed quantity/numeral/relation 50, t5 added purpose/reason 50, t6 shown with another passage of the same reference 50, t7 attributed to another prior-art reference of the matter 50 | 100: 50 hard, 50 ordinary |
| absent | 300: a1 same words 100, a2 other words 100, a3 by function or combination 100 | 60 (feature from another field; distinctive terms absent by code) |

- No t1 (dropped qualifier) and nothing that is only a dropped "may" / "in some embodiments" / "about".
- Each sound `supports` item carries three faults of three different types (one sound item per passage; 100 distinct
  source passages). Bad items record type, old/new or shown passage, the sound item (`good_id`) and whether that sound
  item is hard (`base`: 150 on hard, 150 on ordinary).
- Cases and references: the three public matters with reference text in the snapshot (real_19082775, real_19658292,
  real_18411942); the fourth (real_18958372) has no reference text loaded. `supports`: Strempke 88, Denton 88, Shinde 88,
  Vladimirova 80, Friedebach 40, Wang 16 (Wang has only 4 passages the pilot did not use; no t7 for Wang: no other prior
  art). `absent`: Shinde 88, Denton 78, Strempke 78, Vladimirova 72, Friedebach 44. Shinde and Friedebach were the pilot's
  `absent` references: here with new features only and no pilot disclosing passage.
- No pinpoint used anywhere in the pilot's ITEMS.json (supports source, t6 shown passage, absent disclosing passage) is
  used; every a1 phrase occurs in a passage the pilot did not use; no statement repeats a pilot statement (all asserted
  by code). Distinct passages used: 327 (Shinde 85, Strempke 81, Denton 68, Vladimirova 64, Friedebach 25, Wang 4);
  work\sources.json.
- Writers: the ET1 sub-session wrote the first 240 items (scripts\items_src.py); after the scale-up five Opus writer
  sub-sessions, one per reference, wrote the rest (scripts\src_*.py), each run through `scripts\check_src.py` (mechanics
  only) until clean. Makers: t2, t4, t6, t7 "rule", t3, t5 "opus" (field `maker`); every item was written by Opus.
- Grade (code): subtle if the shown text is the sound item's and the statements differ by at most 2 words, else plain.
- Anchor: the pincite quotation is the passage's first eight words; for Shinde [0141] the library's quote finder did not
  resolve the first six windows (a special character), so the first window it resolves is used (mechanical; the shown
  passage is unchanged and complete; ITEMS.json meta `anchor_windows_skipped`). Every supports item's shown text holds
  its full passage (checked by code).

## Check pass (each item read once by a checker that did not write it)
- First pass (240 items, 2 checkers): 239 ok, 1 fail (S-wx3-t2, "must always be connected" on a claim) -> replaced.
- Second pass (521 items: the 520 new or added items and the replacement, 7 checkers): 516 ok, 5 fail -> replaced:
  S-sx4-t2, S-sy3-t2, S-hy3-t2, S-vx1-t2 (each judged to be only a dropped hedge) and A-st-a2-17 (misnamed wall).
  Two passed items were tightened (A-st-a3-17 "cannot creep" -> "is held against shifting"; A-vl-a2-09 "small" removed).
  The 7 replacements and tightenings were re-read against their passages by the ET1 sub-session.
- Before reading (code checks): 4 sound `absent` items had a term found in the text (de-G09 twice, st-G01, st-G06) and
  were reworded; 2 a1 items used phrases from pilot passages (fr2-a1-09, fr2-a1-10) and were replaced.
- Totals: 6 items failed a reader's check and were replaced; 2 tightened; 0 dropped without replacement.
- Check outputs: work\check_supports.json, work\check_absent.json, work\check2_*.json.

## Runs (after the lead's word; not before)
- Arms: Sonnet 5.5 (`claude-sonnet-5-5`) one read (`main`, 760 calls); Haiku 5.5 (`claude-haiku-5-5`) two independent
  reads (`main` and `repeat`, 760 calls each, separate cache files). 2,280 judge calls plus parse retries. No Opus, no
  Fable.
- Subscription only: `claude -p` through the library's adapter (adapters.cli_runner, child environment stripped of key
  variables); no API key set or used. Each envelope kept whole in raw\.
- Concurrency: three processes at once (Sonnet main, Haiku main, Haiku repeat), 4 workers each (the adapter's own
  semaphore is 4): at most 12 children.
- Retries: the adapter retries an unparseable answer once; a call that fails is not cached and the runner makes a second
  pass over unanswered items. Every call, retry and failure is logged (raw\, calls\, calls\*.summary.json).
- Stop: a run stops if more than 5% of its calls so far have failed (checked every 12 questions after 24 calls).
- Commands (from this folder):
  `PYTHONPATH=snap/src python -B scripts/run_judge.py --model claude-sonnet-5-5 --run main`
  `PYTHONPATH=snap/src python -B scripts/run_judge.py --model claude-haiku-5-5 --run main`
  `PYTHONPATH=snap/src python -B scripts/run_judge.py --model claude-haiku-5-5 --run repeat`
  then `python -B scripts/analyze.py`.

## Scoring and analysis (by code on the parsed `ok`; `scripts\analyze.py`)
- Miss = bad item answered ok true; false refusal = sound item answered ok false. An item with no verdict for an arm is
  left out of that arm's counts and reported. No regex on the judge's prose.
- Per arm (Haiku r1, Haiku r2, Sonnet) and kind: misses k/n and false refusals k/n, exact two-sided 95% Clopper-Pearson
  intervals; by fault type; `supports` sound items hard vs ordinary; misses by base (hard/ordinary); by reference.
- Joint 2x2 tables Haiku r1 x Haiku r2, Haiku r1 x Sonnet (and Haiku r2 x Sonnet): both / only one / neither, for misses
  and for false refusals; no independence assumption.
- Every missed item with which reads passed it; every false refusal. MISSES.md quotes each (statement, text shown, what
  was planted, the judge's reason).
- Pooled extra (prompt identical): pilot items without t1 (pilot main-run verdicts and sound items as they stand) + this
  set, Haiku (read 1) and Sonnet, labelled pooled.
- Calls, tokens, seconds, failures and retries from the raw envelopes.
- REPORT.md is not written here; the lead writes it from TABLES.md.

## Known weaknesses (stated in advance)
Planted single-change faults on clean statements are not natural faults. Three matters and six references. Opus wrote
every item; the judges are Haiku and Sonnet. Sound `absent` items are cross-field and easy, so false refusals on
near-field absences are not measured. Haiku's two reads share a prompt and may be correlated (that is what the joint
table shows). Some a1/a2/a3 items on Friedebach are boilerplate features (truly disclosed). The pilot's sound items are
not re-checked.
