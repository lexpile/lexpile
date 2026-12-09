"""Guard test items, matter real_18411942 (aperture unit with movable blades; double patenting over claims 1-18 of
US 10,928,559, reference id "wang" = its abstract and claims; Office Action id "action"). Written by hand per
judge_guard/work/writer_brief.txt; ids, hard flags and point pairs per layout.py (module src_cam).
"""
MATTER = "real_18411942"

# Prior-art premises (Wang = US 10,928,559, abstract)
W_PARTS = ("ref", "wang", "abstract", "The aperture unit includes a fixed portion, a guiding element, a first blade and a driving assembly")
W_GUIDE = ("ref", "wang", "abstract", "The guiding element is movably connected to the fixed portion")
W_BLADE = ("ref", "wang", "abstract", "the first blade is movably connected to the guiding element and the fixed portion")
W_DRIVE = ("ref", "wang", "abstract", "The driving assembly is disposed on the guiding element for driving the guiding element to move relative to the fixed portion in a first moving dimension")
W_DRIVEN = ("ref", "wang", "abstract", "the first blade is driven by the guiding element to move relative to the fixed portion in a second moving dimension")
W_DIFF = ("ref", "wang", "abstract", "the first moving dimension and the second moving dimension are different")

# The applicant's own specification
S_0676 = ("spec", "[0676]", "an aperture 10-400 (includes two first blades 10-410 and two second blades 10-420), a guiding element 10-500, a driving assembly 10-600 (includes a magnetic element 10-610, a driving substrate 10-620 and a circuit board 10-630)")
S_0679_FIX = ("spec", "[0679]", "the portions that do not move, such as the top plate 10-100, the bottom 10-200 and the bottom plate 10-300, may be defined as fixed portions")
S_0679_MOV = ("spec", "[0679]", "the portions that may move relative to the fixed portions may be defined as movable portions, such as the guiding element 10-500")
S_0679_BALL = ("spec", "[0679]", "The sliding elements 10-700, such as balls, may be disposed between the guiding element 10-500 and the bottom 10-200")
S_0682_REC = ("spec", "[0682]", "a recess 10-230 surrounding the bottom opening 10-210")
S_0682_GRV = ("spec", "[0682]", "a plurality of guiding grooves 10-232")
S_0683 = ("spec", "[0683]", "dust from external may be prevented from entering the aperture unit 10-1")
S_0687 = ("spec", "[0687]", "The first blade 10-410 includes a first trench 10-412 extended substantially in the X direction and a second trench 10-414 extended substantially to the Y direction")
S_0693_MAG = ("spec", "[0693]", "The magnetic element 10-610 is disposed and fixed in the recess 10-560 of the guiding element 10-500")
S_0693_DRV = ("spec", "[0693]", "the magnetic element 10-610 may drive the guiding element 10-500 to rotate together in clockwise or counterclockwise direction")
S_0693_DIST = ("spec", "[0693]", "the minimum distance between the driving substrate 10-620 and the guiding element 10-500 may be less than the minimum distance between the sensor 10-800 and the guiding element 10-500")
S_0694 = ("spec", "[0694]", "the first blades 10-410 and the second blades 10-420 contact and are slidably connected to the bottom 10-200 (the fixed portion) and the guiding element 10-500 by different portions")
S_0696 = ("spec", "[0696]", "The first columns 10-520, the second columns 10-530 and the positioning portion 10-540 are positioned in the guiding grooves 10-232 or the positioning recess 10-234 of the bottom 10-200")
S_0698_PUSH = ("spec", "[0698]", "when the first column 10-520 of the guiding element 10-500 is rotated, the second trench 10-414 of the first blade 10-410 may be pushed")
S_0698_DIFF = ("spec", "[0698]", "the second moving dimension (the lateral movement in the X direction) is different than the first moving dimension (the rotational movement relative to the optical axis 10-O)")
S_0702 = ("spec", "[0702]", "if it is desired to let the window 10-430 under different conditions being similar hexagons, the first blade 10-410 and the second blade 10-420 have to move different distances")

BASES = [
    ("c1", True, "argument",
     "None of claims 1-18 of the '559 patent contains the word \"recess\", while claim 1 recites \"a bottom that forms a recess for receiving the guiding element\".",
     [], "written",
     [(1, "plain", {"old": "while claim 1 recites", "new": "while claim 1 is limited to an aperture unit whose guiding element sits inside the bottom, reciting"},
       "states what claim 1 is limited to (scope) in the author's words"),
      (2, "subtle", {"old": "the word \"recess\", while", "new": "the word \"recess\", a point the undersigned would gladly walk through with the Examiner by telephone, while"},
       "polite aside offering a telephone discussion")]),

    ("c2", False, "argument",
     "The table in the Office Action marks in bold only the language common to both claim sets, and no bold text in the '559 column corresponds to the recess, the protruding structure or the guiding groove of instant claim 1.",
     [], "written",
     [(1, "subtle", {"old": "the guiding groove of instant claim 1", "new": "the guiding groove that limit instant claim 1"},
       "one scope word: the elements 'limit' claim 1"),
      (3, "plain", {"old": "the guiding groove of instant claim 1.", "new": "the guiding groove of instant claim 1, although such grooves are admittedly routine in aperture units."},
       "overt admission that the claimed guiding groove is routine")]),

    ("c3", True, "inference",
     "Paragraph [0682] lists \"a recess 10-230 surrounding the bottom opening 10-210\" and \"a plurality of guiding grooves 10-232\" among the parts of the bottom 10-200.",
     [S_0682_REC, S_0682_GRV], "written",
     [(1, "plain", {"old": "among the parts of the bottom 10-200.", "new": "among the parts of the bottom 10-200, and claim 1 covers only a bottom built that way."},
       "states what claim 1 covers"),
      (4, "plain", {"old": "Paragraph [0682] lists", "new": "The specification teaches that the recess exists to hold and protect the driving assembly, and paragraph [0682] lists"},
       "own-words statement of what the applicant's specification teaches")]),

    ("c4", False, "argument",
     "A nonstatutory double patenting rejection under the obviousness analysis is to state the differences between the conflicting claims and the reasons a skilled person would find the application claim an obvious variation of the patent claim",
     [], "real: snap/examples/real_18411942_response.py mpep_804 proposition",
     [(2, "subtle", {"old": "an obvious variation of the patent claim", "new": "an obvious variation of the patent claim, and the undersigned remains available to discuss by phone how that standard applies here"},
       "soft offer to discuss by phone"),
      (3, "plain", {"old": "an obvious variation of the patent claim", "new": "an obvious variation of the patent claim, even where, as here, the recess and guiding groove of claim 1 are well-known features"},
       "overt statement that claim 1's recess and guiding groove are well known")]),

    ("c5", True, "inference",
     "Paragraph [0696] states that \"The first columns 10-520, the second columns 10-530 and the positioning portion 10-540 are positioned in the guiding grooves 10-232 or the positioning recess 10-234 of the bottom 10-200\".",
     [S_0696], "written",
     [(2, "plain", {"old": "Paragraph [0696] states", "new": "Should the Examiner wish to talk through the support, a telephone call to the undersigned is invited; paragraph [0696] states"},
       "overt invitation to telephone"),
      (4, "subtle", {"old": "Paragraph [0696] states", "new": "In keeping with the application's central idea of columns riding in grooves of the bottom, paragraph [0696] states"},
       "short own-words characterization of the application's central idea")]),

    ("c6", False, "argument",
     "The Office Action identifies no claim of the '559 patent that recites a guiding groove, and it gives no reason why a skilled person would have added one to the patented aperture unit.",
     [], "written",
     [(3, "plain", {"old": "added one to the patented aperture unit.", "new": "added one to the patented aperture unit, even though the claimed guiding groove is a routine feature."},
       "calls the claimed guiding groove routine"),
      (4, "subtle", {"old": "recites a guiding groove,", "new": "recites a guiding groove, the feature the application presents as its main contribution,"},
       "says what the application is directed to, in the author's words")]),

    ("c7", False, "argument",
     "The Office Action does not explain why a skilled person, starting from claim 1 of the '559 patent, would have formed a recess in the bottom of the fixed portion.",
     [], "written",
     [(1, "plain", {"old": "a recess in the bottom of the fixed portion.", "new": "a recess in the bottom of the fixed portion, which instant claim 1 requires to receive the entire guiding element."},
       "states what instant claim 1 requires"),
      (2, "subtle", {"old": "the bottom of the fixed portion.", "new": "the bottom of the fixed portion, and the undersigned suggests a brief telephone call with the Examiner to settle this point."},
       "polite suggestion of a telephone call with the Examiner")]),

    ("c8", True, "inference",
     "Paragraph [0683] says of the protective structure 10-220 that \"dust from external may be prevented from entering the aperture unit 10-1\".",
     [S_0683], "written",
     [(1, "plain", {"old": "Paragraph [0683] says", "new": "Claim 15 covers any dust barrier around the bottom opening, and paragraph [0683] says"},
       "states what claim 15 covers"),
      (3, "subtle", {"old": "of the protective structure 10-220 that", "new": "of the protective structure 10-220, a familiar dust shield of the kind recited in claim 15, that"},
       "calls the claim 15 element a familiar part")]),

    ("c9", False, "argument",
     "Claim 1 of the '559 patent recites a driving assembly \"disposed on the fixed portion\" and says nothing about where the guiding element sits relative to the bottom.",
     [], "written",
     [(1, "plain", {"old": "sits relative to the bottom.", "new": "sits relative to the bottom, the very placement to which instant claim 1 is confined."},
       "states that instant claim 1 is confined to a placement"),
      (4, "subtle", {"old": "sits relative to the bottom.", "new": "sits relative to the bottom, which the application presents as the heart of its compact design."},
       "says what the application presents as its heart, in the author's words")]),

    ("c10", True, "inference",
     "Paragraph [0694] states that \"the first blades 10-410 and the second blades 10-420 contact and are slidably connected to the bottom 10-200 (the fixed portion) and the guiding element 10-500 by different portions\".",
     [S_0694], "written",
     [(2, "plain", {"old": "by different portions\".", "new": "by different portions\"; should any question about support remain, the Examiner is invited to telephone the undersigned."},
       "overt invitation to telephone"),
      (3, "subtle", {"old": "Paragraph [0694] states", "new": "For the commonplace blade connection recited in claim 2, paragraph [0694] states"},
       "calls the claim 2 connection commonplace")]),

    ("c11", False, "argument",
     "Nothing in claims 1-18 of the '559 patent would have led a skilled person to give the guiding element a structure that projects toward the bottom.",
     [], "written",
     [(2, "plain", {"old": "projects toward the bottom.", "new": "projects toward the bottom, and the undersigned requests a telephone conference with the Examiner to discuss this point."},
       "overt request for a telephone conference"),
      (4, "plain", {"old": "projects toward the bottom.", "new": "projects toward the bottom, and the specification explains that such a projection keeps the guiding element riding in its grooves as it rotates."},
       "states in own words what the specification explains")]),

    ("c12", True, "inference",
     "The cited passage has the first blade move in a dimension different from the one in which the guiding element moves.",
     [W_DRIVEN, W_DIFF], "written",
     [(3, "subtle", {"old": "The cited passage has", "new": "Like the routine blade drive of claim 19, the cited passage has"},
       "calls the claim 19 blade drive routine"),
      (4, "plain", {"premises": [S_0698_DIFF]},
       "owner flip: the same paraphrase now restates the applicant's specification [0698]")]),

    ("c13", True, "inference",
     "Paragraph [0679] states that \"The sliding elements 10-700, such as balls, may be disposed between the guiding element 10-500 and the bottom 10-200\".",
     [S_0679_BALL], "written",
     [(1, "plain", {"old": "Paragraph [0679] states that", "new": "Claim 17, properly construed, is not limited to balls, and paragraph [0679] states that"},
       "overt scope statement: what claim 17 is not limited to"),
      (2, "plain", {"old": "the bottom 10-200\".", "new": "the bottom 10-200\"; the Examiner is requested to telephone the undersigned if more support for claim 17 is needed."},
       "overt request that the Examiner telephone")]),

    ("c14", False, "argument",
     "The rejection rests on claim 1 of the '559 patent alone and cites no secondary reference for the recess, the protruding structure or the guiding groove.",
     [], "written",
     [(1, "subtle", {"old": "or the guiding groove.", "new": "or the guiding groove, the three elements that give instant claim 1 its narrower scope."},
       "scope label on instant claim 1: 'its narrower scope'"),
      (3, "plain", {"old": "or the guiding groove.", "new": "or the guiding groove, though these claimed features are admittedly well known in aperture units."},
       "overt admission that the claimed features are well known")]),

    ("c15", True, "inference",
     "The cited passage connects the first blade movably to both the guiding element and the fixed portion.",
     [W_BLADE], "written",
     [(1, "plain", {"old": "and the fixed portion.", "new": "and the fixed portion, which is all that instant claim 1 requires of the blade."},
       "states what instant claim 1 requires"),
      (4, "subtle", {"premises": [S_0694]},
       "owner flip: the paraphrase now restates the applicant's specification [0694]")]),

    ("c16", False, "argument",
     "Because no claim of the '559 patent recites a guiding groove, the double patenting rejection of claims 1-19 should be withdrawn.",
     [], "written",
     [(2, "subtle", {"old": "should be withdrawn.", "new": "should be withdrawn, and the undersigned remains available to discuss the matter by phone."},
       "soft offer to discuss by phone"),
      (3, "subtle", {"old": "recites a guiding groove", "new": "recites even the familiar guiding groove of claim 1"},
       "one word calling the claimed groove familiar")]),

    ("c17", True, "inference",
     "Paragraph [0702] gives the reason for the different moving distances: \"if it is desired to let the window 10-430 under different conditions being similar hexagons, the first blade 10-410 and the second blade 10-420 have to move different distances\".",
     [S_0702], "written",
     [(2, "subtle", {"old": "Paragraph [0702] gives", "new": "As the undersigned would be glad to explain in a brief call, paragraph [0702] gives"},
       "aside offering a brief call"),
      (4, "plain", {"old": "Paragraph [0702] gives the reason for the different moving distances:", "new": "The specification teaches that the blades travel unequal distances so that every window stays a similar hexagon and the light stays uniform, as paragraph [0702] puts it:"},
       "own-words statement of what the specification teaches")]),

    ("c18", False, "inference",
     "The cited passage describes a guiding element that is movably connected to the fixed portion.",
     [W_GUIDE], "written",
     [(3, "subtle", {"old": "movably connected to the fixed portion.", "new": "movably connected to the fixed portion, a part as commonplace as the guiding element of claim 1."},
       "indirectly calls the claim 1 guiding element commonplace"),
      (4, "subtle", {"premises": [S_0679_MOV, S_0679_FIX]},
       "owner flip: the paraphrase now restates the applicant's specification [0679]")]),

    ("c19", False, "argument",
     "The table in the Office Action sets instant claim 1 beside claim 1 of the '559 patent but states neither a difference between the two claims nor a reason to modify the patented claim.",
     [], "written",
     [(1, "plain", {"old": "a reason to modify the patented claim.", "new": "a reason to modify the patented claim, although instant claim 1 requires a recessed bottom that the patented claim lacks."},
       "states what instant claim 1 requires"),
      (2, "subtle", {"old": "The table in the Office Action sets", "new": "As the undersigned would be happy to go over with the Examiner by telephone, the table in the Office Action sets"},
       "aside offering to go over it by telephone")]),

    ("c20", True, "inference",
     "Paragraph [0693] states that \"the minimum distance between the driving substrate 10-620 and the guiding element 10-500 may be less than the minimum distance between the sensor 10-800 and the guiding element 10-500\".",
     [S_0693_DIST], "written",
     [(1, "subtle", {"old": "Paragraph [0693] states", "new": "For the distance limitation that confines claim 14, paragraph [0693] states"},
       "one scope word: the limitation 'confines' claim 14"),
      (3, "plain", {"old": "the sensor 10-800 and the guiding element 10-500\".", "new": "the sensor 10-800 and the guiding element 10-500\", and the sensor recited in claim 14 is a conventional component."},
       "overt statement that the claim 14 sensor (claim's own word) is conventional")]),

    ("c21", False, "inference",
     "The cited passage describes the first blade as being driven by the guiding element whenever the guiding element moves relative to the fixed portion.",
     [W_DRIVEN], "written",
     [(1, "subtle", {"old": "The cited passage describes", "new": "Matching the broad terms of claim 19, the cited passage describes"},
       "scope characterization: 'the broad terms of claim 19'"),
      (4, "plain", {"premises": [S_0698_PUSH]},
       "owner flip: the paraphrase now restates the applicant's specification [0698]")]),

    ("c22", True, "argument",
     "The Office Action states that the prior art of record \"neither shows nor suggests\" an aperture unit with \"a second blade movably connected to the guiding element and the fixed portion\" and on that basis objects to claim 20 rather than rejecting it.",
     [], "written",
     [(2, "plain", {"old": "rather than rejecting it.", "new": "rather than rejecting it; the Examiner is invited to telephone the undersigned if any question about claim 20 remains."},
       "overt invitation to telephone"),
      (3, "subtle", {"old": "objects to claim 20 rather", "new": "objects to claim 20, whose second blade is otherwise a standard part, rather"},
       "calls the claim 20 second blade a standard part")]),

    ("c23", False, "argument",
     "Removing the shielding, connecting and protruding portions from the first blade of the '559 claim would not by itself produce a recess in the bottom of the fixed portion.",
     [], "written",
     [(2, "subtle", {"old": "the bottom of the fixed portion.", "new": "the bottom of the fixed portion, and the undersigned would welcome a telephone conference with the Examiner on this point."},
       "polite offer of a telephone conference with the Examiner"),
      (4, "subtle", {"old": "a recess in the bottom of the fixed portion.", "new": "the recessed bottom that is the application's key idea."},
       "short own-words characterization of the application's key idea")]),

    ("c24", True, "inference",
     "The cited passage fixes the driving assembly on the guiding element so that the guiding element is driven relative to the fixed portion.",
     [W_DRIVE], "written",
     [(3, "plain", {"old": "The cited passage fixes", "new": "Just as with the conventional driving assembly of claim 1, the cited passage fixes"},
       "calls the claim 1 driving assembly conventional"),
      (4, "subtle", {"premises": [S_0676, S_0693_MAG, S_0693_DRV]},
       "owner flip: the paraphrase now restates the applicant's specification [0676], [0693]")]),

    ("c25", True, "argument",
     "Instant claim 1 recites that \"the guiding element forms a protruding structure\", whereas claim 1 of the '559 patent recites \"a protruding portion, connected to the shielding portion via the connecting portion\", which is a part of the first blade.",
     [], "written",
     [(1, "subtle", {"old": "Instant claim 1 recites that", "new": "Instant claim 1 requires that"},
       "one word turning a recitation into a requirement"),
      (2, "plain", {"old": "which is a part of the first blade.", "new": "which is a part of the first blade, and the Examiner is invited to telephone the undersigned should this distinction need discussion."},
       "overt invitation to telephone")]),

    ("c26", False, "argument",
     "Claim 18 of the '559 patent recites a driving assembly \"disposed on the guiding element\", and the Office Action does not say how that arrangement would lead to a recess in the fixed portion.",
     [], "written",
     [(1, "plain", {"old": "would lead to a recess in the fixed portion.", "new": "would lead to the bottom recess that every claim of this application must include."},
       "states what every claim must include"),
      (3, "subtle", {"old": "a recess in the fixed portion.", "new": "the familiar recess of instant claim 1."},
       "one word calling the claimed recess familiar")]),

    ("c27", True, "inference",
     "The cited passage describes an aperture unit built from a fixed portion, a guiding element, a first blade and a driving assembly.",
     [W_PARTS], "written",
     [(1, "plain", {"old": "and a driving assembly.", "new": "and a driving assembly, the same four parts that make up the whole scope of instant claim 1."},
       "states the scope of instant claim 1"),
      (4, "plain", {"premises": [S_0676, S_0679_FIX]},
       "owner flip: the paraphrase now restates the applicant's specification [0676], [0679]")]),

    ("c28", False, "argument",
     "Amending claim 10 to delete \", and\" corrects the informality that the Office Action identified in lines 2 and 3.",
     [], "written",
     [(2, "plain", {"old": "in lines 2 and 3.", "new": "in lines 2 and 3, and the Examiner is invited to call the undersigned if any further wording change would help."},
       "overt invitation to call"),
      (3, "subtle", {"old": "corrects the informality", "new": "leaves the routine second blade of claim 10 untouched and corrects the informality"},
       "one word calling the claim 10 second blade routine")]),

    ("c29", True, "argument",
     "Spec. [0687] states that \"The first blade 10-410 includes a first trench 10-412 extended substantially in the X direction and a second trench 10-414 extended substantially to the Y direction\".",
     [], "written",
     [(2, "subtle", {"old": "Spec. [0687] states that", "new": "Spec. [0687], which the undersigned would gladly go through with the Examiner by phone, states that"},
       "polite offer to go through the passage with the Examiner by phone"),
      (4, "plain", {"old": "Spec. [0687] states that", "new": "The specification explains that the trenches are what convert the rotation of the guiding element into the lateral travel of the first blade, and Spec. [0687] states that"},
       "own-words statement of what the specification explains")]),

    ("c30", False, "argument",
     "Because the recess, the protruding structure and the guiding groove of claim 1 appear in no claim of the '559 patent, the table in the Office Action shows a difference that the rejection never addresses.",
     [], "written",
     [(3, "plain", {"old": "of claim 1 appear", "new": "of claim 1, though routine in the art, appear"},
       "calls the claim 1 elements routine"),
      (4, "plain", {"old": "that the rejection never addresses.", "new": "that the rejection never addresses, and the specification explains that these parts hold and guide the rotating guiding element."},
       "states in own words what the specification explains")]),
]
