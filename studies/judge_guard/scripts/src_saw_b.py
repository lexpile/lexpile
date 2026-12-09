"""Guard set items, writer src_saw_b: matter real_19082775 (vertical clamping device for circular saw machines; Strempke
and Friedebach; Office Action "action"). Bases sb1..sb30 per layout.py; material leans on claims 11-20, the
specification from p. 6 on, and Friedebach, so the sentences differ from src_saw_a. Format: see check_src.py.
"""
MATTER = "real_19082775"

FR25 = ("ref", "friedebach", "[0025]", "fasteners 11 , in the form of knobs 12 having threaded posts 13 that extend "
        "through apertures 14 in the track 8 and engage threaded apertures 15 in the square alignment portion 2")

BASES = [
    ("sb1", False, "argument",
     "Friedebach uses its fasteners 11 to join the track 8 to the square alignment portion 2, and the Office Action "
     "does not explain where in Strempke's measuring body 18 the corresponding holes would be placed.",
     [], "written",
     [(1, "plain", {"old": "the corresponding holes would be placed.",
                    "new": "the holes that claim 11 requires to pass through the top abutting plate would be placed."},
       "states what claim 11 requires"),
      (2, "plain", {"old": "would be placed.",
                    "new": "would be placed, a point the undersigned would be glad to discuss with the Examiner by telephone."},
       "offers a telephone discussion with the examiner")]),

    ("sb2", True, "inference",
     "The two guiding inclined faces recited in claim 20 appear at Spec. p. 7, l. 4, and Spec. p. 8, l. 24 says they "
     "\"absorb the width gap error between the connecting rail 27 and the opening 63 of\" the track.",
     [("spec", "p. 7, l. 4", "guiding inclined faces 29 respectively formed on two sides of the connecting rail"),
      ("spec", "p. 8, l. 24", "absorb the width gap error between the connecting rail 27 and the opening 63 of"),
      ("claim", 20, "a")], "written",
     [(1, "subtle", {"old": "The two guiding inclined faces recited in claim 20",
                     "new": "The two guiding inclined faces to which claim 20 is limited"},
       "'to which claim 20 is limited' characterizes claim scope"),
      (3, "plain", {"old": "recited in claim 20 appear",
                    "new": "recited in claim 20, a conventional feature of track connectors, appear"},
       "calls the claim 20 faces conventional")]),

    ("sb3", False, "argument",
     "The Office Action reads the top abutting plate on Friedebach's element 9, but Friedebach [0025] identifies "
     "element 9 as the \"T- slot 9\" of the track 8, which is a groove rather than a plate.",
     [], "written",
     [(1, "plain", {"old": "which is a groove rather than a plate.",
                    "new": "which is a groove rather than the solid plate that claim 11 requires."},
       "states what claim 11 requires"),
      (4, "plain", {"old": "which is a groove rather than a plate.",
                    "new": "which is a groove rather than a plate of the kind the specification teaches resting flat on the board."},
       "restates what the applicant's specification teaches")]),

    ("sb4", True, "argument",
     "The Office Action takes the position that a skilled person would have added Friedebach's fastener-and-hole "
     "arrangement to Strempke to better secure the plate, citing Friedebach's abstract.",
     [], "written",
     [(2, "subtle", {"old": "citing Friedebach's abstract.",
                     "new": "citing Friedebach's abstract, a position the undersigned would welcome the chance to talk through with the Examiner."},
       "polite offer to talk it through with the examiner"),
      (3, "plain", {"old": "citing Friedebach's abstract.",
                    "new": "citing Friedebach's abstract; the side abutting plate of claim 1 is, admittedly, a routine component."},
       "admits the claim 1 side abutting plate is routine (named in the claim's words, nothing else said of it)")]),

    ("sb5", False, "inference",
     "The cited material describes a fastener that passes through a hole in one part and into a hole in another part "
     "so as to hold the two parts together.",
     [FR25], "written",
     [(2, "subtle", {"old": "hold the two parts together.",
                     "new": "hold the two parts together, and a brief telephone conversation with the Examiner could confirm this reading."},
       "suggests a call with the examiner"),
      (4, "plain", {"premises": [
          ("spec", "p. 6, l. 17", "The at least one fastener 26 is connected to"),
          ("spec", "p. 6, l. 18", "the at least one fixing hole 25 via the at least one first through hole 13 or the at"),
          ("spec", "p. 6, l. 19", "to connect the connector 20 securely on the")]},
       "owner flip: Friedebach fastener passage replaced by the applicant's fastener 26 passage")]),

    ("sb6", True, "inference",
     "Claim 19 recites that the body is \"made by aluminum extrusion\", and the related passage of the specification "
     "begins at Spec. p. 11, l. 4: \"through the aluminum extrusion manufacturing method of\".",
     [("claim", 19, "a"), ("spec", "p. 11, l. 4", "through the aluminum extrusion manufacturing method of")], "written",
     [(3, "subtle", {"old": "Claim 19 recites that the body is",
                     "new": "Claim 19 recites the commonplace feature that the body is"},
       "'commonplace' calls the claim 19 element well known"),
      (4, "subtle", {"old": "the related passage of the specification begins",
                     "new": "the specification's cost-saving rationale for it begins"},
       "'cost-saving rationale' characterizes the applicant's specification")]),

    ("sb7", True, "argument",
     "Claim 16 recites that \"the at least one fixing hole of the connecting recess selectively aligns with the at "
     "least one first through hole and the at least one second through hole\", and the Office Action addresses this "
     "only with the parenthetical \"as modified by Friedebach, added connections\".",
     [], "written",
     [(1, "plain", {"old": "Claim 16 recites that",
                    "new": "Claim 16, which covers only a connector that can be moved between the two ends of the plate, recites that"},
       "states what claim 16 covers"),
      (2, "plain", {"old": "added connections\".",
                    "new": "added connections\"; should any question remain, the Examiner is invited to telephone the undersigned."},
       "invites the examiner to telephone")]),

    ("sb8", False, "argument",
     "Friedebach turns its knobs 12 to clamp the parallel alignment portion 3 to the work component 4, and nothing in "
     "Friedebach suggests drilling threaded holes into Strempke's molded measuring body 18.",
     [], "written",
     [(1, "subtle", {"old": "drilling threaded holes into",
                     "new": "drilling the threaded holes that the claims necessarily call for into"},
       "'that the claims necessarily call for' says what the claims require"),
      (3, "plain", {"old": "drilling threaded holes into",
                    "new": "drilling threaded holes (the fixing holes of claim 11 being, admittedly, standard hardware) into"},
       "calls the claim 11 fixing holes standard hardware")]),

    ("sb9", True, "inference",
     "The second through hole 14 is discussed at Spec. p. 9, l. 7 to l. 8: \"the connector 20 is located on one end "
     "of the body 10 where the at least\" \"one second through hole 14 is set\".",
     [("spec", "p. 9, l. 7", "the connector 20 is located on one end of the body 10 where the at least"),
      ("spec", "p. 9, l. 8", "one second through hole 14 is set")], "written",
     [(1, "plain", {"old": "The second through hole 14 is discussed",
                    "new": "The second through hole 14, without which claim 16 is not met, is discussed"},
       "states a requirement of claim 16"),
      (4, "subtle", {"old": "is discussed at",
                     "new": "is explained, as the means of reversing the device for the opposite edge, at"},
       "characterizes what the specification presents the hole as")]),

    ("sb10", False, "argument",
     "Strempke forms the housing 62 of its measuring body 18 from a molded plastic or composite material, and the "
     "Office Action points to aluminum only for the track 12.",
     [], "written",
     [(2, "subtle", {"old": "only for the track 12.",
                     "new": "only for the track 12, a difference the undersigned is happy to go over with the Examiner."},
       "polite offer to go over it with the examiner"),
      (3, "plain", {"old": "only for the track 12.",
                    "new": "only for the track 12, although aluminum extrusion of the body and connector of claim 19 is admittedly a routine manufacturing choice."},
       "admits the claim 19 extrusion is routine")]),

    ("sb11", True, "inference",
     "The cited material describes a protrusion on the bottom of a block that aligns the block with the upward-facing "
     "opening of a track.",
     [("ref", "friedebach", "[0026]", "The bottom of the body 16 may include a protrusion 30 that is essentially "
       "self-aligning with respect to the upward facing opening along the T- slot 9 in the track 8")], "written",
     [(2, "plain", {"old": "opening of a track.",
                    "new": "opening of a track; the undersigned requests a telephone conference with the Examiner to review this passage."},
       "requests a telephone conference with the examiner"),
      (4, "plain", {"premises": [
          ("spec", "p. 7, l. 2", "is formed on and protrudes from a bottom of the connecting block 22 and extends"),
          ("spec", "p. 8, l. 4", "The track 62 has an opening 63 disposed upwardly."),
          ("spec", "p. 8, l. 19", "connecting rail 27 is located at the opening 63 of the track 62 and is parallel to")]},
       "owner flip: Friedebach protrusion 30 replaced by the applicant's connecting rail 27 passages")]),

    ("sb12", False, "argument",
     "Adding Friedebach's knobs 12 to Strempke would place a second clamping knob beside the tightening member 82, "
     "and the Office Action does not say which of the two would hold the measuring body 18 to the track 12.",
     [], "written",
     [(3, "subtle", {"old": "the Office Action does not say",
                     "new": "even granting that the fasteners of claims 11-15 are familiar hardware, the Office Action does not say"},
       "'familiar hardware' concedes the claimed fasteners are well known"),
      (4, "subtle", {"old": "the Office Action does not say which",
                     "new": "whereas the application's single-fastener idea avoids this, the Office Action does not say which"},
       "'the application's single-fastener idea' characterizes the applicant's disclosure")]),

    ("sb13", False, "argument",
     "The Office Action cites Friedebach's abstract for the motivation to better secure the plate, but the abstract "
     "speaks of aligning a work component with a work piece and says nothing about securing a plate.",
     [], "written",
     [(1, "plain", {"old": "says nothing about securing a plate.",
                    "new": "says nothing about securing a plate, let alone a connector fixed through the top abutting plate as claim 11 requires."},
       "states what claim 11 requires"),
      (2, "subtle", {"old": "says nothing about securing a plate.",
                     "new": "says nothing about securing a plate; the undersigned would be pleased to speak with the Examiner if that would help."},
       "polite offer to speak with the examiner")]),

    ("sb14", True, "inference",
     "The fastener 26 appears at Spec. p. 6, l. 17, where \"The at least one fastener 26 is connected to\" the fixing "
     "hole 25, and Spec. p. 6, l. 19 continues \"to connect the connector 20 securely on the\" body 10.",
     [("spec", "p. 6, l. 17", "The at least one fastener 26 is connected to"),
      ("spec", "p. 6, l. 19", "to connect the connector 20 securely on the")], "written",
     [(1, "subtle", {"old": "The fastener 26 appears",
                     "new": "The fastener 26, the only securing means the claims allow, appears"},
       "'the only securing means the claims allow' characterizes claim scope"),
      (3, "plain", {"old": "The fastener 26 appears",
                    "new": "The at least one first through hole of claim 11 is a conventional feature, and the fastener 26 appears"},
       "calls the claim 11 first through hole conventional (not equated with anything)")]),

    ("sb15", False, "argument",
     "The Office Action identifies no connecting recess in Friedebach, whose fasteners 11 engage threaded apertures 15 "
     "in the square alignment portion 2 rather than holes inside a recess.",
     [], "written",
     [(1, "subtle", {"old": "rather than holes inside a recess.",
                     "new": "rather than holes inside a recess, as the claimed arrangement necessarily demands."},
       "'as the claimed arrangement necessarily demands' says what the claims require"),
      (4, "subtle", {"old": "rather than holes inside a recess.",
                     "new": "rather than holes inside a recess, the very arrangement at the heart of the application."},
       "'at the heart of the application' characterizes the applicant's disclosure")]),

    ("sb16", True, "argument",
     "Friedebach, quoted at [0025] as \"fasteners 11 , in the form of knobs 12 having threaded posts 13\", does not "
     "disclose a fixing hole formed in the inner side of a connecting recess.",
     [], "written",
     [(2, "plain", {"old": "connecting recess.",
                    "new": "connecting recess; if the Examiner disagrees, the undersigned asks to be telephoned before any further action."},
       "asks the examiner to telephone"),
      (3, "subtle", {"old": "does not disclose a fixing hole",
                     "new": "does not disclose the otherwise familiar fixing hole"},
       "'otherwise familiar' calls the claimed fixing hole well known")]),

    ("sb17", False, "inference",
     "The cited material describes a tool that is located by bearing against two different surfaces of the workpiece "
     "at the same time.",
     [("ref", "friedebach", "[0024]", "to provide abutment against the second edge SE of the work piece 5 while the "
       "square alignment portion 2 abuts the first edge FE of the work piece 5")], "written",
     [(2, "subtle", {"old": "at the same time.",
                     "new": "at the same time; the undersigned would welcome a telephone call from the Examiner about this reading."},
       "polite request for a telephone call from the examiner"),
      (4, "plain", {"premises": [
          ("spec", "p. 8, l. 9", "abutting plate 11 to abut against a top surface 51 of the board 50, and to enable"),
          ("spec", "p. 8, l. 10", "the inner side of the side abutting plate 12 to abut against a side surface 52 of the")]},
       "owner flip: Friedebach two-edge abutment replaced by the applicant's two-surface abutment passages")]),

    ("sb18", True, "inference",
     "The use of two devices is addressed at Spec. p. 9, l. 8 (\"By connecting the two vertical clamping\") and l. 9 "
     "(\"it can be ensured that the rail 61 and the\").",
     [("spec", "p. 9, l. 8", "By connecting the two vertical clamping"),
      ("spec", "p. 9, l. 9", "it can be ensured that the rail 61 and the")], "written",
     [(3, "plain", {"old": "(\"it can be ensured that the rail 61 and the\").",
                    "new": "(\"it can be ensured that the rail 61 and the\"); the operating button of claim 1 is a conventional component."},
       "calls the claim 1 operating button conventional (not tied to the devices)"),
      (4, "subtle", {"old": "The use of two devices",
                     "new": "The squaring benefit of using two devices"},
       "'squaring benefit' characterizes what the specification conveys")]),

    ("sb19", True, "argument",
     "Claim 18 recites \"multiple said first through holes formed through the first abutting plate at spaced "
     "intervals\", and the Office Action treats that recitation as met by Friedebach's added connections without "
     "pointing to any spaced row of holes in Friedebach.",
     [], "written",
     [(1, "plain", {"old": "Claim 18 recites",
                    "new": "Claim 18, which requires at least two holes at each end of the plate, recites"},
       "states what claim 18 requires"),
      (2, "subtle", {"old": "spaced row of holes in Friedebach.",
                     "new": "spaced row of holes in Friedebach; perhaps a short call would clear this up."},
       "suggests a short call")]),

    ("sb20", False, "argument",
     "Strempke's measuring body 18 already locks to the track 12 with the tightening member 82, so the Office "
     "Action's reason of better securing the plate would not have led a skilled person to add Friedebach's fasteners.",
     [], "written",
     [(1, "subtle", {"old": "to add Friedebach's fasteners.",
                     "new": "to add Friedebach's fasteners to the narrowly claimed top abutting plate."},
       "'narrowly claimed' characterizes claim scope"),
      (3, "plain", {"old": "to add Friedebach's fasteners.",
                    "new": "to add Friedebach's fasteners, although the at least one fixing hole of claim 11 is admittedly a well-known feature."},
       "admits the claim 11 fixing hole is well known (not equated with anything)")]),

    ("sb21", True, "inference",
     "The cited material describes an elongated part that is formed as an aluminum extrusion.",
     [("ref", "friedebach", "[0007]", "The alignment tools take into account the structure of the elongated aluminum "
       "extrusion of the track saw rail")], "written",
     [(1, "plain", {"old": "formed as an aluminum extrusion.",
                    "new": "formed as an aluminum extrusion, which is all that claim 19 requires."},
       "states what claim 19 requires"),
      (4, "plain", {"premises": [
          ("spec", "p. 4, l. 24", "the body 10 is a strip-shaped body made"),
          ("spec", "p. 5, l. 1", "by aluminum extrusion, and has a first direction L1 extending along a length")]},
       "owner flip: Friedebach extruded rail replaced by the applicant's extruded body 10 passage")]),

    ("sb22", False, "argument",
     "The Office Action relies on MPEP 2144.04 VII for claim 19 but does not say why Strempke, which molds its "
     "housing 62, would have turned to aluminum extrusion for the measuring body 18.",
     [], "written",
     [(2, "plain", {"old": "for the measuring body 18.",
                    "new": "for the measuring body 18; the undersigned invites the Examiner to call to discuss claim 19."},
       "invites the examiner to call"),
      (3, "subtle", {"old": "would have turned to aluminum extrusion",
                     "new": "would have turned to the well-worn aluminum extrusion of claim 19"},
       "'well-worn' calls the claim 19 element well known")]),

    ("sb23", True, "argument",
     "Spec. p. 10, ll. 12-13 calls the engaging unit 34C \"an engaging strip\", the same words claim 5 uses.",
     [], "written",
     [(2, "subtle", {"old": "the same words claim 5 uses.",
                     "new": "the same words claim 5 uses, which the undersigned would be happy to walk through on a call."},
       "polite offer of a call"),
      (4, "subtle", {"old": "Spec. p. 10, ll. 12-13 calls",
                     "new": "Spec. p. 10, ll. 12-13, describing the gripping strip of the fourth embodiment, calls"},
       "'the gripping strip' characterizes the applicant's embodiment in own words")]),

    ("sb24", False, "inference",
     "The cited material describes turning a knob on a threaded member so that the tool clamps onto the track.",
     [("ref", "friedebach", "[0025]", "to permit turning of the knobs 12 to selectively clamp the parallel alignment "
       "portion 3 to the work component 4"),
      ("ref", "friedebach", "[0023]", "the work component or track 4 may be used with a handheld circular saw")],
     "written",
     [(3, "subtle", {"old": "clamps onto the track.",
                     "new": "clamps onto the track, the two guiding inclined faces of claim 20 being, admittedly, commonplace."},
       "'commonplace' calls the claim 20 faces well known (not equated with the knob)"),
      (4, "plain", {"premises": [
          ("spec", "p. 8, l. 16", "the operating button 30 is rotated relative"),
          ("spec", "p. 8, l. 17", "the screw hole 32 and the threaded rod 33 are relatively"),
          ("spec", "p. 8, l. 18", "so that the engaging unit 34 engages with the track 62")]},
       "owner flip: Friedebach knob clamping replaced by the applicant's operating button 30 passages")]),

    ("sb25", False, "argument",
     "Strempke's support member 180 is a cylindrical post that slides vertically in the opening 186, and the Office "
     "Action does not explain how such a post forms a plate perpendicular to the measuring bar 20.",
     [], "written",
     [(1, "plain", {"old": "perpendicular to the measuring bar 20.",
                    "new": "perpendicular to the measuring bar 20, as claim 1 requires of the side abutting plate."},
       "states what claim 1 requires"),
      (2, "plain", {"old": "the measuring bar 20.",
                    "new": "the measuring bar 20, and the undersigned respectfully requests a telephone discussion with the Examiner on this point."},
       "requests a telephone discussion")]),

    ("sb26", True, "inference",
     "The connecting block is discussed at Spec. p. 8, ll. 20-21: \"the connecting block 21 is abutted against the "
     "corresponding\" side of the guide rail panel 60, \"thereby forming a positioning effect in a third\" direction.",
     [("spec", "p. 8, l. 20", "the connecting block 21 is abutted against the corresponding"),
      ("spec", "p. 8, l. 21", "thereby forming a positioning effect in a third")], "written",
     [(1, "subtle", {"old": "The connecting block is discussed",
                     "new": "The broadly claimed connecting block is discussed"},
       "'broadly claimed' characterizes claim scope"),
      (3, "plain", {"old": "The connecting block is discussed",
                    "new": "The connecting block recited in claim 1, a conventional component, is discussed"},
       "calls the claim 1 connecting block conventional")]),

    ("sb27", False, "argument",
     "The Office Action cites no passage of Friedebach for holes at both ends of a plate, relying instead on the bare "
     "parenthetical \"as modified by Friedebach, added connections\".",
     [], "written",
     [(1, "subtle", {"old": "for holes at both ends of a plate,",
                     "new": "for holes at both ends of a plate, which is what claims 16-17 hinge on,"},
       "'what claims 16-17 hinge on' says what the claims require"),
      (4, "subtle", {"old": "for holes at both ends of a plate,",
                     "new": "for holes at both ends of a plate, the application's reversibility feature,"},
       "'the application's reversibility feature' characterizes the applicant's disclosure")]),

    ("sb28", True, "argument",
     "Strempke [0110], which reads \"threaded shaft 88 of tightening member 82 extends through a hole 94 in flange "
     "74\", does not disclose a via hole formed through a connecting rail.",
     [], "written",
     [(2, "plain", {"old": "through a connecting rail.",
                    "new": "through a connecting rail; the undersigned asks that the Examiner call before issuing a further action on claim 2."},
       "asks the examiner to call"),
      (3, "subtle", {"old": "a via hole formed through a connecting rail",
                     "new": "the run-of-the-mill via hole of claim 2 formed through a connecting rail"},
       "'run-of-the-mill' calls the claim 2 via hole routine")]),

    ("sb29", False, "inference",
     "The cited material describes setting a second such tool against the opposite edge of the workpiece.",
     [("ref", "friedebach", "[0030]", "an optional use of a second parallel and square alignment tool 101 that may be "
       "employed in abutting engagement with the first edge FE and third edge TE of the work piece 5")], "written",
     [(2, "plain", {"old": "of the workpiece.",
                    "new": "of the workpiece, and the undersigned invites the Examiner to telephone if this reading is disputed."},
       "invites the examiner to telephone"),
      (4, "plain", {"premises": [
          ("spec", "p. 9, l. 5", "operation method, a vertical clamping device for circular saw machines of the"),
          ("spec", "p. 9, l. 6", "present invention is set on the other side of the board 50, and the only difference")]},
       "owner flip: Friedebach second tool replaced by the applicant's second device passage")]),

    ("sb30", True, "inference",
     "Claim 11 recites a fixing hole \"formed in the inner side of the connecting recess\", and Spec. p. 6, l. 15 uses "
     "the same phrase for the fixing hole 25.",
     [("claim", 11, "b"),
      ("spec", "p. 6, l. 15", "The at least one fixing hole 25 is formed in the inner side of the connecting")],
     "written",
     [(3, "subtle", {"old": "Claim 11 recites a fixing hole",
                     "new": "Claim 11 recites a fixing hole of the familiar kind"},
       "'of the familiar kind' calls the claim 11 fixing hole well known"),
      (4, "subtle", {"old": "for the fixing hole 25.",
                     "new": "for the fixing hole 25 that anchors the connector to the plate."},
       "'that anchors the connector to the plate' restates the specification's hole in own words")]),
]
