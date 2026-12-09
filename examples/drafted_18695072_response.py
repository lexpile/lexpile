"""Response to the non-final Office Action mailed 2026-04-03 in US application 18/695,072
(Cooperative management system and cooperative management method). Art unit 2116.

Strategy (claims are not amended):
  R1 (35 U.S.C. 101, claims 1-12): every item the examiner raises is answered on its own step.
     Claim 1: Step 2A prong one (the Office Action states a conclusion, not an explanation), prong two (the
     examiner's own particular-machine finding, the notification is not data gathering, the specification's
     account of the individual systems setting and operating within the notified conditions), and Step 2B
     (the finding under MPEP 2106.05(d)(II) looks at the notifying alone, not in combination).
     Each dependent claim gets its own answer, quoting the specification's description of what that feature
     does; claims 5 and 7 are analysed by the Office Action as a "selecting" those claims do not recite.
  R2 (35 U.S.C. 103, Fujiwara in view of Kimura, claims 1-6, 8-9, 12): the stated reason to combine is
     Kimura's own benefit for radio secondary systems and does not explain why Fujiwara, whose host only
     derives an incentive that the individual systems use in their own optimization, would be modified to
     arrive at the claim (reaches every claim of R2). Claims 4 and 12 are argued separately: neither
     reference discloses a correlation-based selection (claim 4) or any display screen (claim 12).

Written by a fresh drafting session (a language model given the package, its documentation and the file
wrapper up to the Office Action; the reply actually filed and the next action were withheld). Kept as the
drafter wrote it, apart from the path to the case file. A machine draft, not a filed paper: the drafter's
own list of what a practitioner must still fix by hand is in examples/real_18695072/drafted/NOTES-DRAFT.md.

    python examples/drafted_run.py 18695072     (no model is called; verdicts are read from the cache in
                                                 examples/real_18695072/drafted/verdicts.json)
"""
from pathlib import Path

from lexpile.patentprosecution.officeaction import (
    Absent, EligibleNoException, EligiblePracticalApplication, EligibleSignificantlyMore, ExaminerSays,
    Inference, Matter, MissingLimitation, NoRationale, Recites, Teaches)

HERE = Path(__file__).resolve().parent
m = Matter.from_json(HERE / "real_18695072" / "matter.drafter.json")
fuj, kim, spec = m.references["fujiwara"], m.references["kimura"], m.spec
R1, R2 = m.rejection("R1"), m.rejection("R2")


def el(claim, label):
    return m.claims[claim].element(label)


def spec_q(words, where):
    """A quotation of our own specification: quotation only, never restated."""
    return Teaches(spec.cite(words, where))


# ============================================================ facts: the specification (quoted only)
s_object = spec_q("to easily and appropriately decide goals or operations of the individual systems which are "
                  "low-order systems so as to optimize a goal of the overall system which is a upper system", "[0007]")
s_scale = spec_q("as the number of companies which constitute the supply chain becomes larger, a problem occurs such "
                 "that the calculation to select the pattern of the behavior rules which optimizes the important "
                 "achievement evaluation indicator becomes complicated and enormous", "[0006]")
s_sets = spec_q("The individual system #n sets the individual KPI (kpinkn) / operating parameter On, which has been "
                "reported by the cooperative management system 1, to its local system", "[0024]")
s_operate = spec_q("The individual systems #n operate autonomously so as to achieve the reported individual KPIs or "
                   "operate in accordance with the reported operating parameters, thereby making it possible to "
                   "optimize the total KPI and achieve the goals of the respective individual systems #n.", "[0025]")
s_no_candidates = spec_q("Therefore, the respective systems can be operated appropriately, without any advance input "
                         "of candidates for the conditions of the individual KPIs and the operating parameters, in "
                         "order to improve the total KPI of the multi-systems integration operation system S more.",
                         "[0119]")
s_latest = spec_q("Therefore, the individual KPI conditions / operating parameters for controlling the individual "
                  "systems 2 can be decided based on the model in which the latest system status is reflected.",
                  "[0120]")
s_enormous = spec_q("the individual KPI conditions / operating parameters can be decided easily and appropriately "
                    "even if the number of the individual systems 2 and the operating parameters becomes enormous.",
                    "[0121]")
s_corr = spec_q("the individual KPIs or the operating parameters whose correlation with the total KPI is equal to or "
                "more than a certain value are selected and the minimum information is used, so that the individual "
                "KPI conditions / operating parameters can be decided easily and appropriately even if the number of "
                "the total KPI, the individual KPIs, and the operating parameters becomes enormous.", "[0122]")
s_grounds = spec_q("the individual KPI conditions / operating parameters that are decided by the search problem to "
                   "which the relational model is applied become reliable and have good grounds based on the past "
                   "achievements of the multi-systems integration operation system S and the individual system 2.",
                   "[0123]")
s_characteristics = spec_q("the characteristics of the search problem are selected by the formation method of the "
                           "relational model, so that the characteristics of the search problem become controllable "
                           "and, therefore, the search problem with more appropriate characteristics can be used for "
                           "problems.", "[0124]")
s_degrade = spec_q("Therefore, it is possible to avoid the inconvenience of degradation of the individual KPIs by "
                   "improving the total KPI.", "[0125]")
s_plural = spec_q("even if there are a plurality of total KPIs, it is possible to decide the individual KPI conditions "
                  "/ operating parameters and control the respective individual systems 2 appropriately.", "[0126]")
s_priority = spec_q("Therefore, the individual KPI conditions / operating parameters can be decided to improve the "
                    "plurality of the respective total KPIs, while prioritizing the total KPIs with high priority.",
                    "[0127]")
s_conflict = spec_q("Therefore, even if there is any conflict in the combination of the individual KPIs, the "
                    "individual KPI conditions / operating parameters for controlling the individual systems 2 can be "
                    "decided appropriately.", "[0128]")
s_narrow = spec_q("Therefore, the individual KPI conditions / operating parameters can be searched for efficiently by "
                  "narrowing down the search range in advance.", "[0129]")
s_screen = spec_q("The display screen 500 includes an optimum solution calculation button 50, total KPIs and "
                  "priorities 51, individual KPIs and operating parameters 52, 53, and so on of the individual "
                  "systems.", "[0108]")

# ============================================================ facts: the Office Action (its own words)
oa_mental = ExaminerSays("The search and deciding pertains to a mental process since these steps can be performed in "
                         "the mind using pen and paper and thus falls under the mental process grouping of abstract "
                         "ideas (MPEP 2106.04(a)(2)(III))")
oa_gathering = ExaminerSays("These limitations are recited at a high level of generality and amount to mere data "
                            "gathering which is a form of insignificant extra solution activity (MPEP 2106.05(g))")
oa_machine = ExaminerSays("Further, the searching unit and notification unit are recited at a high level of generality "
                          "and amount to a particular machine (2106.05(b))")
oa_wurc = ExaminerSays("Additionally, the acquiring steps of notifying can also be understood as pertaining to "
                       "well-understood, routine, and conventional activity i.e. data gathering and transmission "
                       "issuance since the MPEP dictates that the courts have recognized data gathering and data "
                       "transmission/issuance to be well-understood, routine and conventional activity "
                       "(MPEP 2106.05(d)(II))")
oa_c5 = ExaminerSays("Claim 5 recites comprising a search problem setting unit that applies the relational model to a "
                     "search problem to search for the conditions of the individual indicators or the operating "
                     "parameters which will improve the overall indicator. The selecting pertains to a mental process")
oa_c7 = ExaminerSays("and wherein the search unit decides the conditions of the individual indicators or the operating "
                     "parameters again based on the constraints. The selecting pertains to a mental process")
oa_rationale = ExaminerSays("It would have been obvious to one of ordinary skill in the art before the effective filing "
                            "date of the instant application to have modified the teachings of Fujiwara with Kimura "
                            "since Kimura teaches a means “beneficial if a mechanism is achieved which can properly "
                            "control accumulative interferences from a plurality of secondary systems without excessively "
                            "increasing the signaling” (0009).", reference="kimura")


# ============================================================ facts: the references (quoted only)
f_again = Teaches(fuj.cite("and wherein the optimization calculation module is configured to again execute the "
                           "optimization calculation based on the incentive derived by the host calculation module.",
                           "[0008]"))
f_repeat = Teaches(fuj.cite("the host calculation module may be configured to repeat the derivation of the incentive "
                            "until the derived prediction value of the total imbalance amount falls within a "
                            "predetermined range", "[0010]"))
f_own_objective = Teaches(fuj.cite("The objective function is set for each individual system 20.", "[0035]"))
f_incentive = Teaches(fuj.cite("For example, a decrease amount of the electricity price is set as the incentive.",
                               "[0049]"))
f_transmits = Teaches(fuj.cite("The host calculation module 70 transmits the derived unit imbalance amount and the "
                               "incentive to each individual system 20.", "[0051]"))
f_weighted = Teaches(fuj.cite("In the optimization calculation, for example, a weighted sum of the objective function, "
                              "the incentive, and a function for reducing the unit imbalance amount is minimized under "
                              "the constraint condition.", "[0070]"))
f_cited = Teaches(fuj.cite("and to derive the incentive based on the prediction value of the total imbalance amount",
                            "[0009]"))
k_benefit = Teaches(kim.cite("Therefore, it is beneficial if a mechanism is achieved which can properly control "
                             "accumulative interferences from a plurality of secondary systems without excessively "
                             "increasing the signaling.", "[0009]"))
k_secondary = Teaches(kim.cite("The secondary usage of a frequency means that part of or all the frequency channels "
                               "preferentially allocated for a system is secondarily used by the other system.",
                               "[0002]"))

# Absences, each over the whole text of the reference (terms searched in each)
no_corr_f = Absent(fuj, "any selection of individual indicators or operating parameters according to their "
                        "correlation with an overall indicator", terms=("correlat",))
no_corr_k = Absent(kim, "any selection of individual indicators or operating parameters according to their "
                        "correlation with an overall indicator", terms=("correlat",))
no_screen_f = Absent(fuj, "any display screen, or any display of the values its host system derives",
                     terms=("display", "screen"))
no_screen_k = Absent(kim, "any display screen, or any display of the transmission power values it decides",
                     terms=("display", "screen"))

# ============================================================ the author's reasoning (each guarded and judged)
i_rationale = Inference(
    "The reason the Office Action gives is a benefit Kimura states for its own setting, in which secondary radio "
    "systems share frequency channels allocated to another system, and the Office Action does not explain why that "
    "benefit would lead a person of ordinary skill to change Fujiwara's host, which derives an incentive that each "
    "individual system takes into its own optimization calculation, into one that, in the words of claim 1, "
    "“decides conditions of the individual indicators or the operating parameters” and “notifies the respective "
    "individual systems” of them.",
    oa_rationale, Recites(el(1, "c")), Recites(el(1, "d")), k_benefit, k_secondary, f_cited, f_again, f_repeat, f_transmits, f_incentive)
i_mental = Inference(
    "The Office Action states that the searching and deciding can be performed in the mind using pen and paper but "
    "does not explain how a person would do so.", oa_mental, Recites(el(1, "c")))
i_machine = Inference(
    "By the Office Action's own finding, the search unit and the notification unit amount to a particular machine, "
    "and the Office Action cites MPEP 2106.05(b), which concerns a particular machine as a consideration in "
    "determining whether a judicial exception is integrated into a practical application.", oa_machine)
i_gathering = Inference(
    "The Office Action does not identify any data that the notification unit gathers.",
    oa_gathering, Recites(el(1, "d")))
i_combination = Inference(
    "The Office Action's finding under MPEP 2106.05(d)(II) is made about the notifying taken alone and does not "
    "consider the notifying in combination with the other elements of claim 1.", oa_wurc, Recites(el(1, "c")),
    Recites(el(1, "d")))
i_selecting = Inference(
    "The Office Action's analysis of claims 5 and 7 calls the mental process “the selecting” and does not say which "
    "words of claim 5 or of claim 7 it treats as a selecting.", oa_c5, oa_c7, Recites(el(5, "a")), Recites(el(7, "a")),
    Recites(el(7, "b")), Recites(el(7, "c")))

# ============================================================ the response
def strategy(name, amend):
    r = m.respond(name=name)

    # ---- amendment of claim 1 (for R1): the individual systems take up the notified conditions and operate within them
    if amend:
        a1 = r.amend(1, add="wherein each of the respective individual systems sets the conditions of the individual "
                            "indicators or the operating parameters, of which it has been notified by the notification unit, "
                            "to its local system and operates within the conditions",
                     support=spec.cite("The individual system #n sets the individual KPI (kpinkn) / operating parameter On, "
                                       "which has been reported by the cooperative management system 1, to its local system "
                                       "and operates autonomously within the condition", "[0024]"))
        e_operates = a1.new_elements[0]
    op = [Recites(e_operates)] if amend else []

    # ---- R1: 35 U.S.C. 101
    r.attack(R1, EligiblePracticalApplication("101-overall", Recites(el(1, "c")), Recites(el(1, "d")), *op,
                                              s_object, s_sets, s_operate, s_no_candidates))
    r.attack(R1, EligibleNoException("c1-mental-process", Recites(el(1, "c")), s_scale, s_enormous, i_mental))
    r.attack(R1, EligiblePracticalApplication("c1-no-practical-application", Recites(el(1, "d")), *op,
                                              oa_gathering,
                                              s_sets, s_operate, i_gathering))
    r.attack(R1, EligiblePracticalApplication("c1-particular-machine", Recites(el(1, "c")), Recites(el(1, "d")),
                                              *op,
                                              oa_machine, s_sets, i_machine))
    r.attack(R1, EligibleSignificantlyMore("c1-wurc", Recites(el(1, "c")), Recites(el(1, "d")), s_no_candidates,
                                           i_combination))
    r.attack(R1, EligibleNoException("c2-mental-process", Recites(el(2, "a")), ExaminerSays("The generating pertains to a "
                                     "mental process"), s_latest))
    r.attack(R1, EligibleNoException("c3-mental-process", Recites(el(3, "a")), ExaminerSays(
        "Claim 3 recites a selection unit that selects the individual indicators or the operating parameters which are "
        "capable of controlling the overall indicator. The selecting pertains to a mental process"), s_enormous))
    r.attack(R1, EligibleNoException("c4-mental-process", Recites(el(4, "a")), ExaminerSays(
        "a correlation with the overall indicator is equal to or more than a certain value. The selecting pertains to a "
        "mental process"), s_corr))
    r.attack(R1, EligibleNoException("c5-mental-process", Recites(el(5, "a")), oa_c5, s_grounds, i_selecting))
    r.attack(R1, EligibleNoException("c6-mental-process", Recites(el(6, "a")), ExaminerSays(
        "selects characteristics of the search problem by a formation method of the relational model. The selecting "
        "pertains to a mental process"), s_characteristics))
    r.attack(R1, EligiblePracticalApplication("c7-mental-process", Recites(el(7, "a")), Recites(el(7, "b")),
                                              Recites(el(7, "c")), oa_c7, s_degrade, i_selecting))
    r.attack(R1, EligibleNoException("c8-mental-process", Recites(el(8, "a")), Recites(el(8, "b")), ExaminerSays(
        "so as to improve the plurality of overall indicators. The deciding pertains to a mental process"), s_plural))
    r.attack(R1, EligibleNoException("c9-mental-process", Recites(el(9, "a")), ExaminerSays(
        "with a second priority lower than the first priority. The deciding pertains to a mental process"), s_priority))
    r.attack(R1, EligibleNoException("c10-mental-process", Recites(el(10, "a")), Recites(el(10, "b")), ExaminerSays(
        "The judging pertains to a mental process"), s_conflict))
    r.attack(R1, EligiblePracticalApplication("c11-field-of-use", Recites(el(11, "a")), ExaminerSays(
        "These limitations do not integrate the judicial exceptions but instead represents a field of use that is "
        "necessary for use of the recited judicial exception (2106.05(h))"), s_narrow))
    r.attack(R1, EligiblePracticalApplication("c12-mental-process", Recites(el(12, "a")), ExaminerSays(
        "are displayed on a display screen. The deciding pertains to a mental process"), s_screen))
    # ---- R2: 35 U.S.C. 103 over Fujiwara in view of Kimura
    r.attack(R2, NoRationale(i_rationale))
    r.attack(R2, MissingLimitation(el(4, "a"), [no_corr_f, no_corr_k]))
    r.attack(R2, MissingLimitation(el(12, "a"), [no_screen_f, no_screen_k]))

    return r


# The paper: argued as filed. The amended alternative is kept for comparison (see GAPS and NOTES, Round 2).
r = strategy("response-18695072", amend=False)
ALSO = {"amended": strategy("response-18695072-amended", amend=True)}

GAPS = [
    "Claims are not amended in the paper (r). Round 2 tried the amendment of claim 1 (ALSO['amended']: the individual "
    "systems set the notified conditions to their local systems and operate within them, spec [0024]). It compiles "
    "(integrity 0.9901, `described` passed), but the 101 judge refused all three claim 1 prong-two answers just as "
    "before, calling the improvement better decision-making rather than a technological one. It would narrow claim 1 "
    "(estoppel on every dependent) while method claim 13 stays broad and unrejected, and buy nothing the judge "
    "credits, so the paper argues as filed. A practitioner may still prefer to file the amendment.",
    "No MissingLimitation is argued for claim 1 element 1.c. Fujiwara's host derives an incentive (Fujiwara [0009], "
    "quoted) rather than deciding the individual systems' conditions, but every reference of the combination must be "
    "covered, and Kimura's 'interference control model' and power distribution unit make an honest absence about "
    "Kimura for 1.c unsafe. The Fujiwara point is carried inside the no-rationale argument instead.",
    "Not argued: principle of operation of Fujiwara (claim 1 reads on 'conditions', e.g. limits, which Fujiwara's "
    "individual systems could still optimize within, so the argument is weak); non-analogous art for Kimura "
    "(Kimura coordinates many subsystems against an aggregate limit, arguably pertinent); separate arguments for "
    "claims 2, 3, 5, 6, 8, 9 (Kimura's model and priority-ordered distribution make absences unsafe; they ride on the "
    "rationale argument).",
    "Claims 5 and 7: the first wording (about the words of the claims) was refused by the guard as claim-scope "
    "characterization; the sentence now speaks only of what the Office Action says.",
    "Claim 13 is rejected on no ground in the action and is not mentioned; the library has no move to ask that it be "
    "indicated allowable.",
]

if __name__ == "__main__":
    print(r.check("draft"))
