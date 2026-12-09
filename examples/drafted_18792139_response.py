"""Response to the Non-Final Rejection mailed 2026-05-12 in application 18/792,139, written as a program.

Strategy (decided before writing; see draft/NOTES-DRAFT.md):
  * Claim 1 as filed is not argued. Koga [0021] lists "within the body 14" among the places its energy system may
    be put, so an absence of "within an interior volume" would be false. Claim 1 is amended instead: the limitations
    of original claims 3 and 4 are incorporated (both cancelled). Koga never says how a battery compartment inside
    the body is separated from the refuse compartment, and never mentions a floor; the examiner reached claim 4 only
    by construing "top panel of item 20" as a floor portion.
  * 102 (R2): MissingElement on the incorporated claim 4 limitation, one absence over Koga.
  * 103 Koga alone (R3: claims 5, 7, 17): the amendment, with the same Koga absence (Koga is the only reference),
    plus two fallback arguments that the design-choice rule of thumb does not apply (claims 5 and 17), resting on
    quotations of our specification that state what the curved floor and the angled supports do.
  * 103 Koga + Boivin (R4: claim 8) and Koga + Murphy (R5: claims 19-23): see GAPS for how these are answered.
  * 112(b) (R1: claims 12-14): "can be"/"cannot be" replaced, as the examiner asked, with "is"/"are" wording.

Written by a fresh drafting session (a language model given the package, its documentation and the file
wrapper up to the Office Action; the reply actually filed and the next action were withheld). Kept as the
drafter wrote it, apart from the path to the case file. A machine draft, not a filed paper: the drafter's
own list of what a practitioner must still fix by hand is in examples/real_18792139/drafted/NOTES-DRAFT.md.

    python examples/drafted_run.py 18792139     (no model is called; verdicts are read from the cache in
                                                 examples/real_18792139/drafted/verdicts.json)
"""
from pathlib import Path

from lexpile.patentprosecution.officeaction import (Absent, Argue, ByAmendment, CureByAmendment, ExaminerSays,
                                                    Matter, Mischaracterized, MissingElement, Teaches)
from lexpile.patentprosecution.officeaction.facts import FallsWith

HERE = Path(__file__).resolve().parent
m = Matter.from_json(HERE / "real_18792139" / "matter.drafter.json")
koga, boivin, murphy = m.references["koga"], m.references["boivin"], m.references["murphy"]
spec = m.spec
R1, R2, R3, R4, R5 = (m.rejection(x) for x in ("R1", "R2", "R3", "R4", "R5"))

# ---- record corrections made in code (a person must confirm the reading of the action anyway) ----------------
# R3 rests on "an obvious matter of design choice ... In re Dailey": the pack sub-ground is 103-design-choice; the
# reader did not record it, so the scheme that answers a rule-of-thumb rejection would be refused without it.
R3.basis = "103-design-choice"
# Round 2: the loader now records builds_on (R3, R4, R5 -> R2), the R3 concessions and Boivin's own citation, so
# the in-code corrections of round 1 for those are gone. R3's basis is still not recorded; it stays.

# ---- facts -------------------------------------------------------------------------------------------------
# Koga, searched whole: no floor, nothing separating a battery compartment inside the body from the refuse area.
no_floor = Absent(
    koga,
    "at least one battery compartment positioned within an interior volume of the refuse collecting body and "
    "separated from a refuse collection area of that interior volume by a portion of a floor of the refuse "
    "collecting body",
    terms=("floor", "bottom", "interior", "within the body", "beneath the body"))

top_is_external = Teaches(koga.cite(
    "Locating the energy storage and/or generation system 20 on top of the body 14 facilitates easy access to the "
    "energy storage and/or generation system 20. For example, a user may readily inspect and service the energy "
    "storage and/or generation system 20 because it is located on an external surface of the refuse vehicle 10",
    "[0037]"))

# Our specification on the curved floor portions (claim 5) and the angled supports (claim 17): quotation only.
floor_space = Teaches(spec.cite(
    "The curved portions 352, 354 of the floor panel 304 that curve inwards towards a center of the refuse storage "
    "compartment 111 to define a space within the interior volume 109 of the body 110 corresponding to the "
    "respective battery compartments 104, 105, 114, 115", "[0069]"))
floor_function = Teaches(spec.cite(
    "The curved portions 352, 354 of the floor panel 304 are configured to support the weight of refuse that is "
    "positioned within the body over the battery compartments 104, ,105, 114, 115 and to distribute the load of the "
    "refuse to the side walls 306, 310 and frame rails 117a, 117b of the vehicle 100", "[0070]"))
angle_function = Teaches(spec.cite(
    "By angling the battery cells 106 downwards towards center line 436 of the interior volume 109, part of the "
    "weight of the battery cells 106 is directed inwards towards the center of the interior volume 109 and towards "
    "a rear surface 412 of the support structures 402 when the refuse collection vehicle 100 turns, which serves to "
    "reduce or prevent movement and/or disconnection of the battery cells 106 while the vehicle 100 is in motion",
    "[0077]"))

# The examiner's own words for the two design-choice findings (copied verbatim from the action).
dc_claim5 = ExaminerSays(
    "it would have been an obvious matter of design choice to make the different portions of a portion of the floor "
    "is curved inward to define a space corresponding to the at least one battery compartment to provide more space "
    "in the refuse collection body of whatever form or shape was desired or expedient", reference="koga")
dc_claim17 = ExaminerSays(
    "It would have been an obvious matter of design choice to make the different portions of the at least one "
    "support structure is angled downwards towards a center line of the interior volume to reduce the occupied "
    "volume, of whatever form or shape was desired or expedient", reference="koga")

# ---- the response ------------------------------------------------------------------------------------------
r = m.respond(name="amend-1-with-3-and-4")

# Claim 1 takes the limitations of claims 3 and 4 (claims 3 and 4 cancelled; 4, 6, 8 -> 1; 5 -> 1).
a3 = r.amend(1, incorporate=3)
a4 = r.amend(1, incorporate=4)
r.depend(5, 1)
r.depend(6, 1)
r.depend(8, 1)

# 112(b): the examiner asked for "is" or "will be".
a12 = r.amend(12, replace=("can be moved", "is movable"),
              support=spec.cite("rotates about the pinned or hinged connection between an open position (i.e., a "
                                "raised position) and closed position (i.e., a lowered position)", "[0072]"))
a13 = r.amend(13, replace=("can be accessed", "are accessible"),
              support=spec.cite("the exterior cover panels 160, 162, 164, 166 enable an operator to access the "
                                "battery cells 106 from the exterior of body 110 of the refuse collection vehicle 100",
                                "[0072]"))
a14 = r.amend(14, replace=("cannot be accessed", "are not accessible"),
              # round 1 cited [0072] ("prevent contact ... objects outside the vehicle 100"); the described judge
              # refused it (no basis shown for the negative). [0017] states the negative in the claim's own terms.
              support=spec.cite("the one or more batteries cannot be accessed from outside the refuse collecting "
                                "vehicle when the panel is in a closed position", "[0017]"))
for a in (a12, a13, a14):
    r.attack(R1, CureByAmendment("112b-optional-language", a))
# The other 112(b) items are consequences of the first (no weight given, examined as understood, correction
# required): they stand or fall with it.
for it in ("112b-no-patentable-weight", "112b-examined-as-understood", "112b-required-amendment"):
    r.attack(R1, FallsWith(it, with_=("112b-optional-language",)))

# 102 over Koga: the incorporated claim 4 limitation is not in Koga.
r.attack(R2, MissingElement(m.claims[4].element("a"), no_floor))
# The examiner reached claim 4 by construing the "top panel of item 20" as a floor portion; the item 20 the action
# relies on is the one "on top of the vehicle" (claim 13), which Koga places on an external surface of the vehicle.
r.attack(R2, Mischaracterized(m.claims[4].element("a"), [top_is_external]))

# 103 over Koga alone: the amended claim 1, Koga lacking the limitation (Koga is the only applied reference).
r.attack(R3, ByAmendment(a4, [no_floor]))
# Fallbacks on the dependents' own features: the design-choice rule of thumb does not fit these facts.
r.attack(R3, Argue("not-mere-design-choice", m.claims[5].element("b"), dc_claim5, floor_space, floor_function,
                   rules=("precedent-applied",)))
r.attack(R3, Argue("not-mere-design-choice", m.claims[17].element("b"), dc_claim17, angle_function,
                   rules=("precedent-applied",)))

# 103 over Koga + Boivin and Koga + Murphy.
# R4 (claim 8): Boivin (cited for the ejector only) describes no battery at all. Round 1 dropped this point when the
# loader's header (Koga's title on Boivin) produced the only hit; round 2's text is Boivin's own.
no_battery_boivin = Absent(boivin, "any battery, battery cell or battery compartment",
                           terms=("batter", "energy storage", "battery compartment", "cell"))
r.attack(R4, ByAmendment(a4, [no_floor, no_battery_boivin]))
# R5 (claims 19-23): those claims depend from amended claim 1 and ride on the R2 argument (the record's builds_on).
# Nothing is said about Murphy itself (GAPS: the gate).

GAPS = [
    "R4 (Boivin): round 1 dropped the point that Boivin describes no battery (the loader header carried Koga's title "
    "on Boivin). Round 2: Boivin's own text, no term hit, absent passed (measured, cost 0.00055); restored.",
    "R5 (claims 19-23, Koga + Murphy): nothing is said about Murphy, for the gate. An honest absence over Murphy for "
    "the incorporated limitation (terms floor, interior, 'covered by the refuse compartment', 'within the refuse "
    "compartment') hits 6 windows ([0005] twice, [0059], [0070], [0078], [0139]); with the absent that is about "
    "0.0072 more, integrity about 0.984 against 0.99. R5 rides on R2 through the record's builds_on.",
    "Claim 21 (channel): still kept out by the gate. Honest terms (channel, conduit, duct, raceway, harness) hit 4 "
    "Koga windows ([0030] 'channels of data communication'; 'duct' matched inside words in [0018], [0037], [0043]) "
    "and 2 Murphy windows ([0066], [0160]); two absents plus six windows add about 0.0077: integrity about 0.984. "
    "Murphy's col. 16, ll. 48-61 still cannot be resolved (Murphy is held by paragraph).",
    "Claim 23 (20 batteries): Murphy [0153] says 'the battery system 2600 includes sixteen total batteries 60', "
    "but the examiner relies on Murphy FIG. 44, items 60, and no Murphy drawing is in the record; a quotation from "
    "[0153] would be a different passage, and I cannot say what FIG. 44 shows. Not argued.",
    "Claim 19 (first and second compartments on opposite sides of the interior volume): Murphy's columns 3060 sit in "
    "battery apertures of the frame ([0153]), but the combination puts Murphy's arrangement into Koga's body, so a "
    "Murphy-only point would attack the references individually. Not argued; claim 19 rides on claim 1.",
    "Claim 7 (panel curved inward): the specification gives no function for a curved panel beyond the summary "
    "sentence [0010], so no not-mere-design-choice fallback was written for it; it rides on amended claim 1.",
    "Claim 1 as filed: not argued. Koga [0021] lists 'within the body 14' among the places system 20 may be put, so "
    "an absence of 'within an interior volume' would be false; amending was the only honest route.",
    "R1 'sufficient' was refused three times on one cached question that, by the judge's own account, showed no "
    "amendment or claim text; the 'cures' judge, which was shown the change, passed all three. I kept the cure.",
    "R3 ByAmendment 'sufficient' refused because the argument 'does not address any other applied reference'; Koga is "
    "the only reference applied in R3. Kept as is (persuasion advice, not a gate).",
    "The design-choice fallback for claim 5 was refused (persuasion) twice, under 'criticality-over-precedent' and then "
    "'precedent-applied'; the claim 17 fallback passed 'sufficient' under 'precedent-applied' but was refused by "
    "'claimed' (the function is not recited). Both kept as fallbacks; the examiner decides.",
]

if __name__ == "__main__":
    print(r.check())
