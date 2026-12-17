"""Extend the US patent-prosecution pack with grounds and schemes, and write PATENT-SITUATIONS.md.

Run: python3 build_patent_pack.py <repo root>
Verification marks: V = MPEP section fetched 7 Dec 2026; P = from PatentAssist's reference files,
which cite the MPEP section named (section not re-read); K = general knowledge, not checked.
"""
import json, sys
from pathlib import Path

root = Path(sys.argv[1])
pack_path = root / "src/lexpile/packs/us-patent-prosecution.json"
pack = json.loads(pack_path.read_text("utf-8"))
pack["version"] = "0.3.5"

# ---- types ---------------------------------------------------------------
T = pack["types"]
T["argument"]["requires"] = [
    {"premises": {"types": ["rule"], "min": 1}},
    {"premises": {"types": ["fact", "claim_language", "examiner_position", "claim_construction", "amendment"], "min": 1}},
]
# An examiner_position may simply report the rejection; it need not feed an argument.
T["examiner_position"]["standalone"] = True
T["claim_construction"] = {
    "description": "States what a claim term or limitation means, read in light of the specification.",
    "exportable": True,
    "requires": [{"premises": {"types": ["claim_language"], "min": 1}}],
    "forbids": ["support"],
    "protocol": {
        "test": "Does the sentence say what claim words mean or require, going beyond quoting them?",
        "examples": ["A “hinge pivotally coupling” two parts requires that one part rotate relative to the other about an axis"],
        "near_misses": ["Quoting the claim is claim_language. Saying what a reference shows is a fact."],
    },
}
T["procedural"] = {
    "description": "States a procedural act taken with the reply: an election, a terminal disclaimer, a declaration filed, a petition.",
    "exportable": True,
    "forbids": ["inference"],
    "protocol": {
        "test": "Does the sentence record something the applicant does by filing this paper, not a reason?",
        "examples": ["Applicant elects Group I, claims 1–10, with traverse", "A terminal disclaimer over U.S. Patent No. X is filed herewith"],
        "near_misses": ["'The restriction requirement is improper' is an argument."],
    },
}
T["conclusion"]["requires"] = [{"premises": {"types": ["argument", "procedural"], "min": 1}}]

def S(ground, desc, authority, premises, side=(), cq=()):
    def slot(x):
        d = {"types": list(x[0]), "min": x[1], "description": x[2]}
        if len(x) > 3:
            d["kinds"] = list(x[3])
        return d
    s = {"ground": ground, "description": desc, "authority": list(authority), "premises": [slot(x) for x in premises]}
    if side:
        s["side_premises"] = [slot(x) for x in side]
    if cq:
        s["critical_questions"] = list(cq)
    return s

# Source kinds added in 0.3.2
pack["source_kinds"]["priority_application"] = {"description": "An earlier application whose filing date is claimed (provisional, parent, foreign priority document)"}
pack["source_kinds"]["prosecution_history"] = {"description": "Earlier papers in this application's file: prior Office Actions, replies, interview summaries"}
REC = ["prior_art", "application", "office_action", "declaration", "priority_application", "prosecution_history"]
T["fact"]["requires"][0]["support"]["kinds"] = REC
T["absence"]["requires"][0]["support"]["kinds"] = REC
T["amendment"]["requires"][0]["support"]["kinds"] = ["application"]
# 0.3.4: a cure by amendment is a result reached by an act, like a terminal disclaimer: a conclusion may rest on
# an amendment (objection-cured-by-amendment, indefiniteness-cured-by-amendment; patents lane FIXES).
T["conclusion"]["requires"] = [{"premises": {"types": ["argument", "procedural", "conclusion", "amendment"], "min": 1}}]
# 0.3.5: a record correction is a result shown by the record itself, with no rule applied: a conclusion may also rest
# on an examiner position TOGETHER WITH a fact or claim language (objection-defect-not-in-record; patents lane OBJ).
# Written as two any_of requirements, (A or examiner_position) and (A or fact/claim_language), which together say
# A or (examiner_position and fact/claim_language); no new requirement form. A lone fact, a lone claim language or a
# lone examiner position still concludes nothing.
_RESULT = {"premises": {"types": ["argument", "procedural", "conclusion", "amendment"], "min": 1}}
T["conclusion"]["requires"] = [
    {"any_of": [_RESULT, {"premises": {"types": ["examiner_position"], "min": 1}}]},
    {"any_of": [_RESULT, {"premises": {"types": ["fact", "claim_language"], "min": 1}}]},
]
T["procedural"]["description"] = ("States a procedural act taken with the reply, or a statement for the record: an election, "
                                  "a terminal disclaimer, a declaration filed, a petition, a reservation of rights.")
if "No acquiescence in the rejection is made by this response" not in T["procedural"]["protocol"]["examples"]:  # 0.3.5: idempotent
    T["procedural"]["protocol"]["examples"].append("No acquiescence in the rejection is made by this response")
T["examiner_position"]["attributes"] = {"mapping": {
    "description": "How well the Office Action maps this claim element to the prior art.",
    "values": ["mapped", "uncharted", "mischaracterized", "assumed"],
    "needs_answer": ["uncharted", "mischaracterized", "assumed"]}}

for _t, _k in {"examiner_position": "sourced", "rule": "sourced", "claim_language": "sourced", "fact": "sourced",
               "absence": "sourced", "amendment": "sourced", "argument": "derived", "conclusion": "derived",
               "claim_construction": "derived", "procedural": "act", "request": "act"}.items():
    T[_t]["kind"] = _k

RULE = (["rule"], 1, "stating the governing standard")
CLAIM = (["claim_language"], 1, "stating what the claim recites")
EXAM = (["examiner_position"], 1, "stating what the Office Action asserts")
def FACT(d, n=1, kinds=None):
    return (["fact"], n, d, kinds) if kinds else (["fact"], n, d)
ART, SPEC, DECL = ["prior_art"], ["application"], ["declaration"]
MISSING = (["absence", "examiner_position"], 1,
           "stating that the applied references do not disclose the feature (an absence), or the examiner's own acknowledgment of that")

schemes = {
    # ---- 102
    "no-anticipation-missing-element": S("102",
        "The claim is not anticipated because a recited element is absent from the single reference relied on.",
        ["MPEP 2131"], [RULE, CLAIM],
        [(["absence"], 1, "stating that the reference, searched as a whole, does not disclose the element")],
        ["Is the element one the claim actually recites, as properly construed?",
         "Was the whole reference searched, including drawings and incorporated material?",
         "Could the element be inherent in what the reference does disclose?",
         "Would the examiner simply switch to an obviousness rejection over the same reference?"]),
    "no-anticipation-mischaracterized": S("102",
        "The passage the examiner maps to a claim element does not disclose that element.",
        ["MPEP 2131"], [RULE, CLAIM, EXAM, FACT("stating what the cited passage of the reference actually discloses", 1, ART)], (),
        ["Does the response address the passage the examiner actually cited?",
         "Does another part of the reference disclose the element?",
         "Is the difference one of wording only? Identical terminology is not required."]),
    "no-anticipation-not-arranged-as-claimed": S("102",
        "The reference discloses the elements only in separate embodiments, not arranged as the claim requires.",
        ["MPEP 2131"], [RULE, CLAIM, FACT("showing where each element appears in the reference", 2, ART)], (),
        ["Does the reference itself teach combining the embodiments?",
         "Would a skilled reader at once envisage the claimed arrangement?"]),
    "no-inherency": S("102/103",
        "A feature the examiner treats as inherent is not necessarily present in the reference.",
        ["MPEP 2112"], [RULE, EXAM, FACT("showing, from the reference or a declaration, that the feature does not necessarily follow", 1, ART + DECL)], (),
        ["Did the examiner give a basis in fact or technical reasoning? If so the burden has shifted to the applicant.",
         "Is the rebuttal supported by evidence (comparative data, a declaration) and not argument alone?",
         "Does the showing address the reference's broader disclosure, not one example?"]),
    "reference-not-prior-art": S("102/103",
        "The reference does not qualify as prior art: its date is too late, or a 102(b) exception applies.",
        ["35 U.S.C. 102(a)-(b)", "MPEP 2152-2154", "37 CFR 1.130"],
        [RULE, FACT("establishing the reference's date", 1, ART),
         FACT("establishing the claim's effective filing date, or the facts of the exception", 1, ["application", "priority_application", "declaration"])], (),
        ["Is the claim entitled to the effective filing date relied on (does the earlier filing support it)?",
         "If an exception is invoked, is the required declaration or statement of common ownership of record?",
         "Does the exception cover the same subject matter, or only part of what the reference discloses?"]),
    "earlier-filing-supports-claim": S("priority",
        "The claim is entitled to the filing date of an earlier application because that application supports it.",
        ["35 U.S.C. 119, 120", "MPEP 211.05"],
        [RULE, CLAIM, FACT("pointing to the supporting disclosure in the earlier application", 1, ["priority_application"])], (),
        ["Does the earlier application support this claim under 112(a), including its full scope? Entitlement is decided claim by claim.",
         "Does every application in the chain disclose the claimed subject matter?",
         "Was the subject matter first added in a continuation-in-part?"]),
    # ---- 102/103 by amendment
    "distinguished-by-amendment": S("102/103",
        "As amended, the claim recites a feature the applied references do not disclose or suggest.",
        ["37 CFR 1.111(c)", "37 CFR 1.121", "35 U.S.C. 132(a)"],
        [RULE, (["amendment"], 1, "stating the amendment and its support in the application as filed")], [MISSING],
        ["Is every added word supported by the application as filed (no new matter)?",
         "Does the reply show how the amendment avoids each applied reference?",
         "Is this the narrowest amendment that works? Narrowing amendments limit later equivalents.",
         "If the action is final, will the amendment be entered?"]),
    # ---- 103
    "no-obviousness-missing-limitation": S("103",
        "Even combined, the references do not teach or suggest a claim limitation.",
        ["MPEP 2143.03"], [RULE, CLAIM], [MISSING],
        ["Does the response address the combination and not each reference alone?",
         "Would the limitation be an obvious variation or within ordinary skill even though no reference shows it?",
         "Is the limitation actually in the claim, not only in the specification?"]),
    "no-rationale-to-combine": S("103",
        "The Office Action does not articulate a reasoned basis, with the required findings, for combining or modifying the references.",
        ["MPEP 2143", "MPEP 2141"], [RULE, EXAM], (),
        ["Which rationale does the examiner rely on, and which of its required findings is missing?",
         "Is the argument only that the references contain no express suggestion to combine? That alone fails.",
         "Is the argument only that the examiner used hindsight? That alone fails if the reasoning rests on prior knowledge."]),
    "combination-defeats-reference": S("103",
        "The proposed modification would change the principle of operation of a reference or make it unsatisfactory for its intended purpose.",
        ["MPEP 2143.01", "MPEP 2145"], [RULE, EXAM, FACT("showing, from the reference, how it operates or what it is for", 1, ART)], (),
        ["Is the incompatibility technical, not merely a matter of cost or physical fit?",
         "Does the examiner propose bodily incorporation, or only use of the reference's teaching?"]),
    "teaching-away": S("103",
        "A reference criticizes, discredits or discourages the claimed approach.",
        ["MPEP 2141.02", "MPEP 2145"], [RULE, FACT("quoting or describing the discouraging passage of the reference", 1, ART)], (),
        ["Does the reference discourage the claimed approach, or only prefer an alternative?",
         "Is the reference read as a whole, including parts that point the other way?"]),
    "no-reasonable-expectation-of-success": S("103",
        "A skilled person would not have reasonably expected the combination to succeed.",
        ["MPEP 2143.02"], [RULE, FACT("showing unpredictability or prior failure, from the art or a declaration", 1, ART + DECL)], (),
        ["Is the showing evidence, not attorney argument?", "Is absolute predictability being demanded? Only a reasonable expectation is required."]),
    "non-analogous-art": S("103",
        "A reference is neither in the inventor's field of endeavor nor reasonably pertinent to the problem addressed.",
        ["MPEP 2141.01(a)"],
        [RULE, FACT("stating the field and problem of the application, from the specification", 1, SPEC),
         FACT("stating the field and problem of the reference", 1, ART)], (),
        ["Are both tests addressed (same field; reasonably pertinent to the problem)?",
         "Is the problem framed from the specification, not narrowed after the fact?"]),
    "objective-indicia": S("103",
        "Objective evidence (unexpected results, commercial success, long-felt need, failure of others, copying, praise) weighs against obviousness.",
        ["MPEP 716.01-716.06", "37 CFR 1.132", "MPEP 2145"],
        [RULE, FACT("stating the evidence, from a declaration of record", 1, DECL)],
        [(["argument", "fact"], 1, "showing a nexus between the evidence and the claimed features")],
        ["Is there a nexus between the evidence and what is claimed?",
         "Are unexpected results commensurate in scope with the claims and compared with the closest prior art?",
         "Is the evidence in a declaration? An attorney's statement is not evidence."]),
    "official-notice-traversed": S("103",
        "A fact the examiner took official notice of, or called common knowledge, is not one capable of instant and unquestionable demonstration.",
        ["MPEP 2144.03", "37 CFR 1.104(d)(2)", "37 CFR 1.111(b)"],
        [RULE, EXAM, (["fact", "absence", "argument"], 1, "giving a specific reason the noticed fact is not common knowledge or well known")], (),
        ["Does the traverse say specifically why the fact is not common knowledge? A bare request for evidence is not an adequate traverse.",
         "Is the traverse made in this reply? A fact not adequately traversed is taken as admitted prior art.",
         "Is the noticed fact the principal evidence for the rejection, or does it fill a small gap?"]),
    "not-mere-design-choice": S("103",
        "A difference the examiner dismissed by a rule of thumb from case law (change of size, shape or sequence, duplication, rearrangement, automation, making integral or separable) matters to how the invention works.",
        ["MPEP 2144.04"],
        [RULE, EXAM, FACT("showing, from the specification or a declaration, the function or result the feature produces", 1, SPEC + DECL)], (),
        ["Did the examiner explain why the precedent applies to these facts, or only cite it?",
         "Does the evidence show the feature is critical, or yields a new or unexpected result?",
         "Is the function relied on actually required by the claim?"]),
    "range-criticality-shown": S("103",
        "A claimed range or value that overlaps or lies near the prior art is not obvious because it is critical: it achieves results that are unexpected relative to the prior art range.",
        ["MPEP 2144.05", "MPEP 716.02"],
        [RULE, CLAIM, FACT("stating the comparative results, from the specification or a declaration", 1, SPEC + DECL)], (),
        ["Are the results unexpected, and a difference in kind and not merely in degree?",
         "Does the showing cover the whole claimed range and compare against the closest prior art?",
         "Does the prior art range touch or overlap the claimed one? If a prior art example falls inside it, the issue is anticipation."]),
    "parameter-not-result-effective": S("103",
        "Optimizing a parameter was not routine because the prior art did not recognize it as affecting the result, or the disclosed range is too broad to invite optimization.",
        ["MPEP 2144.05"],
        [RULE, EXAM],
        [(["absence"], 1, "stating that the applied references do not recognize the parameter as affecting the result")],
        ["Is there any recognition in the art that the parameter affects the result? That is enough to make it result-effective.",
         "Did the examiner explain why optimization was routine and success reasonably expected?",
         "Was the parameter's effect first disclosed in the applicant's own specification?"]),
    "product-differs-in-structure": S("102/103",
        "A product claimed by its process differs from the prior art product, because the process steps give it distinct structure or properties.",
        ["MPEP 2113"],
        [RULE, CLAIM, FACT("stating the evidence of a structural or property difference", 1, DECL + SPEC + ART)], (),
        ["Is the difference shown by evidence (normally a comparison), not by argument about the process?",
         "Do the recited steps imply structure (as 'welded' or 'molded' can)?",
         "Has the examiner given a rationale that the products appear the same or similar? If so the burden is on the applicant."]),
    "functional-language-distinguishes": S("claim interpretation",
        "A functional, preamble or 'adapted to' recitation limits the claim, and the prior art structure does not meet it.",
        ["MPEP 2111.02", "MPEP 2111.04", "MPEP 2114"],
        [RULE, CLAIM, FACT("showing the reference's structure is not capable of the recited function, or lacks the structure the recitation implies", 1, ART + DECL)], (),
        ["Does the recitation require structure, or only state an intended use? Prior art that is capable of the use meets an intended-use recitation.",
         "For a preamble: does it give life and meaning to the claim, or was it relied on to distinguish the art?",
         "Has the examiner explained why the function is inherent? If so the burden has shifted to the applicant."]),
    # ---- 112
    "written-description-shown": S("112(a)",
        "The application as filed shows possession of the claimed subject matter.",
        ["MPEP 2163"], [RULE, CLAIM, FACT("pointing to the supporting disclosure in the application as filed", 1, SPEC)], (),
        ["Is support shown for the limitation as claimed, including its full breadth?",
         "For a genus: are representative species or identifying characteristics disclosed?",
         "Did the examiner identify the limitation at issue and give reasons? A general allegation of unpredictability is not enough."]),
    "enablement-shown": S("112(a)",
        "A skilled person could make and use the full scope of the claim without undue experimentation.",
        ["MPEP 2164", "MPEP 2164.01(a)"],
        [RULE, CLAIM, FACT("addressing the undue-experimentation factors from the specification, the art or a declaration", 1, SPEC + ART + DECL)], (),
        ["Is enablement shown across the full scope of the claim?",
         "Which factors did the examiner rely on, and is each answered?",
         "Does the examiner's objection concern something the claim does not require?"]),
    "definite-as-written": S("112(b)",
        "The claim language, read in light of the specification, has a clear meaning.",
        ["MPEP 2173"], [RULE, CLAIM, (["fact", "claim_construction"], 1, "showing the standard or meaning the specification supplies")], (),
        ["For a term of degree, does the specification give a standard for measuring it?",
         "Would amending be cheaper and safer than arguing? During examination the applicant is expected to amend ambiguous claims.",
         "Is the rejection really about breadth? Breadth is not indefiniteness."]),
    "indefiniteness-cured-by-amendment": S("112(b)",
        "The language the examiner found unclear has been replaced or clarified by amendment.",
        ["37 CFR 1.111(b)-(c)", "37 CFR 1.121", "MPEP 2173"],
        [EXAM, (["amendment"], 1, "stating the clarifying amendment and its support")], (),
        ["Does the amendment remove every term the examiner identified?", "Is the new wording supported by the application as filed?",
         "Does the clarification narrow the claim more than needed?"]),
    "means-plus-function-supported": S("112(f)",
        "Either the limitation does not invoke 112(f), or the specification discloses corresponding structure.",
        ["MPEP 2181"], [RULE, CLAIM, FACT("identifying the corresponding structure disclosed in the specification", 1, SPEC)], (),
        ["Does the term name structure to a skilled person, or is it a generic placeholder?",
         "For a computer-implemented function, is an algorithm disclosed, not just a general-purpose computer?",
         "If 112(f) applies, is the narrower scope acceptable?"]),
    # ---- 101
    "eligible-no-exception-recited": S("101",
        "The claim does not recite a judicial exception (Step 2A, prong one).",
        ["MPEP 2106.04", "MPEP 2106.07(a)-(b)"], [RULE, CLAIM, EXAM], (),
        ["Did the examiner identify the exception as recited in the claim and say why it is one?",
         "For an alleged mental process: can the limitation practically be performed in the human mind?",
         "Does the claim merely involve an exception, or set it forth?"]),
    "eligible-practical-application": S("101",
        "The claim as a whole integrates any exception into a practical application (Step 2A, prong two).",
        ["MPEP 2106.04(d)", "MPEP 2106.05(a)-(c), (e)"],
        [RULE, CLAIM, FACT("pointing to the description of the technical improvement, in the specification or a declaration", 1, SPEC + DECL)], (),
        ["Is the improvement described in the specification and reflected in the claim language?",
         "Do the additional elements do more than say 'apply it', add extra-solution activity, or name a field of use?",
         "Would a declaration establishing the state of the art at filing help?"]),
    "eligible-significantly-more": S("101",
        "The additional elements amount to significantly more than the exception, or the examiner has not supported a finding that they are well-understood, routine and conventional (Step 2B).",
        ["MPEP 2106.05", "MPEP 2106.07(a)"], [RULE, EXAM], (),
        ["Did the examiner support the well-understood, routine, conventional finding in one of the required ways?",
         "Are the additional elements considered in combination, not only one by one?",
         "Does the argument rest only on adding a generic computer? That does not overcome the rejection."]),
    # ---- double patenting
    "claims-patentably-distinct": S("double patenting",
        "The pending claims are patentably distinct from the reference claims, so the nonstatutory double patenting rejection is improper.",
        ["MPEP 804"], [RULE, CLAIM, FACT("stating what the reference claims recite", 1, ART)], (),
        ["Is the comparison claim to claim, not claim to the reference's specification?",
         "Would distinguishing the claims create an admission that matters elsewhere?"]),
    "terminal-disclaimer-filed": S("double patenting",
        "A terminal disclaimer obviates the nonstatutory double patenting rejection.",
        ["37 CFR 1.321(c)-(d)", "MPEP 804.02"], [(["procedural"], 1, "stating that the terminal disclaimer is filed")], (),
        ["Is the rejection statutory (same invention)? A terminal disclaimer cannot cure that.",
         "Are the application and the reference commonly owned, and will they stay so?",
         "Does the reply avoid conceding that the claims are obvious over the reference claims?"]),
    # ---- across grounds
    "allowable-by-dependency": S("any",
        "A dependent claim is patentable for at least the reasons given for the claim it depends from.",
        ["35 U.S.C. 112(d)"],
        [(["conclusion"], 1, "stating that the base claim is patentable over the rejection"), CLAIM], (),
        ["Was the dependent claim rejected on an additional reference or ground that the base-claim argument does not reach?",
         "Does the dependent claim add a limitation worth arguing separately, in case the base claim falls?"]),
    "prima-facie-case-not-made": S("any",
        "The Office Action does not identify where a claim element is found or otherwise fails to set out the rejection.",
        ["35 U.S.C. 132(a)", "37 CFR 1.104(c)(2)", "MPEP 707.07"], [RULE, CLAIM],
        [(["absence"], 1, "stating that the Office Action, read as a whole, identifies no basis for the element", ["office_action"])],
        ["Is the omission real, or is the mapping elsewhere in the action (an earlier paragraph, a claim chart)?",
         "Will this only buy a better-explained rejection? Consider pairing it with a substantive argument."]),
    "restriction-traversed": S("restriction",
        "The restriction or election requirement is improper: the inventions are not independent or distinct, or examining them together imposes no serious burden.",
        ["35 U.S.C. 121", "37 CFR 1.143", "MPEP 803"],
        [RULE, EXAM, (["procedural"], 1, "stating the election made")], (),
        ["Is an election made? A traverse without an election is not a complete reply.",
         "Does arguing the inventions are not distinct risk an admission that one is obvious over the other?",
         "Is a divisional the better course?"]),
    "finality-premature": S("final rejection",
        "The action should not have been made final because it contains a new ground not necessitated by the applicant's amendment.",
        ["MPEP 706.07(a)", "37 CFR 1.113"],
        [RULE, FACT("stating what the earlier action and reply contained", 1, ["prosecution_history"]),
         FACT("stating the new ground in the present action", 1, ["office_action"])], (),
        ["Was the new ground necessitated by an amendment or by a late IDS?",
         "Is the request made promptly, and is a full reply still filed in time?"]),
    "objection-cured-by-amendment": S("objection",
        "An objection to the claims, specification or drawings is overcome by amendment or replacement drawing sheets.",
        ["37 CFR 1.111(b)", "37 CFR 1.121"], [EXAM, (["amendment"], 1, "stating the correcting amendment")], (),
        ["Does the amendment add new matter?", "Should the objection be held in abeyance until allowable subject matter is indicated?"]),
    "objection-traversed": S("objection",
        "An objection is wrong on the record: the feature is shown, the term has antecedent basis, the form is correct.",
        ["37 CFR 1.111(b)", "37 CFR 1.83(a)"],
        # 0.3.5: the rule slot takes authority only (statute, regulation, MPEP), never the examiner's own words
        [(["rule"], 1, "stating the form requirement the objection invokes, e.g. 37 CFR 1.83(a)", ["statute", "regulation", "mpep"]), EXAM,
         FACT("pointing to where the application shows what the examiner says is missing", 1, SPEC)], (),
        ["Is correcting it cheaper than arguing?", "For a drawing objection: is the claimed feature actually illustrated, or only described?"]),
    # 0.3.5 (patents lane OBJ): where no statute, rule or MPEP sentence states the requirement (a bare "informalities"
    # objection), the reply may still show that the paper of record does not contain what the action says it does.
    # No rule slot: the conclusion is only that the objection does not apply to the paper of record. K: 37 CFR 1.111(b)
    # (the reply points out the supposed errors in the examiner's action), MPEP 714.02 (comply or specifically traverse).
    "objection-defect-not-in-record": S("objection",
        "The Office Action says the paper contains a defect at a named place, and the paper of record at that place does not contain it: the objection does not apply to the paper of record. No rule is applied.",
        ["37 CFR 1.111(b)", "MPEP 714.02"],
        [(["examiner_position"], 1, "quoting the words the Office Action says are in the paper, and the place it names", ["office_action"]),
         (["fact", "claim_language"], 1, "quoting the paper of record at the place the Office Action names", ["application", "claims", "prosecution_history"])], (),
        ["Is the paper quoted the paper of record (the claims or specification as last entered), at the very place the Office Action names?",
         "Is correcting it cheaper than arguing?"]),
    # 0.3.4 (operator ruling, 8 Dec 2026: add the scheme; the move should be rare). V: 37 CFR 1.111(b), MPEP 714.02,
    # MPEP 804 I.B.1 and 37 CFR 1.85(a) read in the local verbatim cache (R-01.2024; eCFR 2026-09-24).
    "held-in-abeyance": S("objection",
        "A request that an objection or requirement as to form, not necessary to further consideration of the claims, be held in abeyance until allowable subject matter is indicated (37 CFR 1.111(b)). Rarely the right move: a rejection is never held in abeyance, nor (unless the Office action says otherwise) an objection to the drawings.",
        ["37 CFR 1.111(b)", "MPEP 714.02", "MPEP 804, subsection I.B.1", "37 CFR 1.85(a)"],
        [(["rule"], 1, "stating 37 CFR 1.111(b), which allows the request for matters of form only", ["regulation"]), (["examiner_position"], 1, "stating the objection or requirement as to form", ["office_action"])], (),
        ["Is the objection or requirement one of form, not necessary to further consideration of the claims?", "Is it an objection to the drawings? Unless the Office action says otherwise, objections to the drawings in a utility or plant application are not held in abeyance (37 CFR 1.85(a)).", "Is it a rejection rather than an objection? A rejection, double patenting included, is not held in abeyance (MPEP 804, subsection I.B.1).", "Would correcting the matter now cost less than carrying it to allowance?"]),
    "claim-construction": S("claim interpretation",
        "A claim term has a stated meaning under the broadest reasonable interpretation consistent with the specification.",
        ["MPEP 2111", "MPEP 2111.01"], [CLAIM, FACT("pointing to how the specification uses or defines the term", 1, SPEC)], (),
        ["Is a limitation being imported from the specification into the claim?",
         "Is the examiner's reading unreasonably broad in light of the specification, or merely broader than preferred?",
         "Will the construction argued here limit the claim later (prosecution disclaimer)?"]),
}
pack["schemes"] = schemes

# ---- grounds: the situations ------------------------------------------------
def G(title, authority, must_show, moves, schemes_, review, verified):
    return {"title": title, "authority": authority, "examiner_must_show": must_show, "moves": moves,
            "schemes": schemes_, "review": review, "verified": verified}

grounds = {
    "102": G("Anticipation", ["35 U.S.C. 102", "MPEP 2131", "MPEP 2112"],
        ["A single reference that qualifies as prior art", "Every claim element disclosed in it, expressly or inherently",
         "The elements arranged as the claim requires", "For inherency: a basis in fact or technical reasoning that the feature necessarily follows"],
        ["argue", "amend", "declaration (1.130 exception; evidence against inherency)", "interview"],
        ["no-anticipation-missing-element", "no-anticipation-mischaracterized", "no-anticipation-not-arranged-as-claimed",
         "no-inherency", "reference-not-prior-art", "product-differs-in-structure", "distinguished-by-amendment"],
        "appeal", "V: MPEP 2131, 2112, 2113. P: 102(b) exceptions and 1.130 practice."),
    "103": G("Obviousness", ["35 U.S.C. 103", "MPEP 2141-2145"],
        ["The scope and content of the prior art, from analogous references", "The differences from the claim, taken as a whole",
         "The level of ordinary skill", "An articulated rationale with its required findings",
         "A reasonable expectation of success", "Consideration of any objective evidence of record"],
        ["argue", "amend", "declaration (1.132 evidence)", "interview"],
        ["no-obviousness-missing-limitation", "no-rationale-to-combine", "combination-defeats-reference", "teaching-away",
         "no-reasonable-expectation-of-success", "non-analogous-art", "objective-indicia", "no-inherency",
         "reference-not-prior-art", "product-differs-in-structure", "distinguished-by-amendment"],
        "appeal", "V: MPEP 2143 rationales A-E and their findings, 2145 rebuttal arguments. P: 2141, 2143.01-.03, 716."),
    "103-official-notice": G("Obviousness resting on official notice or common knowledge", ["MPEP 2144.03", "37 CFR 1.104(d)(2)"],
        ["That the noticed fact is capable of instant and unquestionable demonstration", "The explicit basis and technical reasoning for the notice",
         "After an adequate traverse: documentary evidence, or an affidavit if relying on personal knowledge"],
        ["traverse specifically in this reply", "amend", "interview"],
        ["official-notice-traversed"], "appeal", "V: MPEP 2144.03."),
    "103-design-choice": G("Obviousness resting on a case-law rule of thumb", ["MPEP 2144.04"],
        ["Why the precedent applies to the facts of this claim, not just a citation to it"],
        ["argue with evidence of criticality or function", "declaration", "amend"],
        ["not-mere-design-choice", "objective-indicia"], "appeal", "V: MPEP 2144.04."),
    "103-ranges": G("Obviousness of ranges and optimization", ["MPEP 2144.05", "MPEP 2131.03"],
        ["An overlapping, enclosing or close prior art range; or general conditions plus a reason optimization was routine",
         "A reasonable expectation of success"],
        ["argue criticality with comparative data", "argue teaching away", "argue the parameter was not recognized as result-effective", "amend the range"],
        ["range-criticality-shown", "parameter-not-result-effective", "teaching-away", "objective-indicia"],
        "appeal", "V: MPEP 2144.05, 2131.03."),
    "claim-interpretation": G("Disputes about what the claim requires", ["MPEP 2111-2111.05", "MPEP 2114", "MPEP 2113"],
        ["The broadest reasonable interpretation consistent with the specification",
         "For a functional recitation treated as met: why the prior art structure is capable of, or inherently performs, the function"],
        ["argue construction", "amend to recite structure", "declaration"],
        ["claim-construction", "functional-language-distinguishes", "product-differs-in-structure"],
        "appeal", "V: MPEP 2111, 2111.01, 2111.02, 2111.04, 2111.05, 2113, 2114."),
    "priority": G("Entitlement to an earlier filing date", ["35 U.S.C. 119, 120", "MPEP 211.05"],
        ["Which claims the earlier application does not support under 112(a)"],
        ["argue support in the earlier application", "amend to supported subject matter", "perfect the priority or benefit claim", "accept the later date and distinguish the intervening art"],
        ["earlier-filing-supports-claim", "reference-not-prior-art"], "appeal (when it underlies a rejection)", "V: MPEP 211.05. K: how a foreign priority claim is perfected."),
    "112a-written-description": G("Written description", ["35 U.S.C. 112(a)", "MPEP 2163"],
        ["The claim limitation at issue", "Reasons a skilled person would not recognize possession of it in the application as filed"],
        ["argue (point to support)", "amend to supported language", "declaration"],
        ["written-description-shown", "distinguished-by-amendment"], "appeal",
        "V: MPEP 2163 part III.A and 2163.03 (page truncated before 2163.04-.07). P: genus rules."),
    "112a-enablement": G("Enablement", ["35 U.S.C. 112(a)", "MPEP 2164"],
        ["Why the full scope could not be made and used without undue experimentation, by reference to the Wands factors"],
        ["argue", "amend to narrow scope", "declaration"], ["enablement-shown", "claim-construction"], "appeal", "P: MPEP 2164, 2164.01(a). Not re-read."),
    "112b": G("Indefiniteness", ["35 U.S.C. 112(b)", "MPEP 2173"],
        ["The claim language that is unclear and why"], ["amend (usual)", "argue", "interview"],
        ["indefiniteness-cured-by-amendment", "definite-as-written", "means-plus-function-supported", "claim-construction"], "appeal", "P: MPEP 2173, 2181. Not re-read."),
    "101": G("Subject-matter eligibility", ["35 U.S.C. 101", "MPEP 2106", "MPEP 2106.07"],
        ["Step 2A prong one: the judicial exception as recited in the claim, and why it is one",
         "Step 2A prong two: the additional elements, and why they do not integrate it into a practical application",
         "Step 2B: why the additional elements are not significantly more",
         "Support for any finding that elements are well-understood, routine and conventional"],
        ["argue", "amend", "declaration (1.132)", "interview"],
        ["eligible-no-exception-recited", "eligible-practical-application", "eligible-significantly-more"], "appeal",
        "V: MPEP 2106.07(a)-(b). P: step structure and considerations; 2025-2026 developments (Desjardins, eligibility declarations) not checked."),
    "double-patenting": G("Double patenting", ["35 U.S.C. 101 (statutory)", "MPEP 804"],
        ["Statutory: the same invention claimed twice", "Nonstatutory: claims not patentably distinct from claims of a commonly owned patent or application"],
        ["argue", "terminal disclaimer (nonstatutory only)", "amend"],  # 0.3.4: no abeyance (MPEP 804 I.B.1)
        ["claims-patentably-distinct", "terminal-disclaimer-filed"], "appeal", "P: MPEP 804, 804.02. Recent decisions not checked."),
    "restriction": G("Restriction or election of species", ["35 U.S.C. 121", "37 CFR 1.141-1.146", "MPEP 803"],
        ["Independent or distinct inventions", "A serious search or examination burden"],
        ["elect without traverse", "elect with traverse", "petition after the requirement is made final"],
        ["restriction-traversed"], "petition", "P: 37 CFR 1.142-1.146, MPEP 803. Not re-read."),
    "objection": G("Objections (form), including drawings", ["37 CFR 1.111(b)", "37 CFR 1.83(a)", "37 CFR 1.121(d)", "37 CFR 1.181"],
        ["The informality in the claims, specification or drawings"],
        ["amend or file replacement sheets", "argue", "hold in abeyance", "petition"],
        ["objection-cured-by-amendment", "objection-traversed", "objection-defect-not-in-record", "held-in-abeyance"], "petition", "P: PatentAssist prosecution reference. K: drawing practice (MPEP 608.02 not reached)."),
    "final": G("Final rejection", ["37 CFR 1.113", "37 CFR 1.114", "37 CFR 1.116", "MPEP 706.07"],
        ["That any new ground was necessitated by the applicant's amendment or a late IDS"],
        ["after-final amendment (1.116)", "request for continued examination", "notice of appeal, with or without pre-appeal request",
         "continuation", "request withdrawal of finality", "interview"],
        ["finality-premature"], "petition (finality); appeal (merits)", "P: PatentAssist prosecution reference. MPEP 706.07 not re-read."),
    "any": G("Across all grounds", ["35 U.S.C. 132(a)", "35 U.S.C. 112(d)", "37 CFR 1.104", "MPEP 707.07"],
        ["The reasons for the rejection, and the particular part of each reference relied on"],
        ["argue", "interview"], ["prima-facie-case-not-made", "allowable-by-dependency"], "appeal", "K: not checked this pass."),
}
pack["grounds"] = grounds
pack_path.write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n", "utf-8", newline="\n")

# ---- pack schema: allow the new fields ----------------------------------------
sp = root / "src/lexpile/schema/pack.schema.json"
sch = json.loads(sp.read_text("utf-8"))
sprops = sch["$defs"]["scheme"]["properties"]
sch["$defs"]["type"]["properties"]["standalone"] = {"type": "boolean", "description": "A sentence of this type may stand without anything resting on it (no unused-premise advice)."}
sprops["ground"] = {"type": "string"}
sprops["authority"] = {"type": "array", "items": {"type": "string"}}
strs = {"type": "array", "items": {"type": "string"}}
sch["$defs"]["ground"] = {
    "type": "object", "required": ["title", "examiner_must_show", "schemes"], "additionalProperties": False,
    "properties": {"title": {"type": "string"}, "authority": strs, "examiner_must_show": strs, "moves": strs,
                   "schemes": strs, "review": {"type": "string"}, "verified": {"type": "string"}},
}
sch["properties"]["grounds"] = {"type": "object", "additionalProperties": {"$ref": "#/$defs/ground"}}
sp.write_text(json.dumps(sch, indent=2, ensure_ascii=False) + "\n", "utf-8", newline="\n")

# ---- the human-readable map ----------------------------------------------------
L = []
A = L.append
A("# Patent prosecution: map of situations\n")
A("8 December 2026. Generated from the `us-patent-prosecution` pack (v0.3.5) by `tools/build_patent_pack.py`, so this page and the pack cannot drift apart.\n")
A("**What this is.** For each situation an Office Action can present: what the examiner has to show, the moves open to the applicant, and the argument forms (schemes) a reply can use, each with the premises it needs and the questions a reviewer should ask of it.\n")
A("**Where it comes from.** The breakdown follows PatentAssist (kvngnsn/patentassist, commit 0b57e72, 19 Nov 2026; its reference files are CC0), read in full for `modules/prosecution.md`, `references/prosecution.md` and `references/examiner-review.md`, and by section for 102/103, 112 and 101. PatentAssist is a guide to structure, not an authority. The authority is the MPEP and the rules.\n")
A("**How far it is checked.** Each situation carries a mark: **V** = I fetched the MPEP section on 7 December 2026 and the point is there; **P** = taken from PatentAssist, which cites the MPEP section named, and I did not re-read the section; **K** = general knowledge, not checked. The wording of schemes and critical questions is mine. **None of this has been reviewed by a practitioner. Correct it from practice.**\n")
A("**Limits.** US utility prosecution only. Responses only: no application drafting, appeal briefs, PTAB, reissue or reexamination. Scheme slots are checked by sentence type and count, not by what the sentences say.\n")
A("## Three ideas taken from PatentAssist\n")
A("1. **Every element of the examiner's mapping is in one of four states**: properly mapped, *uncharted* (no passage named), *mischaracterized* (the passage does not say it), or *assumed* (official notice or inherency without evidence). The last three are argument targets. In the pack these are `prima-facie-case-not-made`, `no-anticipation-mischaracterized` and `no-inherency`.")
A("2. **Per rejection, the applicant chooses among moves**: argue, amend, cancel, submit a declaration, interview first, or a mix. The choice has costs that the argument itself does not show: narrowing amendments and argued distinctions limit later claim scope.")
A("3. **Completeness is checkable**: every rejection, objection and claim listed in the Office Action must get a response. The pack does not enforce this yet (it needs the undecided `issues` proposal).\n")
A("## Rules for remarks (from PatentAssist `references/prosecution.md` §10)\n")
A("- Argue only what is needed to overcome the rejection.\n- Argue the claim words; do not characterize \"the invention\" broadly or disparage alternatives.\n- Do not concede that unamended claims were anticipated or obvious.\n- Cite support for every amendment.\n")
A("These are candidates for validator warnings or a reviewer checklist. Not built.\n")
A("## Situations\n")
for gid, g in grounds.items():
    A(f"### {g['title']}  (`{gid}`)\n")
    A(f"Authority: {'; '.join(g['authority'])}. Reviewed by: {g['review']}. Checked: {g['verified']}\n")
    A("The examiner must show:\n")
    for m in g["examiner_must_show"]:
        A(f"- {m}")
    A(f"\nMoves: {'; '.join(g['moves'])}.\n")
    A("| Scheme | The argument | Premises needed | Side premises | Ask of it |")
    A("| --- | --- | --- | --- | --- |")
    for sid in g["schemes"]:
        s = schemes[sid]
        prem = "; ".join(f"{p['min']}× {'/'.join(p['types'])}" for p in s["premises"])
        side = "; ".join(f"{p['min']}× {'/'.join(p['types'])}: {p['description']}" for p in s.get("side_premises", [])) or "—"
        cq = " ".join(s.get("critical_questions", [])[:2])
        A(f"| `{sid}` | {s['description']} ({'; '.join(s['authority'])}) | {prem} | {side} | {cq} |")
    A("")
A("## Arguments the MPEP says fail on their own (MPEP 2145, fetched 7 December 2026)\n")
A("A reviewer, or a later validator rule, should flag an obviousness response that rests only on one of these:\n")
for x in ["Attorney argument where evidence is needed.", "Attacking the references one at a time when the rejection is over their combination.",
          "The number of references combined.", "Limitations that are in the specification but not in the claim.",
          "That the combination would be uneconomical, as opposed to technically incompatible.", "The age of the references, without evidence that others tried and failed.",
          "Hindsight, where the examiner's reasoning rests only on what was known before filing.", "That the references contain no express suggestion to combine.",
          "An additional advantage or latent property that would flow naturally from the prior art.", "That the field is unpredictable, as a reason the obviousness framework does not apply."]:
    A(f"- {x}")
A("\n## What is not checked by the tool\n")
A("- Scheme slots are checked by sentence type, count and the kind of source a premise cites. Whether the premise says what the slot needs is a judgment.")
A("- An examiner-position sentence can carry `attrs: {mapping: uncharted | mischaracterized | assumed}`. The tool then requires that something answers it. It does not check that every claim element has been given a mapping state.")
A("- Nothing yet checks that every rejection, objection and claim in the Office Action gets a response.")
A("\n## Completeness\n")
A("Whether this list of situations is complete is an **open question**. It is tracked in `PATENT-COVERAGE.md`, generated from the ledger `coverage/us-patent-prosecution.json`: the example responses read so far, each move in them mapped to a scheme or recorded as a gap, and the candidate situations not yet built. Extend the ledger, not this page.")
A("\nStill unverified: 2025-2026 eligibility and double-patenting developments reported by PatentAssist (Ex parte Desjardins, subject-matter-eligibility declarations, Ex parte Baurin).")
(root / "PATENT-SITUATIONS.md").write_text("\n".join(L) + "\n", "utf-8", newline="\n")
print(len(schemes), "schemes;", len(grounds), "grounds")
