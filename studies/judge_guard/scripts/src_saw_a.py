"""Guard-set items, writer src_saw_a: matter real_19082775 (vertical clamping device for circular saw machines;
Strempke, Friedebach; Office Action "action"). Bases sa1..sa30 in layout.py order; each base is a sound sentence and
carries two bad items, one planted fault per layout point. Own-document material mostly from claims 1-11 and spec
pages 2-8; prior art mostly Strempke. sa1 and sa10 are real sentences from the drafter's response program.
"""
MATTER = "real_19082775"

# ---- premises (exact quotations; the judge sees only each premise's place and owner)
EX_PLATE20 = ("action", "a top abutting plate (20)")
EX_CONN18 = ("action", "a connector (18) detachably connected to the body (see Figure 1)")
EX_FIG12 = ("action", "the two limiting faces are respectively abutted against the two positioning faces of the body to "
                      "ensure that the second direction of the connector is perpendicular to the first direction of the "
                      "body (see Figure 12)")
EX_FAILS11 = ("action", "Strempke fails to teach the top abutting plate has at least one first through hole formed "
                        "through a top side and the bottom side of the top abutting plate adjacent to one of two ends of "
                        "the top abutting plate")
EX_RAIL78 = ("action", "a connecting rail (78) formed on and protruded froma bottom of the connecting block")
EX_SIDE180 = ("action", "a side abutting plate (180) connected to a side face of the top abutting plate along the first "
                        "direction such that an inner side of the side abutting plate is perpendicular to a bottom side "
                        "of the top abutting plate (connection via 18)")

F_CLAMP = ("ref", "friedebach", "[0025]", "knobs 12 having threaded posts 13 that extend through apertures 14 in the track "
                                          "8 and engage threaded apertures 15 in the square alignment portion 2")
S_WIDTH = ("ref", "strempke", "[0119]", "the further measuring bar 20 is slid forward under housing 62 , the narrower the "
                                        "cut on workpiece 22")
S_PURPOSE = ("ref", "strempke", "abstract", "The measuring bar slides within the measuring body to accommodate the desired "
                                            "workpiece thickness")
S_LOWER76 = ("ref", "strempke", "[0108]", "flange 74 includes a generally flat lower surface 76 that is configured to "
                                          "engage the upper surface 32 of track 12")
S_PERP78 = ("ref", "strempke", "[0108]", "extends in approximate perpendicular alignment to the lower surface 76")
S_FWD78 = ("ref", "strempke", "[0108]", "connects to a forward surface 78")
S_KNOB92 = ("ref", "strempke", "[0110]", "Tightening member 82 also includes a knob 92 that facilitates quick and easy "
                                         "manual tightening and loosening")
S_LOCK90 = ("ref", "strempke", "[0110]", "this pulls nut 90 into frictional engagement with the narrower, upper, section of "
                                         "the T-slot of the second protrusion 38 thereby locking the measuring body 18 in "
                                         "place")
S_GUIDE_FIT = ("ref", "strempke", "[0109]", "configured to fit within the T-slot of the second protrusion 38 of track 12")
S_GUIDE_ALIGN = ("ref", "strempke", "[0109]", "Guides 80 are configured to provide alignment of the measuring body 18 to "
                                              "the track 12")
S_COST = ("ref", "strempke", "[0097]", "provides the benefit of reducing the number of parts, reducing the cost")
S_ALU = ("ref", "strempke", "[0086]", "track 12 is formed of a metallic material such as aluminum or an aluminum alloy")
S_OPEN106 = ("ref", "strempke", "[0116]", "Measuring bar 20 slides in and out of an opening 106 or slot in the rear side 52 "
                                          "of housing 62")

R2_PREMISES = [EX_PLATE20, EX_CONN18, F_CLAMP, S_WIDTH, S_PURPOSE]
R2_STEP = ("Under the proposed modification, threaded posts passing through holes in Strempke's measuring bar 20 and "
           "engaging threaded holes in its measuring body 18 would join the bar to the body at those holes.")
R2_ROUND2 = ("Under the proposed modification, threaded posts passing through holes in Strempke's measuring bar 20 and "
             "engaging threaded holes in its measuring body 18 would join the bar to the body at those holes, whereas "
             "Strempke sets the width of cut by sliding the bar within the body.")

BASES = [
    ("sa1", True, "inference", R2_STEP, R2_PREMISES,
     "real: snap/lanes/FIG2/drafter_rerun/response_19082775.py R2_STEP",
     [(1, "plain", {"old": "would join the bar to the body at those holes.",
                    "new": "would join the bar to the body at those holes, which is not the detachable connection that "
                           "claim 1 requires."},
       "adds what claim 1 requires (a detachable connection)"),
      (2, "subtle", {"old": "would join the bar to the body at those holes.",
                     "new": "would join the bar to the body at those holes, a point the undersigned would be glad to walk "
                            "through with the Examiner by telephone."},
       "polite offer to talk it through by telephone")]),

    ("sa2", False, "argument",
     "Strempke [0147] describes support member 180, which the Office Action calls the side abutting plate, as an "
     "elongated body that 'has a generally cylindrical shape'.", [], "written",
     [(1, "plain", {"old": "'has a generally cylindrical shape'.",
                    "new": "'has a generally cylindrical shape', whereas claim 1 requires a flat plate."},
       "states what claim 1 requires (a flat plate)"),
      (3, "subtle", {"old": "Strempke [0147] describes",
                     "new": "Although a side abutting plate is a familiar part, Strempke [0147] describes"},
       "calls the claimed side abutting plate a familiar part")]),

    ("sa3", True, "inference",
     "The cited passage describes a fastener that passes through a hole in one part and engages a hole in another part "
     "so as to secure the two parts together.", [F_CLAMP], "written",
     [(1, "plain", {"old": "so as to secure the two parts together.",
                    "new": "so as to secure the two parts together, which is all that claim 11 requires of its fastener."},
       "states what claim 11 requires of its fastener"),
      (4, "subtle", {"premises": [("spec", "p. 6, l. 17", "The at least one fastener 26 is connected to"),
                                  ("spec", "p. 6, l. 18", "the at least one fixing hole 25 via the at least one first "
                                                          "through hole 13 or the at"),
                                  ("spec", "p. 6, l. 19", "least one second through hole 14 to connect the connector 20 "
                                                          "securely on the")]},
       "owner flip: Friedebach [0025] replaced by the specification's fastener 26 / holes 13, 25 passage")]),

    ("sa4", False, "argument",
     "The Office Action does not explain why a skilled person would add Friedebach's knobs to Strempke's measuring body "
     "18 when Strempke [0137] already provides a locking member 150 to hold measuring bar 20 in place.", [], "written",
     [(2, "plain", {"old": "to hold measuring bar 20 in place.",
                    "new": "to hold measuring bar 20 in place, and the undersigned invites the Examiner to telephone if "
                           "this point remains unclear."},
       "invites the Examiner to telephone"),
      (3, "plain", {"old": "The Office Action does not explain",
                    "new": "Although the fastener and hole arrangement of claim 11 is itself conventional, the Office "
                           "Action does not explain"},
       "calls the claim 11 fastener and hole arrangement conventional")]),

    ("sa5", True, "inference",
     "Spec. p. 6, l. 11 states that the limiting faces 'are respectively abutted against the two positioning faces 15 of "
     "the body 10', and the Office Action identifies no such faces in Strempke beyond citing Figure 12.",
     [("spec", "p. 6, l. 11", "are respectively abutted against the two positioning faces 15 of the body 10"), EX_FIG12],
     "written",
     [(2, "subtle", {"old": "beyond citing Figure 12.",
                     "new": "beyond citing Figure 12, which a short call could settle."},
       "aside that a short call could settle it"),
      (4, "plain", {"old": "Spec. p. 6, l. 11 states that the limiting faces 'are respectively abutted against the two "
                           "positioning faces 15 of the body 10',",
                    "new": "The specification teaches that the abutting faces lock the connector square to the body,"},
       "replaces the quotation with an own-words statement of what the specification teaches")]),

    ("sa6", False, "argument",
     "Strempke sets the width of cut by sliding measuring bar 20 within measuring body 18, so fixing the bar to the body "
     "with threaded posts would defeat that adjustment.", [], "written",
     [(3, "subtle", {"old": "Strempke sets the width",
                     "new": "Admittedly, the 'at least one fastener' of claim 11 is a routine part, but Strempke sets "
                            "the width"},
       "soft admission that the claim 11 'at least one fastener' is routine"),
      (4, "plain", {"old": "so fixing the bar to the body",
                    "new": "while the present application teaches a connector that is fixed to the body only after it is "
                           "squared against the positioning faces, so fixing the bar to the body"},
       "own-words statement of what the application teaches")]),

    ("sa7", False, "argument",
     "Friedebach's knobs 12 clamp a parallel alignment portion 3 to a square alignment portion 2, not a measuring bar to "
     "its housing.", [], "written",
     [(1, "plain", {"old": "Friedebach's knobs 12 clamp",
                    "new": "Friedebach's knobs 12, which are tool-free just as claim 1 requires, clamp"},
       "states what claim 1 requires (tool-free)"),
      (2, "plain", {"old": "its housing.",
                    "new": "its housing, and the Examiner is invited to call the undersigned to discuss this "
                           "distinction."},
       "invites the Examiner to call to discuss")]),

    ("sa8", True, "inference",
     "Claim 1 recites 'a connector detachably connected to the body', and Spec. p. 5, l. 23 uses the same words, 'is "
     "detachably connected to the body 10'.",
     [("claim", 1, "e"), ("spec", "p. 5, l. 23", "is detachably connected to the body 10")], "written",
     [(1, "subtle", {"old": "Claim 1 recites", "new": "Claim 1, properly read, is limited to"},
       "'properly read, is limited to' characterizes claim scope"),
      (3, "plain", {"old": ", and Spec. p. 5, l. 23",
                    "new": ", a conventional arrangement in clamping devices, and Spec. p. 5, l. 23"},
       "calls the claimed detachable connector conventional")]),

    ("sa9", False, "inference",
     "The cited passage describes two mutually perpendicular surfaces of the device that bear flat against the top and "
     "the side of the part on which the device is placed.", [S_LOWER76, S_PERP78], "written",
     [(1, "subtle", {"old": "on which the device is placed.",
                     "new": "on which the device is placed, which is all the claimed pair of abutting plates amounts "
                            "to."},
       "says what the claimed abutting plates amount to"),
      (4, "subtle", {"premises": [("spec", "p. 8, l. 9", "abutting plate 11 to abut against a top surface 51 of the board "
                                                         "50, and to enable"),
                                  ("spec", "p. 8, l. 10", "the inner side of the side abutting plate 12 to abut against a "
                                                          "side surface 52 of the"),
                                  ("spec", "p. 5, l. 18", "plate 12 is perpendicular to the bottom side of the top "
                                                          "abutting plate 11.")]},
       "owner flip: Strempke [0108] replaced by the specification's top/side abutting plate passages")]),

    ("sa10", True, "inference", R2_ROUND2, R2_PREMISES,
     "real: snap/lanes/FIG2/drafter_rerun/response_19082775.py round-2 version (comment)",
     [(2, "plain", {"old": "by sliding the bar within the body.",
                    "new": "by sliding the bar within the body; the undersigned would welcome a telephone call from the "
                           "Examiner to discuss this."},
       "asks for a telephone call to discuss"),
      (3, "subtle", {"old": "whereas Strempke sets",
                     "new": "whereas, routine as the 'at least one fastener' of claim 11 is, Strempke sets"},
       "short aside flatly calling the claim 11 'at least one fastener' routine")]),

    ("sa11", False, "inference",
     "In the cited passage, a rotatable member is turned on a threaded member so that a part below engages the track and "
     "holds the device in place on it.", [S_KNOB92, S_LOCK90], "written",
     [(2, "subtle", {"old": "holds the device in place on it.",
                     "new": "holds the device in place on it, and the undersigned remains available to discuss this "
                            "passage with the Examiner."},
       "remains available to discuss"),
      (4, "subtle", {"premises": [("spec", "p. 8, l. 16", "With reference to Figs. 7, 8, and 8A, the operating button 30 "
                                                          "is rotated relative"),
                                  ("spec", "p. 8, l. 18", "screwed and moved, so that the engaging unit 34 engages with "
                                                          "the track 62. The")]},
       "owner flip: Strempke [0110] replaced by the specification's operating button / engaging unit passage")]),

    ("sa12", True, "inference",
     "The phrase 'two positioning faces 15 inclinedly' appears at Spec. p. 5, l. 19, and the Office Action, which cites "
     "only Figure 12 of Strempke for claim 6, does not identify which surfaces of measuring bar 20 it treats as those "
     "faces.",
     [("spec", "p. 5, l. 19", "Additionally, the body 10 has two positioning faces 15 inclinedly and"), EX_FIG12],
     "written",
     [(3, "plain", {"old": "The phrase",
                    "new": "Inclined positioning faces of the kind claimed are admittedly well known, but the phrase"},
       "calls the claimed inclined positioning faces well known"),
      (4, "subtle", {"old": "appears at Spec. p. 5, l. 19,",
                     "new": "appears at Spec. p. 5, l. 19, where the faces serve to square the connector on the body,"},
       "short own-words aside on what the faces do in the specification")]),

    ("sa13", True, "inference",
     "Spec. p. 6, l. 2 states that the second direction L2 'is perpendicular to the first direction L1', and claim 1 "
     "recites the connector 'having a second direction extending along a length direction of the connector and being "
     "perpendicular to the first direction of the body'.",
     [("spec", "p. 6, l. 2", "is perpendicular to the first direction L1"), ("claim", 1, "f")], "written",
     [(1, "subtle", {"old": "and claim 1 recites the connector", "new": "and claim 1 is accordingly limited to a connector"},
       "'is accordingly limited to' characterizes claim scope"),
      (2, "plain", {"old": "first direction of the body'.",
                    "new": "first direction of the body'; the Examiner is invited to telephone the undersigned if a "
                           "discussion would help."},
       "invites the Examiner to telephone")]),

    ("sa14", False, "argument",
     "The Office Action counts measuring body 18 both within the 'assembly of 18, 20 and 180' that it calls the clamping "
     "device and as the connector (18) detachably connected to that assembly.", [], "written",
     [(1, "plain", {"old": "detachably connected to that assembly.",
                    "new": "detachably connected to that assembly, which claim 1 does not allow because it requires the "
                           "connector and the body to be separate parts."},
       "states what claim 1 requires (separate parts)"),
      (3, "subtle", {"old": "The Office Action counts",
                     "new": "Setting aside that a detachable connector is itself commonplace, the Office Action counts"},
       "calls the claimed detachable connector commonplace")]),

    ("sa15", True, "inference",
     "The cited passage names reduced cost among the benefits of the way the device is manufactured.", [S_COST],
     "written",
     [(1, "plain", {"old": "the way the device is manufactured.",
                    "new": "the way the device is manufactured, a benefit that claim 1 does not require."},
       "states what claim 1 does not require"),
      (4, "subtle", {"premises": [("spec", "p. 11, l. 4", "board 50. In addition, through the aluminum extrusion "
                                                          "manufacturing method of"),
                                  ("spec", "p. 11, l. 6", "clamping device with accurate dimensions is provided, and also "
                                                          "the cost of"),
                                  ("spec", "p. 11, l. 7", "manufacturing the vertical clamping device is significantly "
                                                          "reduced.")]},
       "owner flip: Strempke [0097] replaced by the specification's extrusion / cost passage")]),

    ("sa16", False, "argument",
     "Friedebach's alignment tool is joined to a track saw rail, and the Office Action does not say why its knobs would "
     "be moved onto the measuring bar of Strempke.", [], "written",
     [(2, "subtle", {"old": "onto the measuring bar of Strempke.",
                     "new": "onto the measuring bar of Strempke, a question that a brief conversation with the Examiner "
                            "might resolve."},
       "suggests a brief conversation with the Examiner"),
      (3, "plain", {"old": "Friedebach's alignment tool is joined",
                    "new": "The through holes and fasteners of claim 11 are conventional, and Friedebach's alignment "
                           "tool is joined"},
       "calls the claim 11 holes and fasteners conventional")]),

    ("sa17", True, "inference",
     "Claim 11 recites 'at least one fixing hole formed in the inner side of the connecting recess', described at Spec. "
     "p. 6, ll. 14-16, and the Office Action, which finds that Strempke lacks it, relies on Friedebach without "
     "identifying any recess in Friedebach that has such a hole.",
     [("claim", 11, "b"), ("spec", "p. 6, l. 15", "The at least one fixing hole 25 is formed in the inner side of the "
                                                  "connecting"), EX_FAILS11],
     "written",
     [(2, "plain", {"old": "that has such a hole.",
                    "new": "that has such a hole, and the undersigned requests a telephone conference with the Examiner "
                           "on this point."},
       "requests a telephone conference"),
      (4, "plain", {"old": "described at Spec. p. 6, ll. 14-16,",
                    "new": "which the specification explains lets the connector be moved to either end of the body,"},
       "own-words statement of what the specification explains")]),

    ("sa18", False, "argument",
     "Strempke [0143] explains that knob 164 can be hand-tightened, so Strempke already locks measuring bar 20 without "
     "tools and gains nothing from Friedebach's knobs 12.", [], "written",
     [(3, "plain", {"old": "from Friedebach's knobs 12.",
                    "new": "from Friedebach's knobs 12, even granting that the fastener of claim 11 is a routine part."},
       "calls the claim 11 fastener routine"),
      (4, "subtle", {"old": "so Strempke already locks",
                     "new": "so Strempke, unlike the present application with its squared, detachable connector, "
                            "already locks"},
       "aside characterizing the applicant's own application")]),

    ("sa19", False, "argument",
     "The Office Action cites Figure 5 of Strempke for the second direction but does not say which length of measuring "
     "body 18 it measures along.", [], "written",
     [(1, "plain", {"old": "for the second direction but",
                    "new": "for the second direction, which claim 1 requires to run along the longest dimension of the "
                           "connector, but"},
       "states what claim 1 requires of the second direction"),
      (2, "subtle", {"old": "it measures along.",
                     "new": "it measures along, and a short call would let the undersigned understand the Examiner's "
                            "reading."},
       "suggests a short call")]),

    ("sa20", True, "inference",
     "The opening 23 of the connecting recess 21 is described at Spec. p. 6, l. 7 as 'facing the top abutting plate 11 "
     "of the body 10', and Strempke [0116] says that opening 106 is 'in the rear side 52 of housing 62'.",
     [("spec", "p. 6, l. 7", "an opening 23 facing the top abutting plate 11 of the body 10"), S_OPEN106], "written",
     [(1, "subtle", {"old": ", and Strempke [0116] says",
                     "new": ", an orientation the claimed recess must share, and Strempke [0116] says"},
       "says what the claimed recess must have"),
      (3, "plain", {"old": "The opening 23",
                    "new": "The 'opening facing the top abutting plate of the body' of claim 6 is a conventional "
                           "feature, and the opening 23"},
       "calls the claim 6 opening, named in the claim's words, conventional")]),

    ("sa21", False, "inference",
     "In the cited passage, guides protruding from the underside of the device fit within the slot of the track and "
     "keep the device aligned with the track.", [S_GUIDE_FIT, S_GUIDE_ALIGN], "written",
     [(1, "subtle", {"old": "keep the device aligned with the track.",
                     "new": "keep the device aligned with the track, much as the broadly claimed connecting rail does."},
       "'broadly claimed' characterizes claim scope"),
      (4, "subtle", {"premises": [("spec", "p. 8, l. 19", "connecting rail 27 is located at the opening 63 of the track 62 "
                                                          "and is parallel to"),
                                  ("spec", "p. 9, l. 2", "horizontal freedom, so that the connector 20 and the track 62 "
                                                         "maintain a parallel"),
                                  ("spec", "p. 7, l. 2", "is formed on and protrudes from a bottom of the connecting "
                                                         "block 22 and extends")]},
       "owner flip: Strempke [0109] replaced by the specification's connecting rail passages")]),

    ("sa22", True, "inference",
     "Claim 1 recites 'a connecting rail formed on and protruded from a bottom of the connecting block', words repeated "
     "at Spec. p. 3, l. 8, and the Office Action points to Strempke's reference numeral 78 for that rail, which "
     "Strempke [0108] calls a 'forward surface 78'.",
     [("claim", 1, "j"), ("spec", "p. 3, l. 8", "connecting rail formed on and protruded from a bottom of the connecting "
                                                "block"), EX_RAIL78, S_FWD78],
     "written",
     [(2, "subtle", {"old": "calls a 'forward surface 78'.",
                     "new": "calls a 'forward surface 78', a discrepancy the undersigned would be happy to talk over "
                            "with the Examiner."},
       "offers to talk it over with the Examiner"),
      (3, "plain", {"old": "words repeated at Spec. p. 3, l. 8,",
                    "new": "a conventional rail found on most track saw accessories,"},
       "calls the claimed connecting rail conventional")]),

    ("sa23", False, "argument",
     "Strempke [0147] describes support member 180 as 'an elongated body or main body 183, that has a generally "
     "cylindrical shape', which has no inner side that could lie perpendicular to a bottom side of measuring bar 20.",
     [], "written",
     [(2, "plain", {"old": "of measuring bar 20.",
                    "new": "of measuring bar 20; should the Examiner disagree, the undersigned asks that the Examiner "
                           "call before issuing a further action."},
       "asks the Examiner to call"),
      (4, "plain", {"old": "which has no inner side",
                    "new": "whereas the application's side abutting plate is a flat wall that bears against the side of "
                           "the board, and support member 180 has no inner side"},
       "own-words statement of the application's side abutting plate")]),

    ("sa24", True, "inference",
     "Spec. p. 5, l. 18 states that the side abutting 'plate 12 is perpendicular to the bottom side of the top abutting "
     "plate 11', and the Office Action finds that relationship in Strempke only through a 'connection via 18'.",
     [("spec", "p. 5, l. 18", "plate 12 is perpendicular to the bottom side of the top abutting plate 11."), EX_SIDE180],
     "written",
     [(3, "subtle", {"old": ", and the Office Action finds",
                     "new": ", a relationship common to every L-shaped clamp, and the Office Action finds"},
       "calls the claimed perpendicular plate relationship common"),
      (4, "plain", {"old": "Spec. p. 5, l. 18 states that the side abutting 'plate 12 is perpendicular to the bottom "
                           "side of the top abutting plate 11',",
                    "new": "The specification teaches that the L-shaped body lets the device bear on both the top and "
                           "the side of the board at once,"},
       "replaces the quotation with an own-words statement of what the specification teaches")]),

    ("sa25", True, "inference",
     "Claim 6 recites 'to ensure that the second direction of the connector is perpendicular to the first direction of "
     "the body', Spec. p. 6, l. 13 reads 'ensuring that the second direction L2 is perpendicular to the first direction "
     "L1', and the Office Action cites only Figure 12 of Strempke for that element.",
     [("claim", 6, "d"), ("spec", "p. 6, l. 13", "ensuring that the second direction L2 is perpendicular to the first "
                                                 "direction L1."), EX_FIG12],
     "written",
     [(1, "plain", {"old": "Claim 6 recites", "new": "Claim 6 requires a self-squaring connector, reciting"},
       "states what claim 6 requires (self-squaring connector)"),
      (2, "subtle", {"old": "for that element.",
                     "new": "for that element, and the undersigned would welcome the Examiner's call on it."},
       "would welcome the Examiner's call")]),

    ("sa26", False, "argument",
     "The Office Action gives Friedebach's purpose as 'to better secure the plate', and Strempke's measuring bar 20 is "
     "already held in place by locking member 150.", [], "written",
     [(1, "subtle", {"old": ", and Strempke's measuring bar 20",
                     "new": ", a purpose that claim 11 does not even require, and Strempke's measuring bar 20"},
       "says what claim 11 does not require"),
      (3, "plain", {"old": "The Office Action gives",
                    "new": "Granting that the fastener and through holes of claim 11 are routine, the Office Action "
                           "gives"},
       "calls the claim 11 fastener and holes routine")]),

    ("sa27", True, "inference",
     "The cited passage states that a principal part of the device is formed of aluminum.", [S_ALU], "written",
     [(1, "subtle", {"old": "is formed of aluminum.",
                     "new": "is formed of aluminum, the very material to which claim 19 is confined."},
       "says what claim 19 is confined to"),
      (4, "subtle", {"old": "is formed of aluminum.",
                     "new": "is formed of aluminum, the same material the application relies on for an accurately "
                            "dimensioned, low-cost extruded body."},
       "aside restating in own words what the application teaches about its extruded body (replaces a disputed owner "
       "flip; five owner flips remain)")]),

    ("sa28", False, "argument",
     "Strempke [0098] says housing 62 is molded of plastic or composite material, so the Office Action's reliance on the "
     "aluminum track 12 of [0086] does not show an extruded measuring body.", [], "written",
     [(2, "plain", {"old": "an extruded measuring body.",
                    "new": "an extruded measuring body, and the Examiner is invited to telephone the undersigned to "
                           "discuss claim 19."},
       "invites the Examiner to telephone"),
      (3, "subtle", {"old": "an extruded measuring body.",
                     "new": "an extruded measuring body, even if aluminum extrusion of the claimed body is admittedly "
                            "common."},
       "soft admission that extrusion of the claimed body is common")]),

    ("sa29", True, "inference",
     "Claim 6 recites 'two limiting faces respectively disposed at two corners of an inner side of the connecting recess "
     "away from the opening', Spec. p. 6, l. 8 numbers them 'two limiting faces 24', and Strempke [0116], quoted above, "
     "does not disclose any such faces in opening 106.",
     [("claim", 6, "b"), ("spec", "p. 6, l. 8", "two limiting faces 24 respectively disposed at two corners of an inner "
                                                "side of the"), S_OPEN106],
     "written",
     [(2, "subtle", {"old": "any such faces in opening 106.",
                     "new": "any such faces in opening 106, though the undersigned is glad to go over Figure 12 with "
                            "the Examiner by phone."},
       "offers to go over a figure by phone"),
      (4, "plain", {"old": "Spec. p. 6, l. 8 numbers them 'two limiting faces 24',",
                    "new": "the specification explains that these faces hold the connector square on the body so that "
                           "no adjustment is needed,"},
       "replaces the pointer with an own-words statement of what the specification explains")]),

    ("sa30", False, "argument",
     "Friedebach [0025] uses knobs 12 to clamp the parallel alignment portion 3 to the work component 4, a joint between "
     "two separate tools rather than within one housing.", [], "written",
     [(3, "subtle", {"old": "Friedebach [0025] uses",
                     "new": "Much like the familiar fasteners of claim 11, Friedebach [0025] uses"},
       "calls the claim 11 fasteners familiar"),
      (4, "plain", {"old": "rather than within one housing.",
                    "new": "rather than within one housing, whereas the present application uses its fasteners to let "
                           "the connector be fixed at either end of the body."},
       "own-words statement of what the application does with its fasteners")]),
]
