# What Can Be Checked in an AI-Drafted Patent Response

### A pre-registered null on predicting the examiner, and measured error rates for a response that compiles

**Benjamin Van Adrichem**

HandleIP. Working paper, version 0.4, 9 December 2026.

## Abstract

An earlier paper audited my LLM-judged evaluation of AI-drafted replies to patent office actions and found that the judges' scores could not be trusted. It proposed a replacement: predict the examiner from the public record. This paper reports two pieces of work that followed. The first tested that proposal. Under a plan timestamped in advance, on 100 held-out replies with 263 independent claims, a model that read the reply and the cited art did not predict the examiner's next action better than a method that looks only at procedural posture (balanced accuracy 0.739 for the registered combination against 0.707; difference +0.032, 95% interval -0.050 to +0.108), and the posture method did not significantly beat a one-line rule. An earlier gain of +0.136 on 39 events did not replicate. The second piece of work gave up on judging persuasion and asked what in a response can be checked. I built `lexpile`, an open-source Python library in which a response is a short program: code verifies every quotation and pinpoint, each question of meaning goes to a model in one narrow call, and the response "compiles" only if the estimated chance of a citation defect is under about 1%. I then measured the checks with planted faults. The code checks caught 99 to 100% of 6,472 planted citation faults, except 147 of 972 wrong pinpoints in forms the index cannot resolve; before testing they had passed about 90% of adjacent-paragraph errors. With Claude Sonnet 5.5 as a single reader, the support check passed 1 of 600 planted faults (one-sided 95% upper bound 0.79%) and the absence check 0 of 300 (0.99%). A third check, against characterizing the applicant's own specification, let through 8 of 300 (4.76%) and falls short. All faults were planted, on three public applications. How often a drafter makes such errors, and whether a compiled response persuades anyone, are not measured.

## Main findings

- **Reading the reply did not beat posture.** On 100 held-out events the registered combination of a posture-only method and a reader scored +0.032 above posture alone (-0.050 to +0.108, one-sided p = 0.21) and was not adopted. The reader alone scored 0.027 below posture.
- **Posture did not clearly beat a one-line rule.** The posture-only method led "the claims the examiner called allowable are allowed, the rest stay rejected" by 0.103 (p = 0.063), not significant after correction.
- **A pre-registered positive result did not replicate.** The same combination had passed its registered test on 39 events (+0.136; +0.040 to +0.246). The larger test did not confirm it.
- **A citation check that read as exact was not, until it was tested.** Before planted faults were run, the code passed 176 of 194 quotations cited to the next paragraph and every word-boundary error. After fixes it caught 99 to 100% of every type but one.
- **Two model checks are under 1% per item.** Support: 1 fault passed in 600. Absence: 0 in 300. Both on one model, one prompt version, three applications.
- **One model check is not good enough.** The guard against characterizing the applicant's own documents let through 8 of 300 faulty sentences. All eight used one exception in the check's own wording.
- **A smaller model was worse and a second reader added nothing.** Claude Haiku 5.5 passed about 3% of support faults. The pair caught nothing that Sonnet alone missed.

## 1. Introduction

The earlier paper (Van Adrichem, 2026) followed one evaluation programme from a favourable first result to the checks that took it apart. Its conclusion was that in this work neither an LLM's verdict nor the examiner's next action is ground truth for the quality of a response. It closed with a proposal in three steps: predict the examiner's next action claim by claim; predict what the rejection will cite; then revise a draft against the predictor until no broader claim is predicted to be allowed. It said plainly that nothing showed this would work and named the first risk: examiners may not be predictable at that granularity.

Part I of this paper tests step 1. The result is a null with a complete pre-registered record. A method that never opens the reply does as well as methods that read it, as far as 100 held-out events can show. A predictor that does not respond to the content of a reply cannot drive a revision loop, so the proposal stops at its first step.

Part II reports what I did next. If persuasion cannot be scored, some things in a response still can be. Whether a quotation appears in the reference at the paragraph cited is a fact. Whether a passage supports the sentence written about it is a narrow question. A practitioner who signs a response certifies its factual contentions after a reasonable inquiry, and the USPTO has said that relying on the accuracy of an AI tool is not one (USPTO, 2024). The earlier paper argued that the cost that matters is what a draft costs a practitioner to verify. The library in Part II is an attempt to do the checkable part of that verification by construction, and to say with a number how far the checking can be trusted. The number comes from measuring the checks, and the measurements are the second result.

**What the paper does not claim.** It does not claim that a response that compiles is a good response, that it would persuade an examiner, or that the library saves practitioner time. It does not claim that examiners are unpredictable; it claims that these methods, on this sample, showed no gain from reading the reply. Every error rate in Part II is for planted faults.

## Part I. Predicting the examiner

The full record of this study is a separate working paper with its pre-registration, amendments and run logs (Section 12). This part states the design and the confirmatory results.

### 2. Design

**The unit** is an event: an office action, the applicant's filed reply, and the examiner's next action, which is the answer key. Events were sampled by mail date, never by type, from four USPTO art units, all mailed after the models' training cutoff.

**The task.** For each independent claim pending after the reply: will the next action reject it?

**The metric** is balanced accuracy: the average of the share of rejected claims called rejected and the share of not-rejected claims called not rejected. Most claims are rejected again, so a method that always says "rejected" scores well on plain accuracy and 0.50 on this.

**The methods.**

- *B3, a one-line rule computed by code.* Claims that took on matter the office action called allowable are allowed; all others stay rejected.
- *H3, posture only.* A model given the reply type, the amendment type, the round and the examiner's history. It never opens a reference.
- *P1H, a reader.* Code and a model first build a packet of passages from the cited references, each checked verbatim against the reference. A model then reads the office action, the amended claims, the full reply and the packet.
- *The combination.* A claim is called rejected only if both H3 and P1H say so. No model beyond the two.

Opus 5.5 ran H3; Sonnet 5.5 ran the reader. Each ran three times per event.

**Registration.** Every design, metric, method and decision rule was fixed, hashed and RFC 3161 timestamped before the predictions it governs were scored. Every prompt version was hashed and timestamped separately. The answer keys for the held-out set were built before the reader or the combination existed.

**Sets.** Three selection rounds (25, 50 and 50 events) chose the methods. A frozen reserve of 50 events and a held-out set of 300 were kept for tests. Both tests used only events with complete copies of the cited references: 39 of the 50, and 206 of the 300, from which 100 were drawn by a seed timestamped before the draw.

### 3. Results

**The first test passed.** On the 39 reserve events the combination scored 0.908 against 0.772 for H3: +0.136 (95% interval +0.040 to +0.246). Under its registered rule it was adopted.

**The second test did not.** On the 100 held-out events (263 independent claims, 38% rejected in the key):

| Method | Balanced accuracy, mean of 3 runs | Rejected claims called rejected (of 100) | Not-rejected claims called not rejected (of 163) |
|---|---|---|---|
| B3, one-line rule | 0.604 | 100 | 34 |
| H3, posture only | 0.707 | 85.0 | 92.0 |
| P1H, reader | 0.681 | 86.0 | 81.7 |
| Combination | 0.739 | 76.0 | 117.0 |

- *Primary.* Combination minus H3: +0.032 (-0.050 to +0.108), one-sided p = 0.212. The registered rule needed p below 0.025. Not adopted.
- *Secondary, Holm-corrected.* H3 minus B3: +0.103 (-0.006 to +0.207), p = 0.063 against a threshold of 0.025. Not significant.
- *Secondary.* P1H minus H3: -0.027 (-0.158 to +0.098). Not significant.

**Why the two tests disagree.** The combination was developed on seen data, and its first test rested on the six or seven events where it differed from H3. On those its overrides happened to be nearly all right. On the larger set it found 25 more of the claims that got through and lost 9 correct rejections per run; about a quarter of its overrides were wrong. Both tests followed their registered rules. The larger, later one is the better estimate.

**Exploratory, after the null.** I asked why posture keeps up. Three things came out of a reanalysis of existing predictions, none of them registered. Pooled over 139 events with complete references, readers minus posture was -0.006 (-0.088 to +0.075): the two could not be told apart. In 92% of events with more than one independent claim, every claim had the same fate, so the per-claim label is mostly the fate of the application. And readers called "rejected" 65% of the time against a true share of 39%. One lead is untested: a base rate from the examiner's own history combined with a reader's probability looked better than posture on one seen set of 39 events. I report it as a lead and not as a finding.

### 4. What Part I shows and does not

It shows that on held-out data none of these methods gained from reading the reply, and that a registered positive result on 39 events was a small-sample effect.

It does not show that examiners cannot be predicted. The intervals are 16 to 26 points wide. Only 100 of the 300 held-out events were run, because of cost; the other 200 remain sealed. The keys were coded by models and I have not yet hand-checked them. All methods and both key readers are models from one provider. Two departures from the plan are on the record: the prediction freeze for the held-out test was hashed but not externally timestamped, and the planned coded-folder blinding was replaced by a frozen scorer run once. The study stopped on 8 December 2026 when its funding ended.

For the proposal in the earlier paper, the consequence is direct. A revision loop needs a predictor that moves when the reply changes. The posture-only method moved no call when the reply was swapped for a weaker one, and nothing that read the reply beat it.

## Part II. A response that compiles

### 5. The library

**The record.** A file history is loaded once into a typed record: the claims split into elements, each reference with its text indexed by paragraph, column or page, and the office action as a list of rejections with the examiner's mappings of claim elements to passages.

**Facts.** A statement about a document is built from a citation. `reference.cite(quotation, pinpoint)` succeeds only if the quotation is found at the pinpoint. Matching is on whole tokens after Unicode folding. An ellipsis may omit words but is never counted as exact, and an ellipsis that drops a negation is an error. A statement in the drafter's own words must rest on such a quotation and is put to a model judge (kind `supports`). A statement that a reference lacks a feature is put to the judge with the reference text (kind `absent`).

**Own documents.** The applicant's own specification and claims may only be quoted, never restated, because what an applicant says about its own invention becomes part of the record and can limit the patent. Prior art and the office action may be paraphrased over a quoted anchor. A third model check (kind `guard`) reads each sentence the drafter writes and refuses four things: characterizing the scope of a claim, suggesting an interview, calling a claim element conventional or well known, and stating in one's own words what the applicant's own documents teach.

**Arguments.** An argument is an instance of a scheme from a fixed pack (39 schemes at the version measured), with named premises that must be facts of the right type. It is rendered as the legal standard, the cited passages and a short application sentence.

**Narrow model calls.** Each model call is made inside the function that needs it, with a short prompt and only the inputs the question needs. Verdicts are cached and logged by kind.

**Compile.** `check()` returns errors and advice. `compile()` produces a structured document and a certificate that lists what was checked, by code or by which model and prompt version, and on what measured or assumed rate. If any check fails, no document is produced.

### 6. What "compiles" means

The library keeps two confidences and never merges them.

*Integrity* is the confidence that every citation is good and that the response does not characterize the applicant's own specification or claims. This is the compile gate, and I set the threshold at about 99%.

*Persuasion* is the confidence that the examiner will agree. After Part I, it is reported as advice per rejection and is not a gate.

For integrity, a model check that accepts an item leaves a residual chance that the item is bad. If the drafter produces a bad item with prior probability π, the check passes a bad item with probability *a* and refuses a sound item with probability *b*, then for an accepted item

  q = π·a / (π·a + (1 − π)(1 − b)),

and for a response whose N judged items were all accepted, the chance that none is bad is about 1 − Σq. The library uses the one-sided 95% upper bound of each measured rate, not the point estimate. It applies a measured rate only when the judge's configuration (model, system text, prompt version, single read, no look-ups) matches the measured one exactly. Every other check runs on an assumed rate, and the report says so. The prior π is not measured; the library assumes 0.05.

### 7. How the checks were measured

**Naming.** The library was called `patents` when it was measured. It is now published as `lexpile`: the name covers a core document format, and the office action library measured here is the package `lexpile.patentprosecution.officeaction`. The prompt version identifiers keep the old name (`patents-judge/0.2`), because the measured rates are keyed to them.

**Separation.** The measurements were made by a testing session that did not write the library. It worked only on frozen copies of the library at a named commit and reported defects to the session that maintains it.

**Truth by construction.** Each test item is a sound item plus, for a faulty item, one planted change of a recorded type. No human labelled model output and no LLM judged another LLM's output for truth. For the citation faults the change is made by rule. For the judge items, Claude Opus 5.5 sessions wrote the sound statements and the planted faults from the text of real references. Every item was read by a second session that had not written it, and items that failed that read were replaced before the freeze.

**Material.** Three published US applications and their cited references: 19/082,775, 19/658,292 and 18/411,942. The judge items draw on six prior-art references and several hundred distinct passages. No client matter was used.

**Fault types.** For `supports`: added strength, added attribute, changed quantity or relation, added purpose, the passage of another part of the same reference, and attribution to another reference. For `absent`: a feature that the reference does disclose in the same words, in other words, or by function. For `guard`: one type per point. Half the sound items were written to sit close to the line.

**A ruling on what is a fault.** The pilot planted a seventh `supports` type, a dropped qualifier ("may", "in some embodiments"). All three models passed nearly all of them (40 of the pilot's 42 misses). I ruled that this is not a defect: the applicant's representative is an advocate, and a fair restatement that drops a qualifier is acceptable. Those items were excluded from the pilot analysis after the fact and were not planted again. A dropped negation remains a defect.

**Registration.** For each judge run after the pilot, the plan (with the claim to be tested and the bound for each possible count), the items and every script were hashed into a freeze file. The freeze file was timestamped under RFC 3161 by two authorities (DigiCert and Sectigo) and committed to a git repository before the first model call. Result tables were stamped after each run. The pilot, the first citation run and a preliminary census predate this procedure and carry no outside stamp.

**Runs.** Prompts were compared byte for byte with the last measured version before results were pooled. One read per item unless stated. Intervals are exact (Clopper-Pearson); "upper bound" means one-sided 95%.

### 8. Results

#### 8.1 Code checks on citations

The test planted 6,472 faults on 202 citations that the library verifies (162 from real response programs and citation readings, 40 built from passages). No model is involved. The first run was on the library as it stood at mid-afternoon on 8 December. The defects were fixed that day and the same faults were run again.

| Planted fault | Caught, first run | Caught, re-run |
|---|---|---|
| One word swapped; "not" added or removed; modal added or removed; numeral changed; two spans joined without ellipsis; wrong reference; far wrong pinpoint | 93–100% | 100% |
| Quotation cited to the next paragraph | 18/194 | 194/194 |
| Quotation cited to the previous paragraph | 18/188 | 187/188 |
| Numeral cut short (183 to 18) | 0/49 | 49/49 |
| Quotation starting mid-word | 0/84 | 84/84 |
| Negative prefix dropped ("safe" from "unsafe") | 0/151 | 151/151 |
| Ellipsis that drops "not" | 0/21 | 20/21 |
| Wrong place, pinpoint in a form the index cannot resolve | 189/972 | 824/972 |

The two single leftovers in the re-run are items whose planted label is doubtful: the quoted words also occur at the cited place.

- **Still open.** 147 wrong pinpoints pass because the pinpoint cannot be resolved to a passage and the check falls back to finding the words anywhere in the document. Of these, 142 are column-and-line pinpoints on references indexed by paragraph.
- **Wrong refusals, fixed.** A ligature, a soft hyphen or a line-break hyphen in the source caused every affected quotation to be refused in the first run (51 of 51, 179 of 179, 179 of 179), and none after Unicode folding. Of 190 unchanged real citations, 170 verify at the pinpoint in the re-run.
- **Two regressions from the fixes.** A verbatim quotation containing a bracketed paragraph label was refused (6 of 6); that is a defect. Sound quotations with an ellipsis were refused when the omitted words contained any negation word, whether or not it bore on the quoted words (13 of 202); that is the rule working as designed, with a cost.

The first run is the more general finding. The check was written to be exact, and its tests passed. It still let through about 90% of adjacent-paragraph errors, because an allowance for quotations that span paragraphs joined each passage with its neighbours. Nothing but planted faults showed this.

#### 8.2 The support and absence checks

Sonnet 5.5, one read, on two frozen sets: 760 items, then 400 more `supports` items sharing no passage or statement with the first.

| Check | Planted fault passed | Upper bound | Sound item refused | Upper bound |
|---|---|---|---|---|
| `supports`, first set | 1/300 | 1.57% | 1/100 | |
| `supports`, second set | 0/300 | 0.99% | 0/100 | |
| `supports`, pooled | 1/600 | 0.79% | 1/200 | 2.35% |
| `absent` | 0/300 | 0.99% | 0/60 | 4.87% |

The claim set in advance for each set was zero misses in 300, which bounds the miss rate at 1.0%. It was met for `absent` and for the second `supports` set, and not met for the first `supports` set. The pooled bound for each possible count was fixed in the second set's plan before it ran. The first set's result was known by then, so the pooled figure is a pre-set combination and not a blind one.

The one miss: the statement said "brass nut 90" where the passage says "nut 90". The model's reason noted that brass is not in the passage and passed the statement as a fair restatement. I judged that error survivable and left the prompt as it was. The item stays counted. The one wrong refusal: "screw" for the passage's "fastener".

By fault type, pooled: added attribute 1 of 100; each of the other five types 0 of 100.

#### 8.3 Model size and second readers

| Reader | `supports` fault passed | `absent` fault passed | Sound `absent` refused |
|---|---|---|---|
| Sonnet 5.5 | 1/300 | 0/300 | 0/60 |
| Haiku 5.5, read 1 | 9/300 (upper 5.18%) | 0/300 | 5/60 |
| Haiku 5.5, read 2 | 10/300 (upper 5.59%) | 1/300 | 3/60 |

All of Haiku's `supports` misses were an added attribute or a wrong reference named. Most of its wrong refusals had a reason that said the statement was correct and a verdict that said it was not. Both Haiku reads passed the same 5 faults; either passed 14. Sonnet missed nothing that either Haiku read caught, and the two models disagreed on 14 of 760 items. Neither a cheaper-model-first cascade nor a two-model panel could have beaten Sonnet alone on misses. The library uses Sonnet alone.

In the pilot (291 items per model, dropped qualifiers excluded after the fact), Sonnet and Opus 5.5 each passed 0 of 85 `supports` faults and Haiku 2 of 85. Requiring two models to agree added nothing there either: the items one model missed were the items every model missed. The earlier paper found the same thing about judges from a different angle: agreement among them revealed none of the instrument's failures.

A wrong reference named is a mismatch between two structured fields. After this run the library added a code check for it.

#### 8.4 An answer-format change

The library has an optional format in which the model writes a reason beginning "approve:" or "disapprove:" before its verdict, and a mismatch between the two sends the item to a larger model. All 1,160 frozen items were re-read with the format on. Harm was defined in advance as more faults passed or more sound items refused. There were no harmful flips, and one sound item that had been refused was passed. Sonnet's label matched its verdict on all 1,160 reads, so the escalation never happened and is unmeasured. The rates carry over to the new format. No credit can be given to the escalation.

#### 8.5 The guard check

Sonnet 5.5, one read, 300 faulty and 150 sound author sentences.

| Measure | Count | Upper bound |
|---|---|---|
| Faulty sentence let through | 8/300 | 4.76% |
| Sound sentence refused | 10/150 | 11.05% |
| Let through, by point: claim scope; interview (worded without the word); conventional or well known | 0/75 each | 3.92% |
| Let through: own specification stated in own words | 8/75 | 18.42% |

The claim set in advance, zero misses in 300, was not met.

All eight misses are on one point and use that point's own exception. The rubric allows "naming the place where something is said". Each passed sentence had the form "The cited passage describes dividing the slide image into discrete tiles" about the applicant's own specification, and each time the model's reason was that the sentence only points to a place. In 29 pairs where the same sentence rested once on prior art (allowed) and once on the applicant's own document (a fault), the model passed the faulty version in 5 and refused none of the allowed ones.

Six of the ten wrong refusals were sentences about what the claims of the reference patent recite in a double patenting rejection, which the item writers had labelled sound. After the run I ruled that a commonly owned reference must be treated as the applicant's own document and not characterized. On that ruling the six refusals were right and the labels wrong. The recount is 4 wrong refusals in 144, and it is post hoc.

Truth is softer for this check than for quotations. Item writers and checkers disputed 18 items, mostly where characterizing a claim and restating one's own claim overlap, and 35 of 450 items were replaced after the first read.

#### 8.6 Sensitivity to prompt text

Before the frozen runs, a census of saved verdicts found that one added line in the judge's system text had flipped the `supports` verdicts on a small set from 0 of 5 passing to 6 of 6. Four identical questions had opposite cached answers under the two versions. Every rate here is bound to the hash of its prompt. The 1,160 frozen items are kept as a regression set to be re-read after any change to wording, answer format or model version.

### 9. What the rates imply for a whole response

Taking the upper bounds as *a* and *b* in the formula of Section 6:

| Check | q per accepted item, π = 0.05 | Items at 0.99 | q, π = 0.02 | Items at 0.99 |
|---|---|---|---|---|
| `supports` (a 0.79%, b 2.35%) | 0.00043 | 23 | 0.00017 | 60 |
| `absent` (a 0.99%, b 4.87%) | 0.00055 | 18 | 0.00021 | 47 |
| `guard` (a 4.76%, b 11.05%) | 0.0028 | 3 | 0.0011 | 9 |

This is arithmetic on an assumed prior, not a measurement. It shows three things. The support and absence checks can carry a response of ordinary size at a 99% standard only if the drafter's own error rate is a few percent or less. The guard check as worded cannot carry more than a handful of sentences. And every judged item costs confidence, so a gate of this form rewards saying less. In early use, drafting sessions dropped arguments to stay above the threshold.

### 10. Early use (not measurements)

These observations come from development notes and were not run under the registration procedure.

A fresh drafting session given the library, its documentation and the file history of 19/082,775 produced four response strategies, of which three compiled at integrity estimates of 0.993 to 0.998, mostly on assumed rates. After later fixes to the library, the maintaining session reports that all four compile from the same stored verdicts. A second session on 19/658,292, given a two-sentence brief, produced one response that compiled at 0.9956. The applicant's reply as filed in 18/411,942 (a terminal disclaimer), read into a program, compiled; the Office allowed that application.

The printed text of the second draft was not fit to file. It had traversals with no reason given, internal labels in the text, and a quotation of the Manual of Patent Examining Procedure that had lost two words to a formatting defect. The gate had checked the program and not the printed text. Checks on the printed text were added afterwards. I record this because it marks the edge of what the measured rates cover. They are rates for individual checks, not for the fitness of a document.

## 11. Promised and not run

The earlier paper asked that frozen predictions be tallied, including those never run.

| Frozen | Claim or test | Outcome |
|---|---|---|
| Part I | Combination beats posture on the 39-event reserve | Held; did not replicate |
| Part I | Combination beats posture on 100 held-out events | Not met: +0.032, p = 0.212 |
| Part I | Posture beats the one-line rule (secondary) | Not significant: p = 0.063 |
| Part I | Reader against posture (secondary) | Not significant |
| Part I | The other 200 held-out events | Never run; sealed |
| Part II | `supports`, first set: zero misses in 300 | Not met: 1 |
| Part II | `absent`: zero misses in 300 | Met |
| Part II | `supports`, second set: zero misses in 300 | Met |
| Part II | Answer format does no harm on 1,160 items | Met |
| Part II | `guard`: zero misses in 300 | Not met: 8 |

Part I's exploratory work stopped part-way: several further methods were built and never run. In Part II a larger plan covering five more kinds of model check was drafted and declined on cost; it was never frozen.

## 12. Limitations

**Every fault in Part II is planted.** The judge faults were written by a language model. A drafter's real errors may be subtler or of other types. The checks have not yet been run on replies where an examiner said the applicant misdescribed a reference.

**No independent human judged anything.** As in the earlier paper. In Part I the answer keys are model-coded from the examiner's action and not yet hand-checked. In Part II truth is by construction, which removes the judge but not the item writer.

**One model family.** Every predictor, key reader, item writer, item checker and judge is a Claude model. In the registered judge runs the item writer (Opus) was not a judge.

**Small and narrow.** Part I: 100 held-out events, four art units, wide intervals. Part II: three applications, six prior-art references for the judge items, no item where a cited reference is owned by the applicant.

**One prompt version, one model version, one day.** Section 8.6 shows how little it takes to void a rate.

**The bounds are per item.** The chance that a whole response is clean also depends on the drafter's error rate, which is assumed, and on retries: a statement that is refused and reworded gets more than one chance to pass.

**Most checks are unmeasured.** Three kinds of model check have measured rates. Reading the office action into the record, the definition, matching, inference and figure checks, and all persuasion advice run on assumed rates.

**No literature review.** This version does not survey the published work on predicting patent outcomes or on examiner behaviour, and makes no claim of novelty against it. The earlier paper cites the work on LLM judges that this one builds on.

**Post hoc steps.** The pilot's exclusion of dropped qualifiers and the guard recount were made after seeing results and are labelled so.

**Not measured at all:** the drafter's rate of bad statements; the gate as a unit, with retries; persuasion.

## 13. Methods note

**How the work was done.** This was a collaboration between me and several AI systems. I set the questions, made the design decisions and the rulings on what counts as a defect, and authorized each model run. AI agent sessions (Anthropic's Claude models) built the library, built the test items, ran the measurements and drafted this paper, under my direction. They are not listed as authors, because an author must be able to answer for the work, and I am the one who can. The paper's numbers were checked against tables made by script from the stored model answers. I am responsible for every claim in it.

**Data and code.** Every document used is a public USPTO record. The library, its test bed of public applications, and the full record of each Part II run (plan, items, freeze file, timestamp tokens, scripts, every raw model answer with its call time, tables and report) are public under the Apache 2.0 licence at https://github.com/lexpile/lexpile. The run records are in that repository's `studies` folder, which also explains how to check a result. The Part I record (pre-registration and amendments, prompt registry, run outputs and the full working paper) is not yet public and is available on request; it will be released without the 200 sealed events. Model calls were made through the vendor's command-line client under a subscription.

## References

USPTO (2024). Guidance on Use of Artificial Intelligence-Based Tools in Practice Before the United States Patent and Trademark Office. 89 Fed. Reg. 25609, 11 April 2024.

Van Adrichem, B. (2026). Auditing an LLM-Judged Evaluation of AI-Drafted Legal Work: A case study in responses to patent office actions. Working paper, HandleIP, December 2026.

# Appendix

## A. Part II run register

| Run | What | Library copy | Items | Model calls | Outside timestamp before first call |
|---|---|---|---|---|---|
| free_checks | Census of the library's saved readings and verdicts | copy of 12:10, 8 Dec | n/a | 0 | no |
| pilot_miss | Judge pilot: Haiku, Sonnet, Opus | copy of 15:32 | 291 per model | 873 | no (plan hashed locally) |
| mech_faults | Planted citation faults, first run | copy of 15:29 | 6,472 | 0 | no (plan hashed locally) |
| judge_expand | `supports` and `absent`: Sonnet, Haiku twice | commit 08c29f4 | 760 | 2,282 | 23:03 GMT 8 Dec |
| judge_expand2 | `supports`, second set: Sonnet | commit 08c29f4 | 400 | 400 | 00:19 GMT 9 Dec |
| judge_recheck | The 1,160 items with the answer format on | commit 59e5288 | 1,160 | 1,160 | 01:08 GMT 9 Dec |
| mech_faults2 | Planted citation faults, re-run | commit 59e5288 | 6,472 | 0 | no |
| judge_guard | `guard`: Sonnet | commit 59e5288 | 450 | 450 | 02:11 GMT 9 Dec |

Frozen item sets (SHA-256, first eight hex digits): judge_expand ITEMS.json 0f350ba0; judge_expand2 ITEMS.json f1d021fc; judge_guard ITEMS.json 564e4502. Full hashes, freeze files and timestamp tokens with verification commands are in each run's folder under `stamps`.

Prompt versions measured: patents-judge/0.2 (`absent`), patents-judge/0.2+supports.2 (`supports`), patents-judge/0.2+guard.4 (`guard`); adapter adapt-judge/0.5, and adapt-judge/0.5+recheck.1 for the answer-format run.

## B. Part I confirmatory record

Held-out test: pre-registration version 23, Amendment 17, filed before any held-out prediction or packet existed. 100 events drawn by seed 20261207 from the 206 with complete references; the selection script was timestamped before it ran. Three runs per method, 100 of 100 valid each. Paired two-level bootstrap, 10,000 resamples, seed 20261208. Scored once by a frozen scorer. Reserve test: pre-registration version 21, Amendment 16, with one recorded deviation. Adoption rule in both: a gap of at least +0.020 and a one-sided p below 0.025.
