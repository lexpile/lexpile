# Measurements: why the library needs them, what exists, what is missing, and how to add one

Lexpile's office action package says a response *compiles* when its structure is sound, its code
checks pass, and the judge refused none of its integrity questions. Beside that it reports an
estimated integrity figure per rejection and for the whole paper. Until the rates behind that figure
are measured, the figure is advisory: a value under 0.99 is reported, not counted as an error. The
figure is only as good as the error rates behind it. This page explains where those rates come from,
which are measured and which are guesses, which studies would improve the library most, and how to
run one and publish it.

[What Can Be Checked](../papers/what-can-be-checked.pdf) reports the planted-fault studies in
[`studies/`](../studies/README.md). [Warranted Reliance](../papers/warranted-reliance.pdf) draws on those
results and [three later studies](../studies/WARRANTED-RELIANCE-VERIFICATION.md) to explain why measuring
individual checks leaves open how often an accepted response contains a material defect.

## Why measurements decide what "compiles" can mean

A response program makes statements about the record: a reference says this, a passage does not
disclose that, a sentence of the author's own stays within what the quotations show. Code checks what
code can check exactly (a quotation is in the text at the cited place). Everything that needs reading
is put to a model as one narrow question, and the model's answer is called a *judgment*.

A judge can be wrong in two ways:

- **false accept**: it passes a statement that is bad;
- **false reject**: it refuses a statement that is sound.

For each accepted judgment the library estimates the chance that the statement is bad anyway:

    q = p·a / (p·a + (1 − p)·(1 − b))

where `a` is the judge's false-accept rate, `b` its false-reject rate, and `p` the chance that a
drafter's statement of that kind is bad before anyone checks it. Integrity is the chance that no
accepted statement is bad, the product of `(1 − q)` over the judgments. It is figured for each
rejection, for matters tied to no rejection (amendment support, new claims, formal statements), and
for the whole paper.

So three numbers per kind of question carry the whole claim:

| Number | Where it comes from today |
|---|---|
| `a`, false-accept rate | measured for two kinds on one model; assumed 0.02 for the rest (0.05 for drawings) |
| `b`, false-reject rate | measured for the same two kinds; assumed 0.05 for the rest (0.10 for drawings) |
| `p`, how often a drafter errs | assumed 0.05 for every kind; never measured |

When a rate is measured, the library uses the one-sided 95% upper bound of the count, not the point
estimate, and a record applies only to the exact judge that was measured: model, prompt version,
number of reads, look-ups, effort. Change any of these and the library falls back to assumed rates
and the report says "integrity estimate on assumed rates".

An assumed rate is a guess, so the figure built from it is not yet a measured statement about
anything. Until December 2026 the whole-paper figure had to reach 0.99 for a response to compile.
On assumed rates each judged statement costs about 0.1%, so that rule mostly limited how many
statements a paper could make, and drafters dropped true arguments to stay above it. In application
18/792,139 the drafter left out an absence over one secondary reference and a dependent-claim point,
because either would have taken the paper to about 0.984.

So, by [the maintainer’s decision of 9 December 2026](OFFICEACTION.md#compiling-structure-plus-integrity-8-and-9-december-2026), the rule is now:

- **What blocks compiling:** a structural error, a failed code check, an integrity question the
  judge refused, and at file level a question nobody judged.
- **What is reported:** the integrity figure per rejection, for other matters, and for the whole
  paper, each labelled with whether its rates are measured or assumed. A figure under 0.99 is the
  advisory `integrity-estimate-low`, not an error. The certificate and the compiled document record
  the figures, the threshold, and that the figure is advisory.
- **Turning the threshold back on:** `check(enforce_estimate=True)` makes the whole-paper figure
  under 0.99 a compile error again. That is meant for when the rates are measured.

## What is measured

All on planted faults, on three public US applications. Details and files: [study index](../studies/README.md).

| Check | Planted fault passed | Sound item refused | In the shipped rates file? |
|---|---|---|---|
| Citation code checks (6,472 faults) | 99–100% caught; one known gap in pinpoint forms | 0 after Unicode folding | not a rate: these are exact checks |
| `supports` (Sonnet 5.5, one read) | 1/600 | 1/200 | yes |
| `absent` (Sonnet 5.5, one read) | 0/300 | 0/60 | yes |
| `guard` (Sonnet 5.5, one read) | 8/300 | 10/150 | **no** |

## What is not measured, and what it costs

Ranked by how much each one limits the library today.

1. **`guard` is measured but not applied.** The guard question checks that a sentence of the
   author's own says no more than its quoted premises. Its measured false-accept bound (4.76%) is
   worse than the assumed 2%. With the measured rates, each guard judgment costs about 0.3% of
   integrity instead of about 0.1%, and a response with four or more guard sentences would fall under
   0.99 (an advisory now, not a compile error). Every drafted example in this repository has three to six. Needed: a better guard question
   (the study's error cases are in [the guard study](../studies/judge_guard/)), re-measured, then entered in the rates file.
2. **The drafter's own error rate `p`.** Assumed 0.05 for every kind. Needed: a set of drafted
   programs whose every statement is labelled sound or bad by people who read the record, giving the
   rate per kind. This is the least glamorous and most valuable study: it scales every `q`.
3. **`described` and `same-passage`.** Integrity kinds with no study at all. They decide whether the
   specification supports an amendment and whether a quotation found elsewhere is the passage the
   examiner cited.
4. **`figure`.** Judgments that read a drawing. Assumed 0.05 / 0.10, no study.
5. **Overstatement.** A drafter's sentence can say more about a reference than the quotations show
   ("the single radar", when the reference has several) and pass, because the question asked is
   whether the conclusion follows from the premises. No check and no study covers it.
6. **The reader of the Office Action.** The record a response is checked against is itself produced
   by a model reading the action. Drafts on prosecuted cases found wrong entries (a mapping to the
   wrong reference, a heading read as an item). Needed: reader output compared with hand-made
   records, per field.
7. **Other models and configurations.** Rates bind to one model and one prompt version. Any other
   judge (another provider, a panel, look-ups enabled) runs on assumed rates until measured.
8. **Faults that are not planted.** Every study so far plants faults by rule. Needed: a study on
   errors that drafters actually made.
9. **Persuasion.** Whether an argument persuades an examiner is advice in this library, not part of
   the gate, and is not measured. Part I of *What Can Be Checked* reports a pre-registered attempt to predict
   examiner outcomes that found nothing; treat any persuasion score as unvalidated.

10. **Stability of a verdict.** In one drafted example (18/449,618) the same absence statement was
    passed by the same judge twice, on two versions of the reference text, carried through three
    rounds of drafting, and refused on a later asking. The only known change to the shown text was
    a header line removed from the reference; the two shown texts have not been compared line by
    line. On reading the passage the refusal was right, so a false statement had been counted as
    sound. A persuasion verdict in another example flipped the same way.
    No study has measured how often a verdict changes under a change to the shown text
    that should not matter (order, headers, whitespace). Needed: each item asked under several such
    variations, reporting the share of items whose verdict changes.

## When a measurement must be done

No study is running at present, and none is scheduled: the register below records what is owed and
what triggers it. Until an item is measured, the library keeps saying so in its output ("assumed
rates", "advisory", "unmeasured"), and nothing in this repository should be read as claiming more.

A measurement is REQUIRED before any of the following. Each is a rule for maintainers and
contributors, not a suggestion.

| Before this happens | This must have been measured | Why |
|---|---|---|
| The integrity estimate is enforced again as a compile condition | Every integrity kind that can appear in a response has a measured rate for the judge in use, and the drafter error rate `p` has at least one measured figure | A threshold on guessed rates gates on a guess |
| A new or reworded judge question ships as an integrity check (for example the revised guard questions) | That exact prompt version, on held-out items it was not written against | A changed prompt has no rate; development counts are optimistic |
| A measured rate is entered in [the rates file](../src/lexpile/patentprosecution/officeaction/data/measured-rates.json) | The run folder is in `studies/`, hashes verify, the configuration matches a judge the library can build | So the number can be checked by someone else |
| A different model, a panel, look-ups or another effort setting is described as measured | The same items re-run in that configuration | Rates bind to one configuration |
| Any statement that a response "is X% likely to be free of error" is made outside this repository's own labelled output | `p`, and repeat-read disagreement on hard items | The Crouch case: a false statement was passed twice and counted as sound |
| A persuasion or examiner-outcome number is shown as a forecast | A back-test against the examiner's next action that beats the posture-only baseline on held-out events; and, for any use inside a revision loop, evidence that the number changes when the reply is changed | The pre-registered test found that reading the reply did not beat the baseline, and the baseline moved 0 of 7 calls when the reply was replaced by a bare disagreement |
| The column-and-line estimator is used by any check | Validation against printed patent text on cases with anchors | It is uncalibrated today |
| A review certificate is described as covering every statement in a reply | Reader recall and precision measured on hand-marked or examiner-marked replies | The review checks only what the reader found; a sentence it did not place is listed as unread, and nothing today says how many statements a reading misses |

A measurement is NOT required for: fixes to code checks that are exact (quotation at a pinpoint,
claim wording, record repairs with a caveat); changes to printed wording that is not a judge
premise; removing a question; putting the text shown to a judge into one fixed form in code (headers out,
fixed order and whitespace); documentation.

### Deferred register (as of 9 December 2026)

Nothing below is to be run until its design has been reviewed and a budget is set. The reviewed
design will be published here before any run starts.

| Item | What is owed | Rough size | Blocked on |
|---|---|---|---|
| Guard, revised into three questions | False-accept and false-reject rates per question, on new items with truth rules fixed first: "said" items verified by code against the passage before the freeze, strict and lenient scoring of span answers, disputed items kept as a third stratum; the old held-out items serve only as a regression check | about 75 items for the fault type that failed (own document restated as a pointer), 20 to 30 for the others; sound items read twice | Three rulings on what counts as a fault; design revision |
| `absence-hit`, `described`, `same-passage` | First rates | at least 300 bad items each for a bound near 1% (150 matches the assumed 2%; 100 gives about 3%, worse than it) | Design revision |
| Absence on hard items | Faults built from examiners' own mappings in public office actions, not planted by rule: the examiner says a reference teaches an element, and the applicant did not argue that element in the reply or amended around it. Includes a re-test of `absent` on the whole reference | about 150 faults | Design |
| Repeat-read disagreement | Share of bad items that pass on at least one of three askings, and of sound items refused on at least one of three, on hard items. The 1,160 frozen items are easy for `absent` and are not the place to measure this | to be sized | Design |
| Regression after a change | After any change to judge wording, answer format or model version for `supports` or `absent`: re-read the 1,160 frozen items | about ten minutes of calls | The change itself |
| Drafter error rate `p` | A first estimate without a labeller: (i) from drafting logs, the share of judgments refused per kind, which with the measured false-accept and false-reject rates gives `p`; (ii) public file histories where the examiner's next action says the applicant misdescribed a reference | Drafting logs are outside this repository. Method (i) needs no model calls. | Design |
| Action reader | Reader output against hand-made records, per field | to be sized | Design |
| Persuasion | Part I of the working paper [What Can Be Checked](../papers/what-can-be-checked.md) reports a pre-registered null result on predicting the examiner's next action. The [amendment cost and allowable claim findings](OFFICEACTION.md#amendment-cost-and-allowable-claims-taken-in-full-9-december-2026) are exploratory. A follow-up could measure a reader's gain over posture alone on balanced pairs matched by examiner and posture. | New events and a pre-registered plan | Budget and a candidate that might beat the baseline |

## How to run a study and contribute it

A study is useful to others only if they can check it without trusting you. The runs in `studies/`
follow one pattern; copy it.

1. **Say what you will measure before you measure it.** Write a short plan: the kind of check, the
   exact judge configuration (model identifier, prompt version, reads, look-ups, effort), the items,
   the fault types, the counts, and what result would change a shipped rate. Hash the plan and get an
   outside timestamp for the hash (the runs here use an RFC 3161 timestamp) before the first model
   call.
2. **Use public material only.** Published applications and their public file wrappers. No client
   matter, nothing confidential.
3. **Build items with known answers.** For a false-accept rate: take sound statements and plant one
   defined fault in each (wrong pinpoint, altered word, statement broader than the passage). For a
   false-reject rate: sound statements, verified by a person against the record. Keep the item
   builder in the run folder so anyone can regenerate the items.
4. **Run the judge exactly as the library runs it.** One call per item, the shipped prompt, no
   retries that pick the better answer. Keep every raw answer.
5. **Report counts, not impressions.** For each kind: faults passed out of faults planted, sound
   items refused out of sound items, and the exact one-sided 95% upper bound of each. Report every
   run, including the ones that came out badly, and list each error case.
6. **Freeze the library copy.** Record the commit you measured. A rate belongs to that prompt
   version; if the prompt changes, the rate no longer applies.
7. **Publish the folder.** Plan, item builder, items, raw answers, tables, a short report, and a
   [manifest of SHA-256 hashes](../studies/MANIFEST.sha256). Open a pull request that adds the folder under `studies/` and, if the
   result should change a shipped rate, a proposed record for
   `src/lexpile/patentprosecution/officeaction/data/measured-rates.json` with every configuration
   field filled in.

A rate is entered in the shipped file only when the run folder is in the repository, the hashes
verify, and the configuration matches a judge the library can actually build.

### Smaller contributions that still help

- **Run a draft and report where it broke.** Write a response program for a public application and
  send the frictions: checks that refused something true, sentences that printed something false,
  records the loader got wrong. See [one such list for 18/449,618](../examples/real_18449618/drafted/NOTES-DRAFT.md); most fixes in the library started there.
- **Label one drafted example.** Read one printed response against its record and mark each
  statement sound or bad. A few hundred labelled statements would give the first real figure for `p`.
- **Repeat a study.** Re-run an existing run folder on the same or another model and report whether
  the counts hold.

## Limits to state whenever a figure is quoted

Three public applications; planted faults; one model version and one prompt version per rate; no
measurement of how often drafters err; no measurement of persuasion. A figure quoted without these
limits claims more than the studies show.
