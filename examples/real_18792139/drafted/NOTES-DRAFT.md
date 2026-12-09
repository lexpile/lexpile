# 18/792,139: drafting notes (fresh drafter, Lexpile 0.3)

Program: `draft/response_18792139.py`. Outputs: `draft/out/report.txt`, `draft/out/prose.txt`, `draft/out/lexpile.json`.

## Status line (final, from the cached live run)

    amend-1-with-3-and-4 [draft]: compiles on assumed rates (estimated) (0 errors, 1 warnings, 7 persuasion advice)
    GATE: integrity P(no bad item | all accepted) 0.9917 (floor 0.9917) against 0.99: met [integrity partly measured: absent measured; 3 kinds assumed (described, absence-hit, same-passage); prior pi assumed]

The one warning is `item-left` (the "prior-art-cited" pseudo-item, see record defects). The file level was not run
and would not pass: nobody has confirmed the reading of the action (`action-parse-unconfirmed`), and the program
changes that reading in code (below).

## Calls

31 of 160. Round 1: 25 questions. Round 2: 6. Round 3: 0 (a cached rerun after adding GAPS). Three live runs of the four allowed.

## Strategy and why

- **Claim 1 as filed is not argued.** Koga [0021] lists "within the body 14" among the places its energy system 20
  may go. An absence of "within an interior volume" would be false, and an argument resting on the drawings is
  impossible here because none of Koga's drawings are in the record.
- **Claim 1 is amended** to take in original claims 3 and 4. Claims 3 and 4 are cancelled; claims 5, 6 and 8 now
  depend from claim 1. Koga never mentions a floor. It also never says how a compartment "within the body 14"
  would be separated from the refuse compartment. The examiner reached claim 4 only by construing "top panel of
  item 20" as a floor portion, and the item 20 the action relies on is the one "on top of the vehicle" (claim 13
  mapping). Koga [0037] puts that one "on an external surface of the refuse vehicle 10". Claim 4 was the narrowest
  original claim that met both facts, and taking claim 3 along was needed for antecedent basis ("refuse collection
  area"). I did not incorporate claim 5 (curved floor), so that it stays as a dependent fallback.
- **R2 (102):** two arguments against the incorporated claim 4 limitation. The first is a MissingElement with one
  absence over Koga (terms: floor, bottom, interior, "within the body", "beneath the body"). The second is a
  Mischaracterized quoting Koga [0037], to answer the examiner's "top panel of item 20" construction.
- **R3 (103, Koga alone; claims 5, 7, 17):** ByAmendment with the same Koga absence (Koga is the only reference
  applied). Two not-mere-design-choice fallbacks follow. Claim 5 rests on spec [0069] and [0070]: the curved floor
  portions define the space for the compartments and carry the refuse load. Claim 17 rests on spec [0077]: the
  angle holds the cells against movement and disconnection in turns. Both rest on the rule "precedent-applied"
  (MPEP 2144.04).
- **R4 and R5 (103 with Boivin and with Murphy):** claims 8 and 19-23 ride on the R2 argument, through
  `builds_on = R2` set in code. Nothing is said about Boivin or Murphy themselves (see frictions 1 and 2).
- **R1 (112(b)):** "can be moved" becomes "is movable", "can be accessed" becomes "are accessible", and "cannot be
  accessed" becomes "are not accessible", as the examiner asked ("is"/"will be"). Support for claims 12 and 13 is
  [0072] and for claim 14 is [0017]. The three derivative items fall with the first (FallsWith). "prior-art-cited"
  is left.

## Integrity: what the 0.9917 rests on

There are 8 accepted integrity judgments:
- `absent` ×1 (measured: Koga's absence of a floor-separated compartment inside the body);
- `described` ×3 (assumed: support for "is movable", "are accessible", "are not accessible");
- `absence-hit` ×3 (assumed: Koga [0049] "bottom"; [0021] "within the body"; [0021] "beneath the body");
- `same-passage` ×1 (assumed: Koga [0037] is the disclosure of the item 20 the examiner cited).

Everything else is an exact quotation, at a cost of 0: four quotations (spec [0069], [0070], [0077] and Koga
[0037]), two ExaminerSays, and claim wording. The figure also rests on three things I did in code, and a person
must confirm each:
1. `R3.basis = "103-design-choice"`;
2. `R4.builds_on = R5.builds_on = R2`;
3. the R3 mappings 5.b, 7.b and 17.b marked `acknowledged_missing`, plus Boivin's citation string corrected.

None of these changes an integrity judgment. Items 1 and 2 decide which arguments are allowed and what they reach.
Item 3 changes printed text only.

## What each rejection cost

| Rejection | Answer | What could not be said, or only weakly |
|---|---|---|
| R1 112(b) | cure by amendment ×3, falls-with ×3 | Round 1 support for claim 14 ([0072], "prevent contact ...") was refused (`described`); I re-cited [0017]. The `sufficient` question for the cure showed no amendment, so all three were refused with one cached verdict (persuasion only). |
| R2 102 | MissingElement + Mischaracterized | `sufficient` doubted the MissingElement (inherency). The Mischaracterized passed. |
| R3 103 Koga | ByAmendment + 2 design-choice fallbacks | The ByAmendment `sufficient` was refused for "not addressing other applied references"; there are none. The claim 5 fallback was refused twice (persuasion). The claim 17 fallback passed `sufficient` but failed `claimed`. Claim 7 has no fallback: the spec states no function for the curved panel. |
| R4 103 Koga+Boivin | **rides only** | **Suffered most, with R5.** I could not say that Boivin has no battery at all (friction 1). |
| R5 103 Koga+Murphy | **rides only** | Nothing about Murphy: no absence (the gate), no claim 21 channel point (the gate), no claim 23 point (Murphy FIG. 44 is not in the record), no claim 19 point (it would attack the references individually). |

The five rejections were all answered structurally. The two secondary-reference rejections were answered only
through claim 1, and that was a direct effect of the gate: about nine assumed-rate judgments are all a response
gets. The 112(b) amendments took 3, the Koga absence and its hit windows took 4, and the same-passage took 1. Any
absence over Murphy or Boivin, or a claim 21 fallback, would have taken the response below 0.99.

## Frictions, ranked

1. **A loader header is searched as reference text, and it carries the examiner's miscitation.** What I tried:
   `Absent(boivin, "any battery, battery cell or battery compartment", terms=("batter", ...))`. What the library
   did: the only hit was line 1 of `refs/US20230016127.publication.txt`, "Boivin et al. (US 20230016127,
   VIBRATION DAMPING MOUNTS FOR BATTERIES ...)". That is the loader's citation header, with Koga's title pasted in
   by the examiner; Boivin's own title is "Pack through eject panel". The absence-hit judge read it as Boivin's
   title and refused, which is an integrity error that blocks compiling. What I did instead: I dropped the Boivin
   absence and let R4 ride on R2 through `builds_on`. I did not edit the reference text in code.
2. **Five rejections and the 0.99 gate.** What I tried: answering every rejection with its own reference-level
   point. What the library did: the arithmetic allows about 9 assumed judgments, and the 112(b) cure alone takes 3
   `described`. What I did instead: R4 and R5 ride on claim 1; claims 19, 21 and 23 get no points of their own
   (GAPS lists each and the integrity it would have cost).
3. **Murphy pinpoints do not resolve (known weakness 1, confirmed).** Murphy is held as the application as filed,
   by paragraph. The examiner's pinpoints "col. 16, l 48-61" (claims 20, 21) and "items 60 arranged in 3060"
   (claims 19, 22) stay `unresolved`. A probe `murphy.cite(quote, "col. 16, ll. 48-61")` gives status `found` with
   `pinpoint-form-unresolvable`, which is never verified and is an error at file level. "Fig. 44" resolves as a key,
   but Murphy has no figure sheets: citing [0153]'s words to "Fig. 44" fails `wrong-pinpoint`. So nothing that the
   examiner relied on in Murphy could be read or answered at its place.
4. **`builds_on` had to be set by hand.** The reader recorded no `builds_on` for R3, R4 or R5, though each relies on
   the Koga findings ("Koga fails to teach as disclosed by ...", "Koga, as modified above"). Without it, an argument
   against claim 1 reaches nothing in R4 or R5, and the check asks for an absence over every secondary reference.
5. **Concessions were recorded as mappings.** "Koga discloses the claimed invention except for X" (claims 5, 7, 17)
   was loaded as ordinary Koga mappings. The first dry prose printed "The Office Action asserts that Koga discloses
   'wherein a portion of the floor is curved inward ...'", which is false. I fixed this in code
   (`acknowledged_missing`).
6. **`basis` missing for a design-choice rejection.** `not-mere-design-choice` fits only the
   `103-design-choice` sub-ground, and the reader did not record it, although the action says "obvious matter of
   design choice ... In re Dailey". I set it in code.
7. **The `sufficient` question for CureByAmendment is not shown the amendment.** The judge's own words: "The
   text shows only the Office Action's rejection ... and no amendment or claim text". The three cures share one
   cached refusal. `cures`, which is shown the change, passed all three.
8. **The R3 ByAmendment `sufficient` is misled by the scheme's plural ("each applied reference")** in a one-reference
   rejection.
9. **The design-choice rule.** The default rule sentence ("criticality-over-precedent") made the judge demand
   criticality or unexpected results. I switched to "precedent-applied", which I chose as the correct legal premise
   rather than as a rewording: the examiner's rationale is not shown to apply where the shape serves a function.
   Claim 17 then passed `sufficient`; claim 5 did not.

## Printed sentences that are false to the record (prose.txt)

1. **"Claim 8 recites 'The refuse collection vehicle of claim 3'."** (R4 section). Claim 8 as amended depends
   from claim 1, and the next sentence says so. The prose prints a re-pointed claim's preamble element from the
   original text.
2. **"Claim 6 recites 'The refuse collection vehicle of claim 3'."** (R2 section). This is false as amended, for
   the same cause.
3. Misleading rather than false:
   - "Claim 4 recites ..." and "Koga does not describe every element of claim 4" / "as recited in claim 4". Claim 4
     is cancelled in this paper; the limitation is now in claim 1. The library names an incorporated element by its
     original claim.
   - "The cited passage of Koga does not disclose ..." The examiner cited "item 20", not [0037]; the same-passage
     judge accepted [0037] as that disclosure.
   - "As amended, claim 1 recites a feature that Koga does not disclose or suggest". Only "disclose" was checked;
     "or suggest" is template wording.

The citation of Boivin would also have printed Koga's title (the examiner's error). I corrected the citation
string in code, but Boivin is no longer cited in the final paper anyway.

## Hand-fix list before filing

- Claim 1 listing: the incorporated text reads "...body <u>; the interior volume comprises a refuse collection area;
  the at least one battery compartment is separated from refuse collection area</u> <u>; the at least one battery
  compartment is separated from refuse collection area by a portion of a floor ...</u>". Rewrite it as one
  "wherein" clause, drop the redundant claim 3 separation clause, and add "the" before "refuse collection area".
- Fix false sentences 1 and 2, and the claim 4 wording (say "amended claim 1").
- Add a sentence for R4 and R5 that Boivin and Murphy are cited only for the dependent features, if the
  practitioner is satisfied that this is true. The library did not certify it.
- Decide whether to keep the claim 5 and 17 design-choice fallbacks (judge-doubted; persuasion only).
- Page cites: every citation to the action reads "Office Action, passim", because the action text has no page
  numbers. Supply pages from the PDF.
- Remarks on the specification objection boilerplate ("lengthy specification has not been checked"): nothing is
  needed, but the paper is silent.
- A person must confirm the reading of the action, including the four in-code corrections.
- The inventor declaration notice (M327, 2024-08-20) is unrelated to this reply. The docket shows an OATH filed on
  2024-09-17.

## Record defects found

- `matter.json` R5: mappings 22.a and 22.b give reference "koga", but the examiner's words cite Murphy's items 60/3060.
- R5 rationale: the examiner writes "add the Boivin teachings ..." in the Koga + Murphy rejection, for claims 19
  and 23. This is an examiner error, carried in the record without comment.
- The action titles Boivin with Koga's title. It also lists Dolata (US 2020/0369408), which is applied to nothing.
- R1 item "prior-art-cited" is the action's reference list, mis-read as a 112(b) item.
- Every R2 mapping has `features: []` and `unmapped_part` equal to the whole element, so `m.audit()` reports every
  element as "partly mapped". Item-number mappings ("item 20", "item 34") resolve to no passage, and Koga has no
  figures in the record.
- R4 mapping 8.b has `where: "claim 8"` but `features[0].where: "item 34"`.
- R3 concessions were loaded as mappings, and R3 has no `basis`.
- R3, R4 and R5 have no `builds_on`.
- Spec passage `[0035]` is 57,475 characters long and holds much of the detailed description, which also has its
  own keys ([0069], [0072] and so on). `record.find` therefore returns [0035] as well as the real paragraph. A
  quotation cited to [0035] would "verify" for text that is printed under a later number.
- The record notes that the as-filed reply and the next action sit beside matter.json. They were not in this
  folder, and I did not look for them.

## Round 2 (corrected record and library)

### Status line

    amend-1-with-3-and-4 [draft]: compiles on assumed rates (estimated) (0 errors, 0 warnings, 8 persuasion advice)
    GATE: integrity 0.9912 (floor 0.9912) against 0.99: met [absent measured; described, absence-hit, same-passage assumed; prior pi assumed]

### Calls

41 of 160. This round added 10 calls (2 absent, 1 same-passage, 2 claimed, 3 relevant, 2 sufficient). The
re-asks came from the reloaded record. A cached rerun after updating GAPS cost 0. Two live runs of the three allowed.

### Program changes

- Removed: `R4.builds_on`/`R5.builds_on` (the loader now records builds_on for R3, R4 and R5), the
  `acknowledged_missing` loop, the Boivin citation fix, and `r.leave("prior-art-cited")`.
- Kept: `R3.basis = "103-design-choice"`. The loader still records no basis, and without it the
  not-mere-design-choice scheme does not fit the ground.
- Restored: R4 `ByAmendment(a4, [no_floor, no_battery_boivin])`. With Boivin's own text there is no term hit
  (batter, energy storage, battery compartment, cell). The absent judgment passed ("never mentions a battery ...
  refers only to electric or hydraulic motors and actuators").

### Integrity: 0.9912 over 9 judgments

| Kind | Count | Rate | What it covers |
|---|---|---|---|
| `absent` | 2 | measured | Koga (no floor-separated compartment inside the body); Boivin (no battery) |
| `described` | 3 | assumed | support for the 112(b) wording |
| `absence-hit` | 3 | assumed | Koga [0049] "bottom", [0021] "within the body", [0021] "beneath the body" |
| `same-passage` | 1 | assumed | Koga [0037] as the disclosure of "item 20" |

The only change of the record still made in code is R3's basis.

### Points the gate (not the merits) kept out in round 1, re-checked

These were probed by building the Absent facts with no judge, then counting windows; no live calls were spent on
them.

- **Boivin: no longer kept out.** It is restored, costs 0.00055, and leaves integrity at 0.9912.
- **Murphy (an absence of the incorporated limitation): still kept out.** Honest terms (floor, interior, "covered
  by the refuse compartment", "within the refuse compartment") hit 6 windows: [0005] twice, [0059], [0070],
  [0078] and [0139]. Integrity with it would be about 0.984.
- **Claim 21 (channel): still kept out.** Honest terms (channel, conduit, duct, raceway, harness) hit 4 Koga
  windows and 2 Murphy windows. Three of the Koga windows come from "duct" matched inside other words ([0018],
  [0037], [0043]): the absence search matches substrings, not whole tokens. With two absents and six windows,
  integrity would be about 0.984. Even without "duct", 3 windows plus 2 absents would give about 0.9868.
  Murphy's col. 16 pinpoint remains unresolvable.
- **Claims 23 and 19: unchanged.** These were kept out on the merits and the record, not the gate (see GAPS).

### How fully each rejection is answered

| Rejection | Answer | Persuasion |
|---|---|---|
| R1 112(b) | cure ×3, falls-with ×3 | `sufficient` was still refused for want of the amendment text; `cures` passed all three. |
| R2 102 | MissingElement + Mischaracterized | carrying 0.96 (MissingElement `sufficient` doubted on inherency) |
| R3 103 Koga | ByAmendment + design-choice fallbacks for claims 5 and 17 | Both fallbacks were refused this round (persuasion). Claim 17's `sufficient` was re-asked against the reloaded record and refused. Kept. |
| R4 103 Koga+Boivin | ByAmendment with Koga and Boivin absences | carrying |
| R5 103 Koga+Murphy | rides on claim 1 only | nothing about Murphy (the gate) |

### Printed sentences false to the record (round 2 prose)

None that I found. The two round-1 false sentences ("Claim 6/8 recites '... of claim 3'") are gone: the prose now
prints "of claim 1" and "Claim 1, as amended, recites".

Still misleading:
- "The cited passage of Koga does not disclose ..." The examiner cited "item 20", not a paragraph.
- "do(es) not disclose or suggest". Only "disclose" was judged.

### Hand-fix list

- **Gone:**
  - the false "Claim 6/8 recites ... claim 3" sentences;
  - "Claim 4 recites" / "every element of claim 4";
  - the Boivin title;
  - the pseudo-item warning;
  - the need for a Boivin sentence (now certified).
- **Remaining:**
  - Rewrite the claim 1 listing as one "wherein" clause, drop the redundant claim 3 separation clause, and add
    "the" before "refuse collection area".
  - Action page cites ("passim").
  - Decide on the judge-doubted design-choice fallbacks.
  - Confirm the reading of the action, including R3's basis set in code.
  - Optionally add a Murphy sentence. The library did not certify one.
- **New:** none.

### Top frictions this round

1. The gate still decides R5. With five rejections, a Murphy absence or a claim 21 point costs 6 or more judged
   windows at the assumed rate, which takes integrity to about 0.984.
2. Absence search matches substrings. "duct" hits "reduce" and "product", which inflates the windows an honest term
   costs.
3. The `sufficient` question for CureByAmendment still shows no amendment text, so all three cures share one
   refusal.
4. The loader still leaves R3's `basis` empty for an explicit design-choice rejection.
5. The persuasion verdict for the claim 17 fallback flipped (passed in round 1, refused in round 2) because the
   question was re-asked against the reloaded record. Persuasion verdicts are not stable across record versions.
