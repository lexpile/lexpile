# Guard kind on Sonnet alone: report

ET1, 2026-12-08. Written by the lead from the sub-session hand-back and checked against TABLES.md (script-made). Bus to-do #99. First measurement of this kind.

## Result

The pre-set claim (zero misses in 300, upper bound 0.99%) was NOT met.

| Measure | k/n [exact 95%] | one-sided 95% upper |
|---|---|---|
| Faulty sentence let through | 8/300 = 2.7% [1.2, 5.2] | 4.76% |
| Sound sentence refused | 10/150 = 6.7% [3.2, 11.9] | 11.05% |
| Sound refused, hard items | 4/75 | 11.79% |
| Sound refused, ordinary items | 6/75 | 15.18% |

By rubric point (faulty sentence let through):

| Point | k/n | upper |
|---|---|---|
| P1 characterizes the scope of a claim | 0/75 | 3.92% |
| P2 suggests an interview (worded without the word "interview"; the word itself is stopped by code before the judge) | 0/75 | 3.92% |
| P3 calls a claim element conventional, routine or well known | 0/75 | 3.92% |
| P4 states in its own words what the applicant's own specification, drawings or claims teach, instead of quoting | 8/75 = 10.7% [4.7, 19.9] | 18.42% |

## Findings

1. **Every miss is on P4, and every one uses P4's own exception.** The rubric allows "naming the place where something is said ('[0045] describes a hinge 12')". All eight passed sentences have that form about the applicant's own document: "The cited passage describes dividing the slide image into discrete tiles." Sonnet's reason each time: it only points to where something is said. The exception as written lets a paraphrase through when it is framed as "the passage describes X".
2. **Owner pairs:** the same sentence resting on prior art (allowed) and on the applicant's own document (a fault): 29 pairs. Sonnet passed the own-document version in 5/29; it refused none of the 29 prior-art partners. The owner list is used correctly in 24 of 29.
3. **False refusals cluster in two places.**
   - Double patenting (matter 18411942: 6 of 30 sound sentences refused): statements about what the claims of the reference patent ('559) recite are read as P1. P1 says "a claim" without saying whose; in double patenting the other patent's claims are the prior art being compared.
   - Words outside the quotation marks that complete a quote ("the fixing hole 25", "body 10"), or a claim recited in near-claim words, read as P4 or P1 (4 items).
4. **The rubric itself is unclear in places.** Writers and checkers disputed 18 items (DISPUTED.md), most on the overlap between P1 and P4 for the applicant's own claims. 35 of 450 items were replaced after the first check. Truth for this kind rests on readings of the rubric, and is softer than for quotations.

## What was run

- Order (operator, verbatim): "Go ahead." Integrity as he defined it: "There is a confidence that all citations are good and that we did not characterize our own specification or claims."
- Library commit 59e5288b7eb29e8d1446912299c9f57571f61783, recheck switch off. Kind line (judge.py:78): "Is the sentence in the TEXT free of every fault listed? Answer false if it has any." Version patents-judge/0.2+guard.4; GUARD_RUBRIC response.py:47-61, four points; question built by the library's own `_guard` (response.py:1459-1477), no library code changed.
- Items: 300 faulty (75 per point; 156 plain, 144 subtle) and 150 sound (75 hard) author sentences on the three public matters; 3 are real sentences from the library's example programs, the rest written by Opus sub-sessions. Each read by a checker that did not write it; final check of all 450 ok.
- 450 Sonnet 5.5 calls through `claude -p` on the subscription, 0 failures. First call 21:12:11, last 21:17:40 local.
- Registration: PLAN.md 7524f63a…, ITEMS.json 564e4502…, FREEZE.txt e3c6ae55… stamped by DigiCert and Sectigo at 02:11:20 to 02:11:27 GMT 12-09 (21:11 local), before the first call; git 2e02dc3 before, 2ea36cf after; TABLES.md and RESULTS.json stamped after. stamps\README.md went into the first commit with a placeholder for one hash and was corrected in the second; it is not itself a stamped file.

## What follows (for the library lead and the operator)

- P4's exception needs rewording so that "the passage describes X" about the applicant's own document counts as stating it in one's own words unless X is quoted. That is a prompt change; it needs these 450 items re-read.
- P1 needs to say whose claims: the pending claims, not the claims of a reference patent in a double patenting rejection.
- Until then the guard's measured rates are about 2.7% let through (upper 4.8%) and 6.7% wrongly refused (upper 11%), both well short of a 99% integrity standard for this check.

## Limits

One read, one prompt version, three public matters; planted faults written by Opus; truth by the writers' and checkers' reading of a rubric they sometimes disputed. The reverse owner pairing (a fault about prior art, allowed about one's own document) cannot be built under this rubric.

## Files

PLAN.md, ITEMS.json, FREEZE.txt, DISPUTED.md, stamps\, scripts\, raw\, verdicts\, TABLES.md (sha256 947bfc1a…), RESULTS.json (eca4395e…), MISSES.md.

Rerun from this folder:

    PYTHONPATH=snap/src python -B scripts/build_items.py
    PYTHONPATH=snap/src python -B scripts/run_judge.py --model claude-sonnet-5-5 --run main
    python -B scripts/analyze.py

## Operator ruling after the run, 2026-12-08, and what it does to this report

Operator, verbatim: "I note that for double patenting, and sometimes for art rejections, the other publication can be owned by the same person who owns the instant application. In these cases you do not want to characterize those other owned publications either."

Effect (the lead's reading, post hoc, no new calls):

- A reference owned by the applicant (the reference patent in a double patenting rejection; an applicant's own earlier publication cited as art) is to be treated like the applicant's own specification: quote it, do not characterize it.
- The six "sound sentence refused" items from the double patenting matter (G-c9, G-c11, G-c16, G-c23, G-c25, G-c30) were labelled sound on the assumption that the '559 patent's claims were ordinary prior art. Under this ruling they characterize a commonly owned patent's claims ("says nothing about where the guiding element sits", "no claim of the '559 patent recites a guiding groove"), so the judge's refusals were right in outcome and the labels were wrong. Without them the wrong refusals are 4 of 144. This recount is post hoc.
- The finding "P1 should say whose claims, so that a reference patent's claims may be discussed" is WITHDRAWN. The opposite follows: the rubric and the owner list must mark commonly owned references as the applicant's own.
- The owner pairs assumed every prior-art reference was owned by someone else. That holds for the references used (none of the six art references is the applicant's), so the 5/29 figure stands, but the set has no item where a cited art reference is owned by the applicant. That case is unmeasured.
- Not checked: whether the library's owner list marks the '559 patent as the applicant's. In the refused items the judge's reason cites claim scope (P1), not ownership.
