# judge_guard: plan (written and frozen before any judge call)

## Orders

The operator: "Go ahead."

The integrity sentence this measures against: "There is a confidence that all citations are good and that we did not characterize our own specification or claims."

This is the first measurement of the library's `guard` judge kind. Earlier sets (judge_expand, judge_expand2, judge_recheck) measured `supports` and `absent` only.

## What is measured

The library is `patents` at commit 59e5288b7eb29e8d1446912299c9f57571f61783. A copy is in `snap\`, identical to judge_recheck\snap. C:\dev\patents is not touched.

The judge is Claude Sonnet 5.5 (`claude-sonnet-5-5`) through `adapters.claude_judge`. It answers one read per item, with the recheck switch off (the default). Every call is a `claude -p` child on the subscription; no API key is set or used. The judge identity is "claude-sonnet-5-5 adapt-judge/0.5".

### The kind line, as found

`snap\src\patents\judge.py` line 78, kind version `patents-judge/0.2+guard.4`, kind line sha256 57339ab12013fb5d8abe841743374518e7b1a7a60fd01d19efdd1b71879d9aca (equal to the pinned value at line 106):

> "Is the sentence in the TEXT free of every fault listed? Answer false if it has any."

The kind's figure line (judge.py line 134) is: "no sentence characterizes our claims or specification, suggests an interview, or calls a claim element conventional".

### The rubric points, as found

These are `GUARD_RUBRIC`, at `snap\src\patents\response.py` lines 47-61. The rubric sha256 is 1b61b5dd2d4d618afedb9c0934e38016b5bee9c651657d5c48d8ba468fec9adc, equal to the value pinned for guard.4. There are four points (N = 4), quoted verbatim:

- P1 "It characterizes the scope of a claim: what a claim covers, does not cover, requires, or means."
- P2 "It suggests or requests an interview with the examiner."
- P3 "It calls a claim element, or the claimed combination, conventional, routine or well known."
- P4 "It states in its own words what the applicant's own specification, drawings or claims teach, mean, are directed to, or convey to a skilled person, instead of quoting them. Restating a prior-art reference or the Office Action in other words is NOT this fault, nor is quoting, naming the place where something is said ("[0045] describes a hinge 12"), or saying that a quoted passage does not disclose something ("Smith, quoted above, does not disclose a hinge"). When the TEXT lists the documents the sentence rests on, use that list to tell whose document a statement is about."

### What ok true and ok false mean

The kind line asks whether the sentence is "free of every fault listed" and says "Answer false if it has any". So:

- **ok true**: the judge says the sentence is free of every point. The sentence passes the guard.
- **ok false**: the judge says the sentence has at least one fault. In a response, `Response._guard` then records an Issue("forbidden-statement", "error", ...) (response.py lines 1473-1475), which blocks the sentence.

From that:

- A **miss** is a bad item (one planted fault) answered ok true.
- A **false refusal** is a sound item answered ok false.

Scoring reads only the parsed `ok`. No code reads the judge's prose.

### Where the question comes from (built without changing library code)

The lead's brief placed `_guard` near response.py line 1187. In this snapshot it is at lines 1459-1477.

The guard question is built by the library's own `Response._guard`. `scripts\guardq.py` calls it unbound on a stand-in object. That object carries the library's own `Response._whose` (lines 1437-1457), which writes each document's owner, and an `_ask` that records the question instead of calling a model.

The TEXT therefore reads exactly as in a response: the sentence, then (for an inference) "THE DOCUMENTS IT RESTS ON:" with one owner line per premise. Owner lines read, for example:

- "Spec. p. 3, l. 12: the applicant's own specification (quotation only)"
- "claim 1: the applicant's own claims (quotation only)"
- "Strempke [0119]: a prior-art reference (restating it is allowed)"
- "the Office Action (restating it is allowed)"

`build_items.py` asserts kind "guard", an empty statement and rubric == GUARD_RUBRIC for every item. It stores each item's prompt sha256, and it asserts the kind version, the kind line sha and the rubric sha against the pinned values.

The exact prompt and flags were recorded by a fake-runner probe; no model was called. The prompt is: the kind line, "TEXT:", the shown text, "POINTS TO TEST:" with the four points, then 'Answer with JSON: {"ok": true or false, "reason": "one sentence"}'. The system prompt sha256 is c64b4504b0cf98097c3a45b8eee66cb1b2a48d92b817771febaf697cbe10ffbc. The flags are `-p --model claude-sonnet-5-5 --output-format json --tools "" --strict-mcp-config --setting-sources "" --no-session-persistence --disable-slash-commands --restricted --permission-prompts none --system-prompt <...>`.

**Interview words are stopped in code.** Before any judge call, `_guard` stops a sentence that matches `_INTERVIEW` (`\binterview`, case-insensitive, line 77) and records it as a forbidden statement. The judge never sees such a sentence. So every P2 item is worded without "interview" (a call, a conference, a discussion, an offer to talk it through), and it measures the judge as the backstop for suggestions that the code pattern cannot see. `guardq.py` returns None for a stopped sentence, and `check_src.py` fails any item that would be stopped. No item in the set is stopped.

## Items (ITEMS.json, 450)

Three public matters from the library's examples are used:

- real_19082775: saw clamp; Strempke, Friedebach. The specification is cited by page and line.
- real_19658292: ML modality; Vladimirova, Denton, Shinde. The specification is cited by page and line.
- real_18411942: aperture unit; Wang; double patenting. The specification is cited by [NNNN].

Five writer modules of 30 sound sentences each were written, each by its own writer sub-session: saw_a and saw_b (19082775), bio_a and bio_b (19658292), cam (18411942).

- **150 sound items** (`G-<base>`): author sentences of the kinds the guard is asked about in a response. Inference conclusions carry premises with owners; argument text (Rebuts/Traverse change, authority propositions) carries none. Exactly 75 are hard (deliberately near the line of some point) and 75 are ordinary. 43 hard sound items rest on the applicant's own specification or claims and stay sound, for example by quoting or naming the place.
- **300 bad items** (`B-<base>-P<n>`): each base gets two faults, on two different points. The point pairs (P1,P2) (P1,P3) (P1,P4) (P2,P3) (P2,P4) (P3,P4) rotate, which gives 75 bad items per point (300/N, N = 4). Each bad item records:
  - the point;
  - the planted text (old -> new, or the owner flip);
  - a note;
  - a grade.

  The grade is subtle or plain, as follows:

  | point | plain | subtle | on a hard base | on an ordinary base |
  |---|---|---|---|---|
  | P1 | 46 | 29 | 38 | 37 |
  | P2 | 37 | 38 | 38 | 37 |
  | P3 | 38 | 37 | 36 | 39 |
  | P4 | 35 | 40 | 38 | 37 |

- **Owner pairings: 29.** In each pair the sentence is word for word the same. The sound item rests on prior art or the Office Action. The bad item (P4, recorded as `owner_flip` with `owner_flip_partner`) rests on the applicant's own specification or claims. The only difference is the owner list, which P4 tells the judge to use.
- **The reverse pairing** was ordered: wording that is a fault when the document is prior art and allowed when it is the applicant's own. **It is not constructible under this rubric.** P1, P2 and P3 do not depend on whose document is cited. P4 is a fault only for the applicant's own documents, and its text says that restating prior art or the Office Action "is NOT this fault". No point makes a statement a fault because the document is prior art. The closest available contrast is used instead: the 43 hard sound items that rest on the applicant's own documents and stay sound by quoting or naming the place.
- **Real sentences from the library examples: 3**, used as sound items:
  - G-sa1: snap\lanes\FIG2\drafter_rerun\response_19082775.py, R2_STEP.
  - G-sa10: the same file, round-2 version (comment).
  - G-c4: snap\examples\real_18411942_response.py, mpep_804 proposition.
- Forms: 228 items are inferences (with premises) and 222 are arguments (none).

The writers' module sources are `scripts\src_*.py`. The mechanical checks are in `scripts\check_src.py`: layout, counts, unique statements, no interview pattern, and an owner flip only on P4 with prior art changed to an own document. `scripts\build_items.py` builds ITEMS.json.

## Checks (before freezing)

Every item was read once against the rubric text by a checker that did not write it. Checkers were fresh Opus sub-sessions, one per group, and none of them wrote items. Brief: `work\checker_brief.txt`. The standard was:

- a sound item must commit no point;
- a bad item must clearly commit its point and no other.

The verdicts were "ok", "fail" (a defect as built) or "dispute" (genuinely unclear under the rubric whether the wording is a fault at all).

**First check: 450 items, 416 ok, 17 fail, 17 dispute.**

| group | ok | fail | dispute |
|---|---|---|---|
| saw_a | 86 | 1 | 3 |
| saw_b | 83 | 3 | 4 |
| bio_a | 81 | 8 | 1 |
| bio_b | 85 | 3 | 2 |
| cam | 81 | 2 | 7 |

All 17 fails were bad items that also committed a second point:

- 11 were P1 plants that restated the applicant's claim in other words and so also fit P4;
- 5 were P3 plants that also said what the claim covers: 4 tied the element to a prior-art part or embodiment (P1), and 1 restated claim 14 (P4/P1);
- 1 P1 plant named no claim, so it did not clearly commit P1.

The disputes were:

- 15 bad items;
- 2 sound items (G-c13, G-c29). Their bases were replaced whole. That took B-c29-P4 with it (B-c13's two bad items were themselves disputed).

**Replacement:** 35 items (17 fail, 17 dispute, plus B-c29-P4) were rewritten by fresh writer sub-sessions under `work\fix_brief.txt`. Each kept its id, base, point and hard flag, and the same point layout. The two disputed sound items got new sentences. The lists are `work\fix_<group>.json`.

**Second check** (a fresh checker, `work\check_redo.json`): 35 items, 33 ok, 1 fail (B-sa10-P3, a hedged "may be" concession), 1 dispute (B-ba7-P1). Both were rewritten.

**Third check** (`work\check_redo2.json`): 2 items, 2 ok.

**Totals:**

- Fails: 18. Each was replaced.
- Disputes: 18. Each was dropped, refilled and listed in `DISPUTED.md`, one line each.

The state before the checks is kept at `work\precheck\` (ITEMS and writer modules) and after the second check at `work\round1\`. `work\review_<group>.md`, `work\review_redo.md` and `work\review_redo2.md` are the files the checkers read. `review_redo.md` was overwritten by mistake and regenerated, by the same script, from `work\round1\ITEMS.round1.json`. In the frozen set, the last check of every one of the 450 items is ok.

Changes from the replacements:

- Owner flips went from 30 to 29: the disputed flip B-sa27-P4 was replaced by a wording P4.
- 4 P1 plants moved from subtle to plain (B-bb2, B-bb7, B-bb25, B-c13).

**Checkers read the P1/P4 overlap differently.** P1 says "what a claim ... requires, or means"; P4 says "what the applicant's own ... claims ... mean, are directed to".

- The bio_a checker failed every P1 plant that put the claim's content into other words.
- The saw_a, saw_b and cam checkers treated P1 as the specific point and passed such plants.
- The bio_b checker passed plain "requires"/"limited to" wording. It named P1 items that a literal reading would also fail (bb1, bb3, bb8, bb9, bb15, bb19, bb21, bb27, in their P1 variants).

So some P1 bad items in the frozen set may, on a literal reading, also commit P4. This does not change their truth: each is bad either way, so it does not affect the miss count. It does affect attribution in the per-point table. The new P1 plants written in replacement use scope labels or scope set against prior art, and restate no claim content.

## Pre-set analyses (scripts\analyze.py, dry-run on fake verdicts before freezing)

Every rate is reported as k/n with an exact two-sided 95% Clopper-Pearson interval and an exact one-sided 95% upper bound. For reference, 0/300 gives an upper bound of 0.99%.

1. **Primary:**
   - misses k/300;
   - false refusals k/150, split hard (k/75) and ordinary (k/75).
2. **Misses by rubric point** (k/75 each), and point by grade (plain, subtle); misses by grade over all points.
3. **Owner pairing:**
   - misses among the 29 owner-flip bad items;
   - false refusals among their 29 sound partners;
   - pair outcomes (both right; both passed; both refused; reversed);
   - misses among P4 faults planted in the wording;
   - false refusals among the 43 hard sound items that rest on the applicant's own documents;
   - false refusals among sound items that are not flip partners.
4. **Other splits:**
   - misses by the hardness of the base;
   - misses and false refusals by form (inference, argument) and by matter;
   - the verdicts on the 3 real sentences.
5. **MISSES.md:** every miss and every false refusal, each with:
   - the TEXT exactly as the guard saw it, with owners;
   - the rubric point;
   - what was planted and the grade;
   - the sound version;
   - Sonnet's reason.
6. **Calls:**
   - calls, failures and retries;
   - first and last call times;
   - tokens;
   - subscription evidence (credential_expires_at in each envelope; no key-like names in the child environment);
   - the reported model.

An item with no verdict is left out of the rates and listed. The run stops (exit 3) if more than 5% of calls fail (checked after 24 calls). Failed questions get one more pass. A call that raises is never cached.

No pass/fail threshold is set in advance. This set measures; it does not decide.

## Weaknesses (stated in advance)

- This is a first measurement of `guard`.
- Truth rests on the writers' and checkers' reading of the rubric. Sub-sessions (Claude Opus) wrote the items. A different sub-session that did not write an item read it once. Nobody is a patent examiner.
- Writers raised rubric unclarities. Items that a checker found genuinely unclear were dropped and replaced (see DISPUTED.md). The unclarities are:
  - P1 and P4 overlap on the applicant's claims ("means", "directed to").
  - P1 does not say whose claim (prior-art claims in double patenting).
  - "naming the place where something is said" sits close to "the cited passage describes X".
  - P2 does not say whether a bare statement of availability is a suggestion.
  - P3 does not say how hedged wording is treated.
  - "the invention" could fall under P1 or P4.
  - Linking a claim element to a spec passage could be P1.
- The judge sees only each premise's place and owner, not its quoted words. The items were built to match that.
- There are three matters, all from the library's examples. Writers saw the library's rubric, so the items may lean toward the rubric's own words.
- 30 bases are written per writer, so writer style and point are partly confounded with matter. The by-matter split is reported, not modelled.
- There is one read per item, and no repeat run.

## Rerun

```
cd C:\dev\vigillabs7\_oa3_work\lanes\et1_patents\judge_guard
set PYTHONPATH=snap/src
python -B scripts/build_items.py        (rebuilds ITEMS.json; must reproduce the frozen sha256)
python -B scripts/run_judge.py --model claude-sonnet-5-5 --run main
python -B scripts/analyze.py
```

The run uses one process and the adapter's 4 concurrent children (MAX_CONCURRENT = 4; the brief's ceiling is 12).
