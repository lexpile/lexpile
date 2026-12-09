"""Strempke items for the second supports set (matter real_19082775; other prior art of the matter, for t7: Friedebach).
Written by hand against work/ref_strempke.txt; 24 sound items sz1..sz24 with the hard flags and fault-type triples of
plan_layout.py. Source and t6 shown passages are all ones neither the pilot nor the first set used.
"""

M1 = "real_19082775"

SUPPORTS = [
    ("sz1", M1, "strempke", "[0089]", True,
     "Strempke teaches putting compressible, high-friction strips, such as rubber or foam, on the underside of the "
     "track so that, once the track is lowered onto a workpiece, the strips grip it and keep it from moving during "
     "the cut",
     [("t2", {"old": "such as rubber or foam", "new": "made exclusively of rubber"}),
      ("t4", {"old": "on the underside of the track", "new": "on the upper side of the track"}),
      ("t6", {"where": "[0091]"})]),
    ("sz2", M1, "strempke", "[0091]", True,
     "Strempke explains that the track can carry recessed or raised features in its surfaces, whose recesses give "
     "room for wood chips, debris and unevenness in the workpiece surface, and which also make the track stiffer and "
     "stronger, in the way corrugation strengthens sheet metal",
     [("t3", {"old": "recessed or raised features", "new": "recessed or raised V-shaped features"}),
      ("t5", {"old": "make the track stiffer and stronger",
              "new": "make the track stiffer and stronger so that it does not bow under the weight of the saw"}),
      ("t7", {"old": "Strempke explains", "new": "Friedebach explains"})]),
    ("sz3", M1, "strempke", "[0096]", False,
     "Strempke discloses that, in the arrangement shown, measuring bodies 18 include a housing 62 that is formed of "
     "any suitable size, shape and design and is configured to provide structural rigidity to the narrow stock rip "
     "guide cutting system 10 and facilitate attachment to track 12",
     [("t2", {"old": "and facilitate attachment to track 12",
              "new": "and is the only part that facilitates attachment to track 12"}),
      ("t5", {"old": "rip guide cutting system 10",
              "new": "rip guide cutting system 10 so that it withstands being dropped on a job site"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("sz4", M1, "strempke", "[0103]", False,
     "Strempke discloses that, in the arrangement shown, when viewed from the front side 50 or rear side 52, "
     "measuring bodies 18 are substantially narrower from left side 58 to right side 60 than they are long from front "
     "side 50 to rear side 52, and taper outwardly slightly as they extend downward",
     [("t3", {"old": "measuring bodies 18", "new": "aluminum measuring bodies 18"}),
      ("t4", {"old": "substantially narrower", "new": "substantially wider"}),
      ("t6", {"where": "[0106]"})]),
    ("sz5", M1, "strempke", "[0152]", True,
     "Strempke describes how the user, after setting the track with its attached measuring bodies on the workpiece, "
     "loosens the tightening member so the support member drops by gravity until its lower end rests on the work "
     "surface, then retightens it to hold the support there, keeping the rear of the measuring body level with the "
     "track",
     [("t2", {"old": "keeping the rear of the measuring body level with the track",
              "new": "which is the only way to keep the rear of the measuring body level with the track"}),
      ("t4", {"old": "loosens the tightening member", "new": "tightens the tightening member"}),
      ("t6", {"where": "claim 17"})]),
    ("sz6", M1, "strempke", "[0161]", True,
     "Strempke explains that to keep the measuring bodies level with the track, the knob is turned loose so the "
     "support can slide freely, the support is moved vertically until its bottom touches the benchtop under the "
     "workpiece and the measuring body lines up flat and flush with the track, and the knob is then turned back to "
     "lock the support",
     [("t3", {"old": "the knob is turned loose", "new": "the knurled knob is turned loose"}),
      ("t5", {"old": "turned back to lock the support",
              "new": "turned back to lock the support, so that vibration from the saw cannot shift it"}),
      ("t7", {"old": "Strempke explains", "new": "Friedebach explains"})]),
    ("sz7", M1, "strempke", "[0170]", False,
     "Strempke discloses that, while the manual arrangement in which the user sets and reads the measurement using "
     "measuring bar 20, measuring indicia 108 and adjustable member 118 is effective, efficient and accurate, it is "
     "contemplated to include electronic components that provide an electronic readout of the measurement",
     [("t2", {"old": "it is contemplated to include", "new": "every arrangement is required to include"}),
      ("t5", {"old": "an electronic readout of the measurement",
              "new": "an electronic readout of the measurement so that the measurement can be sent to a smartphone"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("sz8", M1, "strempke", "[0172]", False,
     "Strempke discloses that, in one arrangement, the electronic measuring system is more accurate than a manual "
     "system as the electronic reading mechanism provides a higher level of accuracy, and that in one arrangement the "
     "display may be back-lit, which makes it easier and faster to read",
     [("t3", {"old": "the display may be back-lit", "new": "the color LCD display may be back-lit"}),
      ("t4", {"old": "is more accurate than a manual system", "new": "is less accurate than a manual system"}),
      ("t6", {"where": "[0170]"})]),
    ("sz9", M1, "strempke", "[0164]", True,
     "Strempke describes, as an alternative way to attach the measuring bodies, a snap piece that fits into the "
     "track's T-slot; seen from the side, it has a flat top at its front end joined to a rounded bottom, a small "
     "detent sticking out near the upper rear edge of that rounded bottom, and an arm rising up and back from the flat "
     "top to join the front of the measuring body",
     [("t2", {"old": "as an alternative way to attach the measuring bodies",
              "new": "as the one way the measuring bodies must always be attached"}),
      ("t4", {"old": "a flat top at its front end joined to a rounded bottom",
              "new": "a rounded top at its front end joined to a flat bottom"}),
      ("t6", {"where": "[0074]"})]),
    ("sz10", M1, "strempke", "[0132]", True,
     "Strempke offers, as alternatives to a see-through second section, making that section opaque and taking as the "
     "reference point either its edge (such as the rear edge), a mark on it like a pointer arrow, or a line or edge "
     "inside an opening in it",
     [("t3", {"old": "making that section opaque", "new": "making that section of opaque black plastic"}),
      ("t5", {"old": "inside an opening in it",
              "new": "inside an opening in it, so that the reference stays visible under heavy sawdust"}),
      ("t7", {"old": "Strempke offers", "new": "Friedebach offers"})]),
    ("sz11", M1, "strempke", "[0134]", False,
     "Strempke discloses that, in an alternative arrangement, fastener 142 threads into the upper surface 130 of first "
     "section 120 of adjustable member 118, thereby pulling adjustable member 118 upward into engagement with housing "
     "62 of measuring body 18, and the threaded shaft 146 extends through a slot in measuring body 18, allowing "
     "forward-to-back movement of fastener 142",
     [("t2", {"old": "in an alternative arrangement, fastener 142", "new": "in every arrangement, fastener 142"}),
      ("t5", {"old": "forward-to-back movement of fastener 142",
              "new": "forward-to-back movement of fastener 142 so that the calibration can be set without tools"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("sz12", M1, "strempke", "[0126]", False,
     "Strempke discloses that, in the arrangement shown, adjustable member 118 includes a first section 120 that "
     "connects to a second section 122, and extends a length from a forward end 124 to a rearward end 126 and a width "
     "between opposing sides 128",
     [("t3", {"old": "a first section 120", "new": "a metal first section 120"}),
      ("t4", {"old": "connects to a second section 122",
              "new": "is spaced apart from, and does not connect to, a second section 122"}),
      ("t6", {"where": "[0132]"})]),
    ("sz13", M1, "strempke", "[0010]", True,
     "Strempke notes that handheld circular saws are cheap and simple, usually come with a blade guard that makes "
     "users feel safer than with a table saw, and are small and easy to carry, which suits them to job sites rather "
     "than only the workshop",
     [("t2", {"old": "usually come with a blade guard", "new": "always come with a blade guard"}),
      ("t4", {"old": "makes users feel safer than", "new": "makes users feel less safe than"}),
      ("t6", {"where": "[0013]"})]),
    ("sz14", M1, "strempke", "[0008]", True,
     "Strempke warns that table saws tend to kick material back: when a workpiece binds between the spinning blade "
     "and a guide surface, or twists while being cut, the blade can throw it back at the user, sometimes "
     "catastrophically",
     [("t3", {"old": "the spinning blade", "new": "the spinning carbide-tipped blade"}),
      ("t5", {"old": "or twists while being cut", "new": "or twists while being cut because the fence is misaligned"}),
      ("t7", {"old": "Strempke warns", "new": "Friedebach warns"})]),
    ("sz15", M1, "strempke", "[0013]", False,
     "Strempke discloses that miter saws cannot be used for cutting through wide and/or thick workpieces, and that it "
     "is difficult to see exactly where a cut is going to be made on a workpiece prior to making the cut, which leads "
     "to inaccurate cuts as well as delay in making the cuts",
     [("t2", {"old": "it is difficult to see", "new": "it is never possible to see"}),
      ("t5", {"old": "prior to making the cut,", "new": "prior to making the cut, because the blade guard hides the line,"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("sz16", M1, "strempke", "[0004]", False,
     "Strempke discloses that band saws are formed of a rotating saw blade formed in the shape of a band, or "
     "continuous loop, and that this blade is relatively narrow, so band saws are well suited for cutting intricate "
     "shapes or features in both large and small pieces of material",
     [("t3", {"old": "a rotating saw blade", "new": "a rotating steel saw blade"}),
      ("t4", {"old": "relatively narrow", "new": "relatively wide"}),
      ("t6", {"where": "[0003]"})]),
    ("sz17", M1, "strempke", "[0082]", True,
     "Strempke describes the track as an extrusion whose features run unchanged, or nearly so, from one end to the "
     "other; it guides a saw carrying a guide, and it has a front cutting edge, a rear non-cutting edge, and upper and "
     "lower surfaces",
     [("t2", {"old": "the track as an extrusion", "new": "the track as always being an extrusion"}),
      ("t4", {"old": "a front cutting edge, a rear non-cutting edge",
              "new": "a rear cutting edge, a front non-cutting edge"}),
      ("t6", {"where": "[0081]"})]),
    ("sz18", M1, "strempke", "[0095]", True,
     "Strempke says the measuring bodies attach to the track and help measure narrow workpieces accurately, while "
     "being easy to put on, adjust and take off, small, easy to carry and easy to store",
     [("t3", {"old": "the measuring bodies", "new": "the injection-molded measuring bodies"}),
      ("t5", {"old": "help measure narrow workpieces accurately",
              "new": "help measure narrow workpieces accurately so that no tape measure is needed"}),
      ("t7", {"old": "Strempke says", "new": "Friedebach says"})]),
    ("sz19", M1, "strempke", "[0054]", False,
     "Strempke discloses that the measuring body includes a support leg and associated locking mechanism that may be "
     "set to support the measuring body at a desired height above a work surface so as to facilitate a level "
     "orientation",
     [("t2", {"old": "so as to facilitate a level orientation",
              "new": "which is the only way to achieve a level orientation"}),
      ("t5", {"old": "a level orientation",
              "new": "a level orientation, so that the measuring bar does not sag under its own weight"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("sz20", M1, "strempke", "abstract", False,
     "Strempke discloses a measuring bar that extends forward from the front side of the measuring body and under the "
     "track as well as extends rearward from the rear side of the measuring body, and that slides within the "
     "measuring body to accommodate the desired workpiece thickness",
     [("t3", {"old": "a measuring bar", "new": "a graduated aluminum measuring bar"}),
      ("t4", {"old": "and under the track", "new": "and over the track"}),
      ("t6", {"where": "claim 1"})]),
    ("sz21", M1, "strempke", "claim 32", True,
     "Strempke claims a narrow-workpiece cutting system whose sliding measuring bar, marked with measuring indicia, "
     "reaches under the track at its forward end and is one continuous monolithic piece",
     [("t2", {"old": "marked with measuring indicia",
              "new": "marked with measuring indicia that are the system's only means of measurement"}),
      ("t4", {"old": "reaches under the track", "new": "reaches over the track"}),
      ("t6", {"where": "claim 24"})]),
    ("sz22", M1, "strempke", "claim 14", True,
     "Strempke claims a narrow-workpiece cutting system in which the measuring body's bar slides to set the cut "
     "length, and a support attached to the measuring body adjusts to hold it at different heights above the work "
     "surface",
     [("t3", {"old": "a support attached", "new": "a telescoping support attached"}),
      ("t5", {"old": "above the work surface",
              "new": "above the work surface so that the system can be used on uneven ground"}),
      ("t7", {"old": "Strempke claims", "new": "Friedebach claims"})]),
    ("sz23", M1, "strempke", "claim 18", False,
     "Strempke claims a tightening member that operably engages the support thereby locking the support in place, "
     "wherein the tightening member includes a threaded shaft that directly engages the support",
     [("t2", {"old": "a threaded shaft that directly engages the support",
              "new": "a threaded shaft that is the only part that engages the support"}),
      ("t5", {"old": "locking the support in place",
              "new": "locking the support in place so that it cannot be lost during transport"}),
      ("t7", {"old": "Strempke claims", "new": "Friedebach claims"})]),
    ("sz24", M1, "strempke", "claim 10", False,
     "Strempke claims a calibration member connected to the first measuring body, wherein the calibration member "
     "facilitates calibration of measuring indicia of the measuring bar to the track, wherein the calibration member "
     "is an adjustable lens",
     [("t3", {"old": "an adjustable lens", "new": "an adjustable magnifying lens"}),
      ("t4", {"old": "connected to the first measuring body", "new": "connected to the second measuring body"}),
      ("t6", {"where": "claim 20"})]),
]
