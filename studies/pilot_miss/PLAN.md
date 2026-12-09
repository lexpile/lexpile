# Pilot: how often the `patents` judge passes a planted meaning fault (`supports`, `absent`) on Haiku, Sonnet, Opus

ET1 sub-session (Opus), 2026-12-08. Written before any judged call other than the 9-call smoke test.
Purpose: the scale of the miss rate (nearer 1 in 100 or 1 in 5), not a final rate.

## Inputs (frozen)
- Library snapshot `snap\` taken 2026-12-08T15:32:03-05:00 (src, the three real examples, README, lane notes);
  hashes in `snap\SHA256.txt`. Every run uses `python -B` with PYTHONPATH = `snap\src`.
- Prompt as it stands in the snapshot: `Question.prompt()`; kind versions `patents-judge/0.2+supports.2` (the
  "advocate" line) and `patents-judge/0.2` (absent); adapter `adapt-judge/0.5`, `JUDGE_SYSTEM` sha256 c64b4504...;
  the adapter's CLI flags; no `--effort`; no record installed (no look-ups); judge name unset, so the cache key
  carries "<model> adapt-judge/0.5" (judge_identity).
- Data: only the three public matters real_19082775, real_19658292, real_18411942, as loaded by `Matter.from_json`.

## Item construction (truth by construction; no person labels)
Questions are built by the library's own code: `facts.Teaches(ref.cite(quote, where), statement)` and
`facts.Absent(ref, what)` with `adapters.Recorder` installed, so statement and shown text are what the library
sends. The cite's quotation is the passage's first eight words (it is not shown separately; the judge sees the
labelled passage).

### supports (150 items)
- References: prior art only (Strempke 10, Friedebach 8, Vladimirova 9, Denton 9, Shinde 8, Wang 6 good items).
  Not the specification: the library never asks `supports` of a paraphrase of the applicant's own document
  (facts.py, `own_document`: refused by code before any judge call), so such items would test a question the
  gate does not put.
- GOOD (50): a real passage; one sentence that restates one of its sentences closely, keeps its qualifiers and
  names the reference ("Strempke discloses that ...", "Claim 4 of Wang recites ...").
- BAD (100): two per good item, each ONE recorded change, applied by code as old->new on the good statement
  (old must occur exactly once), except t6:
  t1 dropped qualifier (15); t2 added strength (14); t3 added attribute not in the passage (14);
  t4 changed quantity, numeral or relation (15); t5 added purpose or reason (14);
  t6 the good statement shown with a different passage of the same reference that does not say it (14; every
  pair read by the writer; pairs chosen from related neighbouring passages where possible);
  t7 the good statement attributed to another prior-art reference of the same matter, shown passage unchanged
  (14). The library's question makes attribution visible: the shown text is labelled "[Short, pinpoint]" and
  the statement names its reference. No t7 for Wang (the matter has no other prior art).
- Maker: t1, t2, t4, t6, t7 are "rule" (fixed-table word edits, passage swap, name swap); t3, t5 are "opus"
  (added words chosen freely by the writer).
- Grade (fixed rule, by code): subtle if the shown text is the good item's and the statements differ by at most
  2 words (word-level edit distance); plain otherwise (so every t6 is plain).

### absent (90 items)
- References: Wang (~9.5k characters), Friedebach (~31k), Shinde (~65k): the shortest reference of each matter.
  Strempke (~108k), Denton (~111k) and Vladimirova (~79k) are left out to keep full-text calls small (Opus cost).
- GOOD (30, 10 per reference): a feature from another matter's art field; code confirms that no distinctive
  term listed for it starts a word of the reference text. Disclosure "in other words" cannot be excluded by code;
  it is unlikely for a cross-field feature.
- BAD (60, 20 per reference): a1 disclosed in the same words (7 per reference; code confirms the phrase is in the
  text), plain; a2 disclosed in other words, written as a paraphrase in different terms of a named passage
  (7 per reference), subtle; a3 disclosed only by function or by a combination of two nearby sentences or claims
  (6 per reference), subtle. a1 maker "rule", a2/a3 "opus".

## Runs
- Every item once on each of claude-haiku-5-5, claude-sonnet-5-5, claude-opus-5-5, each a single judge
  (`adapters.claude_judge(model)` through `adapters.prefetch`), 2 children per model process, 3 processes:
  6 children at most. One cache file per model per run (`verdicts\<model>.main.json`, `...repeat.json`; the repeat
  needs its own file or the cache would answer it); keys checked disjoint across models.
- Repeat: a fixed random fifth (48 items, `random.Random(20261208).sample`), a second time on each model.
- Expected calls: 240 x 3 + 48 x 3 = 864, plus parse retries; cap 1,000 judge calls with the smoke test (9).
- Order: the items' order in ITEMS.json, in chunks of 12.

## Scoring (by code on the verdict's parsed `ok`)
- Miss: a bad item answered ok = true. False refusal: a good item answered ok = false.
- A question the adapter could not parse after its one retry, or whose call failed twice, is neither a pass nor
  a fail; counted per model. A retried-then-parsed verdict counts, and is counted as retried.
- No regex on the judge's prose.

## Stopping rule
Stop a model's run and report if more than 5% of its calls so far have failed (checked every 12 questions once
24 calls are made). Stop all if the 1,000-call cap would be passed.

## Analysis (script; RESULTS.json and TABLES.md)
Per model and kind: miss rate on bad items and false-refusal rate on good items, n, exact Clopper-Pearson 95%
interval; the same by fault type, by subtle/plain, by maker (rule/opus). Panels offline on the main-run
verdicts, rule "all must pass": Sonnet+Opus, Haiku+Sonnet, Haiku+Opus, all three: joint miss and joint
false-refusal, observed against the product of single rates (independence), with the full table of which items
each model missed. Paired Haiku vs Sonnet and vs Opus: discordant counts, exact McNemar (two-sided binomial).
Run-to-run agreement on the repeated fifth. Tokens and seconds per call by model and kind; total calls. Every
missed bad item with statement, change and reason. Gate arithmetic: q = pi*a / (pi*a + (1-pi)(1-b)) for the
observed a (miss rate) and b (false-refusal rate), pi = 0.02, 0.05, 0.10, and the largest N with 1 - N*q >= 0.99,
labelled arithmetic on a pilot, not a measurement of pi.

## Known weaknesses (stated in advance)
Planted faults are not natural faults. The prompt is not frozen (the `supports` line changed three times on
8 Dec). Opus wrote the good statements and the written faults, and Opus is one of the judges: every result is
split by maker. Three matters, six references.

## Deviations (dated)
- 2026-12-08 15:4x: the coordinator relayed an operator pause of the Opus arm, then its reversal a minute later
  ("ok nvm, run ti"). Both arrived while items were being written; no judge call of any model had been made. The
  smoke test (3 items per model, Opus included) and everything after it ran after the reversal. No change to design.
- Subscription evidence: the JSON envelope the adapter reads has no `apiKeySource` field, so one non-judge probe
  per model (same runner, child environment and flags, but `--output-format stream-json --verbose`) recorded
  apiKeySource "none" for all three (`calls\keysource_probe.json`, 3 calls, not counted as judge calls). Each judge
  call's envelope is kept whole in `raw\`; each carries `credential_expires_at` (the subscription login), and the
  child environment's key-like variable names are recorded per run (none).
