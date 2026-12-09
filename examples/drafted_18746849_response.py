"""Response to the Final Rejection mailed 2026-03-26 in U.S. Application 18/746,849, written as a program.

Strategy (see NOTES-DRAFT.md):
  R1 (nonstatutory double patenting over US 12,042,887, claims 1-3, 5-10, 12-17, 19, 20): a terminal disclaimer
     over US 12,042,887 is filed with the reply. The applicant's earlier remarks call the '887 patent "the parent
     patent"; common ownership is the applicant's own statement and must be confirmed before filing.
  R2 (102 over Wiryadinata, claims 1-20): claims 7, 14 and 20 (each examined in this action) are pulled up into
     claims 1, 8 and 15, and cancelled. The argument is against the examiner's own mapping of the pulled-up
     limitation: the examiner maps the "enable command" to Wiryadinata's turning on of power supplies (para. 36
     and 45), but Wiryadinata turns them on upon receipt of the weld signal, which the same action maps to the
     claimed "welding data", not upon receipt of a downtime activity.

Written by a fresh drafting session (a language model given the package, its documentation and the file
wrapper up to the Office Action; the reply actually filed and the next action were withheld). Kept as the
drafter wrote it, apart from the path to the case file. A machine draft, not a filed paper: the drafter's
own list of what a practitioner must still fix by hand is in examples/real_18746849/drafted/NOTES-DRAFT.md.

    python examples/drafted_run.py 18746849     (no model is called; verdicts are read from the cache in
                                                 examples/real_18746849/drafted/verdicts.json)
"""
from pathlib import Path

from lexpile.patentprosecution.officeaction.facts import NoPartDesignated
from lexpile.patentprosecution.officeaction import (PrimaFacieNotMade, ExaminerSays, Inference, Matter, Mischaracterized, Recites, Teaches,
                                                    TerminalDisclaimer)

HERE = Path(__file__).resolve().parent
m = Matter.from_json(HERE / "real_18746849" / "matter.drafter.json")
wiry = m.references["wiryadinata"]
rej_odp, rej_102 = m.rejection("R1"), m.rejection("R2")

# ---------------------------------------------------------------- facts (quotations only: no judge needed for them)
# What Wiryadinata turns its power supplies back on in response to: the weld signal.
on_weld_signal_45 = Teaches(wiry.cite(
    "Upon receiving the high value weld signal 176 at time t6, the supervising circuitry transitions from the first "
    "monitoring mode 198 to the second welding mode 200", "[0045]"))
turns_on_45 = Teaches(wiry.cite(
    "the supervising circuitry in the second welding mode 200 distributes input power to turn on the power "
    "conversion circuitry, the welding accessory (e.g., wire feeder), the fan (e.g., conversion fan), and the tool "
    "(e.g., grinder) at t7", "[0045]"))
on_weld_signal_36 = Teaches(wiry.cite(
    "the supervising circuitry 14 may close the weld switch 74 and re-enter the welding mode upon receipt of the "
    "weld signal", "[0036]"))

# The examiner's own mappings, verbatim from the action.
says_welding_data = ExaminerSays(
    "receive welding data (e.g. weld signal) from the welding device during a first time period (e.g. idle delay "
    "period or monitoring delay period)", reference="wiryadinata")
says_downtime_activity = ExaminerSays(
    "in response to receiving a downtime activity (e.g. shut down welding power source)", reference="wiryadinata")
says_enable = ExaminerSays(
    "in response to receiving a downtime activity, send an enable command (e.g. turning on power supply) to the "
    "welding device, via the communication circuitry (e.g. ¶36 and 45)", reference="wiryadinata")

# INFERENCE: the one step the quotations do not state. Premises: the examiner's mappings of "welding data" (weld
# signal), of "downtime activity" (shut down welding power source) and of the "enable command" (turning on power
# supply, para. 36 and 45); Wiryadinata para. 45 and 36 (turn-on follows receipt of the weld signal).
on_weld_signal_not_downtime = Inference(
    "Wiryadinata turns its power supplies on upon receipt of the weld signal, which the Office Action maps to the "
    "claimed welding data, and the cited passages do not describe turning them on in response to the shut down "
    "of the welding power source, which the Office Action maps to the claimed downtime activity.",
    says_enable, says_welding_data, says_downtime_activity, on_weld_signal_45, turns_on_45, on_weld_signal_36)

# ---------------------------------------------------------------- the response
r = m.respond(name="td-plus-pull-up-7")

# R1: terminal disclaimer over the '887 patent.
r.attack(rej_odp, TerminalDisclaimer(None, over="U.S. Patent No. 12,042,887", ownership="common"))

# R2: pull claims 7, 14, 20 up into claims 1, 8, 15; argue against the mapping of the pulled-up limitation.
for base, dep in ((1, 7), (8, 14), (15, 20)):
    r.amend(base, incorporate=dep)
    enable = m.claims[dep].element("b")
    r.attack(rej_102, Mischaracterized(enable, [Recites(enable), says_enable, says_welding_data,
                                                says_downtime_activity, on_weld_signal_45, turns_on_45,
                                                on_weld_signal_36, on_weld_signal_not_downtime]))

# Antecedent basis: the base claims now introduce "a downtime activity", so claims 6, 13 and 19 refer back to it.
for dep in (6, 13, 19):
    r.amend(dep, replace=("in response to receiving a downtime activity", "in response to receiving the downtime activity"))

# The examiner's note (Response to Arguments) that a torch need not be part of the claimed welding device: the
# reply does not rest on the torch, so the note is expressly left (any answer would construe the claim).
r.leave("interp-1", "not relied on: the argument is on the enable-command limitation, not on which part is the "
                    "welding device; answering the note would mean stating what the claim term covers")

# ---------------------------------------------------------------- a second strategy, for comparison (not the one filed)
# "argue-as-filed": keeps claims 1, 8, 15 at full breadth. Terminal disclaimer for R1; for R2 an argument against the
# examiner's mapping of the threshold limitation (as restated in the Response to Arguments), plus the claim 7/14/20
# argument above as a dependent-claim fallback.
says_threshold = ExaminerSays(
    "determine whether a threshold amount of time (e.g. time t₁₀) has passed since an end of the first time period "
    "(e.g. monitoring delay) with no further welding data being received (i.e. no weld signal received)",
    reference="wiryadinata")
t10_47 = Teaches(wiry.cite(
    "the supervising circuitry may transition to a shut down mode 204 at a time t10 after a monitoring delay 206 from "
    "entering the second monitoring mode 202", "[0047]"))
reset_40 = Teaches(wiry.cite(
    "If the weld signal is received, the timer is reset (block 157) and the supervising circuitry re-enters the "
    "welding mode (block 152)", "[0040]"))
shutdown_40 = Teaches(wiry.cite(
    "If the weld signal is not received and the timer is substantially equal to the monitoring delay period, then the "
    "supervising circuitry may shut down (block 162) the welding power source or remain in monitoring mode (block 158)",
    "[0040]"))
# INFERENCE. Premises: the examiner's mapping (first time period = monitoring delay; threshold = time t10; welding data
# = weld signal received during the first time period); Wiryadinata para. 47 (t10 comes after the monitoring delay
# from entering the monitoring mode) and para. 40 (a weld signal in that period resets the timer; shut down only if
# none is received by the end of the monitoring delay period).
# Live round 1: the guard refused an earlier version whose closing clause ("rather than a threshold amount of time
# measured since the end of a period in which a weld signal was received") restated the claim in my own words. The
# ground is right (claim-scope characterization), so that clause is dropped, not reworded; the claim's words reach
# the judge only through Recites.
t10_is_end = Inference(
    "On the Office Action's mapping, Wiryadinata's time t10 is reached when the monitoring delay ends, and a weld "
    "signal received during the monitoring delay resets the timer and returns the supervising circuitry to the "
    "welding mode instead of leading to a shut down.",
    says_threshold, says_welding_data, t10_47, reset_40, shutdown_40)

r2 = m.respond(name="argue-as-filed")
r2.attack(rej_odp, TerminalDisclaimer(None, over="U.S. Patent No. 12,042,887", ownership="common"))
for n in (1, 8, 15):
    thr = m.claims[n].element("threshold amount of time has passed since")
    r2.attack(rej_102, Mischaracterized(thr, [Recites(thr), says_threshold, says_welding_data, t10_47, reset_40,
                                              shutdown_40, t10_is_end]))
for dep in (7, 14, 20):
    enable = m.claims[dep].element("b")
    r2.attack(rej_102, Mischaracterized(enable, [Recites(enable), says_enable, says_welding_data,
                                                 says_downtime_activity, on_weld_signal_45, turns_on_45,
                                                 on_weld_signal_36, on_weld_signal_not_downtime]))
# Round 2 (library fix 3): the designation argument (37 CFR 1.104(c)(2)) for "communication circuitry configured for
# communication with a welding device", which the action maps only to "(e.g. Fig. 1-2)". Put in the comparison
# strategy only, as a probe: it is not in the filed paper because Wiryadinata itself names communications circuitry
# 32 (para. 15), so the examiner can cure the designation in one line, and after final it adds no path to allowance.
# It does not reach claims 8-14 (the method's communication circuitry sits in 8.b, mapped to text).
r2_designation = []
for n, lab in ((1, "b"), (15, "j")):
    comm = m.claims[n].element(lab)
    arg = PrimaFacieNotMade(comm, Recites(comm), NoPartDesignated(m.references["action"], rej_102, comm),
                            rules=("particular-part", "pertinence-explained"))
    r2.attack(rej_102, arg)
    r2_designation.append(arg)
r2.leave("interp-1", "not relied on")
ALSO = {"argue-as-filed": r2}

GAPS = [
    "37 CFR 1.116 entry: the reply amends after a final rejection. I wanted to state why the amendment should be "
    "entered (it only moves limitations of claims 7, 14 and 20, which this action examined and mapped, into their "
    "base claims, and fixes antecedent basis in claims 6, 13 and 19). The library has no move for that statement; "
    "it only warns after-final-amendment. Add it by hand.",
    "Ownership for the terminal disclaimer: ownership='common' is the applicant's own statement. The record holds no "
    "assignment; the earlier remarks (2026-02-11) call US 12,042,887 'the parent patent' and the specification "
    "[0001] says this application continues 16/872,891, but nothing in the folder ties 12,042,887 to 16/872,891 "
    "except the reference text's header (ABST 16872891). Confirm before filing.",
    "Patentable distinctness over US 12,042,887 (e.g. the examiner's chart maps nothing to '...welding-type power "
    "supply configured to receive input power and convert...' for claims 1, 8, 15): not argued. The reference text "
    "is the 16/872,891 application as filed (CLM of 2020-05-12), keyed by paragraph; every ODP pinpoint ('claim 1', "
    "'claim 3', ... and 'not stated' for 9.a) is unresolved, so a quotation of the patent's claims would be only "
    "'found' (error at file) and might not be the issued wording. The terminal disclaimer makes the point moot.",
    "Designation argument (37 CFR 1.104(c)(2)) for 1.b / 15.j ('e.g. Fig. 1-2', no numeral): available since round 2 "
    "(the range now parses) and tried in the comparison strategy only. Kept out of the filed paper: Wiryadinata "
    "para. 15 names 'communications circuitry 32', so the examiner can designate a part in one line, and the "
    "argument does not reach claims 8-14. The 'no passage identified' form refuses every 'not specified' element "
    "(4.a/c/d/f, 8.c, 15.b, 15.i, 19.a/b) because the action's one long sentence carries citations.",
    "Independent claims as filed (strategy argue-as-filed, in ALSO): the threshold-time argument compiles but the "
    "judge refused all three 'sufficient' questions (it reads Wiryadinata para. 39-40/47 as the claimed threshold). "
    "Its first inference was refused by the guard for restating the claim in my words; that clause was dropped, not "
    "reworded. Not filed: the main response pulls up claims 7, 14, 20 instead.",
    "The 'claimed' judge refused the claim-7 argument (unclaimed-feature: it relies on the examiner's mapping of "
    "downtime activity to shut down) but passed the identical claim-14 and claim-20 arguments. Kept as written: the "
    "shut-down mapping is the examiner's premise, not a feature I read into the claim. Advice only, not a gate.",
    "Record defects that print: claims 3, 4, 11, 18 carry words struck in the 2026-02-11 amendment (e.g. claim 3 "
    "'or the weldin g -type power supply welding torch .'); the claim listing reproduces them. Fix by hand.",
    "The record holds an examiner interview summary dated 2026-09-14, after this action (2026-03-26); the library "
    "therefore raises interview-substance-needed. I did not open it and the reply says nothing about an interview.",
]

if __name__ == "__main__":
    print(r.check())
