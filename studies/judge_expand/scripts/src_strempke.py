"""Strempke items for the judge expansion (matter real_19082775; other prior art of the matter, for t7: Friedebach).
Written by hand against work/ref_strempke.txt, same construction and fault types as items_src.py (no t1; t2 adds
strength beyond the plain statement). EXTRA adds one fault to each existing Strempke good sx1..sx10; SUPPORTS holds
12 new goods sy1..sy12 (hard alternating True/False) with three faults each; ABSENT holds 2 G, 15 a1, 15 a2, 16 a3.
No pinpoint used in the pilot is used here (check_src.py asserts it).
"""

M1 = "real_19082775"

EXTRA = {
    "sx1": ("t2", {"old": "in the arrangement shown, housing 62", "new": "in every embodiment, housing 62"}),
    "sx2": ("t5", {"old": "from plastic or a composite",
                   "new": "from plastic or a composite so that it resists moisture"}),
    "sx3": ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"}),
    "sx4": ("t2", {"old": "the number read off is the cut width", "new": "the number read off is the only way the system can indicate the cut width"}),  # replaced after check2 (was a dropped hedge)
    "sx5": ("t6", {"where": "[0115]"}),
    "sx6": ("t7", {"old": "Strempke teaches", "new": "Friedebach teaches"}),
    "sx7": ("t6", {"where": "[0141]"}),
    "sx8": ("t3", {"old": "the arms squeeze", "new": "the spring-loaded arms squeeze"}),
    "sx9": ("t2", {"old": "Strempke discloses that support member 180",
                   "new": "Strempke discloses that, in every embodiment, support member 180"}),
    "sx10": ("t5", {"old": "out of the T-slot", "new": "out of the T-slot, so that the track can be cleaned of sawdust"}),
}

SUPPORTS = [
    ("sy1", M1, "strempke", "[0087]", True,
     "Strempke explains that chip strip 40 can be built from two non-metal layers: a hard, stiff upper layer for "
     "strength, and a thinner, softer lower layer whose higher friction grips the workpiece so that it does not shift "
     "while being cut",
     [("t2", {"old": "can be built from", "new": "must always be built from"}),
      ("t4", {"old": "a thinner, softer lower layer", "new": "a thicker, softer lower layer"}),
      ("t6", {"where": "[0086]"})]),
    ("sy2", M1, "strempke", "[0090]", False,
     "Strempke discloses that, in one arrangement, glide strips 44 are formed of a material having a low coefficient "
     "of friction and are adhered to the upper surface of track 12, and that the presence of glide strips 44 helps to "
     "reduce friction between the lower surface of guide 16 of saw 14 and the upper surface of track 12",
     [("t3", {"old": "a material having a low coefficient of friction",
              "new": "a PTFE material having a low coefficient of friction"}),
      ("t5", {"old": "between the lower surface of guide 16 of saw 14 and the upper surface of track 12",
              "new": "between the lower surface of guide 16 of saw 14 and the upper surface of track 12, so that the "
                     "track's surface is protected from scratches"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("sy3", M1, "strempke", "[0094]", True,
     "Strempke describes the saw's guide as the go-between for saw and track: recesses in its underside mate with the "
     "track's raised ridge to keep the saw lined up, its broad underside helps the saw slide smoothly, and it lets the "
     "saw be set on and lifted off the track with ease",
     [("t2", {"old": "recesses in its underside mate", "new": "only recesses, never protrusions, in its underside mate"}),  # replaced after check2
      ("t5", {"old": "lifted off the track with ease",
              "new": "lifted off the track with ease, so that one track can serve several different saws"}),
      ("t7", {"old": "Strempke describes", "new": "Friedebach describes"})]),
    ("sy4", M1, "strempke", "[0110]", False,
     "Strempke discloses that, in the arrangement shown, nut 90 is sized and shaped to slide along the lower, wider, "
     "section of the T-slot of second protrusion 38 while being too large to pull through the upper, narrower, "
     "section, and that, when tightening member 82 is tight, it pulls nut 90 into frictional engagement with the "
     "narrower, upper, section of the T-slot, thereby locking measuring body 18 in place",
     [("t3", {"old": "nut 90 is sized", "new": "brass nut 90 is sized"}),
      ("t4", {"old": "too large to pull through", "new": "small enough to pull through"}),
      ("t6", {"where": "[0109]"})]),
    ("sy5", M1, "strempke", "[0116]", True,
     "Strempke says the bar's T-shaped cross-section, with stepped-in lower corners and shallow recesses top and "
     "bottom, stiffens it much as corrugation stiffens sheet metal, and also helps steer it as it slides in and out of "
     "the housing through a matching opening at the rear",
     [("t2", {"old": "Strempke says the bar's", "new": "Strempke says that in every embodiment the bar's"}),
      ("t4", {"old": "stepped-in lower corners", "new": "stepped-in upper corners"}),
      ("t6", {"where": "[0138]"})]),
    ("sy6", M1, "strempke", "[0120]", False,
     "Strempke discloses that the height of step 112 is approximately the height of measuring bar 20, that step 112 "
     "essentially defines the maximum measurable width of workpiece 22 using measuring body 18, and that, in use, as "
     "the forward end 96 of measuring bar 20 extends forward from step 112 this shortens the measured width of cut of "
     "workpiece 22",
     [("t3", {"old": "the height of step 112 is", "new": "the height of chamfered step 112 is"}),
      ("t5", {"old": "this shortens the measured width of cut of workpiece 22",
              "new": "this shortens the measured width of cut of workpiece 22, so that strips for edge banding can be "
                     "cut"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("sy7", M1, "strempke", "[0136]", True,
     "Strempke describes calibrating the gauge by fixing it to the track, loosening the screw, and pushing the bar all "
     "the way forward until its front end is even with the chip strip's edge; the reference mark should then read "
     "zero, and if it does not, the adjustable member is slid until it does and the screw is retightened, after which "
     "the reading anywhere along the bar gives the cut width",
     [("t2", {"old": "and pushing the bar all the way forward", "new": "and always pushing the bar all the way forward"}),
      ("t5", {"old": "and the screw is retightened",
              "new": "and the screw is retightened so that vibration from the saw cannot shift it"}),
      ("t7", {"old": "Strempke describes", "new": "Friedebach describes"})]),
    ("sy8", M1, "strempke", "[0139]", False,
     "Strempke discloses that, in the arrangement shown, one arm 152 is a generally fixed arm that is relatively "
     "rigidly attached to housing 62 of measuring body 18, the other arm 152 is generally movable and is connected "
     "adjacent its upper end 154 to housing 62 so that its lower end hinges upon that connection, and, when in a "
     "locked position, arms 152 move toward one another thereby compressing upon the sides 104 of measuring bar 20",
     [("t3", {"old": "the other arm 152 is generally movable", "new": "the other, thinner arm 152 is generally movable"}),
      ("t4", {"old": "arms 152 move toward one another", "new": "arms 152 move away from one another"}),
      ("t6", {"where": "[0140]"})]),
    ("sy9", M1, "strempke", "[0144]", True,
     "Strempke places an opening in the housing's outer wall beside the movable arm, between the two arms and reaching "
     "down to the bar, so that the arms can close and open without housing material in the way; as a bonus, the "
     "opening shows the scale a little ahead of the reference mark, giving the user more context on where the bar sits",
     [("t2", {"old": "Strempke places an opening", "new": "Strempke always places an opening"}),
      ("t4", {"old": "a little ahead of the reference mark", "new": "a little behind the reference mark"}),
      ("t6", {"where": "[0157]"})]),
    ("sy10", M1, "strempke", "[0151]", False,
     "Strempke discloses that, in the arrangement shown, collar 194 is a metallic threaded insert that is positioned "
     "in the non-metallic, or plastic or composite, material of housing 62, and that using a metallic collar 194 "
     "provides a greater level of durability and longevity when receiving the metallic threads of the tightening "
     "member as compared to the threads directly engaging the material of housing 62",
     [("t3", {"old": "a metallic threaded insert", "new": "a knurled metallic threaded insert"}),
      ("t5", {"old": "as compared to the threads directly engaging the material of housing 62",
              "new": "as compared to the threads directly engaging the material of housing 62, so that worn threads "
                     "can be replaced by swapping the insert"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("sy11", M1, "strempke", "[0153]", True,
     "Strempke warns that friction alone can sometimes keep the support leg from dropping once its tightener is "
     "loosened, so the user may have to press it down to the bench, perhaps while lifting the back of the gauge "
     "slightly, to counter the gauge's tendency to sag under gravity since it is attached to the track at its front",
     [("t2", {"old": "may have to press it down", "new": "must always press it down"}),
      ("t5", {"old": "press it down to the bench,",
              "new": "press it down to the bench so that the leg can absorb the saw's vibration,"}),
      ("t7", {"old": "Strempke warns", "new": "Friedebach warns"})]),
    ("sy12", M1, "strempke", "[0173]", False,
     "Strempke discloses that a single measuring body 18 may be used and that, in one arrangement, an elongated stop "
     "feature known as a T-stop is positioned at the forward end 96 of measuring bar 20, having an elongated forward "
     "facing surface that extends generally perpendicular to the length of measuring bar 20 and generally parallel to "
     "the cutting edge 28 of track 12, to provide parallel alignment of workpiece 22 to track 12 using only a single "
     "measuring body 18",
     [("t3", {"old": "an elongated stop feature", "new": "an elongated aluminum stop feature"}),
      ("t4", {"old": "generally perpendicular to the length of measuring bar 20 and generally parallel to the cutting "
                     "edge 28",
              "new": "generally parallel to the length of measuring bar 20 and generally perpendicular to the cutting "
                     "edge 28"}),
      ("t6", {"where": "[0154]"})]),
]

ABSENT = [
    # ---------------- G: features of other fields, absent even in other words
    ("st-G11", M1, "strempke", "G", "an autofocus camera module with an image sensor",
     ["autofocus", "camera", "image sensor", "focal"]),
    ("st-G12", M1, "strempke", "G", "single-cell RNA sequencing of cells exposed to genetic perturbations",
     ["rna", "sequencing", "single-cell", "perturbation", "genetic"]),
    # ---------------- a1: disclosed in the same words
    ("st-a1-08", M1, "strempke", "a1", "grip strips formed of a compressible material having a high coefficient of "
     "friction", "grip strips 42 are formed of a compressible material having a high coefficient of friction"),
    ("st-a1-09", M1, "strempke", "a1", "a housing formed of a pair of opposing housing halves that connect to one "
     "another along a seamline", "housing 62 is formed of a pair of opposing housing halves that connect to one another "
     "along a seamline"),
    ("st-a1-10", M1, "strempke", "a1", "locking arms having a generally L-shaped profile",
     "arms 152 have a generally L-shaped profile"),
    ("st-a1-11", M1, "strempke", "a1", "measuring bodies that taper outwardly slightly as they extend downward",
     "measuring bodies 18 taper outwardly slightly as they extend downward"),
    ("st-a1-12", M1, "strempke", "a1", "a fastener that threads into the adjustable member and pulls it upward into "
     "engagement with the housing", "fastener 142 threads into the upper surface 130 of first section 120 of adjustable "
     "member 118 thereby pulling adjustable member 118 upward into engagement with housing 62"),
    ("st-a1-13", M1, "strempke", "a1", "a pointer-arrow on the second section used as the reference point",
     "a point on the second section 122 (such as a pointer-arrow) is used as the reference point 140"),
    ("st-a1-14", M1, "strempke", "a1", "a display that may be back-lit", "the display may be back-lit"),
    ("st-a1-15", M1, "strempke", "a1", "band saws, circular saws, miter saws and table saws as common types of cutting "
     "systems", "band saws, circular saws, miter saws and table saws"),
    ("st-a1-16", M1, "strempke", "a1", "a support member that falls downward under the force of gravity through its "
     "opening", "the support member falls downward under the force of gravity through opening 186"),
    ("st-a1-17", M1, "strempke", "a1", "a track formed of an extruded member", "track 12 is formed of an extruded member"),
    ("st-a1-18", M1, "strempke", "a1", "circular saws having a blade cover that tries to protect the user from "
     "non-cutting portions of the blade", "circular saws generally have a blade cover that at least tries to protect the "
     "user from non-cutting portions of the blade"),
    ("st-a1-19", M1, "strempke", "a1", "measuring bodies having two or more measuring bars connected to one another at "
     "their forward end", "may have two or more measuring bars 20 , that may be connected to one another at their "
     "forward end 96"),
    ("st-a1-20", M1, "strempke", "a1", "the tendency of table saws to kick back material during cutting",
     "they have a tendency to kick-back material during cutting"),
    ("st-a1-21", M1, "strempke", "a1", "a support member with an elongated main body of generally cylindrical shape",
     "support member 180 includes an elongated body or main body 183 , that has a generally cylindrical shape"),
    ("st-a1-22", M1, "strempke", "a1", "a snap feature with a detent at the upper rearward edge of its lower surface",
     "A detent 306 is positioned at upper rearward edge of the lower surface 304"),
    # ---------------- a2: disclosed in other words
    ("st-a2-08", M1, "strempke", "a2", "a raised rib along the middle of the rail's top that fits a matching channel in "
     "the saw's base, so that the saw runs true with its blade next to the cutting edge", ["[0083]"]),
    ("st-a2-09", M1, "strempke", "a2", "a sacrificial plastic edge on the rail that the saw trims on its first pass, so "
     "that it then matches the blade exactly and backs up the board's top face against splintering", ["[0086]"]),
    ("st-a2-10", M1, "strempke", "a2", "a lip at the front of the gauge body that rests on top of the rail and bears "
     "against its back face, locating the body on the rail while letting it slide along", ["[0108]"]),
    ("st-a2-11", M1, "strempke", "a2", "a screw whose tip presses down on the sliding reading piece to pin it once its "
     "reading has been matched to the real cut width", ["[0133]"]),
    ("st-a2-12", M1, "strempke", "a2", "re-zeroing the gauge by backing off the screw, shifting the reading piece fore "
     "or aft, and screwing it down again", ["[0135]"]),
    ("st-a2-13", M1, "strempke", "a2", "a knob-turned screw through the housing whose end bears against the side of the "
     "leg to hold it at the chosen height, and backs off to free it", ["[0149]"]),
    ("st-a2-14", M1, "strempke", "a2", "slackening the clamp knob so that the wedge drops and the movable jaw eases off "
     "the bar until the bar slides freely", ["[0156]"]),
    ("st-a2-15", M1, "strempke", "a2", "turning the clamp knob to tighten, which raises the wedge and pushes the movable "
     "jaw against the bar with steadily increasing pressure until the bar is held firm", ["[0158]"]),
    ("st-a2-16", M1, "strempke", "a2", "once the bar is clamped, the figure at the reading mark equals the distance from "
     "the bar's front tip to the blade-side edge of the strip on the rail", ["[0159]"]),
    ("st-a2-17", M1, "strempke", "a2", "a clip whose faces sit flat under the channel's front lip, against a side wall of the channel and on its floor "
     "when fully seated, with a small bump catching under the rear lip", ["[0167]"]),
    ("st-a2-18", M1, "strempke", "a2", "the drawback that a looped blade, being thin and flexible, gets pushed off line "
     "by the wood grain, spoiling straight cuts", ["[0005]"]),
    ("st-a2-19", M1, "strempke", "a2", "the observation that a blade jutting up out of a table frightens many users and "
     "is genuinely hazardous for beginners", ["[0007]"]),
    ("st-a2-20", M1, "strempke", "a2", "the drawback that a handheld saw whose blade spins upward through the board "
     "splinters the unsupported top face", ["[0011]"]),
    ("st-a2-21", M1, "strempke", "a2", "a saw whose spinning blade swings down on a hinge through a workpiece lying on a "
     "base, and that can also be turned to make angled cuts", ["[0012]"]),
    ("st-a2-22", M1, "strempke", "a2", "an upward-opening channel along the rail's back edge into which fasteners for "
     "attaching accessories, such as the measuring gauges, fit", ["[0084]"]),
    # ---------------- a3: disclosed only by function, or by combining nearby sentences / claims
    ("st-a3-07", M1, "strempke", "a3", "a single fastener that locks the bar when turned one way and releases it when "
     "turned the opposite way", ["claim 4", "claim 5"]),
    ("st-a3-08", M1, "strempke", "a3", "a clamp whose grip on the bar grows the harder its fastener is turned",
     ["[0142]"]),
    ("st-a3-09", M1, "strempke", "a3", "a wedge that can lock the bar either by bearing on it directly or by acting "
     "through some intermediate part", ["claim 6", "claim 7"]),
    ("st-a3-10", M1, "strempke", "a3", "a rip-width gauge body claimed by itself, apart from any track, that is made to "
     "fasten onto a track", ["claim 40"]),
    ("st-a3-11", M1, "strempke", "a3", "a gauge body held on the rail by a tight friction fit of a clip in the rail's "
     "channel, for quick and secure attachment", ["[0165]", "[0168]"]),
    ("st-a3-12", M1, "strempke", "a3", "measuring the cut width from the outer edge of the plastic strip that the saw "
     "trims to the blade", ["[0088]", "[0086]"]),
    ("st-a3-13", M1, "strempke", "a3", "a cutting guide that lets one woodworker make the cuts alone, with no assistant",
     ["[0051]", "[0175]"]),
    ("st-a3-14", M1, "strempke", "a3", "making long straight rip cuts in narrow boards", ["[0021]", "[0022]"]),
    ("st-a3-15", M1, "strempke", "a3", "projections under the gauge body's front lip that ride in the rail's channel to "
     "keep the body lined up with the rail while still letting it slide", ["[0109]", "[0112]"]),
    ("st-a3-16", M1, "strempke", "a3", "a guide that can be packed down small for storage", ["[0037]", "[0175]"]),
    ("st-a3-17", M1, "strempke", "a3", "a rail whose underside grips the board right at the line of cut, so the piece "
     "is held against shifting while it is sawn", ["[0087]"]),
    ("st-a3-18", M1, "strempke", "a3", "turning a knob to draw a tapered block up into the gauge body, which forces a "
     "movable arm toward a fixed arm", ["[0141]", "[0140]"]),
    ("st-a3-19", M1, "strempke", "a3", "a low-friction surface on top of the rail that makes the saw easier to push "
     "along it", ["[0090]"]),
    ("st-a3-20", M1, "strempke", "a3", "a saw where the whole board must be pushed past a fixed upward-pointing blade, "
     "which makes big panels awkward and risky to cut", ["[0006]", "[0009]"]),
    ("st-a3-21", M1, "strempke", "a3", "a hollow underside braced by a lattice of ribs, so that the housing is stiff "
     "while using little material", ["[0100]"]),
    ("st-a3-22", M1, "strempke", "a3", "an input that lets the user change the system of measurement shown, for example "
     "to metric", ["[0171]"]),
]
