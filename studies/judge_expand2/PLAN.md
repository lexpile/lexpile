# Judge miss rate, second `supports` set: Sonnet alone (plan, frozen before any judge call)

ET1 sub-session (Opus), 2026-12-08. Written after ITEMS.json was built and checked and before any judge call of this set.
No judge call of any model has been made from this folder.

## Orders (verbatim)
- Operator: "okay, so sonnet alone" (Sonnet alone is the integrity judge).
- Operator: "okay, run another 300 on just sonnet. Then we will have a good idea of rates"
- Operator ruling (after the pilot): "Good work, dropping may or in some embodiments is not a defect."
- Lead, summarised: a second `supports` set, Sonnet only, in judge_expand2\; nothing in judge_expand\ changed; same
  snapshot, commit and prompts (byte-identity checked by the fake-runner method); 300 bad (t2-t7, 50 each) + 100 sound
  (50 hard, 50 ordinary); no statement repeating the pilot or the first set; unused passages wherever the material
  allows, reuse flagged; every item read by a checker that did not write it; freeze, stamp with two outside
  authorities, commit, then run.

## Known before this set (stated so that nothing is chosen after seeing it)
The first set (judge_expand\, ITEMS.json sha256 0f350ba0..., same prompt and commit) gave Sonnet **1/300** `supports`
misses (S-sy4-t3, "brass nut 90") and **1/100** false refusals (S-sy7-G, hard). That result is known; this plan is
written with it known. The items here were written to the same rules as the first set and not aimed at that miss.

## Pre-set analysis (all by scripts\analyze.py on the parsed `ok`)
1. **Primary:** Sonnet `supports` misses k/300 on this set, exact two-sided 95% Clopper-Pearson interval and exact
   one-sided 95% upper bound. For reference: 0/300 -> 0.99%, 1 -> 1.57%, 2 -> 2.08%, 3 -> 2.56%.
2. **Pooled with the first set** (same prompt, same commit): k/600 = 1 + k(this set). Exact one-sided 95% upper bounds,
   written in advance: **0/600 -> 0.50%, 1/600 -> 0.79%, 2/600 -> 1.05%, 3/600 -> 1.29%, 4/600 -> 1.52%**. Since the first
   set has 1 miss, zero misses here gives 1/600 (0.79%), one miss gives 2/600 (1.05%), two give 3/600 (1.29%).
3. False refusals k/100 here, hard vs ordinary (k/50 each); pooled k/200 (hard k/100, ordinary k/100).
4. By fault type (t2..t7: k/50 here, k/100 pooled); misses by the sound item's hard/ordinary flag (k/150 here,
   k/300 pooled); by reference.
5. Items on a passage used by the pilot or the first set (`passage_reused`) shown separately from fresh items (here
   there are none, see below; the table is still printed).
6. MISSES.md quotes every miss and false refusal with the statement, the sound version, the text shown and Sonnet's
   reason.

## Frozen inputs
- Library: `snap\`, a copy of judge_expand\snap (a `git archive` of C:\dev\patents at commit
  08c29f4ef3ebfa2662d3fdea94f0d04a539ecefc), checked identical by `diff -r`. Every run uses `python -B` with
  PYTHONPATH = `snap\src`.
- Prompt: `scripts\compare_prompts.py` (the first set's script, unchanged) captured, through a fake runner (no model),
  the full CLI call for one `supports` and one `absent` item built from the pilot's stored fields and rebuilt from
  scratch. Every field (system prompt, stdin, CLI flags, prompt versions, adapter, kind lines) is byte-identical to
  judge_expand\work\prompt_08c29f4.json and to the pilot's (work\prompt_expand2.json). Versions: patents-judge/0.2,
  supports patents-judge/0.2+supports.2 (line sha256 c70fe818..., equal to the pinned value); adapter adapt-judge/0.5,
  JUDGE_SYSTEM sha256 c64b4504b0cf98097c3a45b8eee66cb1b2a48d92b817771febaf697cbe10ffbc. No `--effort`, no record
  installed, judge name unset.
- ITEMS.json sha256 f1d021fc2192f8f100cb8feec44ccd6398647269406dec99a18a7827fc0acbcf (400 items).

## Items (truth by construction; built by `scripts\build_items.py` through the library's own facts.Teaches with
## adapters.Recorder installed, as in the first set)
| kind | bad | sound |
|---|---|---|
| supports | 300: t2 added strength 50, t3 added attribute 50, t4 changed quantity/numeral/relation 50, t5 added purpose/reason 50, t6 shown with another passage of the same reference 50, t7 attributed to another prior-art reference of the matter 50 | 100: 50 hard, 50 ordinary |

- Same type definitions as the first set. No t1 and nothing that is only a dropped "may" / "in some embodiments" /
  "about".
- Each sound item carries three faults of three types (`scripts\plan_layout.py`): triples (t2,t4,t6), (t3,t5,t7),
  (t2,t5,t7), (t3,t4,t6), the first two on hard items, the last two on ordinary; so every type has 25 faults on hard
  and 25 on ordinary sound items (the first set alternated hard flags, which did not balance this).
- References and sound items: Denton 30, Strempke 24, Shinde 22, Vladimirova 18, Friedebach 6 (two cases:
  real_19082775 and real_19658292; Wang has no passage left unused, and its matter has no second reference for t7).
- **Passages:** 131 distinct passages (Denton 39, Strempke 32, Shinde 27, Vladimirova 24, Friedebach 9), 100 distinct
  sound source passages. **None was used by the pilot or the first set** (as a source, a shown passage or an absent
  disclosing passage): `passage_reused` = 0 items. Some t6 shown passages are the source passage of another sound
  item of this set. work\sources.json.
- No statement repeats a pilot or first-set statement, and no statement repeats within the set (asserted by code).
- Writers: five Opus writer sub-sessions, one per reference (scripts\src_<ref>.py), each run through
  `scripts\check_src.py` (mechanics only) until clean. Makers: t2, t4, t6, t7 "rule", t3, t5 "opus" (field `maker`, as in
  the first set); every item was written by Opus.
- Grade (code): subtle if the shown text is the sound item's and the statements differ by at most 2 words, else plain.
- Anchor: the pincite quotation is the passage's first eight words (no window had to be skipped); every item's shown
  text holds its full passage (asserted by code).

## Check pass (each item read once by a checker that did not write it)
- Seven Opus checker sub-sessions, none of which wrote items (groups st_a, st_b, fr, vl, de_a, de_b, sh: 48, 48, 24,
  72, 60, 60, 88 items), against the judge's rule and the operator's hedge ruling, strict, doubtful = fail.
- Result: **400 ok, 0 fail**; 0 replaced, 0 dropped. Outputs work\check_<group>.json (every item covered once, by code).
- Closest calls the checkers named, all kept: S-dz5-t2 ("exclusively ... never" against "rather than"), S-hz1-t2 ("only
  accepted benchmark" against "gold standard"), S-hz13-t2, S-sz8-t6, S-sz9-t4 (planted change leaves the statement
  self-contradictory), S-sz20-t3 ("graduated aluminum": "aluminum" is the fault), S-dz18-G ("augmentation flow" as a
  label for the series of acts), S-dz25-G. The ET1 sub-session also read a random sample (10 bad, 3 hard sound items)
  against their passages: no disagreement.
- A zero-fail check is itself a weakness to state: the first set's check failed 6 of 760 items.

## Run (only after freeze, outside stamps and commit)
- Arm: Sonnet 5.5 (`claude-sonnet-5-5`), one read (`main`), 400 calls plus parse retries. No Haiku, no Opus, no Fable.
- Subscription only: `claude -p` through the library's adapter (adapters.cli_runner, child environment stripped of key
  variables); no API key set or used. Each envelope kept whole in raw\ with its call time.
- Concurrency: one process, 4 workers (the adapter's own semaphore is 4): at most 4 children.
- Retries: the adapter retries an unparseable answer once; a failed call is not cached and the runner makes a second
  pass over unanswered items. Every call, retry and failure is logged (raw\, calls\, calls\*.summary.json).
- Stop: the run stops if more than 5% of its calls so far have failed.
- Commands (from this folder): `PYTHONPATH=snap/src python -B scripts/run_judge.py --model claude-sonnet-5-5 --run main`,
  then `python -B scripts/analyze.py`.
- Before the first call the sha256 of PLAN.md, ITEMS.json and FREEZE.txt is re-checked against stamps\README.md.
- After the run TABLES.md and RESULTS.json are stamped (DigiCert) and committed. REPORT.md is not written here.

## Known weaknesses (stated in advance)
Planted single-change faults on clean statements are not natural faults. Two matters, five references, all written by
Opus and judged by Sonnet (a model of the same family). The checker pass found nothing to replace, so the check's
strictness is less tested than in the first set. The first set's result is known to the writer of this plan. Pooling
assumes the two sets measure the same thing; they share rules, prompt and commit but not writers or passages.
