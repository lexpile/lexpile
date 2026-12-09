"""Item source: Friedebach (real_19082775) and Wang (real_18411942) additions to items_src.py (ET1 writer, 8 Dec 2026).

EXTRA adds one fault to existing sound items fx1-fx6 and wx1-wx4. SUPPORTS adds four Friedebach sound items fy1-fy4
(fy1, fy3 hard) with three faults each. ABSENT adds 44 Friedebach items (8 G, 12 a1, 12 a2, 12 a3) whose features and
disclosing passages avoid the pilot's ([0006], [0023]-[0031], claim 5, claim 10). Same formats as items_src.py; no
dropped-qualifier faults; t2 adds strength or exclusivity the passage does not state.
"""

M1, M3 = "real_19082775", "real_18411942"

EXTRA = {
    "fx1": ("t3", {"old": "the elongated aluminum extrusion", "new": "the elongated anodized aluminum extrusion"}),
    "fx2": ("t7", {"old": "Friedebach observes", "new": "Strempke observes"}),
    "fx3": ("t2", {"old": "and engages the retention element to clamp",
                   "new": "and is the only element that engages the retention element to clamp"}),
    "fx4": ("t6", {"where": "[0021]"}),
    "fx5": ("t7", {"old": "Friedebach claims", "new": "Strempke claims"}),
    "fx6": ("t5", {"old": "without measuring and marking each one",
                   "new": "without measuring and marking each one, so that less sheet material is wasted"}),
    "wx1": ("t5", {"old": "by different portions",
                   "new": "by different portions, so that the blade does not tilt as it slides"}),
    "wx2": ("t4", {"old": "both reaching toward the first blade", "new": "both reaching away from the first blade"}),
    "wx3": ("t3", {"old": "a first window edge", "new": "a curved first window edge"}),
    "wx4": ("t6", {"where": "claim 2"}),
}

SUPPORTS = [
    ("fy1", M1, "friedebach", "[0004]", True,
     "Friedebach notes that, with existing methods, when a panel is not known to have square edges the user must first "
     "make a squaring cut and then, in separate extra steps, either mark the cutline by hand or use another known way of "
     "making a parallel cut, and that doing the two cuts in the opposite order gains nothing in accuracy or efficiency",
     [("t2", {"old": "use another known way of making a parallel cut",
              "new": "use the only other known way of making a parallel cut"}),
      ("t4", {"old": "gains nothing in accuracy or efficiency", "new": "improves both accuracy and efficiency"}),
      ("t6", {"where": "[0005]"})]),
    ("fy2", M1, "friedebach", "[0003]", False,
     "Friedebach discloses that, within existing prior art, in a first step one must manually mark the intended cutline "
     "by measuring from the second edge and placing a mark on the work piece at the location of the intended cut or "
     "routing, and in a second step a work component, such as a track saw rail, must be placed along the first edge and "
     "moved to be aligned with the mark on the work piece",
     [("t3", {"old": "placing a mark on the work piece", "new": "placing a pencil mark on the work piece"}),
      ("t5", {"old": "moved to be aligned with the mark on the work piece",
              "new": "moved to be aligned with the mark on the work piece, so that the blade cuts on the waste side of "
                     "the line"}),
      ("t7", {"old": "Friedebach discloses", "new": "Strempke discloses"})]),
    ("fy3", M1, "friedebach", "[0002]", True,
     "Friedebach observes that tools, fixtures and guides are often aligned and joined through channels such as "
     "T-slots, which works for many uses but falls short when the connection has to be precise and sturdy, and that a "
     "common shortcoming is tools that help with only one of the two alignments needed, squaring the cut to one edge or "
     "keeping it parallel to a second edge at right angles to the first",
     [("t2", {"old": "are often aligned and joined", "new": "are always aligned and joined"}),
      ("t5", {"old": "has to be precise and sturdy",
              "new": "has to be precise and sturdy, because the slots wear and let the parts shift"}),
      ("t7", {"old": "Friedebach observes", "new": "Strempke observes"})]),
    ("fy4", M1, "friedebach", "[0018]", False,
     "Friedebach discloses that FIG. 5 shows two parallel and square alignment tools removably connected to a track saw "
     "rail to assist in retaining parallelism for cuts over greater lengths, the first tool having its square alignment "
     "portion abutting a first edge of the work piece and its parallel alignment portion abutting a second edge, and the "
     "second tool having its square alignment portion abutting a third edge, opposed to the first edge, and its parallel "
     "alignment portion abutting the second edge",
     [("t3", {"old": "removably connected to a track saw rail", "new": "removably connected to a steel track saw rail"}),
      ("t4", {"old": "opposed to the first edge", "new": "opposed to the second edge"}),
      ("t6", {"where": "[0014]"})]),
]

ABSENT = [
    # ---------------- G: features from other fields, not disclosed in any words
    ("fr2-G01", M1, "friedebach", "G", "a convolutional neural network that classifies biopsy images",
     ["convolution", "neural", "biopsy"]),
    ("fr2-G02", M1, "friedebach", "G", "a hazard ratio from a Kaplan-Meier survival analysis",
     ["hazard", "kaplan", "survival"]),
    ("fr2-G03", M1, "friedebach", "G", "gene expression values inferred from a histology image",
     ["gene expression", "histolog", "genomic"]),
    ("fr2-G04", M1, "friedebach", "G", "a phenomic embedding of a cell image produced by an image encoder",
     ["phenomic", "embedding", "encoder"]),
    ("fr2-G05", M1, "friedebach", "G", "a camera iris diaphragm with overlapping blades in front of a lens",
     ["iris", "diaphragm", "camera", "lens"]),
    ("fr2-G06", M1, "friedebach", "G", "an ovarian cancer patient's response to platinum chemotherapy",
     ["ovarian", "platinum", "patient", "chemotherap"]),
    ("fr2-G07", M1, "friedebach", "G", "principal component analysis that reduces the dimensionality of feature vectors",
     ["principal component", "dimensionality", "dimension reduction", "feature vector", "pca"]),
    ("fr2-G08", M1, "friedebach", "G", "a cell painting assay imaging cells exposed to a small-molecule perturbation",
     ["cell painting", "perturbation", "microscop", "molecule"]),
    # ---------------- a1: disclosed in the same words
    ("fr2-a1-01", M1, "friedebach", "a1", "a square alignment portion configured to be removably connected to the work "
     "component", "a square alignment portion that is configured to be removably connected to the work component"),
    ("fr2-a1-02", M1, "friedebach", "a1", "a parallel alignment portion configured to be removably connected to the "
     "square alignment portion",
     "a parallel alignment portion that is configured to be removably connected to the square alignment portion"),
    ("fr2-a1-03", M1, "friedebach", "a1", "a movable arm assembly that is adjustable along the track",
     "the movable arm assembly is adjustable along the track"),
    ("fr2-a1-04", M1, "friedebach", "a1", "a second arm that is pivotable relative to the first arm",
     "with the second arm being pivotable relative to the first arm"),
    ("fr2-a1-05", M1, "friedebach", "a1", "Computer Numerical Controlled machine tools",
     "Computer Numerical Controlled machine tools"),
    ("fr2-a1-06", M1, "friedebach", "a1", "channels in the form of T-shaped slots for connecting elements of tools",
     "channels, such as in the form of T-shaped slots"),
    ("fr2-a1-07", M1, "friedebach", "a1", "a parallel alignment portion that includes a track",
     "the parallel alignment portion includes a track"),
    ("fr2-a1-08", M1, "friedebach", "a1", "cutting or routing flat sheet materials to common square or rectangular shapes",
     "flat sheet materials to common square or rectangular shapes"),
    ("fr2-a1-09", M1, "friedebach", "a1", "an incorporation by reference of U.S. patent application Ser. No. 15/748,089",
     "Ser. No. 15/748,089"),  # lead's sub-session: replaced a phrase from [0024] (a pilot pinpoint)
    ("fr2-a1-10", M1, "friedebach", "a1", "a work piece that is a wood panel",
     "a work piece, such as a wood panel"),  # lead's sub-session: replaced a phrase from [0023] (a pilot pinpoint)
    ("fr2-a1-11", M1, "friedebach", "a1", "drawings that are not to scale", "the drawings are not to scale"),
    ("fr2-a1-12", M1, "friedebach", "a1", "operations performed with portable power or hand tools",
     "portable power or hand tools"),
    # ---------------- a2: disclosed in other words
    ("fr2-a2-01", M1, "friedebach", "a2", "a fixture joined to a working tool so that it acts as an exact gauge or guide",
     ["[0001]"]),
    ("fr2-a2-02", M1, "friedebach", "a2", "a groove of T-shaped cross-section in the rail in which the repositionable "
     "arm unit slides", ["claim 4"]),
    ("fr2-a2-03", M1, "friedebach", "a2", "in building furniture such as cupboards, the parts matching one another "
     "mattering more than their hitting an exact size", ["[0008]"]),
    ("fr2-a2-04", M1, "friedebach", "a2", "a definition under which the words \"a\", \"an\" and \"the\" also cover more "
     "than one", ["[0020]"]),
    ("fr2-a2-05", M1, "friedebach", "a2", "identical parts carrying identical reference numbers across the figures",
     ["[0013]"]),
    ("fr2-a2-06", M1, "friedebach", "a2", "a risk that the guide is accidentally shifted away from the marked line after "
     "it has been positioned", ["[0004]"]),
    ("fr2-a2-07", M1, "friedebach", "a2", "mating faces that may be a single wide plane or as few as two separated, "
     "lined-up contact features that may be flat, rounded or sharp", ["[0022]"]),
    ("fr2-a2-08", M1, "friedebach", "a2", "fasteners drawn without their threads so that the figures stay simple",
     ["[0032]"]),
    ("fr2-a2-09", M1, "friedebach", "a2", "laying out a cut by measuring from one edge of the board and marking where the "
     "cut is to go", ["[0003]"]),
    ("fr2-a2-10", M1, "friedebach", "a2", "a guide rail, with the tool fitted near one of its ends, lying on top of a "
     "wooden board", ["[0014]"]),
    ("fr2-a2-11", M1, "friedebach", "a2", "an acknowledgement that not every possible arrangement of the tool is "
     "illustrated", ["[0021]"]),
    ("fr2-a2-12", M1, "friedebach", "a2", "a statement that both the summary and the detailed description are "
     "illustrative only and do not limit what is claimed", ["[0012]"]),
    # ---------------- a3: disclosed only by function or by combining nearby sentences
    ("fr2-a3-01", M1, "friedebach", "a3", "connecting the alignment parts accurately enough that no separate measuring "
     "instrument is needed to check that they line up", ["[0011]"]),
    ("fr2-a3-02", M1, "friedebach", "a3", "joining the parts by pressing matching reference faces together instead of "
     "relying on slot-type connections as earlier tools did", ["[0002]", "[0011]"]),
    ("fr2-a3-03", M1, "friedebach", "a3", "giving users of hand-held power tools repeatability and speed approaching "
     "those of industrial machines", ["[0008]"]),
    ("fr2-a3-04", M1, "friedebach", "a3", "using a squaring tool described in an earlier patent application to set the "
     "guide rail at a right angle to the panel's edge", ["[0003]"]),
    ("fr2-a3-05", M1, "friedebach", "a3", "having to make a squaring cut first when a panel's corners are not known to be "
     "right angles", ["[0004]"]),
    ("fr2-a3-06", M1, "friedebach", "a3", "fastening the guide rail to a bench or a panel by means of features of its "
     "profile", ["[0007]"]),
    ("fr2-a3-07", M1, "friedebach", "a3", "leaving out of the drawings mechanical details that a skilled person could "
     "work out", ["[0019]"]),
    ("fr2-a3-08", M1, "friedebach", "a3", "exploded views of both the complete tool and its parallel-guiding section",
     ["[0015]", "[0017]"]),
    ("fr2-a3-09", M1, "friedebach", "a3", "choosing the parts' materials, shapes and sizes to suit a particular user's "
     "needs", ["[0032]"]),
    ("fr2-a3-10", M1, "friedebach", "a3", "using the tool to set up a router as well as a saw", ["abstract", "[0002]"]),
    ("fr2-a3-11", M1, "friedebach", "a3", "a guide set-up that may be left attached for a short time or for a longer "
     "period", ["[0001]"]),
    ("fr2-a3-12", M1, "friedebach", "a3", "a design that may achieve only some of the stated advantages, depending on the "
     "particular design chosen", ["[0032]"]),
]
