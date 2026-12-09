"""Item source, second supports set: Friedebach (real_19082775), sound items fz1-fz6 with three faults each.

All source passages and t6 shown passages are passages that neither the pilot nor the first set used ([0009]/[0010],
[0016], claims 1-3, 8, 9, 11, 14-17 were the unused material). t2 adds exclusivity the passage does not state; no
dropped-qualifier faults; t7 names Strempke, the matter's other prior-art reference.
"""

M = "real_19082775"

SUPPORTS = [
    ("fz1", M, "friedebach", "claim 9", True,
     "In claim 9 Friedebach has the second arm act as a flipstop that rests against the work piece's second edge, "
     "with the square alignment portion meeting the first edge",
     [("t2", {"old": "act as a flipstop", "new": "act as the tool's only stop"}),
      ("t4", {"old": "rests against the work piece's second edge, with the square alignment portion meeting the first "
                     "edge",
              "new": "rests against the work piece's first edge, with the square alignment portion meeting the second "
                     "edge"}),
      ("t6", {"where": "claim 8"})]),
    ("fz2", M, "friedebach", "[0010]", True,
     "Friedebach's second aspect pairs the alignment tool with a work component and a second alignment tool, which in "
     "turn has its own square alignment portion that attaches to and detaches from the work component, its own "
     "parallel alignment portion that attaches to and detaches from that square portion, and its own track on that "
     "parallel portion",
     [("t3", {"old": "its own track", "new": "its own extruded aluminum track"}),
      ("t5", {"old": "pairs the alignment tool with a work component and a second alignment tool",
              "new": "pairs the alignment tool with a work component and a second alignment tool, so that the rail "
                     "stays parallel over especially long cuts"}),
      ("t7", {"old": "Friedebach's second aspect", "new": "Strempke's second aspect"})]),
    ("fz3", M, "friedebach", "claim 17", False,
     "Claim 17 of Friedebach recites that the first alignment portion and second alignment portion position the work "
     "component parallel to the second edge of the work piece without needing to mark measurements on the work piece",
     [("t2", {"old": "second alignment portion position the work component",
              "new": "second alignment portion are the only parts that position the work component"}),
      ("t5", {"old": "without needing to mark measurements on the work piece",
              "new": "without needing to mark measurements on the work piece, so that successive panels come out "
                     "identical"}),
      ("t7", {"old": "Claim 17 of Friedebach", "new": "Claim 17 of Strempke"})]),
    ("fz4", M, "friedebach", "claim 3", False,
     "Claim 3 of Friedebach recites that the movable arm assembly is adjustable along the track",
     [("t3", {"old": "the movable arm assembly", "new": "the spring-loaded movable arm assembly"}),
      ("t4", {"old": "is adjustable along the track", "new": "is fixed in a single position on the track"}),
      ("t6", {"where": "claim 11"})]),
    ("fz5", M, "friedebach", "[0016]", True,
     "Friedebach presents FIG. 3 as a partly exploded perspective of the parallel alignment portion, a part that can be "
     "attached to and detached from the work component, for instance by mounting it on the square alignment portion, "
     "which is itself detachably mounted on the work component",
     [("t2", {"old": "for instance by mounting it", "new": "and only by mounting it"}),
      ("t4", {"old": "a partly exploded perspective", "new": "a fully assembled perspective"}),
      ("t6", {"where": "claim 2"})]),
    ("fz6", M, "friedebach", "claim 15", False,
     "Claim 15 of Friedebach recites that the first alignment portion and second alignment portion engage the second "
     "edge of the work piece without the second edge being perpendicular to the first edge",
     [("t3", {"old": "engage the second edge", "new": "engage the planed second edge"}),
      ("t5", {"old": "without the second edge being perpendicular to the first edge",
              "new": "without the second edge being perpendicular to the first edge, so that the saw blade does not "
                     "splinter the panel"}),
      ("t7", {"old": "Claim 15 of Friedebach", "new": "Claim 15 of Strempke"})]),
]
