# 18/746,849: drafting notes (fresh drafter, Final Rejection mailed 2026-03-26)

Program: `draft/response_18746849.py` (`r` = filed strategy, `ALSO["argue-as-filed"]` = comparison, `GAPS`).
Outputs: `draft/out/report.txt`, `draft/out/prose.txt`; comparison: `draft/out/report.argue-as-filed.txt`.

## Strategy and why

The action is final and carries two rejections.

- **R1, nonstatutory double patenting over US 12,042,887 (claims 1-3, 5-10, 12-17, 19, 20).** I answered it with a terminal disclaimer: `TerminalDisclaimer(None, over="U.S. Patent No. 12,042,887", ownership="common")`. The examiner's chart says the patented claims "contain all the limitations". The applicant's own remarks of 2026-02-11 call the '887 patent "the parent patent", and the earlier reply asked to hold the rejection in abeyance. MPEP 804 I.B.1 does not allow that again, so a TD is the realistic answer. Common ownership is the applicant's own statement and has to be confirmed (see GAPS).
- **R2, §102 over Wiryadinata (claims 1-20).** I amended and argued.
  - Claims 7, 14 and 20 are pulled up into claims 1, 8 and 15, and those three dependents are cancelled.
  - Antecedent basis is fixed in claims 6, 13 and 19 ("the downtime activity").
  - The argument attacks the examiner's own mapping of the limitation I pulled up. The action maps the "enable command" to "turning on power supply (e.g. ¶36 and 45)". Wiryadinata ¶45 and ¶36 turn the circuitry on "upon receiving the high value weld signal" / "upon receipt of the weld signal", and the same action maps the weld signal to the claimed **welding data**. The action maps the downtime activity to "shut down welding power source", and the cited passages do not turn anything on in response to that.
  - The argument uses quotations only (no integrity cost) plus one Inference (guarded).
  - Why amend and not argue as filed: after final, an argument the examiner already answered (torch / t10) is likely to produce an advisory action. Claims 7, 14 and 20 were examined in this action, so pulling them up raises no new search, and their mapping is the weakest in the action. If the amendment is not entered, the same argument still stands for claims 7, 14 and 20 as dependents.
- **Comparison strategy `argue-as-filed`** (in ALSO, not filed). It files the TD, makes a threshold-time argument on claims 1, 8 and 15 (t10 is the end of the monitoring delay, and a weld signal in that period resets the timer), and keeps the claim 7/14/20 argument as a fallback. It compiles, but the judge refused all three `sufficient` questions: it reads ¶39-40/47 as the claimed threshold. This confirms the choice of amendment.

## Final status line

    td-plus-pull-up-7 [draft]: compiles on assumed rates (estimated) (0 errors, 1 warnings, 4 persuasion advice)
    GATE: integrity P(no bad item | all accepted) 0.9989 (floor 0.9989) against 0.99: met [integrity NOT MEASURED: figure computed from assumed rates]

- The one warning is `after-final-amendment`.
- At file level the response fails only on `action-parse-unconfirmed`, which needs a person by design.
- Comparison: `argue-as-filed [draft]: compiles on assumed rates`, integrity 0.9978. R2 is answered-doubtful (3 `sufficient` refused).

## Integrity and what it rests on

- One integrity judgment: the `guard` on the Inference (assumed rates, q 0.0011).
- Everything else is exact code checks: 3 Wiryadinata quotations verified at [0045], [0045] and [0036], plus 3 `Recites`.
- The 3 `ExaminerSays` premises are **not** checked by the library inside `Mischaracterized` (see friction 1). I checked them myself: all four (including the comparison's) are verbatim in the action after normalization.
- Integrity says nothing about two inputs: the ownership statement (Filed-type, "not checked"), and the loader's reading of the action (unconfirmed).
- Persuasion: 17 judgments. 16 passed; 1 was refused (`claimed` on claim 7, but the same question passed for claims 14 and 20).

## Calls

43 of 160 spent, in three live rounds:

| Round | Calls | What it asked |
| --- | --- | --- |
| 1 | 35 | relevant 18, sufficient 7, claimed 6, guard 2, follows 2 |
| 2 | 8 | re-asked after the guard refusal in the comparison strategy |
| 3 | 0 | regenerated the outputs after adding `r.leave("interp-1")` and GAPS |

I ran `--count` before every live round.

## Frictions, most important first

1. **`ExaminerSays` is not verified inside `Mischaracterized`.**
   - What I tried: built a test response with a fabricated `ExaminerSays("the examiner says Wiryadinata teaches a purple enable button")` as a premise.
   - What the library did: the response compiled at draft with no error and would print "The Office Action states: '...purple enable button'". The verbatim check exists only on the 103 coverage path.
   - What I did instead: I checked my four statements by code myself.
   - This is an integrity hole: a false sentence attributed to the examiner would compile.
2. **Pinpoints that did not resolve.**
   - ODP: all ~50 mapping pinpoints are `claim N` or `not stated`, and the '887 text is the 16/872,891 application **as filed**, keyed by paragraph. `cite(..., "claim 1")` gives only `found` with `pinpoint-form-unresolvable`, which is an error at file. Even if it resolved, the words might not be the issued claims.
     - Cost: no quotation of the patented claims was possible, so no patentable-distinctness argument could be made. For example, the examiner's chart maps nothing to "configured to receive input power and convert ..." in claims 1, 8 and 15 (the audit flags 1.d-1.h, 8.e-8.i and 15.d-15.h as unmapped under R1).
     - Moot here because of the TD, but the alternative to a TD cannot be written.
   - R2: the core mappings resolved (¶36, 39, 40, 45, 47). Three kinds did not:
     - **"Fig. 1-2" (a range) never resolved, and no Wiryadinata drawings are loaded.** `NoPartDesignated` therefore refuses the designation argument (37 CFR 1.104(c)(2)) on 1.b and 15.j ("communication circuitry ... (e.g. Fig. 1-2)", no numeral). Its reason is false: "cites more than a figure, or names a reference numeral". Any dispute of a figure mapping would also be unjudgeable.
     - **"not specified"** (4.a, 4.c, 4.d, 4.f, 6.b, 8.c, 15.b, 15.i, 19.a, 19.b): no move exists for "the action cites nothing for this element". Only `MissingElement` with an `Absent` over the whole reference is available, and that would be weak (search terms hit).
     - **"#46" and similar** (numeral-only pins): left unresolved.
   - Statements I could not make: the designation argument on 1.b/15.j; "the action cites nothing for 15.i (a weld monitoring station in communication with the welding device)"; any quotation of the '887 claims.
   - Statements I could make only weakly: none in the filed response, which is built on resolved ¶ pins.
   - The audit is also noisy. Paragraph-only citations with no feature named (e.g. 5.a/5.b at ¶11-12, 14-17, 34-35) were loaded as `unmapped_part`, so `partly-mapped` over-reports.
3. **The TD template prints a wrong sentence and an unverified fact.**
   - "Claims 2-3, 5-6, ... depend from the claims addressed above and are patentable over US12042887 for at least the same reasons": a TD does not make any claim patentable over the reference claims.
   - "the application and the reference are commonly owned" is printed from a code field that has no record behind it.
   - The TD sentence is printed twice.
   - What I did: kept it, and listed it for a hand fix. The library has no other wording.
4. **Claim listing.**
   - The loader kept words struck in the 2026-02-11 amendment, so claims 3, 4, 11 and 18 print garbled (claim 3: "or the weldin g -type power supply welding torch .").
   - Incorporated limitations are appended after the claim's end with a leading ";".
   - There is no move for the 37 CFR 1.116 entry statement.
   - What I did: put all three in GAPS and the hand-fix list.
5. **The judge is inconsistent.**
   - The same `claimed` question was refused for claim 7 ("relies on the examiner's mapping of downtime activity to shut down") and passed for claims 14 and 20.
   - What I did: kept the wording, per PRACTICE (no rewording to pass). It is persuasion advice and does not gate.
6. **The guard refusal was right.**
   - The comparison's first t10 inference ended "rather than a threshold amount of time measured since the end of a period in which a weld signal was received", which restates the claim.
   - What I did: dropped that clause rather than rewording it. The `sufficient` judge then refused on the substance.
7. **A post-action document in the record.**
   - `exin-2026-09-14-82` (an interview summary dated after the 2026-03-26 action) makes the library raise `interview-substance-needed`.
   - What I did: did not open it. The reply says nothing about any interview.
   - Also: the prior round's A1 covers the same limitations as the comparison's threshold argument, but `already-answered` did not fire.
8. **`run.py` reports only `r`.** Questions for `ALSO` are asked but never reported. I evaluated the comparison with a cache-only harness (model runner disabled, 0 calls).
9. **Prose talks about claims this reply cancels.** It says "...does not disclose ... as recited in claim 7" (and 14, 20) although the same paper cancels those claims. The limitation is now in claims 1, 8 and 15.

## Printed sentences that are false (a) or not shown by the record

- **FALSE: the claim listing for claims 3, 4, 11 and 18.** It reproduces struck words, so it does not state the pending claims. The action itself reads claim 3 as "...the wire feeder, or the welding torch" and claims 4/11/18 as "is representative of".
- **FALSE as a legal statement:** "Claims 2-3, 5-6, 9-10, 12-13, 16-17 and 19 ... are patentable over US12042887 for at least the same reasons" (ODP section). The only reason given is a terminal disclaimer.
- **Not shown by the record (not known to be false):** "the application and the reference are commonly owned."
- **Loose:** "Wiryadinata turns its power supplies on upon receipt of the weld signal". ¶45 turns on "the power conversion circuitry, the welding accessory ..., the fan ..., and the tool", and ¶36 closes the weld switch. "Power supplies" is the examiner's word ("turning on power supply"). A careful reader may call it a slight overstatement.

## Hand-fix list before filing

1. A person confirms the reading of the action (`action-parse-unconfirmed`).
2. Fix the claim listing:
   - Claims 3, 4, 11 and 18 to the pending text, taken from the 2026-02-11 amendment as filed. Claim 11's "is representative of relates to" order needs the PDF.
   - Re-mark claims 1, 8 and 15: punctuation, and "and" before the last step.
3. Add the 37 CFR 1.116 statement: the amendment only incorporates claims 7, 14 and 20 as examined and fixes antecedent basis.
4. ODP section:
   - Confirm common ownership and file an eTD (PTO/AIA/26), signed per 37 CFR 1.321(b), with the fee.
   - Replace the "patentable ... for the same reasons" sentence: the TD applies to the whole application.
   - Delete the duplicate TD sentence and the claim-by-claim "recites" litany.
5. Replace "as recited in claim 7/14/20" with "now recited in claims 1/8/15".
6. Replace "Office Action, passim" with page cites (the record has no page numbers).
7. Confirm the client accepts the scope change: claims 1, 8 and 15 now require the enable-on-downtime-activity step.

## Record defects

- Claims 3, 4, 11 and 18 carry struck words. The XML lost the strike-through.
- `exin-2026-09-14-82` is dated after the action, so the record is not cut off at the action.
- No Wiryadinata drawings are loaded, although most mappings cite "Fig. 1-2".
- The '887 text is the parent application as filed, not the issued patent. The ODP pinpoints are claim numbers that the paragraph-keyed text cannot resolve, and the ODP mapping of 9.a is "not stated".
- R2 paragraph-only mappings with no named feature were loaded as `unmapped_part` (5.a, 5.b, 1.h, 2.a, ...).
- The examiner's own text maps claim 3 inconsistently: the ODP chart has "welding torch" and the 102 section has "welding-type power supply". This is a defect in the action, not the loader.

## Round 2 (library corrected for the round-1 defects)

### What I ran
- The purple-button probe, as a dry run against the corrected library: it is now refused, with three `examiner-statement-not-in-action` integrity errors, so it does not compile. The probe was a one-off command and never part of the program, so there was nothing to remove. My four `ExaminerSays` still pass.
- Dry run, then `--count`. The filed strategy `r` had 0 new questions; the comparison had 6 (the designation probe). One live round: 6 calls. Total 49 of 160.
- The filed response is unchanged in substance. I added nothing to it.

### Status line (filed strategy `r`)

    td-plus-pull-up-7 [draft]: compiles on assumed rates (estimated) (0 errors, 1 warnings, 4 persuasion advice)
    GATE: integrity P(no bad item | all accepted) 0.9989 (floor 0.9989) against 0.99: met [integrity NOT MEASURED: figure computed from assumed rates]

- Integrity rests on one `guard` judgment (assumed rates).
- New info line: `ownership-taken-as-given`.
- File level still stops only on `action-parse-unconfirmed`.

### Fix 3: the designation argument (37 CFR 1.104(c)(2)). My call: not in the filed paper.
- `NoPartDesignated` now verifies for 1.b and 15.j: "...(e.g. Fig. 1-2)", no numeral.
- I put it in the comparison strategy only, as a probe:
  - `claimed`: passed both.
  - `relevant`: passed both.
  - `sufficient`: refused both. On claim 1 the judge said the omission is not shown to be real. On claim 15 it said the action does designate a part (Fig. 1-2 plus the related mapping of 15.m).
- Why I kept it out of the filed paper:
  - Wiryadinata ¶15 names "communications circuitry 32", so the examiner can cure the designation in one line.
  - The argument does not reach claims 8-14.
  - After a final rejection it adds no path to allowance and only lengthens the paper.
  - The judge's refusals agree with this.

### Fix 4: the "no passage identified" form. It refuses every "not specified" element. Are the refusals right?
| Elements | Refusal (code) | Right? |
| --- | --- | --- |
| 4.a/c/d/f | passage-cited (¶11-13, 15 in the same sentence) | Right. These are alternatives in an "or" list; the examiner cites passages for 4.b and 4.e, and one alternative is enough. |
| 8.c | passage-cited (the claims 1/8/15 sentence cites ¶36... for welding data) | Right. |
| 15.i | passage-cited (Fig. 1-2 in the same sentence) | Right. The opening of the mapping is the examiner's "weld monitoring station ... (e.g. Fig. 1-2)". |
| 15.b (sensors) | passage-cited | Over-cautious. No word of the action addresses "one or more sensors". The record's "examiner words" are only the opening phrase, and the whole claim 1/8/15 mapping is one long sentence that carries other citations. The printed sentence "identifies no passage" would be true, but code cannot tell. |
| 19.a/19.b (record welding data, associate with first period) | passage-cited (¶36... in the claims 6/13/19 sentence) | Defensible, not obviously right. The claims 6/13/19 paragraph never speaks to recording welding data; the examiner covered that only for claims 5 and 12 (¶11-12, 14-17, 34-35). An examiner would point there. |
| 6.b | part-designated (feature "shut down welding power source") | Right. |
| 1.d, 1.f | part-designated (#46 and #16 unresolved) | Right to refuse. The reason (numeral not resolved) is now accurate. |

### Printed sentences in prose.txt, read as the examiner would
FALSE:
1. The claim listing for claims 3, 4, 11 and 18 still reproduces words struck in the 2026-02-11 amendment. It does not state the pending claims.

Gone since round 1:
- "patentable over US12042887 for at least the same reasons" (the terminal disclaimer section).
- The duplicate terminal disclaimer sentence.
- "commonly owned" as a bare fact. It now prints as "Applicant states that ..." and is reported as `ownership-taken-as-given`. It is true as an attribution, but still has to be confirmed.
- "as recited in claim 7/14/20". It now reads "Claim 1, as amended, recites".

Still loose (not false):
- "Wiryadinata turns its power supplies on ...". "Power supplies" is the examiner's word; ¶45 lists the conversion circuitry, accessory, fan and tool.
- "Office Action, passim" after specific quotations. This is a citation form, not a false statement.

### Hand-fix list
Gone:
- The terminal disclaimer "patentable" sentence.
- The duplicate terminal disclaimer sentence.
- The claim-by-claim "recites" litany in the double patenting section.
- References to the cancelled claims 7/14/20.

Remaining:
1. A person confirms the reading of the action.
2. Correct claims 3, 4, 11 and 18 in the listing from the 2026-02-11 amendment as filed. Claim 11's word order needs the PDF.
3. Re-mark claims 1, 8 and 15: the incorporated text is appended with a leading ";" and the "and" needs moving.
4. Add the 37 CFR 1.116 entry statement.
5. Confirm common ownership, then file the eTD (signed per 37 CFR 1.321(b), with the fee).
6. Replace "passim" with page cites.
7. Confirm the client accepts the narrower claims 1, 8 and 15.
8. Optional style: trim the dependent-claim "recites" litany in the §102 section.

New: none.

### Top frictions after round 2
1. Two record defects are not fixed and both print: struck words in the claim listing, and the '887 reference loaded as the parent application as filed. The second still blocks any distinctness argument; it is moot here because of the terminal disclaimer.
2. The "no passage identified" form cannot tell elements apart inside one long examiner sentence. 15.b ("sensors") is a real gap that code cannot certify.
3. There is still no move for the 37 CFR 1.116 statement on an after-final amendment.
4. Judge noise persists: the `claimed` refusal on claim 7 stands while the identical questions on claims 14 and 20 pass. This is advice only.
