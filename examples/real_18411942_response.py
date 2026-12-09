"""Response to the non-final Office Action mailed 2024-12-17 in application 18/411,942, as a program.

Written by hand (lane REAL, 8 Dec 2026) from the strategy of the composite pipeline's draft
(<pipeline runs>/18411942-20261130-141605\\03-b\\matter\\OUT\\strategy.md): argue patentable
distinctness against the double patenting rejection (recitations (a)-(c) of claim 1 appear in no claim
of US 10,928,559), cure the claim 10 typo by amendment, and decline the claim 20 fold-in.

``r_actual`` is the reply the applicant actually filed on 2025-03-13 (remarks read from the file
wrapper copy in nx_calib, read-only): a terminal disclaimer, the claim 10 amendment, and an
acknowledgement of claim 20.

    python examples/real_run.py 18411942 [--live]
"""
from pathlib import Path

from lexpile.patentprosecution.officeaction import (Absent, Filed, Teaches, Matter, ObjectionCured, PatentablyDistinct, Recites,
                     TerminalDisclaimerFiled)
from lexpile.patentprosecution.officeaction.facts import AcknowledgeAllowable, Authority

HERE = Path(__file__).resolve().parent
m = Matter.from_json(HERE / "real_18411942" / "matter.json")
wang, action = m.references["wang"], m.references["action"]
R1, X1, X2 = m.rejection("R1"), m.rejection("X1"), m.rejection("X2")
c = m.claims

wang_claim1 = Teaches(wang.cite("An aperture unit having an optical axis, comprising: a fixed portion; a guiding element, "
                                "movably connected to the fixed portion, having an opening which is passed through by "
                                "the optical axis", "claim 1"),
                     "Claim 1 of the '559 patent recites an aperture unit with a fixed portion and a guiding element "
                     "movably connected to it, having an opening the optical axis passes through")
no_recess = Absent(wang, "in any claim, a bottom of the fixed portion that forms a recess for receiving the guiding "
                         "element", terms=("recess",))
no_protrusion = Absent(wang, "in any claim, a protruding structure of the guiding element that extends toward the "
                             "bottom in a direction perpendicular to the optical axis",
                       terms=("protruding structure",))
no_groove = Absent(wang, "in any claim, a guiding groove formed in a recess", terms=("groove",))

# ------------------------------------------------------------------ the draft's reply
r = m.respond(name="argue-distinct")
mpep_804 = Authority("MPEP 804, subsection II.B",
                     "A nonstatutory double patenting rejection under the obviousness analysis is to state the "
                     "differences between the conflicting claims and the reasons a skilled person would find the "
                     "application claim an obvious variation of the patent claim",
                     quote="Any nonstatutory double patenting rejection made under the obviousness analysis should "
                           "make clear: (A) The differences between the inventions defined by the conflicting claims "
                           "— a claim in the patent compared to a claim in the application; and (B) The reasons "
                           "why a person of ordinary skill in the art would conclude that the invention defined in the "
                           "claim at issue would have been an obvious variation of the invention defined in a claim in "
                           "the patent", section="804")
r.attack(R1, PatentablyDistinct(None, Recites(c[1].element("g")), Recites(c[1].element("h")),
                                Recites(c[1].element("i")), wang_claim1, no_recess, no_protrusion, no_groove, mpep_804))
fix10 = r.amend(10, delete=", and")
r.attack(X1, ObjectionCured("obj-1", fix10))
r.amend(18, replace=("the relative position", "a relative position"))  # the draft's own wording correction
r.attack(X2, AcknowledgeAllowable("obj-2"))  # claim 20 kept in dependent form while claim 1 is argued

# ------------------------------------------------------------------ the reply actually filed (2025-03-13)
r_actual = m.respond(name="as-filed-2025-03-13")
r_actual.attack(R1, TerminalDisclaimerFiled(None, Filed("A terminal disclaimer over U.S. Patent 10,928,559 is "
                                                        "attached herewith", ownership="common")))
a10 = r_actual.amend(10, delete=", and")
r_actual.attack(X1, ObjectionCured("obj-1", a10))
r_actual.attack(X2, AcknowledgeAllowable("obj-2"))

ALSO = {"actual": r_actual}  # real_run.py checks, compiles and validates it beside r

GAPS = [
    "The draft's request that any objection to the specification be withdrawn (Action p. 2, \"request to correct "
    "minor errors\"): not an item of the loaded matter, so nothing answers it.",
    "r_actual: ownership=\"common\" is what a terminal disclaimer under 37 CFR 1.321(c) states on its form; it is "
    "taken as asserted by the applicant's own filing and is not checked against the assignment record.",
]
