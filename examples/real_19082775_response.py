"""Response to the non-final Office Action mailed 2026-10-30 in application 19/082,775, as a program.

Written by hand (lane REAL, 8 Dec 2026) from the strategy the composite pipeline's draft used
(<pipeline runs>/19082775-20261130-132417\\03-b\\matter\\OUT\\strategy.md and response.md):
argue every ground on the claims as filed. Every quotation is Strempke's, Friedebach's, the
application's or the action's own words at the cited paragraph; code checks each one when it is built.

    python examples/real_run.py 19082775 [--live]

What the draft does that this program does not express is listed in GAPS at the end and in
lanes/REAL/FINDINGS.md.
"""
from pathlib import Path

from lexpile.patentprosecution.officeaction import (Absent, Argue, Matter, PrimaFacieNotMade, Teaches, MissingElement, MissingLimitation,
                     DefeatsReference, Depicts, Recites)
from lexpile.patentprosecution.officeaction.facts import NoPartDesignated

HERE = Path(__file__).resolve().parent
m = Matter.from_json(HERE / "real_19082775" / "matter.json")
strempke, friedebach, action = m.references["strempke"], m.references["friedebach"], m.references["action"]
spec = m.spec
R1, R2, R3 = m.rejection("R1"), m.rejection("R2"), m.rejection("R3")
c = m.claims

# ------------------------------------------------------------------ facts: Strempke
post_cylindrical = Teaches(strempke.cite("support member 180 includes an elongated body or main body 183 , that has a "
                                         "generally cylindrical shape", "[0147]"),
                           "Strempke describes support member 180 as including an elongated main body 183 that has a "
                           "generally cylindrical shape")
post_slides = Teaches(strempke.cite("support member 180 is configured to slide vertically between a fully lowered "
                                    "position and a fully raised positon", "[0148]"),
                      "Strempke describes support member 180 as configured to slide vertically between a fully "
                      "lowered position and a fully raised position")
post_in_opening = Teaches(strempke.cite("support member 180 extends through an opening 186 of corresponding size in "
                                        "the rear section 70", "[0147]"),
                          "In Strempke, support member 180 extends through an opening 186 in rear section 70")
post_beside_bar = Teaches(strempke.cite("support 180 is positioned in rear section 70 on one side of measuring bar 20",
                                        "[0147]"),
                          "Strempke positions support 180 in rear section 70 on one side of measuring bar 20")
body_elongated = Teaches(strempke.cite("measuring bodies 18 extend in a generally elongated fashion from their forward "
                                       "end to their rearward end", "[0102]"),
                         "Strempke describes measuring bodies 18 as extending in a generally elongated fashion from "
                         "their forward end to their rearward end")
shared_length = Teaches(strempke.cite("along the forward to back length of measuring body 18 and measuring bar 20",
                                      "[0125]"),
                        "Strempke refers to \"the forward to back length of measuring body 18 and measuring bar 20\"")
# lane FIG2: text-first figure facts. The examiner cited only a figure for 1.h (Fig. 10), 6.c (Fig. 12) and 20.a
# (Fig. 4); presence of the numerals there is a lookup in the sheet inventory (both reads list them), and what the
# parts are is the quotation. No image judgment. Same passages, same arguments.
bar_in_slot = Depicts(strempke.figure("FIG. 10"), numerals=(20, 106),
                      text=strempke.cite("Measuring bar 20 slides in and out of an opening 106 or slot in the rear "
                                         "side 52 of housing 62", "[0116]"))
bar_slides = Teaches(strempke.cite("measuring bodies 18 house and hold a measuring bar 20 that is allowed to slide "
                                   "within measuring body 18 in a forward-to-back manner thereby setting the width of "
                                   "cut of workpiece 22", "[0137]"),
                     "Strempke's measuring body 18 holds a measuring bar 20 that slides within it in a forward-to-back "
                     "manner, thereby setting the width of cut of workpiece 22")
surface78_perpendicular = Teaches(strempke.cite("the rearward edge of lower surface 76 connects to a forward surface 78 "
                                                "that, in the arrangement shown, extends in approximate perpendicular "
                                                "alignment to the lower surface 76", "[0108]"),
                                  "Strempke describes forward surface 78 as connected to the rearward edge of lower "
                                  "surface 76 and extending in approximate perpendicular alignment to lower surface 76")
surface78_engages = Teaches(strempke.cite("Forward surface 78 is configured to engage the rearward surface of track 12 "
                                          "adjacent non-cutting edge 30 in a generally flat and flush manner",
                                          "[0108]"),
                            "Strempke's forward surface 78 engages the rearward surface of track 12 in a generally flat "
                            "and flush manner")
surface78_side_to_side = Teaches(strempke.cite("the width of flange 74 and forward surface 78 of connection section 72 "
                                               "is elongated (from left side 58 to right side 60 )", "[0111]"),
                                 "Strempke states that the width of flange 74 and forward surface 78 is elongated from "
                                 "left side 58 to right side 60")
hole94_in_flange = Teaches(strempke.cite("threaded shaft 88 of tightening member 82 extends through a hole 94 in flange "
                                         "74", "[0110]"),
                           "In Strempke, threaded shaft 88 of tightening member 82 extends through a hole 94 in "
                           "flange 74")
fastener84 = Teaches(strempke.cite("tightening members 82 include a fastener 84 having a head 86 and threaded shaft 88 "
                                   "that connects to a nut 90", "[0110]"),
                     "Strempke describes tightening member 82 as including a fastener 84 with a head 86 and a "
                     "threaded shaft 88 that connects to a nut 90")
nut90_in_slot = Teaches(strempke.cite("Nut 90 is sized and shaped to fit within the lower, wider, section of the T-slot "
                                      "of second protrusion 38", "[0110]"),
                        "Strempke's nut 90 is sized and shaped to fit within the lower, wider section of the T-slot of "
                        "second protrusion 38")
arms_cradle = Depicts(strempke.figure("FIG. 12"), numerals=(152, 20),
                      text=strempke.cite("arms 152 have a generally L-shaped profile that is sized and shaped to "
                                         "cradle and hold the generally T-shaped profile of measuring bar 20", "[0138]"))
arms_free = Teaches(strempke.cite("the opposing arms 152 are spaced apart from one another so that they hold measuring "
                                  "bar 20 there between, but allow relatively free or easy movement of measuring bar 20",
                                  "[0139]"),
                    "In their natural position, Strempke's opposing arms 152 hold measuring bar 20 between them but "
                    "allow relatively free or easy movement of measuring bar 20")
guides_parallel = Depicts(strempke.figure("FIG. 4"), numerals=(80,),
                          text=strempke.cite("the guides 80 have generally flat and straight forward and rearward "
                                             "walls that extend in approximate parallel spaced relation to one "
                                             "another", "[0112]"))
housing_plastic = Teaches(strempke.cite("housing 62 is formed of a plastic or composite material that is molded as a "
                                        "single component, such as through an injection molding process", "[0098]"),
                          "In one arrangement, Strempke's housing 62 is formed of a plastic or composite material "
                          "molded as a single component, such as by injection molding")
track_aluminum = Teaches(strempke.cite("track 12 is formed of a metallic material such as aluminum or an aluminum alloy",
                                       "[0086]"),
                         "The aluminum Strempke describes at paragraph [0086] is the material of track 12")
track_extruded = Teaches(strempke.cite("track 12 is formed of an extruded member, meaning that the features of track 12 "
                                       "extend in a consistent or relatively consistent manner from first end 24 to "
                                       "second end 26", "[0082]"),
                         "Strempke explains that track 12, being an extruded member, has features that extend in a "
                         "consistent or relatively consistent manner from first end 24 to second end 26")

# ------------------------------------------------------------------ facts: Friedebach, the application, the action
fried_abstract = Teaches(friedebach.cite("An alignment tool is disclosed for connection to a work component and for use "
                                         "in aligning the work component with a work piece", "abstract"),
                         "Friedebach's Abstract describes an alignment tool for connection to a work component and for "
                         "aligning the work component with a work piece")
fried_knobs = Teaches(friedebach.cite("to permit turning of the knobs 12 to selectively clamp the parallel alignment "
                                      "portion 3 to the work component 4", "[0025]"),
                      "Friedebach's fasteners 11 permit turning of knobs 12 to selectively clamp parallel alignment "
                      "portion 3 to work component 4")
no_recess_hole = Absent(friedebach, "a recess having an inner side with a fixing hole formed in that inner side",
                        terms=("recess", "inner side"))
no_end_apertures = Absent(friedebach, "where apertures 14 lie along track 8, or that apertures 14 are adjacent to an "
                                     "end of track 8", terms=("adjacent to",))
spec_extrusion = Teaches(spec.cite("through the aluminum extrusion manufacturing method of the body 10 and the connector "
                                   "20 of the vertical clamping device, a vertical clamping device with accurate "
                                   "dimensions is provided", "p. 11, ll. 4-6"))
# The draft's claim 2 point: no hole passes through the mapped "rail" (forward surface 78).
no_hole_through_78 = Absent(strempke, "a hole passing through forward surface 78", terms=("hole 94", "through forward"))
# What the action itself does not do (absences over the office action, for prima-facie-case-not-made)
oa_no_fried_side_plate = Absent(action, "any finding that Friedebach supplies, or any proposed modification of Strempke "
                                        "that would supply, the side abutting plate of claim 1",
                                terms=("side abutting plate",))
oa_no_second_hole = Absent(action, "any passage, figure or reference numeral of Strempke or Friedebach for a second "
                                   "through hole adjacent to the other one of the two ends of the top abutting plate",
                           terms=("second through hole",))

# ------------------------------------------------------------------ the response
r = m.respond(name="argue-as-filed")

# R1, 102 over Strempke. Claim 1, points 1.1 to 1.4 of the draft; claims 2-10 and 20 ride on claim 1.
# (the guard refused a hand sentence naming what claim 1 recites; the generated sentence is used. post_slides
# was dropped: the claimed judgment found it beyond the limitation.)
r.attack(R1, Argue("no-anticipation-mischaracterized", c[1].element("d"), post_cylindrical))
r.attack(R1, Argue("no-anticipation-not-arranged-as-claimed", c[1].element("d"), post_in_opening, post_beside_bar))
r.attack(R1, Argue("no-anticipation-mischaracterized", c[1].element("f"), body_elongated, shared_length))
r.attack(R1, Argue("no-anticipation-mischaracterized", c[1].element("h"), bar_in_slot, bar_slides))
r.attack(R1, Argue("no-anticipation-mischaracterized", c[1].element("j"), surface78_perpendicular, surface78_engages,
                   surface78_side_to_side))
# dependent claims argued in their own right in the draft
r.attack(R1, MissingElement(c[2].element("a"), no_hole_through_78))
r.attack(R1, Argue("no-anticipation-mischaracterized", c[3].element("a"), hole94_in_flange, fastener84))
# survey candidate (m.survey(), Sonnet, judged 'does not hold' for 4.a): not argued in the draft, which answered
# claim 4 through claims 1-2 only; the survey's reading is sound on [0110], so it is added.
r.attack(R1, Argue("no-anticipation-mischaracterized", c[4].element("a"), fastener84, hole94_in_flange))
r.attack(R1, Argue("no-anticipation-mischaracterized", c[5].element("a"), nut90_in_slot, surface78_engages))
# lane DRAFTFIX: the 6.c dispute ("Fig. 12 lacks the limitation as mapped") was refused by the figure panel and the
# refusal is right: Fig. 12 shows bar 20 seated between arms 152 with a side 104 against each, and [0138]-[0139]
# say the arms are "one positioned on each side 104" and compress "upon the sides 104". Dropped. What is true is that
# the action designates no part of Fig. 12 for 6.c (code-checked: "(see Figure 12)", no numeral), so 6.c is answered
# by the designation argument, 37 CFR 1.104(c)(2). arms_cradle is no longer used.
r.attack(R1, PrimaFacieNotMade(c[6].element("c"), Recites(c[6].element("c")),
                               NoPartDesignated(action, R1, c[6].element("c")),
                               rules=("particular-part", "pertinence-explained")))
r.attack(R1, Argue("no-anticipation-mischaracterized", c[20].element("a"), surface78_perpendicular, guides_parallel))

# R2, 103 over Strempke in view of Friedebach (builds on R1).
r.attack(R2, PrimaFacieNotMade(c[1].element("d"), oa_no_fried_side_plate, post_cylindrical, post_beside_bar))
r.attack(R2, Argue("no-rationale-to-combine", R2.the_rationale, fried_abstract, fried_knobs))
r.attack(R2, DefeatsReference(bar_slides, arms_free, purpose=bar_slides,
                              rules=("intended-purpose", "principle-of-operation")))  # draft R2 (c): 2143.01 V and VI

# the draft's claim 18 correction: "the [[first]] top abutting plate" (in place; "first through holes" is untouched)
r.amend(18, replace=("the first abutting plate", "the top abutting plate"))
r.attack(R2, MissingLimitation(c[11].element("b"), [no_recess_hole]))
# draft 13(a), also disputed by the survey for 11.a-15.a: Strempke is conceded; Friedebach's apertures 14 are not placed
r.attack(R2, MissingLimitation(c[11].element("a"), [no_end_apertures]))
r.attack(R2, PrimaFacieNotMade(c[16].element("a"), oa_no_second_hole))

# R3, 103 over Strempke alone (claim 19; builds on R1).
r.attack(R3, PrimaFacieNotMade(c[1].element("d"), oa_no_fried_side_plate, post_cylindrical, post_beside_bar))
r.attack(R3, Argue("no-rationale-to-combine", R3.the_rationale, housing_plastic, track_aluminum))
r.attack(R3, Argue("product-differs-in-structure", c[19].element("a"), track_extruded, spec_extrusion))

GAPS = [
    "Claim 6.c (lane DRAFTFIX, 8 Dec 2026): the mischaracterized argument (arms_cradle, shared_length) put to the "
    "figure panel the statement that Strempke Fig. 12 lacks 6.c as mapped; it was refused (split, Opus not-shown: "
    "bar 20 seated in the channel of arms 152 with its edges 104 bearing against them), and the refusal is right on "
    "the sheet and on the text ([0138] arms 152 'one positioned on each side 104'; [0139] they compress 'upon the "
    "sides 104'). The point is dropped, not reworded. 6.c is now answered by the designation argument only: the "
    "action's mapping of 6.c is '(see Figure 12)' with no numeral (NoPartDesignated, code), 37 CFR 1.104(c)(2). "
    "Claim 6 itself no longer has a substantive answer: an examiner who designates Fig. 12's sides 104 and arms 152 "
    "answers it, and claims 6-10 then stand or fall with claim 1. No honest absence remains (no text says the sides "
    "104 are or are not inclined). The designation argument is code-found for 6.c only; 6.a and 6.b fail "
    "NoPartDesignated as parsed (part-designated), so they are not argued that way.",
    "Figures (lane FIG2): bar_in_slot (Fig. 10: 20, 106) and guides_parallel (Fig. 4: 80) are text-first figure "
    "facts; arms_cradle (Fig. 12: 152, 20) is built but no longer argued (lane DRAFTFIX). Not converted: body_elongated (1.f, Fig. 5): both inventory reads find no "
    "numeral 18 printed in Fig. 5 (the body is drawn there by its sides 54, 56), so it stays a quotation read against "
    "the sheet; shared_length (used by 1.f and 6.c), bar_slides (also the purpose of R2's DefeatsReference) and "
    "surface78_perpendicular (also 1.j) stay quotations because they serve other arguments.",
    "Own-document quotation only (operator, 8 Dec 2026): spec_extrusion is now its quotation (p. 11, ll. 4-6); its "
    "paraphrase said no more than the words, so nothing is lost.",
    "MPEP 2144.04 VII 'PURIFYING AN OLD PRODUCT' (draft R3 (c)): an authority outside the record and outside RULES; "
    "no fact kind cites the MPEP, so the point that the cited subsection does not fit is not expressed.",
    "MPEP 2143.01 VI 'change the principle of operation' (draft R2 (c)): no pack scheme of its own; argued under "
    "combination-defeats-reference with both rule sentences (2143.01 V and VI) as premises.",
    "Draft 1.1 'the same measuring body 18 is used both as the connector and as the structure that connects the "
    "side abutting plate': the second use is the examiner's parenthetical '(connection via 18)'; an ExaminerSays "
    "premise is not accepted for the arranged-as-claimed slots (fact citing prior art), so only Strempke facts carry it.",
    "Draft 13(a) 'Friedebach's numeral 9 is a T-slot, not a top abutting plate' (a 103 mapping dispute): the pack has "
    "no 103 mischaracterized scheme; expressed only as the absence the draft also states (where apertures 14 lie).",
    "Claims 7-10, 12-15, 17 argued claim by claim in the draft with the same reasons: expressible the same way; "
    "here they ride on claims 1, 2-6, 11 and 16 (dependents ride on their parent).",
]
