# Recheck re-read: does the label-first recheck switch do harm? (plan, frozen before any judge call)

ET1 sub-session (Opus), 2026-12-08. Written before any judge call of this re-read. No judge call of any model has been
made from this folder.

## Order (verbatim)
- Operator: "- Re-read the same 1,160 items now to settle whether the switch does any harm. do this"
- Lead, summarised: re-read, with `claude_judge(recheck=True)` ON (commit 59e5288, adapter tag
  adapt-judge/0.5+recheck.1), the exact frozen items of judge_expand (760) and judge_expand2 (400) on Sonnet 5.5, one
  read; Opus 5.5 only through the library's own escalation; no Haiku; items read from the two frozen files, not rebuilt;
  prompt checked first; plan, freeze, two outside stamps, commit; then run, analyze, stamp results, commit.
- Operator rulings that bind the items (unchanged): "okay, so sonnet alone"; "Good work, dropping may or in some
  embodiments is not a defect."

## What is already known, and what this design measures
The switch-off Sonnet results on these same items are known: `supports` misses 1/300 (first set) and 0/300 (second
set), 1/600 pooled; `absent` misses 0/300; false refusals `supports` 1/100 and 0/100, `absent` 0/60. This re-read puts
the SAME 1,160 items to the same model with only the answer format changed (and Opus on a label/ok mismatch). It
therefore shows the effect of the switch on these items (paired), not a new, independent rate: a rate under the switch
is measured on items whose switch-off answers are known, and the items' faults were planted, not natural.

## Step 1 result: the prompt (fake runner, no model; scripts\prompt_probe.py, scripts\compare_probes.py)
Items probed (stored fields, built as the runners build them): first:S-sx1-G (supports), first:A-vl-G01 (absent),
second:S-sz1-G (supports). Outputs work\probe_08c29f4.json, work\probe_59e5288.json, work\prompt_comparison.json.
- (a) **Switch OFF at 59e5288 vs 08c29f4: byte-identical** for all three items: system prompt, stdin (user prompt) and
  CLI flags.
- (b) **Switch ON vs OFF at 59e5288:** system prompt identical (sha256 c64b4504...); CLI flags identical (same model,
  same flags); the user prompt differs only in its last line, the answer line:
  OFF `Answer with JSON: {"ok": true or false, "reason": "one sentence"}`
  ON  `Answer with JSON: {"reason": "approve: ... or disapprove: ... (very brief)", "ok": true or false}` followed by a new
  line `Write "reason" first: very brief, beginning "approve:" if your answer is true or "disapprove:" if it is false;
  then give "ok".` The escalation read (Opus) gets the same prompt (same text, same format) with `--model
  claude-opus-5-5`.
- (c) Kind lines unchanged: `supports` line sha256 c70fe818... (pinned), `absent` line sha256 f3fb67ab...,
  kinds_sha (0.2) ca6c84d6..., kind versions patents-judge/0.2+supports.2 and patents-judge/0.2; JUDGE_SYSTEM sha256
  c64b4504b0cf98097c3a45b8eee66cb1b2a48d92b817771febaf697cbe10ffbc.

## Items (not rebuilt; read from the frozen files, hashes verified by the runner and the analysis)
- judge_expand\ITEMS.json sha256 0f350ba003b3be79caa9b630fa6970aacfdef901ea3624470370dd44448fa4a1: 760 items
  (`supports` 300 bad + 100 sound; `absent` 300 bad + 60 sound).
- judge_expand2\ITEMS.json sha256 f1d021fc2192f8f100cb8feec44ccd6398647269406dec99a18a7827fc0acbcf: 400 items
  (`supports` 300 bad + 100 sound).
- Each question is J.Question(kind, statement, shown, label) from the item's stored fields, as the earlier runners did.

## Run
- Judge: `adapters.claude_judge("claude-sonnet-5-5", recheck=True)` from `snap\` (git archive of commit
  59e5288b7eb29e8d1446912299c9f57571f61783), one read per item. A Sonnet answer whose label and ok disagree goes to
  claude-opus-5-5 (the library's escalation; Opus is called by nothing else); Opus's answer is final unless its own
  label and ok disagree, in which case the item is not judged. No Haiku, no Fable.
- Three processes at once (`scripts\run_recheck.py --part first.supports | first.absent | second.supports`), 4 workers
  each (the adapter's semaphore is 4): at most 12 children. Subscription only: `claude -p` through adapters.cli_runner
  (child environment stripped of key variables); no API key set or used.
- Every raw answer (Sonnet and Opus) kept whole in raw\ with its call time and the model it was started with. The
  adapter retries a malformed answer once (a reason that does not begin with a label is malformed); a failed question
  is not cached and gets a second pass. Every call, retry and failure is logged (raw\, calls\, calls\*.summary.json).
  A process stops if more than 5% of its calls so far fail.
- Before the first call the sha256 of PLAN.md, FREEZE.txt and both ITEMS.json files is re-checked.
- Commands (from this folder): `PYTHONPATH=snap/src python -B scripts/run_recheck.py --part first.supports` (and
  `--part first.absent`, `--part second.supports`, run together), then `python -B scripts/analyze.py`.

## Pre-set readings (all by scripts\analyze.py on parsed fields; no code reads any model's prose)
Switch off = the cached `ok` of the Sonnet main-run verdicts on file (judge_expand, judge_expand2). Switch on = the
recheck record's `final_ok`. Miss = bad item passed; false refusal = sound item refused.
1. **Paired comparison per kind** (`supports`: 600 bad + 200 sound over both sets; `absent`: 300 bad + 60 sound): the
   2x2 of final ok off vs on, for bad items and for sound items; flips in each direction; exact McNemar (binomial on
   the discordant pairs, p = 1/2) two-sided p for each, and the one-sided p in the harm direction.
   **Harm is pre-defined as: more bad items passed, or more sound items refused, under the switch than without it**
   (bad items: off refuse -> on pass flips outnumber off pass -> on refuse; sound items: off pass -> on refuse outnumber
   the reverse). Each table is given with not-judged items excluded and with them counted as refused.
2. **Rates under the switch:** `supports` misses k/600, `absent` misses k/300, false refusals k/200 (`supports`) and
   k/60 (`absent`), exact two-sided 95% intervals and one-sided 95% upper bounds; by set (first, second) and by fault
   type; `supports` sound items hard vs ordinary. Each with not-judged items excluded and with them counted as refused
   (a refused bad item counts as caught, a refused sound item as a false refusal). Switch-off rates on the same items
   printed beside them.
3. **Escalations:** how many, on which items, why (the library's own record: which label disagreed with which ok), what
   Opus answered (label and ok), whether Opus's final answer is right against truth, and the switch-off verdict of the
   same item.
4. **Not judged:** counted separately, listed, never silently counted as pass or refuse (see 1 and 2).
5. **Label compliance:** how many answers did not begin with one of the two labels (the library's retry reason, from
   the raw prompts), what the library did (re-asked once with the reason; a second failure leaves the question
   unanswered and it is asked again in the second pass), how many verdicts needed the retry, and how many questions
   stayed unanswered.
6. Calls per model, failures, retries, tokens, first and last call times.
7. FLIPS.md quotes every item whose final ok differs from its switch-off verdict (or is not judged), every escalation,
   every miss and every false refusal under the switch: statement, text shown, what was planted, the switch-off reason
   and the switch-on reasons (Sonnet, and Opus if asked).

## Known weaknesses (stated in advance)
Same items, so the comparison shows the format's effect on these planted faults, not a fresh rate; the earlier answers
are known to the writer of this plan. Sonnet's switch-off answers were single reads, so some flips may be ordinary
read-to-read variation rather than the format (the first set's Haiku r1 x r2 table showed such variation for Haiku);
there is no switch-off re-read in this run to separate the two. Opus is asked only on a mismatch, so its accuracy is
measured on few, selected items.
