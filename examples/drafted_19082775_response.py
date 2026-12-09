"""Response to the non-final Office Action mailed 30 Oct 2026 in application 19/082,775, as a program.

Written by a fresh drafting session (a language model given the package, its README and the file wrapper only,
with no access to earlier work on the case). Kept as the drafter wrote it, apart from import paths and four small ports to later versions of the package
(marked PORT).

    python examples/drafted_run.py 19082775     (no model is called; verdicts are read from the cache in
                                                 examples/real_19082775/drafted/verdicts.json)

Strategies (each a function over the same facts):
    A  argue                    argue every rejection on the claims as filed (1.f, 1.d, R2 with INFERENCE, R3)
    B  amend_and_argue          claim 6 into claim 1 (the examiner mapped none of its words), cancel 6-10, argue
                                6.c, keep the 1.f argument as a second reason; R2 with INFERENCE, R3
    B-lean amend_lean           as B without the 1.f argument
    C  amend_lean_no_inference  as B-lean, R2 without the INFERENCE sentence (the only one that compiled in the drafter's own live run; all four compile from the cache today)
Facts are quotation-only wherever I could (a quotation costs no judgment). Every `text=` (free argument
sentence, standing in for an Inference) is marked INFERENCE with the premises it rests on.
"""
from __future__ import annotations

from pathlib import Path

from lexpile.patentprosecution.officeaction import (Absent, Argue, ByAmendment, DefeatsReference, ExaminerSays, Inference, Matter, Mischaracterized,  # PORT 1
                     MissingElement, NoRationale, Recites, Teaches)

HERE = Path(__file__).resolve().parent
m = Matter.from_json(HERE / "real_19082775" / "matter.json")
strempke, friedebach, spec = m.references["strempke"], m.references["friedebach"], m.spec
R1, R2, R3 = m.rejection("R1"), m.rejection("R2"), m.rejection("R3")
c = m.claims

# ------------------------------------------------------------------ the examiner's own words (premises)
# Copied verbatim from action.txt (ExaminerSays is not checked against the action by code; I checked by eye).
# Added in round 3 because three refusals said the same thing: "the TEXT does not say which parts the examiner
# treats as the 'connector' and 'body'" (figure jury, 1.f) and "No premise identifies Strempke's measuring bar 20 as
# the claimed top abutting plate or measuring body 18 as the part with the connecting recess" (R2 jury).
ex_plate20 = ExaminerSays("a top abutting plate (20)", "2")
ex_connector18 = ExaminerSays("a connector (18) detachably connected to the body (see Figure 1)", "2")
ex_second_dir = ExaminerSays("having a second direction (top and bottom direction in Figure 5) extending along a "
                             "length direction of the connector and being perpendicular to the first direction of the "
                             "body (see Figure 5)", "2")

# ------------------------------------------------------------------ facts about Strempke (quotation only)
# P1 (1.f): the examiner's second direction is "top and bottom direction in Figure 5". Fig. 5 is a side elevation
# ([0059]); read with its FIG. label upright (as every juror read the sheets), top-bottom is the height of measuring
# body 18, the direction of support member 180, while 18 is long front-to-rear ([0104]). History (LOG steps 12-13):
# round 1 refused this for lack of the examiner's mapping in the question; I misread that as an orientation error
# and moved to 1.b; round 2's jurors refused 1.b, rightly, reading Fig. 4 upright. Back to 1.f, with the mapping.
body18_long = Teaches(strempke.cite("measuring bodies 18 are substantially longer (from front side 50 to rear side 52 ) "
                                    "than they are wide", "[0104]"))
# Round 4: the figure jury refused [0104] because "Numeral 18 (the measuring bodies THE FACT names) does not appear on
# sheet 5". True. [0102] describes the body as seen from the side, by numerals that ARE on sheet 5 (54, 56).
body18_side = Teaches(strempke.cite("when viewed from the side, measuring bodies 18 extend in a generally elongated fashion "
                                    "from their forward end to their rearward end, with their bottom side 56 extending in "
                                    "generally parallel spaced relation to their top side 54", "[0102]"))
fig5_side = Teaches(strempke.cite("FIG. 5 is a left side elevation view", "[0059]"))
bar20_long = Teaches(strempke.cite("measuring bar 20 is a generally rectangular member that extends a length from a "
                                   "forward end 96 to a rearward end 98", "[0115]"))  # used only by the dropped 1.b attack

# P2 (1.d): the examiner's "side abutting plate (180)" is Strempke's support member 180, a cylinder.
pin180 = Teaches(strempke.cite("support member 180 includes an elongated body or main body 183 , that has a generally "
                               "cylindrical shape", "[0147]"))

# P3 (R2): Strempke's purpose needs the bar to slide; Friedebach's posts pass through and engage threaded holes.
purpose_slide = Teaches(strempke.cite("The measuring bar slides within the measuring body to accommodate the desired "
                                      "workpiece thickness", "abstract"))
width_by_sliding = Teaches(strempke.cite("the further measuring bar 20 is slid forward under housing 62 , the narrower "
                                         "the cut on workpiece 22", "[0119]"))
friedebach_clamp = Teaches(friedebach.cite("knobs 12 having threaded posts 13 that extend through apertures 14 in "
                                           "the track 8 and engage threaded apertures 15 in the square alignment "
                                           "portion 2", "[0025]"))
# INFERENCE (text= stands in for an Inference). Premises: ex_plate20, ex_connector18, friedebach_clamp,
# width_by_sliding, purpose_slide. Conclusion (one sentence, the new step only). Round 2 version also said
# "whereas Strempke sets the width of cut by sliding the bar within the body": the guard refused it as an unquoted
# statement of what Strempke teaches. That ground is outside the guard's listed faults (prior art may be
# paraphrased), so I think the refusal itself is wrong; but the clause restated premise [0119], and an
# inference's conclusion should state only the step the premises do not. Removed for that reason (LOG step 13).
R2_STEP = ("Under the proposed modification, threaded posts passing through holes in Strempke's measuring bar 20 and "
           "engaging threaded holes in its measuring body 18 would join the bar to the body at those holes.")
R2_INFERENCE = Inference(R2_STEP, ex_plate20, ex_connector18, friedebach_clamp, width_by_sliding,  # PORT 3: the
                         purpose_slide)  # premises listed in the INFERENCE comment above, in that order

# ------------------------------------------------------------------ claim 6 into claim 1
# The examiner mapped nothing to claim 6's positioning faces, limiting faces or opening ("(see Figure 12)" only;
# m.audit(): partly-mapped 6.a, 6.b, unmapped 6.d). Support: the specification as filed, p. 6, ll. 8-11
# (the positioning faces themselves are at p. 5, ll. 19-21; the amend call takes one support pincite).
support6 = spec.cite("two limiting faces 24 respectively disposed at two corners of an inner side of the connecting "
                     "recess 21 away from the opening 23. When the connector 20 is connected to the body 10 via the "
                     "connecting recess 21, the two limiting faces 24 are respectively abutted against the two "
                     "positioning faces 15 of the body 10", "p. 6, ll. 8-11")
# Round 2 targeted 6.b with "limiting faces at two corners of the opening 106 that abut inclined positioning faces
# ...": refused by `claimed` (6.b recites no abutment, no inclined faces) and `sufficient` ("narrower than and
# located differently from the recited faces at inner corners away from the opening"). Both right: wrong element,
# wrong words. The abutment is element 6.c; "inclinedly" comes to it from 6.a. Retargeted, in the claim's words.
# Not targeted: 6.a alone (Fig. 12 draws chamfered lower corners on bar 20; an examiner could call those inclined).
no_abutment = Absent(strempke, "two limiting faces of the opening 106 respectively abutted against two positioning faces "
                               "inclinedly formed on two edges of the measuring bar 20",
                     terms=("inclin", "bevel", "chamfer", "limiting face", "angle"))


def amend_claim6_up(r):
    """Shared amendment: claim 6 written into claim 1; 6 cancelled; 7-10 cancelled (each would repeat claim 6's
    words over a claim that now has them); 11-15 re-pointed to the claim each depended from through 6-10."""
    a = r.amend(1, incorporate=6, support=support6)
    for n in (6, 7, 8, 9, 10):
        r.cancel(n)
    for n, on in ((11, 1), (12, 2), (13, 3), (14, 4), (15, 5)):
        r.depend(n, on)
    return a


# ------------------------------------------------------------------ the moves
def p1_direction():
    return Argue("no-anticipation-mischaracterized", c[1].element("f"), Recites(c[1].element("f")), ex_connector18,
                 ex_second_dir, body18_side, fig5_side)


def answer_dependent_rejections(r):
    """R2 and R3 are not reached by any claim 1 argument (a 102 scheme cannot answer a 103: probe.py), so each
    gets its own rationale attack, the same in every strategy."""
    r.attack(R2, DefeatsReference(ex_plate20, ex_connector18, width_by_sliding, friedebach_clamp, R2_INFERENCE,
                                  purpose=purpose_slide))  # INFERENCE (PORT 4: text=R2_STEP -> the Inference node)
    r.attack(R3, NoRationale("a reason to make Strempke's measuring body by aluminum extrusion"))


def argue(r):
    """A: argue as filed."""
    r.attack(R1, p1_direction())
    r.attack(R1, Mischaracterized(c[1].element("d"), pin180))
    answer_dependent_rejections(r)


def amend_and_argue(r):
    """B: claim 6 into claim 1; claim 6's abutment argued; the claim 1 direction argument kept as a second,
    independent reason."""
    amend_claim6_up(r)
    r.attack(R1, MissingElement(c[6].element("c"), no_abutment))
    r.attack(R1, p1_direction())
    answer_dependent_rejections(r)


def amend_lean(r):
    """B-lean: claim 6 into claim 1 and claim 6's abutment argued; nothing else on claim 1 (fewest judgments)."""
    amend_claim6_up(r)
    r.attack(R1, MissingElement(c[6].element("c"), no_abutment))
    answer_dependent_rejections(r)


def amend_lean_no_inference(r):
    """C: as B-lean, but R2 without the INFERENCE sentence (the template conclusion only): the price of the
    inference, measured."""
    amend_claim6_up(r)
    r.attack(R1, MissingElement(c[6].element("c"), no_abutment))
    r.attack(R2, DefeatsReference(ex_plate20, ex_connector18, width_by_sliding, friedebach_clamp, purpose=purpose_slide))
    r.attack(R3, NoRationale("a reason to make Strempke's measuring body by aluminum extrusion"))


# ------------------------------------------------------------------ probes (do not compile, by design: LOG step 8)
def argue_claim1_only(r):
    r.attack(R1, p1_direction())


def amend_only(r):
    r.attack(R1, ByAmendment(amend_claim6_up(r), absent=[no_abutment]))


strategies = [argue, amend_and_argue, amend_lean, amend_lean_no_inference]
PROBES = [argue_claim1_only, amend_only]  # do not compile, by design; kept for LOG.md step 8

if __name__ == "__main__":
    import sys
    from lexpile.patentprosecution.officeaction import table
    rs = []
    for s in strategies:
        try:
            r = m.respond(s)
        except Exception as e:  # a strategy that cannot even be built is a finding, not a crash
            print(f"== {s.__name__}: could not be built: {type(e).__name__}: {e}")
            continue
        rs.append(r)
        print(r.listing())
        print(r.check("draft"))
        print()
    print(table(rs))
