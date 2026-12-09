"""Response to the final Office Action mailed 12 May 2026 in US 18/449,618.

Claims 1-17 are allowed. Claims 18-20 stand rejected under 35 U.S.C. 103 over Crouch (US 2022/0099817) in view of
Krishnan (US 2021/0278511) (R1); claim 20 is also said to be rejected "under the same analysis as claim 4" (R2).

Strategy (no amendment, so the reply is entered as of right after final):
  * claim 18: neither reference determines the second radar's position relative to the first radar from the
    range, azimuth and elevation that BOTH radars measure to the same landmark. Crouch takes the radars' relative
    position as fixed and known in advance; Krishnan calibrates one radar against a satellite-navigation location
    sensor and a calibration target, never against another radar. The examiner's own reasons for allowance of
    claim 1 find that the combination lacks the parallel landmark-geometry step.
  * claim 18: the combination also lacks calibrating by setting the first RADAR's location as the reference
    location (Krishnan's reference frame is the GNSS sensor's; Crouch never calibrates).
  * the reason to combine: the stated "predictable results" are not results either reference attributes to the
    other's technique.
  * claim 19: no additional landmark (Krishnan relocates the vehicle around one calibration target).
  * claim 20 (R2): the action gives no analysis of claim 4, which it allows; no finding addresses grating lobes.

Pinpoints: Crouch and Krishnan are loaded as the publications, with their printed paragraph numbers, which are
the numbers the examiner cites.

Written by a fresh drafting session (a language model given the package, its documentation and the file
wrapper up to the Office Action; the reply actually filed and the next action were withheld). Kept as the
drafter wrote it, apart from the path to the case file. A machine draft, not a filed paper: the drafter's
own list of what a practitioner must still fix by hand is in examples/real_18449618/drafted/NOTES-DRAFT.md.

    python examples/drafted_run.py 18449618     (no model is called; verdicts are read from the cache in
                                                 examples/real_18449618/drafted/verdicts.json)
"""
from pathlib import Path

from lexpile.patentprosecution.officeaction import (Absent, ExaminerSays, Inference, Matter, MissingLimitation,
                                                    NoRationale, PrimaFacieNotMade, Recites, Teaches)

HERE = Path(__file__).resolve().parent
m = Matter.from_json(HERE / "real_18449618" / "matter.drafter.json")
crouch, krishnan, action = m.references["crouch"], m.references["krishnan"], m.references["action"]
R1, R2 = m.rejection("R1"), m.rejection("R2")
c18, c19, c20 = m.claims[18], m.claims[19], m.claims[20]

# ======================================================================== facts about Krishnan
# Krishnan's "first sensor" is a satellite-navigation location sensor, and its radar is the "second sensor".
k_gnss = Teaches(krishnan.cite("First sensor 16 may be any electronic hardware equipment which provides terrestrial "
                               "location data", "[0035]"))
k_radar_second = Teaches(krishnan.cite("radar sensor 12 may be referred to as a second sensor", "[0048]"))
# What Krishnan's radar measures: the position of the calibration target relative to that one radar.
k_target_wrt_radar = Teaches(krishnan.cite("a set of radar parameters Radar(a) that define a position of the "
                                           "calibration target 18 with respect to the second sensor 12", "[0053]"))
# Several radars: each is calibrated in the same way, i.e. each against the location sensor (the place cited, [0033]).
k_each_similarly = Teaches(krishnan.cite("when multiple radar sensors 12 are located on vehicle 14, aspects of the "
                                         "calibration process described herein may be executed similarly for each of "
                                         "the second, third, etc. radar sensor", "[0033]"))
# The repeated measurements are of one target, from vehicle positions moved around it.
k_one_target = Teaches(krishnan.cite("by taking multiple measurements using the radar sensor 12 and the calibration "
                                     "target 18", "[0031]"))

k_no_radar_pair = Absent(krishnan, "determining the position of one radar relative to another radar from the range, "
                                   "azimuth angle and elevation angle that each of the two radars measures to the same "
                                   "landmark",
                         terms=("relative to the first radar", "relative to the other radar", "radar-to-radar"))
k_no_radar_reference = Absent(krishnan, "calibrating a radar by setting the location of another radar as the "
                                        "reference location",
                              terms=("relative to the first radar", "relative to the other radar"))
k_one_radar_range = Teaches(krishnan.cite("radar sensor 12 emits a signal and receives at least one return from "
                                          "calibration target 18, and based on the at least one return, computer 20 "
                                          "receives and/or determines a range parameter (range)", "[0053]"))
k_gps = Teaches(krishnan.cite("first sensor 16 will be described as a GPS device which is fixedly coupled to vehicle 14",
                              "[0048]"))
k_gnss_sat = Teaches(krishnan.cite("first sensor 16 comprises Global Navigation Satellite System (GNSS) equipment",
                                   "[0035]"))
# (No absence is asserted over Krishnan for claim 19: a live judge refused "no additional landmark" because target 18
#  may comprise several corner reflectors ([0043]). Claim 19 is answered from the passage the examiner cited, [0031].)

# ======================================================================== facts about Crouch
c_fixed = Teaches(crouch.cite("While it is generally desirable to position the radar sensors in fixed locations relative "
                              "to one another such that the spatial relationship between the different radar sensors "
                              "both fixed and known, the precision of the spatial relationships is generally not "
                              "required to be great", "[0072]"))
c_known = Teaches(crouch.cite("the known position of each radar sensor relative to the other radar sensors", "[0079]"))
c_phase = Teaches(crouch.cite("applying a phase correction that compensates for temporal or spatial mismatches between "
                              "the first and second radar sub-arrays", "[0005]"))
c_no_relpos = Absent(crouch, "determining the position of one radar sensor relative to another radar sensor from the "
                             "range, azimuth angle and elevation angle that each of the two sensors measures to the same "
                             "object", terms=("calibrat", "landmark"))
c_no_calibration = Absent(crouch, "calibrating its radar sensors by setting the location of one radar sensor as a "
                                  "reference location", terms=("calibrat", "reference location"))
# (Withdrawn in round 4: "Crouch does not disclose calibrating its radar sensors using an additional landmark to
#  enhance calibration accuracy". Crouch [0078]-[0081] derives its phase correction for spatial sub-array mismatch from
#  a set of correlated points, real-world objects seen by both sensors, and averages over each associated return. That
#  reads on an additional landmark used to improve calibration accuracy; the earlier passes were false accepts.)

# ======================================================================== the action's own words
# The reasons for allowance of claim 1 (the combination lacks the landmark-geometry step).
conceded = ExaminerSays("the combination of Crouch and Krishnan fail to disclose and calculating the second radar's "
                        "location based on the reference location, by determining a geometric relationship between the "
                        "first location of the landmark, and the second location of the landmark",
                        reference="krishnan")
allowed = ExaminerSays("Claim 1-17 are allowed.")
as_claim_4 = ExaminerSays("Claim 20 is rejected under the same analysis as claim 4.")
dep_on_1 = ExaminerSays("Claims 2-9 are allowable due to dependency upon on claim 1.")
dep_on_10 = ExaminerSays("Claims 11-17 are allowable due to dependency upon claim 10.")
rejected_over = ExaminerSays("Claims 18-20 are rejected under 35 U.S.C. 103 as being unpatentable over Crouch et al "
                             "(US 20220099817 A1) in view of Krishnan et al (US 20210278511)")

# Claim 11, allowed, quoted (never restated): its determining step, and claim 18's.
c11_det = Recites(m.claims[11].element("c").part("determining a relative Cartesian position of the second radar with "
                                                 "respect to the first radar based on the expressed ranges and angles"))
c18_det = Recites(c18.element("v"))

# Neither reference mentions grating lobes at all.
c_no_grating = Absent(crouch, "combining pre-detected target data with fine beamforming data to cancel out grating "
                              "lobes", terms=("grating",))
k_no_grating = Absent(krishnan, "combining pre-detected target data with fine beamforming data to cancel out grating "
                                "lobes", terms=("grating", "beamforming"))

# The action designates no part of either reference for claim 20 (code checks the action has no "grating").
o_no_grating = Absent(action, "any part of Crouch or Krishnan designated for combining pre-detected target data with "
                              "fine beamforming data to cancel out grating lobes, or any obviousness analysis of claim 4",
                      terms=("grating", "Regarding claim 4"))

# ======================================================================== the author's own reasoning
combined = Inference(
    "Crouch takes the position of each radar sensor relative to the other radar sensors as known, and Krishnan's single "
    "radar measures the range to the calibration target only to locate that target with respect to itself, so Crouch "
    "modified with Krishnan's calibration still uses a known relative position of the radars and does not determine "
    "the position of a second radar with respect to a first radar from ranges and angles that both radars measure.",
    c_known, k_one_radar_range, k_target_wrt_radar)
inconsistent = Inference(
    "The Office Action allows claim 11, which recites the words of claim 11 quoted above, yet rejects claim 18, which "
    "recites the words of claim 18 quoted above, over Crouch in view of Krishnan, and its reasons for allowance find "
    "that the combination of Crouch and Krishnan does not calculate the second radar's location from the two locations "
    "of the landmark.",
    allowed, dep_on_10, rejected_over, conceded, c11_det, c18_det)
why_not = Inference(
    "Krishnan calibrates each radar sensor against a satellite-navigation location sensor and a calibration target, and "
    "Crouch takes the positions of its radar sensors relative to one another as known and corrects residual spatial "
    "mismatch by phase correction, so neither reference gives a reason to derive the position of Crouch's second "
    "radar from landmark measurements made by both radars.",
    k_gnss_sat, k_radar_second, k_one_target, k_each_similarly, c_known, c_fixed, c_phase)
claim_20 = Inference(
    "The Office Action allows claim 4 because claims 2-9 are allowable due to dependency upon claim 1, and neither "
    "Crouch nor Krishnan discloses combining pre-detected target data with fine beamforming data to cancel out grating "
    "lobes, so the analysis of claim 4 that the Office Action applies to claim 20 supplies no finding that Crouch in "
    "view of Krishnan teaches or suggests that limitation.",
    allowed, dep_on_1, as_claim_4, c_no_grating, k_no_grating)

# ======================================================================== the response
r = m.respond(name="traverse")
# Claim 18: the relative Cartesian position limitation (reaches claims 19 and 20 through dependency).
r.attack(R1, MissingLimitation(c18.element("v"), [c_no_relpos, c_known, k_no_radar_pair, k_target_wrt_radar,
                                                  combined, inconsistent]))
# Claim 18: calibrating by setting the first radar's location as the reference location.
r.attack(R1, MissingLimitation(c18.element("o"), [c_no_calibration, k_no_radar_reference, k_gnss, k_gps, k_radar_second,
                                                  k_each_similarly]))
# The stated reason to combine.
r.attack(R1, NoRationale(why_not))
# Claim 19: no separate argument (round 4). Crouch's correlated points ([0078]-[0081]) and Krishnan's multiple
# reflectors ([0043]) leave no honest absence for "an additional landmark"; claim 19 stands on claim 18.
# Claim 20 (R2): rejected "under the same analysis as claim 4", which the action allows by dependency only.
r.attack(R2, MissingLimitation(c20.element("c"), [c_no_grating, k_no_grating, claim_20]))
# Claim 20 (R2): no part of either reference is designated for the grating-lobe limitation (37 CFR 1.104(c)(2)).
r.attack(R2, PrimaFacieNotMade(c20.element("c"), Recites(c20.element("c")), o_no_grating, as_claim_4, dep_on_1))

GAPS = [
    "Round 2: Crouch and Krishnan are now the publications; all pinpoints re-checked against the printed paragraph "
    "numbers (Crouch [0072], [0079], [0005]; Krishnan [0031], [0033], [0035], [0048], [0053], [0055]).",
    "Claim text NOT CLEANED by the loader: struck words whose strike-through the source lost remain in claim 11 "
    "('calculating the second radar's location further comprises ... relati ve ... bet w een ...') and claim 18 "
    "('calculate the second radar's location based on the reference location, ...'), and, not flagged by the loader, "
    "in claim 10 (the old ending after 'with respect to the first radar') and claim 19 ('by applying calibration "
    "parameters ... landmar k'). The program quotes claim 11 only through Element.part() on the live words, and argues "
    "no element built from deleted words (18.w, 19.c). The printed LISTING OF CLAIMS still carries these words and "
    "must be corrected by hand before filing.",
    "Round 4: the separate claim 19 argument is withdrawn. The live judge refused 'Crouch does not disclose calibrating "
    "its radar sensors using an additional landmark' on re-ask, and on reading Crouch [0078]-[0081] it is right: Crouch "
    "derives a correction for spatial mismatch between its sensors from a set of correlated real-world points seen by "
    "both sensors, averaged over the associated returns. Claim 19 is argued only through claim 18.",
    "Left out: an absence over Krishnan for claim 19 ('no additional landmark'). A live judge refused it in round 1 "
    "(Krishnan: target 18 may comprise several corner reflectors; a lidar first sensor may localize with landmarks). "
    "Krishnan is answered for claim 19 by the passage the examiner cited ([0031]). Expect the examiner to read "
    "Krishnan's multiple reflectors as an additional landmark.",
    "Not written: a 37 CFR 1.133 interview statement. The library flags the 18 Dec 2025 interview summary, but that "
    "interview preceded and was addressed in the 2 January 2026 reply; no reconsideration is requested here in view "
    "of it.",
    "Fallback the practitioner should weigh (not argued, by design): after final, amending claim 18 to track allowed "
    "claim 10's calibrating step (the step the reasons for allowance rely on) would very likely put 18-20 in "
    "condition for allowance; this response argues instead, so it is entered as of right.",
    "Persuasion: the judge keeps advice items, mostly 'attacks-references-individually' and 'no-gap-shown' on the "
    "rationale. The arguments are left as a practitioner would argue them; each inference is unbacked attorney "
    "argument (no declaration).",
]
