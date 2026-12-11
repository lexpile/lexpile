"""Rule statements, and the argument schemes read from the Lexpile pack.

SCHEMES is READ from a copy of Lexpile's us-patent-prosecution pack shipped in
``lexpile/patentprosecution/officeaction/data`` (version and sha256 below): the scheme names, the grounds each
answers (the pack grounds that list it), the premise and side-premise slots
(types, counts, source kinds) and the critical questions. Nothing about a pack
scheme is typed in here except which rule sentence(s) it rests on (SCHEME_RULE)
and how each critical question is used (the tag file, see CQ_TAGS).
``use_pack(path)`` swaps in another pack file.

Two entries are not in the pack ("acknowledged-allowable", "falls-with"); they are
listed in NOT_IN_PACK and compile as declared gaps. "held-in-abeyance" is a pack
scheme from pack 0.3.4 on (ground objection only).

RULES holds the rule sentences (lane RULES proposal, part D.1, applied by lane
APPLY on 8 December 2026). Each is a ``Rule``: the text, its links, its form
("quote": the source's exact words, printed in quotation marks; "paraphrase":
printed without quotation marks, cited with "See", and carrying the exact spans
it is built from), the authority it is pinned to (a short extract shipped in
``lexpile/patentprosecution/officeaction/data/authority``) and whether it is for print only.

VERIFIED says how each rule was checked. Every rule here was compared with its
authority by a MODEL (lane RULES, 8 Dec 2026; exact match after folding
typography and spacing), not by a person. The operator's ruling of 8 Dec 2026:
a model check counts as verified for now, under the same accepted-risk decision
as the judge, and the certificate says so. Each record carries the sha256 of the
text it was made for: a one-word edit to a rule un-verifies it.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import NamedTuple

SOURCES = {
    "usc": {"id": "usc", "kind": "statute", "citation": "35 U.S.C."},
    "cfr": {"id": "cfr", "kind": "regulation", "citation": "37 C.F.R."},
    "mpep": {"id": "mpep", "kind": "mpep", "citation": "MPEP",
             "version": "Rev. 01.2024 (the latest on uspto.gov on 8 December 2026); each rule's section "
                        "revision mark is in its verification record"},
    "verdegaal": {"id": "verdegaal", "kind": "case",
                  "citation": "Verdegaal Bros. v. Union Oil Co. of Cal., 814 F.2d 628, {pin} (Fed. Cir. 1987)",
                  "short": "Verdegaal, 814 F.2d at {pin}"},
    "wilson": {"id": "wilson", "kind": "case",
               "citation": "In re Wilson, 424 F.2d 1382, {pin} (CCPA 1970)",
               "short": "Wilson, 424 F.2d at {pin}"},
    "ksr": {"id": "ksr", "kind": "case",
            "citation": "KSR Int'l Co. v. Teleflex Inc., 550 U.S. 398, {pin} (2007) (quoting In re Kahn, 441 F.3d "
                        "977, 988 (Fed. Cir. 2006))",
            "short": "KSR, 550 U.S. at {pin}"},
}


class Rule(NamedTuple):
    """A rule sentence. ``RULES[key][0]`` is the text and ``[1]`` the links, as before."""
    text: str
    links: list
    form: str = "quote"  # "quote" | "paraphrase"
    spans: tuple = ()  # the source's exact words the text is made of (for a quote: the whole text)
    pin: tuple = ()  # ((kind, section), ...): where the pinned extract comes from
    print_only: bool = False  # statute text: printed when wanted, never the judging standard
    authority: str = ""  # the authority as the proposal gives it, in words


def _m(section, extra=""):
    return [("mpep", {"scheme": "section", "section": section + (f" ({extra})" if extra else "")})]


def _u(section):
    return [("usc", {"scheme": "section", "section": section})]


def _c(section):
    return [("cfr", {"scheme": "section", "section": section})]


def _span_of(text: str) -> str:
    """A quotation's own words: "[T]he burden" was "the burden" in the source."""
    if len(text) > 3 and text[0] == "[" and text[2] == "]":
        return text[1].lower() + text[3:]
    return text


def Q(text, links, pin, authority="", print_only=False) -> Rule:
    return Rule(text, links, "quote", (_span_of(text),), tuple(pin), print_only, authority)


def P(text, links, pin, spans, authority="") -> Rule:
    return Rule(text, links, "paraphrase", tuple(spans), tuple(pin), False, authority)


RULES: dict[str, Rule] = {
    # ---- needed first by the three real cases (101, 112(a), 112(b), 112(f), double patenting, objections,
    # prima facie case, premature finality)
    "no-exception-recited": Q(
        "If the claim does not recite a judicial exception (a law of nature, natural phenomenon, or abstract idea), "
        "then the claim cannot be directed to a judicial exception (Step 2A: NO), and thus the claim is eligible at "
        "Pathway B without further analysis", _m("2106.04"), [("mpep", "2106.04")], "MPEP 2106.04"),
    "practical-application": Q(
        "If the additional elements in the claim integrate the recited exception into a practical application of the "
        "exception, then the claim is not directed to the judicial exception (Step 2A: NO) and thus is eligible at "
        "Pathway B", _m("2106.04"), [("mpep", "2106.04")], "MPEP 2106.04"),
    "significantly-more": Q(
        "Evaluating additional elements to determine whether they amount to an inventive concept requires considering "
        "them both individually and in combination to ensure that they amount to significantly more than the judicial "
        "exception itself", _m("2106.05, subsection I"), [("mpep", "2106.05")], "MPEP 2106.05, subsection I"),
    "eligibility-burden": Q(
        "[T]he initial burden is on the examiner to explain why a claim or claims are ineligible for patenting clearly "
        "and specifically, so that applicant has sufficient notice and is able to effectively respond",
        _m("2106.07"), [("mpep", "2106.07")], "MPEP 2106.07"),
    "step-2b-support": Q(
        "Examiners should not assert that an additional element (or combination of elements) is well-understood, "
        "routine, or conventional unless the examiner finds, and expressly supports the rejection in writing with "
        "one or more of the following", _m("2106.07(a), subsection III"), [("mpep", "2106.07(a)")],
        "MPEP 2106.07(a), subsection III"),
    "possession": Q(
        "To satisfy the written description requirement, a patent specification must describe the claimed invention "
        "in sufficient detail that one skilled in the art can reasonably conclude that the inventor had possession "
        "of the claimed invention", _m("2163, subsection I"), [("mpep", "2163")], "MPEP 2163, subsection I"),
    "description-presumed": Q(
        "A description as filed is presumed to be adequate, unless or until sufficient evidence or reasoning to the "
        "contrary has been presented by the examiner to rebut the presumption", _m("2163.04"),
        [("mpep", "2163.04")], "MPEP 2163.04"),
    "enablement": P(
        "The specification must teach those skilled in the art how to make and use the full scope of the claimed "
        "invention without undue experimentation",
        _m("2164.08", "quoting In re Wright, 999 F.2d 1557, 1561 (Fed. Cir. 1993)"), [("mpep", "2164.08")],
        ["teach those skilled in the art how to make and use the full scope of the claimed invention without"],
        "MPEP 2164.08 (quoting In re Wright, 999 F.2d 1557, 1561 (Fed. Cir. 1993))"),
    "enablement-burden": Q(
        "In order to make a rejection, the examiner has the initial burden to establish a reasonable basis to question "
        "the enablement provided for the claimed invention", _m("2164.04"), [("mpep", "2164.04")], "MPEP 2164.04"),
    "indefiniteness": Q(
        "[A] claim is indefinite when the boundaries of the protected subject matter are not clearly delineated and "
        "the scope is unclear", _m("2173.02, subsection I"), [("mpep", "2173.02")], "MPEP 2173.02, subsection I"),
    "breadth-not-indefiniteness": Q(
        "Breadth of a claim is not to be equated with indefiniteness",
        _m("2173.04", "citing In re Miller, 441 F.2d 689 (CCPA 1971)"), [("mpep", "2173.04")],
        "MPEP 2173.04 (citing In re Miller, 441 F.2d 689 (CCPA 1971))"),
    "amend-ambiguous": Q(
        "During prosecution, applicant has an opportunity and a duty to amend ambiguous claims to clearly and "
        "precisely define the metes and bounds of the claimed invention", _m("2173.02"), [("mpep", "2173.02")],
        "MPEP 2173.02"),
    "mpf-presumption": Q(
        "[A] claim limitation that does not use the term \"means\" or \"step\" will trigger the rebuttable presumption "
        "that 35 U.S.C. 112(f) does not apply", _m("2181, subsection I"), [("mpep", "2181")],
        "MPEP 2181, subsection I"),
    "mpf-structure": Q(
        "The standard is whether the words of the claim are understood by persons of ordinary skill in the art to "
        "have a sufficiently definite meaning as the name for structure",
        _m("2181, subsection I", "quoting Williamson v. Citrix Online, LLC, 792 F.3d 1339, 1349 (Fed. Cir. 2015)"),
        [("mpep", "2181")],
        "Williamson v. Citrix Online, LLC, 792 F.3d 1339, 1349 (Fed. Cir. 2015), as quoted in MPEP 2181, subsection I"),
    "means-plus-function": Q(
        "An element in a claim for a combination may be expressed as a means or step for performing a specified "
        "function without the recital of structure, material, or acts in support thereof, and such claim shall be "
        "construed to cover the corresponding structure, material, or acts described in the specification and "
        "equivalents thereof", _u("112(f)"), [("usc", "112(f)")], "35 U.S.C. 112(f)"),
    "double-patenting": Q(
        "A nonstatutory double patenting rejection is appropriate where the conflicting claims are not identical, but "
        "at least one examined application claim is not patentably distinct from the reference claim(s) because the "
        "examined application claim is either anticipated by, or would have been obvious over, the reference claim(s)",
        _m("804, subsection II.B"), [("mpep", "804")], "MPEP 804, subsection II.B"),
    "terminal-disclaimer": Q(
        "A rejection based on a nonstatutory type of double patenting can be avoided by filing a terminal disclaimer "
        "in the application or proceeding in which the rejection is made", _m("804.02, subsection II"),
        [("mpep", "804.02")], "MPEP 804.02, subsection II"),
    "drawings-show": Q(
        "The drawing in a nonprovisional application must show every feature of the invention specified in the "
        "claims", _c("1.83(a)"), [("cfr", "1.83")], "37 C.F.R. 1.83(a)"),
    "drawing-corrections": P(
        "Any change to an application drawing must comply with 37 CFR 1.84 and must be submitted on a replacement "
        "sheet of drawings", _c("1.121(d)"), [("cfr", "1.121")],
        ["Any changes to an application drawing must be in compliance with § 1.84",
         "must be submitted on a replacement sheet of drawings"], "37 C.F.R. 1.121(d)"),
    "no-new-matter": Q(
        "No amendment shall introduce new matter into the disclosure of the invention", _u("132(a)"),
        [("usc", "132(a)")], "35 U.S.C. 132(a)"),
    "abeyance": Q(
        "If the reply is with respect to an application, a request may be made that objections or requirements as to "
        "form not necessary to further consideration of the claims be held in abeyance until allowable subject matter "
        "is indicated", _c("1.111(b)"), [("cfr", "1.111")], "37 C.F.R. 1.111(b)"),
    "complete-reply": Q(
        "The reply by the applicant or patent owner must be reduced to a writing which distinctly and specifically "
        "points out the supposed errors in the examiner's action and must reply to every ground of objection and "
        "rejection in the prior Office action", _c("1.111(b)"), [("cfr", "1.111")], "37 C.F.R. 1.111(b)"),
    "reasons-stated": Q(
        "[T]he Director shall notify the applicant thereof, stating the reasons for such rejection, or objection or "
        "requirement, together with such information and references as may be useful in judging of the propriety of "
        "continuing the prosecution of his application", _u("132(a)"), [("usc", "132(a)")], "35 U.S.C. 132(a)"),
    "particular-part": Q(
        "When a reference is complex or shows or describes inventions other than that claimed by the applicant, the "
        "particular part relied on must be designated as nearly as practicable", _c("1.104(c)(2)"),
        [("cfr", "1.104")], "37 C.F.R. 1.104(c)(2)"),
    # lane FIG2: the second sentence of 1.104(c)(2), checked word for word against the live eCFR (8 Dec 2026)
    "pertinence-explained": Q(
        "The pertinence of each reference, if not apparent, must be clearly explained and each rejected claim "
        "specified", _c("1.104(c)(2)"), [("cfr", "1.104")], "37 C.F.R. 1.104(c)(2)"),
    "finality": Q(
        "Second or any subsequent actions on the merits shall be final, except where the examiner introduces a new "
        "ground of rejection that is neither necessitated by applicant's amendment of the claims, nor based on "
        "information submitted in an information disclosure statement filed during the period set forth in 37 CFR "
        "1.97(c) with the fee set forth in 37 CFR 1.17(p)", _m("706.07(a)"), [("mpep", "706.07(a)")],
        "MPEP 706.07(a)"),
    # ---- the rest
    "anticipation": Q(
        "A claim is anticipated only if each and every element as set forth in the claim is found, either expressly "
        "or inherently described, in a single prior art reference",
        [("verdegaal", {"scheme": "page", "page": "631"}), ("mpep", {"scheme": "section", "section": "2131"})],
        [("mpep", "2131")], "Verdegaal Bros. v. Union Oil Co. of Cal., 814 F.2d 628, 631 (Fed. Cir. 1987); MPEP 2131"),
    "arranged-as-claimed": Q(
        "The elements must be arranged as required by the claim",
        _m("2131", "citing In re Bond, 910 F.2d 831 (Fed. Cir. 1990)"), [("mpep", "2131")],
        "MPEP 2131 (citing In re Bond, 910 F.2d 831 (Fed. Cir. 1990))"),
    "inherency": Q(
        "The fact that a certain result or characteristic may occur or be present in the prior art is not sufficient "
        "to establish the inherency of that result or characteristic",
        _m("2112, subsection IV", "citing In re Rijckaert, 9 F.3d 1531, 1534 (Fed. Cir. 1993)"), [("mpep", "2112")],
        "MPEP 2112, subsection IV (citing In re Rijckaert, 9 F.3d 1531, 1534 (Fed. Cir. 1993))"),
    "inherency-basis": Q(
        "In relying upon the theory of inherency, the examiner must provide a basis in fact and/or technical reasoning "
        "to reasonably support the determination that the allegedly inherent characteristic necessarily flows from "
        "the teachings of the applied prior art",
        _m("2112, subsection IV", "quoting Ex parte Levy, 17 USPQ2d 1461, 1464 (Bd. Pat. App. & Inter. 1990)"),
        [("mpep", "2112")],
        "MPEP 2112, subsection IV (quoting Ex parte Levy, 17 USPQ2d 1461, 1464 (Bd. Pat. App. & Inter. 1990))"),
    "all-limitations": Q(
        "All words in a claim must be considered in judging the patentability of that claim against the prior art",
        [("wilson", {"scheme": "page", "page": "1385"}), ("mpep", {"scheme": "section", "section": "2143.03"})],
        [("mpep", "2143.03")], "In re Wilson, 424 F.2d 1382, 1385 (CCPA 1970); MPEP 2143.03"),
    "differences-explained": Q(
        "Office personnel must explain why the difference(s) between the prior art and the claimed invention would "
        "have been obvious to one of ordinary skill in the art", _m("2141, subsection III"), [("mpep", "2141")],
        "MPEP 2141, subsection III"),
    "articulated-reasoning": Q(
        "[R]ejections on obviousness grounds cannot be sustained by mere conclusory statements; instead, there must be "
        "some articulated reasoning with some rational underpinning to support the legal conclusion of obviousness",
        [("ksr", {"scheme": "page", "page": "418"})], [("case", "ksr")],
        "KSR Int'l Co. v. Teleflex Inc., 550 U.S. 398, 418 (2007) (quoting In re Kahn, 441 F.3d 977, 988 "
        "(Fed. Cir. 2006))")._replace(spans=(  # the bracket is the opinion's own (it quotes Kahn)
        "[R]ejections on obviousness grounds cannot be sustained by mere conclusory statements; instead, there must be "
        "some articulated reasoning with some rational underpinning to support the legal conclusion of obviousness",)),
    "as-a-whole": Q(
        "A prior art reference must be considered in its entirety, i.e., as a whole, including portions that would "
        "lead away from the claimed invention", _m("2141.02, subsection VI"), [("mpep", "2141.02")],
        "MPEP 2141.02, subsection VI"),
    "teaching-away": P(
        "A reference teaches away when it criticizes, discredits, or otherwise discourages the solution claimed; its "
        "mere disclosure of more than one alternative is not a teaching away",
        _m("2141.02, subsection VI", "quoting In re Fulton, 391 F.3d 1195, 1201 (Fed. Cir. 2004)"),
        [("mpep", "2141.02"), ("mpep", "2143.01")],
        ["criticize, discredit, or otherwise discourage the solution claimed",
         "mere disclosure of more than one alternative"],
        "MPEP 2141.02, subsection VI (quoting In re Fulton, 391 F.3d 1195, 1201 (Fed. Cir. 2004))"),
    "intended-purpose": Q(
        "If a proposed modification would render the prior art invention being modified unsatisfactory for its "
        "intended purpose, there may be no suggestion or motivation to make the proposed modification",
        _m("2143.01, subsection V", "citing In re Gordon, 733 F.2d 900 (Fed. Cir. 1984)"), [("mpep", "2143.01")],
        "MPEP 2143.01, subsection V (citing In re Gordon, 733 F.2d 900 (Fed. Cir. 1984))"),
    "principle-of-operation": Q(
        "If the proposed modification or combination of the prior art would change the principle of operation of the "
        "prior art invention being modified, then the teachings of the references are not sufficient to render the "
        "claims prima facie obvious",
        _m("2143.01, subsection VI", "citing In re Ratti, 270 F.2d 810 (CCPA 1959)"), [("mpep", "2143.01")],
        "MPEP 2143.01, subsection VI (citing In re Ratti, 270 F.2d 810 (CCPA 1959))"),
    "expectation-of-success": Q(
        "Where there is a reason to modify or combine the prior art to achieve the claimed invention, the claims may "
        "be rejected as prima facie obvious provided there is also a reasonable expectation of success",
        _m("2143.02, subsection I"), [("mpep", "2143.02")], "MPEP 2143.02, subsection I"),
    "analogous-art": P(
        "To be used in an obviousness rejection, a reference must be analogous art: from the same field of endeavor "
        "as the claimed invention, or reasonably pertinent to the problem faced by the inventor",
        _m("2141.01(a), subsection I", "citing In re Bigio, 381 F.3d 1320, 1325 (Fed. Cir. 2004)"),
        [("mpep", "2141.01(a)")],
        ["analogous art", "same field of endeavor as the claimed invention", "reasonably pertinent to the problem"],
        "MPEP 2141.01(a), subsection I (citing In re Bigio, 381 F.3d 1320, 1325 (Fed. Cir. 2004))"),
    "objective-indicia": Q(
        "Affidavits or declarations, when timely presented, containing evidence of criticality or unexpected results, "
        "commercial success, long-felt but unsolved needs, failure of others, skepticism of experts, etc., must be "
        "considered by the examiner in determining the issue of obviousness of claims for patentability under 35 "
        "U.S.C. 103", _m("716.01(a)"), [("mpep", "716.01(a)")], "MPEP 716.01(a)"),
    "official-notice": Q(
        "If applicant adequately traverses the examiner's assertion of official notice, the examiner must provide "
        "documentary evidence in the next Office action if the rejection is to be maintained",
        _m("2144.03, subsection C"), [("mpep", "2144.03")], "MPEP 2144.03, subsection C"),
    "official-notice-scope": Q(
        "It would not be appropriate for the examiner to take official notice of facts without citing a prior art "
        "reference where the facts asserted to be well known are not beyond dispute, or are not capable of instant and "
        "unquestionable demonstration as being well-known", _m("2144.03, subsection A"), [("mpep", "2144.03")],
        "MPEP 2144.03, subsection A"),
    "criticality-over-precedent": Q(
        "If the applicant has demonstrated the criticality of a specific limitation, it would not be appropriate to "
        "rely solely on case law as the rationale to support an obviousness rejection", _m("2144.04"),
        [("mpep", "2144.04")], "MPEP 2144.04"),
    "precedent-applied": Q(
        "In formulating any rejection invoking legal precedent, the examiner must take care to ensure that the "
        "rationale is explained and shown to apply to the facts at hand", _m("2144.04"), [("mpep", "2144.04")],
        "MPEP 2144.04"),
    "range-criticality": Q(
        "Applicants can rebut a prima facie case of obviousness by showing the criticality of the range",
        _m("2144.05, subsection III.A"), [("mpep", "2144.05")], "MPEP 2144.05, subsection III.A"),
    "result-effective": Q(
        "Applicants may rebut a prima facie case of obviousness based on optimization of a variable disclosed in a "
        "range in the prior art by showing that the claimed variable was not recognized in the prior art to be a "
        "result-effective variable", _m("2144.05, subsection III.C"), [("mpep", "2144.05")],
        "MPEP 2144.05, subsection III.C"),
    "product-structure": Q(
        "The structure implied by the process steps should be considered when assessing the patentability of "
        "product-by-process claims over the prior art", _m("2113, subsection I"), [("mpep", "2113")],
        "MPEP 2113, subsection I"),
    "functional-language": Q(
        "A functional limitation must be evaluated and considered, just like any other limitation of the claim, for "
        "what it fairly conveys to a person of ordinary skill in the pertinent art in the context in which it is used",
        _m("2173.05(g)"), [("mpep", "2173.05(g)")], "MPEP 2173.05(g)"),
    "prior-art-date": P(
        "Under 35 U.S.C. 102(a)(1), a disclosure is prior art only if it was available to the public before the "
        "effective filing date of the claimed invention", _u("102(a)(1)"), [("usc", "102")],
        ["available to the public before the effective filing date of the claimed invention"], "35 U.S.C. 102(a)(1)"),
    "prior-art-exception": P(
        "A disclosure made 1 year or less before the effective filing date of a claimed invention shall not be prior "
        "art to the claimed invention under subsection (a)(1) if the disclosure was made by the inventor or joint "
        "inventor or by another who obtained the subject matter disclosed directly or indirectly from the inventor or "
        "a joint inventor", _u("102(b)(1)(A)"), [("usc", "102")],
        ["A disclosure made 1 year or less before the effective filing date of a claimed invention shall not be prior "
         "art to the claimed invention under subsection (a)(1) if",
         "the disclosure was made by the inventor or joint inventor or by another who obtained the subject matter "
         "disclosed directly or indirectly from the inventor or a joint inventor"], "35 U.S.C. 102(b)(1)(A)"),
    "priority": P(
        "For the benefit of an earlier filing date, the disclosure of the invention in the prior application and in "
        "the later-filed application must be sufficient to comply with the requirements of 35 U.S.C. 112(a)",
        _m("211.05, subsection I"), [("mpep", "211.05")],
        ["the disclosure of the invention in the prior application and in the later-filed application must be "
         "sufficient to comply with the requirements of 35 U.S.C. 112(a)"], "MPEP 211.05, subsection I"),
    "amendment-avoids": Q(
        "The applicant or patent owner must also show how the amendments avoid such references or objections",
        _c("1.111(c)"), [("cfr", "1.111")], "37 C.F.R. 1.111(c)"),
    "restriction": Q(
        "If the search and examination of all the claims in an application can be made without serious burden, the "
        "examiner must examine them on the merits, even though they include claims to independent or distinct "
        "inventions", _m("803"), [("mpep", "803")], "MPEP 803"),
    "broadest-reasonable": Q(
        "During patent examination, the pending claims must be \"given their broadest reasonable interpretation "
        "consistent with the specification\"",
        _m("2111", "quoting Phillips v. AWH Corp., 415 F.3d 1303, 1316 (Fed. Cir. 2005) (en banc)"),
        [("mpep", "2111")], "MPEP 2111 (quoting Phillips v. AWH Corp., 415 F.3d 1303, 1316 (Fed. Cir. 2005) (en banc))"),
    "dependent-claims": Q(
        "A claim in dependent form shall be construed to incorporate by reference all the limitations of the claim to "
        "which it refers", _u("112(d)"), [("usc", "112(d)")], "35 U.S.C. 112(d)"),
    "indefiniteness-examination": Q(
        "During examination, after applying the broadest reasonable interpretation consistent with the specification "
        "to the claim, if the metes and bounds of the claimed invention are not clear, the claim is indefinite and "
        "should be rejected", _m("2173.02, subsection I", "citing In re Packard, 751 F.3d 1307, 1311 (Fed. Cir. 2014)"),
        [("mpep", "2173.02")], "MPEP 2173.02, subsection I (citing In re Packard, 751 F.3d 1307, 1311 (Fed. Cir. 2014))"),
    # ---- objections (lane OBJ, 8 Dec 2026): the 25 "pin now" sentences of lane RULES' objection proposal, part 2.1.
    # Each is the sentence of the authority an objection rests on (role and targets in OBJECTION_RULES); the examiner's
    # own words never fill a rule slot. Pinned from the local cache (lanes/OBJ/pin_objection_rules.py).
    "claim-support": Q(
        "[T]he terms and phrases used in the claims must find clear support or antecedent basis in the description so "
        "that the meaning of the terms in the claims may be ascertainable by reference to the description",
        _c("1.75(d)(1)"), [("cfr", "1.75")], "37 C.F.R. 1.75(d)(1)"),
    "multiple-dependent-alternative": Q(
        "Any dependent claim which refers to more than one other claim (\"multiple dependent claim\") shall refer to "
        "such other claims in the alternative only", _c("1.75(c)"), [("cfr", "1.75")], "37 C.F.R. 1.75(c)"),
    "multiple-dependent-basis": Q(
        "A multiple dependent claim shall not serve as a basis for any other multiple dependent claim", _c("1.75(c)"),
        [("cfr", "1.75")], "37 C.F.R. 1.75(c)"),
    "dependent-form": Q(
        "One or more claims may be presented in dependent form, referring back to and further limiting another claim "
        "or claims in the same application", _c("1.75(c)"), [("cfr", "1.75")], "37 C.F.R. 1.75(c)"),
    # pinned, but never offered as a traversal rule (operator ruling: no traversal of a duplicate-claim objection on
    # the merits; NO_TRAVERSAL_RULES)
    "claims-differ": Q(
        "More than one claim may be presented provided they differ substantially from each other and are not unduly "
        "multiplied", _c("1.75(b)"), [("cfr", "1.75")], "37 C.F.R. 1.75(b)"),
    "duplicate-after-allowance": Q(
        "[I]t is proper after allowing one claim to object to the other claim under 37 CFR 1.75 as being a substantial "
        "duplicate of the allowed claim", _m("608.01(m)"), [("mpep", "608.01(m)")], "MPEP 608.01(m)"),
    "claim-numbering-preserved": Q(
        "The original numbering of the claims must be preserved throughout the prosecution", _c("1.126"),
        [("cfr", "1.126")], "37 C.F.R. 1.126"),
    "added-claims-numbered": Q(
        "When claims are added, they must be numbered by the applicant consecutively beginning with the number next "
        "following the highest numbered claim previously presented (whether entered or not)", _c("1.126"),
        [("cfr", "1.126")], "37 C.F.R. 1.126"),
    "claim-capital-period": Q(
        "Each claim begins with a capital letter and ends with a period", _m("608.01(m)"), [("mpep", "608.01(m)")],
        "MPEP 608.01(m)"),
    "claim-periods": Q(
        "Periods may not be used elsewhere in the claims except for abbreviations", _m("608.01(m)"),
        [("mpep", "608.01(m)")], "MPEP 608.01(m)"),
    "british-spelling": Q(
        "Examiners should not object to the specification and/or claims in patent applications merely because "
        "applicants are using British English spellings (e.g., colour) rather than American English spellings",
        _m("608.01"), [("mpep", "608.01")], "MPEP 608.01"),
    "title-specific": Q(
        "The title of the invention may not exceed 500 characters in length and must be as short and specific as "
        "possible", _c("1.72(a)"), [("cfr", "1.72")], "37 C.F.R. 1.72(a)"),
    "title-descriptive": Q(
        "Where the title is not descriptive of the invention claimed, the examiner should require the substitution of "
        "a new title that is clearly indicative of the invention to which the claims are directed", _m("606.01"),
        [("mpep", "606.01")], "MPEP 606.01"),
    "abstract-concise": Q(
        "The abstract must be as concise as the disclosure permits, preferably not exceeding 150 words in length",
        _c("1.72(b)"), [("cfr", "1.72")], "37 C.F.R. 1.72(b)"),
    "abstract-length-check": Q(
        "Abstracts exceeding 15 lines of text or 150 words should be checked to see that they are as concise as the "
        "disclosure permits", _m("608.01(b)"), [("mpep", "608.01(b)")], "MPEP 608.01(b)"),
    "abstract-phraseology": Q(
        "The form and legal phraseology often used in patent claims, such as \"means\" and \"said,\" should be avoided",
        _m("608.01(b)"), [("mpep", "608.01(b)")], "MPEP 608.01(b)"),
    "marks-capitalized": Q(
        "Marks should be identified by capitalizing each letter of the mark (in the case of word or letter marks) or "
        "otherwise indicating the description of the mark (in the case of marks in the form of a symbol or device or "
        "other nontextual form)", _m("608.01(v), subsection II"), [("mpep", "608.01(v)")],
        "MPEP 608.01(v), subsection II"),
    "incorporation-hyperlink": Q(
        "An incorporation by reference by hyperlink or other form of browser executable code is not permitted",
        _c("1.57(e)"), [("cfr", "1.57")], "37 C.F.R. 1.57(e)"),
    "new-matter-any-part": Q(
        "[I]nformation contained in any one of the specification, claims or drawings of the application as filed may "
        "be added to any other part of the application without introducing new matter", _m("2163.06"),
        [("mpep", "2163.06")], "MPEP 2163.06"),
    "new-matter-identified": Q(
        "The subject matter which is considered to be new matter must be clearly identified by the examiner",
        _m("608.04"), [("mpep", "608.04")], "MPEP 608.04"),
    "views-described": Q(
        "When there are drawings, there shall be a brief description of the several views of the drawings",
        _c("1.74"), [("cfr", "1.74")], "37 C.F.R. 1.74"),
    "views-referred": Q(
        "[T]he detailed description of the invention shall refer to the different views by specifying the numbers of "
        "the figures and to the different parts by use of reference letters or numerals (preferably the latter)",
        _c("1.74"), [("cfr", "1.74")], "37 C.F.R. 1.74"),
    "reference-characters-consistent": Q(
        "The same part of an invention appearing in more than one view of the drawing must always be designated by the "
        "same reference character, and the same reference character must never be used to designate different parts",
        _c("1.84(p)(4)"), [("cfr", "1.84")], "37 C.F.R. 1.84(p)(4)"),
    "reference-characters-described": Q(
        "Reference characters not mentioned in the description shall not appear in the drawings", _c("1.84(p)(5)"),
        [("cfr", "1.84")], "37 C.F.R. 1.84(p)(5)"),
    "reference-characters-drawn": Q(
        "Reference characters mentioned in the description must appear in the drawings", _c("1.84(p)(5)"),
        [("cfr", "1.84")], "37 C.F.R. 1.84(p)(5)"),
    # ---- statute text: for print only, never the standard a judge is given (operator's ruling 3)
    "written-description": Q(
        "The specification shall contain a written description of the invention, and of the manner and process of "
        "making and using it, in such full, clear, concise, and exact terms as to enable any person skilled in the art "
        "to which it pertains, or with which it is most nearly connected, to make and use the same", _u("112(a)"),
        [("usc", "112(a)")], "35 U.S.C. 112(a)", print_only=True),
    "definiteness": Q(
        "The specification shall conclude with one or more claims particularly pointing out and distinctly claiming "
        "the subject matter which the inventor or a joint inventor regards as the invention", _u("112(b)"),
        [("usc", "112(b)")], "35 U.S.C. 112(b)", print_only=True),
    "eligibility": Q(
        "Whoever invents or discovers any new and useful process, machine, manufacture, or composition of matter, or "
        "any new and useful improvement thereof, may obtain a patent therefor, subject to the conditions and "
        "requirements of this title", _u("101"), [("usc", "101")], "35 U.S.C. 101", print_only=True),
}

# Rules whose words may include "well known", "routine" or "conventional": exact quotations that describe the
# EXAMINER's assertion (rulings 6 and 7). Nothing else may.
WORDS_ALLOWED = ("official-notice-scope", "step-2b-support")
# A paraphrase is held to 45 words; this one is the statute's own words with the list marker "(A) the" left out.
LONG_PARAPHRASE = ("prior-art-exception",)

# scheme -> the rule premise(s) it rests on by default. () : no rule (the pack has no rule slot and no exact
# sentence exists); nothing is printed or shown for it (ruling 4).
SCHEME_RULE: dict[str, tuple] = {
    "no-anticipation-missing-element": ("anticipation",),
    "no-anticipation-mischaracterized": ("anticipation",),
    "no-anticipation-not-arranged-as-claimed": ("arranged-as-claimed",),
    "no-inherency": ("inherency",),
    "reference-not-prior-art": ("prior-art-date",),
    "earlier-filing-supports-claim": ("priority",),
    "distinguished-by-amendment": ("amendment-avoids",),
    "no-obviousness-missing-limitation": ("all-limitations", "differences-explained"),  # ruling 5: both
    "no-rationale-to-combine": ("articulated-reasoning",),
    "combination-defeats-reference": ("intended-purpose",),
    "teaching-away": ("teaching-away", "as-a-whole"),
    "no-reasonable-expectation-of-success": ("expectation-of-success",),
    "non-analogous-art": ("analogous-art",),
    "objective-indicia": ("objective-indicia",),
    "official-notice-traversed": ("official-notice", "official-notice-scope"),  # ruling 6
    "not-mere-design-choice": ("criticality-over-precedent",),
    "range-criticality-shown": ("range-criticality",),
    "parameter-not-result-effective": ("result-effective",),
    "product-differs-in-structure": ("product-structure",),
    "functional-language-distinguishes": ("functional-language",),
    "written-description-shown": ("possession", "description-presumed"),
    "enablement-shown": ("enablement", "enablement-burden"),
    "definite-as-written": ("indefiniteness",),
    "indefiniteness-cured-by-amendment": (),  # lane FIG2: amend-ambiguous removed from the scheme (its record kept)
    "means-plus-function-supported": ("mpf-presumption",),
    "eligible-no-exception-recited": ("no-exception-recited",),
    "eligible-practical-application": ("practical-application",),
    "eligible-significantly-more": ("significantly-more", "step-2b-support"),  # ruling 7
    "claims-patentably-distinct": ("double-patenting",),
    "terminal-disclaimer-filed": ("terminal-disclaimer",),
    "allowable-by-dependency": ("dependent-claims",),
    "prima-facie-case-not-made": ("reasons-stated",),  # + particular-part against 102 and 103 (rule_keys)
    "restriction-traversed": ("restriction",),
    "finality-premature": ("finality",),
    "objection-cured-by-amendment": (),  # drawings: drawing-corrections (rule_keys)
    "objection-traversed": (),  # the author names the authority the objection rests on (rules=); no default
    "objection-defect-not-in-record": (),  # pack 0.3.5 (lane OBJ): no rule slot; the record shows the result
    "claim-construction": (),
    "held-in-abeyance": ("abeyance",),
    "acknowledged-allowable": (),
    "falls-with": (),
}
# The other rules an argument may name instead (Argue(..., rules=(...))): "by which the argument asserts".
SCHEME_RULE_OPTIONS: dict[str, tuple] = {
    "no-inherency": ("inherency-basis",),
    "reference-not-prior-art": ("prior-art-exception",),
    "combination-defeats-reference": ("principle-of-operation",),
    "not-mere-design-choice": ("precedent-applied",),
    "definite-as-written": ("breadth-not-indefiniteness", "indefiniteness-examination"),
    "means-plus-function-supported": ("mpf-structure", "means-plus-function"),
    "eligible-significantly-more": ("eligibility-burden",),
    "objection-cured-by-amendment": ("drawing-corrections",),
    "objection-traversed": (),  # filled below from OBJECTION_RULES (lane OBJ): every objection rule but claims-differ
    "claim-construction": ("broadest-reasonable",),
    "prima-facie-case-not-made": ("particular-part", "pertinence-explained"),  # lane FIG2: the designation argument
}


# ------------------------------------------------------------------ objections (lane OBJ, 8 Dec 2026)
# The rule premise of objection-traversed is an exact pinned sentence of the authority the objection rests on, with
# its role (lane RULES' objection proposal, adopted): "requirement" (the form requirement; the traversal shows from the
# record that it is met), "limit" (an objection should not be made in stated circumstances; the traversal shows them),
# "burden" (the examiner must state the reasons or identify the matter; the traversal shows the action does not).
# "targets": what the objection must be to (Item.target). "counterparts": the MPEP sections whose opening reproduces
# the regulation or statute and that hold the exact sentence (folded), found by lanes/OBJ/pin_objection_rules.py in the
# local cache; a cited section matches the rule's own citation or any counterpart.
OBJECTION_ROLES = ("requirement", "limit", "burden")
_ALL_TARGETS = ("claims", "specification", "title", "abstract", "drawings", "amendment", "papers")
_NM = ("specification", "claims", "drawings", "amendment")
OBJECTION_RULES: dict[str, dict] = {
    "claim-support": {"role": "requirement", "targets": ("specification", "claims"), "counterparts": ("608.01(i)",)},
    "multiple-dependent-alternative": {"role": "requirement", "targets": ("claims",),
                                       "counterparts": ("608.01(i)", "608.01(n)")},
    "multiple-dependent-basis": {"role": "requirement", "targets": ("claims",), "counterparts": ("608.01(i)", "608.01(n)")},
    "dependent-form": {"role": "requirement", "targets": ("claims",), "counterparts": ("608.01(i)", "608.01(n)")},
    "claims-differ": {"role": "requirement", "targets": ("claims",), "counterparts": ("2173.05(n)", "608.01(i)")},
    "duplicate-after-allowance": {"role": "limit", "targets": ("claims",), "counterparts": ()},
    "claim-numbering-preserved": {"role": "requirement", "targets": ("claims",), "counterparts": ("608.01(j)",)},
    "added-claims-numbered": {"role": "requirement", "targets": ("claims",), "counterparts": ("608.01(j)",)},
    "claim-capital-period": {"role": "requirement", "targets": ("claims",), "counterparts": ()},
    "claim-periods": {"role": "requirement", "targets": ("claims",), "counterparts": ()},
    "british-spelling": {"role": "limit", "targets": ("specification", "claims"), "counterparts": ()},
    "title-specific": {"role": "requirement", "targets": ("title",), "counterparts": ("606",)},
    "title-descriptive": {"role": "requirement", "targets": ("title",), "counterparts": ()},
    "abstract-concise": {"role": "requirement", "targets": ("abstract",), "counterparts": ("608.01(b)",)},
    "abstract-length-check": {"role": "limit", "targets": ("abstract",), "counterparts": ()},
    "abstract-phraseology": {"role": "requirement", "targets": ("abstract",), "counterparts": ()},
    "marks-capitalized": {"role": "requirement", "targets": ("specification",), "counterparts": ()},
    "incorporation-hyperlink": {"role": "requirement", "targets": ("specification",), "counterparts": ()},
    "new-matter-any-part": {"role": "requirement", "targets": _NM, "counterparts": ()},
    "new-matter-identified": {"role": "burden", "targets": _NM, "counterparts": ()},
    "views-described": {"role": "requirement", "targets": ("specification",), "counterparts": ("608.01(f)",)},
    "views-referred": {"role": "requirement", "targets": ("specification",), "counterparts": ()},
    "reference-characters-consistent": {"role": "requirement", "targets": ("drawings",), "counterparts": ()},
    "reference-characters-described": {"role": "requirement", "targets": ("drawings", "specification"),
                                       "counterparts": ()},
    "reference-characters-drawn": {"role": "requirement", "targets": ("drawings",), "counterparts": ()},
    # reused, already pinned
    "drawings-show": {"role": "requirement", "targets": ("drawings",), "counterparts": ("608.02(d)",)},
    "no-new-matter": {"role": "requirement", "targets": _NM, "counterparts": ("608.04",)},
    "reasons-stated": {"role": "burden", "targets": _ALL_TARGETS, "counterparts": ("608.04",)},
}
# Operator ruling (lane OBJ): no traversal of a duplicate-claim objection on the merits. The answers are a cure, or the
# limit rule duplicate-after-allowance when the action's own (quoted) disposition shows neither claim is allowed.
NO_TRAVERSAL_RULES: dict[str, str] = {
    "claims-differ": "a duplicate-claim objection is not traversed on the merits; the two answers allowed are a cure "
                     "(cancel or amend one claim: ObjectionCured / CureByAmendment), or the limit rule "
                     "'duplicate-after-allowance' (MPEP 608.01(m)) with the action's own disposition of both claims, "
                     "quoted, showing neither claim is allowed"}
# The 18 verified "on demand" sentences of the proposal (part 2.2): NOT pinned. Pin one (the extract, the record, an
# entry above) only when a case needs it. key -> (role, authority, text).
OBJECTION_ON_DEMAND: dict[str, tuple] = {
    "dependent-reference": ("requirement", "35 U.S.C. 112(d)", "[A] claim in dependent form shall contain a reference "
                            "to a claim previously set forth and then specify a further limitation of the subject matter "
                            "claimed"),
    "canceled-not-renumbered": ("requirement", "37 C.F.R. 1.126", "When claims are canceled the remaining claims must "
                                "not be renumbered"),
    "claims-numbered": ("requirement", "37 C.F.R. 1.75(f)", "If there are several claims, they shall be numbered "
                        "consecutively in Arabic numerals"),
    "claim-indentation": ("requirement", "37 C.F.R. 1.75(i)", "Where a claim sets forth a plurality of elements or "
                          "steps, each element or step of the claim should be separated by a line indentation"),
    "reference-parentheses": ("requirement", "MPEP 608.01(m)", "The reference characters, however, should be enclosed "
                              "within parentheses so as to avoid confusion with other numbers or characters which may "
                              "appear in the claims"),
    "following-claim-clear": ("limit", "MPEP 608.01(n)", "[I]n situations where a claim refers to a numerically "
                              "following claim and the dependency is clear, both as presented and as it will be "
                              "renumbered at issue, all claims should be examined on the merits and no objection as to "
                              "form need be made"),
    "inherent-antecedent": ("limit", "MPEP 2173.05(e)", "Inherent components of elements recited have antecedent basis "
                            "in the recitation of the elements themselves"),
    "marks-permitted": ("limit", "MPEP 608.01(v), subsection I", "If the product, service, or organization to which a "
                        "mark refers is set forth in such language that its identity is clear, examiners are authorized "
                        "to permit the use of the mark if it is distinguished from common descriptive nouns by "
                        "capitalization"),
    "incorporation-form": ("requirement", "37 C.F.R. 1.57(c)", "(paraphrase) An incorporation by reference must be set "
                           "forth in the specification, must express a clear intent to incorporate by reference by "
                           "using the root words \"incorporat(e)\" and \"reference\", and must clearly identify the "
                           "referenced patent, application, or publication"),
    "essential-material": ("requirement", "37 C.F.R. 1.57(d)", "\"Essential material\" may be incorporated by "
                           "reference, but only by way of an incorporation by reference to a U.S. patent or U.S. patent "
                           "application publication, which patent or patent application publication does not itself "
                           "incorporate such essential material by reference"),
    "no-new-matter-rule": ("requirement", "37 C.F.R. 1.121(f)", "No amendment may introduce new matter into the "
                           "disclosure of an application"),
    "disclosure-includes-claims": ("requirement", "MPEP 608.04", "In establishing a disclosure, applicant may rely not "
                                   "only on the specification and drawing as filed but also on the claims present on "
                                   "the filing date of the application if their content justifies it"),
    "detail-shown": ("requirement", "MPEP 608.02(d)", "Any structural detail that is of sufficient importance to be "
                     "described should be shown in the drawing"),
    "views-numbered": ("requirement", "37 C.F.R. 1.84(u)(1)", "The different views must be numbered in consecutive "
                       "Arabic numerals, starting with 1, independent of the numbering of the sheets and, if possible, "
                       "in the order in which they appear on the drawing sheet(s)"),
    "prior-art-legend": ("requirement", "MPEP 608.02(g)", "However, where needed to understand applicant's invention, "
                         "they may be retained if designated by a legend such as \"Prior Art.\""),
    "own-terminology": ("limit", "MPEP 608.01(g)", "An applicant is ordinarily permitted to use his or her own "
                        "terminology, as long as it can be understood"),
    "objection-reasons": ("burden", "37 C.F.R. 1.104(a)(2)", "The reasons for any adverse action or any objection or "
                          "requirement will be stated in an Office action"),
    "comply-or-traverse": ("-", "MPEP 714.02", "[A] complete reply must either comply with the formal requirements or "
                           "specifically traverse each one not complied with"),
}
SCHEME_RULE_OPTIONS["objection-traversed"] = tuple(k for k in OBJECTION_RULES if k not in NO_TRAVERSAL_RULES)

_CITE_PATTERNS = (
    ("cfr", r"(?:37\s*C\.?\s*F\.?\s*R\.?|\bCFR)\s*(?:§+\s*)?(1\.\d+(?:\s*\([a-z0-9]+\))*)"),
    ("usc", r"35\s*U\.?\s*S\.?\s*C\.?\s*(?:§+\s*)?(\d+(?:\s*\([a-z0-9]+\))*)"),
    ("mpep", r"MPEP\s*(?:§+\s*)?(\d{3,4}(?:\.\d+)*(?:\s*\([a-z0-9]+\))*)"),
)


def parse_citations(text: str) -> list[tuple[str, str]]:
    """Each authority a text cites, as (kind, section): "37 CFR 1.84(p)(5)" -> ("cfr", "1.84(p)(5)"); "35 U.S.C.
    132(a)" -> ("usc", "132(a)"); "MPEP § 608.01(m)" -> ("mpep", "608.01(m)"). Mechanical (a citation's form), no
    reading of meaning."""
    import re
    out = []
    t = (text or "").replace(" ", " ").replace("�", "§")
    for kind, pat in _CITE_PATTERNS:
        for m in re.finditer(pat, t, re.I):
            sec = re.sub(r"\s+", "", m[1]).lower()
            if (kind, sec) not in out:
                out.append((kind, sec))
    return out


def rule_citations(key: str) -> list[tuple[str, str]]:
    """The citations a rule answers to: its own (from its links, e.g. ("cfr", "1.75(c)")) and each counterpart."""
    import re
    out = []
    for src, loc in RULES[key].links:
        kind = SOURCES[src]["kind"]
        k = {"regulation": "cfr", "statute": "usc", "mpep": "mpep"}.get(kind)
        if k and loc.get("section"):
            m = re.match(r"[\d.]+(?:\([a-z0-9]+\))*", loc["section"].strip())
            if m:
                out.append((k, m[0].lower()))
    out += [("mpep", c) for c in OBJECTION_RULES.get(key, {}).get("counterparts", ())]
    return list(dict.fromkeys(out))


def citations_match(a: tuple[str, str], b: tuple[str, str]) -> bool:
    """One citation matches another when they name the same section, or one names a subsection of the other ("37 CFR
    1.75" matches 1.75(c), and the reverse). For the MPEP a numbered subsection counts too (608 holds 608.01(m))."""
    if a[0] != b[0]:
        return False
    x, y = a[1], b[1]
    if x == y:
        return True
    lo, hi = (x, y) if len(x) < len(y) else (y, x)
    return hi.startswith(lo + "(") or (a[0] == "mpep" and hi.startswith(lo + "."))


def rule_answers_cited(key: str, cited) -> bool:
    """Whether a rule is one of the citations the action gives (each a string as written)."""
    mine = rule_citations(key)
    return any(citations_match(c, r) for text in cited for c in parse_citations(text) for r in mine)


def objection_rules_for(target: str = "") -> list[str]:
    """The pinned rules a traversal of an objection to ``target`` may name (all of them when the target is unknown)."""
    return [k for k in SCHEME_RULE_OPTIONS["objection-traversed"]
            if not target or target in OBJECTION_RULES[k]["targets"]]


def pinned_for_citation(text: str) -> list[str]:
    """The pinned objection rules a cited authority (as written) answers to."""
    return [k for k in OBJECTION_RULES if rule_answers_cited(k, [text])]


def ground_rule(ground: str, basis: str = "") -> tuple:
    """The rule of a ground, for a scheme the table does not cover (D.2). Never a statute sentence."""
    if ground == "112a":
        b = basis_name(basis)
        return ("possession",) if b == "112a-written-description" else ("enablement",) if b == "112a-enablement" else ()
    return {"102": ("anticipation",), "103": ("differences-explained",), "112b": ("indefiniteness",),
            "101": ("eligibility-burden",), "odp": ("double-patenting",)}.get(ground, ())


# kept for callers of 0.3: ground -> first rule key (or None)
GROUND_RULE = {"102": "anticipation", "103": "differences-explained", "112a": None, "112b": "indefiniteness",
               "101": "eligibility-burden", "odp": "double-patenting", "objection": None, "other": None}


def text_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# How each rule was checked (proposal part C), and the sha256 of the text checked. All by a model.
_C = {
    "anticipation": "cache MPEP 2131; live uspto.gov; openjurist copy of Verdegaal; pin 631 from the MPEP",
    "arranged-as-claimed": "cache MPEP 2131; live (first clause of the sentence)",
    "inherency": "cache MPEP 2112, subsection IV; live", "inherency-basis": "cache MPEP 2112, subsection IV; live",
    "all-limitations": "cache MPEP 2143.03; live; openjurist copy of Wilson; pin 1385 from the MPEP",
    "differences-explained": "cache MPEP 2141, subsection III; live (exact after the word 'However,')",
    "articulated-reasoning": "KSR opinion at law.cornell.edu (with '[R]'); In re Kahn not read; the MPEP's copies "
                             "of the sentence differ",
    "as-a-whole": "cache MPEP 2141.02, subsection VI; live",
    "teaching-away": "paraphrase; both spans exact in cache MPEP 2141.02 VI and 2143.01 I (Fulton as the MPEP quotes it)",
    "intended-purpose": "cache MPEP 2143.01, subsection V; live",
    "principle-of-operation": "cache MPEP 2143.01, subsection VI; live",
    "expectation-of-success": "cache MPEP 2143.02, subsection I; live",
    "analogous-art": "paraphrase; three spans exact in cache MPEP 2141.01(a), subsection I",
    "objective-indicia": "cache MPEP 716.01(a); live",
    "official-notice": "cache MPEP 2144.03 (C); live", "official-notice-scope": "cache MPEP 2144.03 (A); live",
    "criticality-over-precedent": "cache MPEP 2144.04 (opening paragraph); live",
    "precedent-applied": "cache MPEP 2144.04 (opening paragraph); live",
    "range-criticality": "cache MPEP 2144.05 (III.A); live", "result-effective": "cache MPEP 2144.05 (III.C); live",
    "product-structure": "cache MPEP 2113, subsection I; live (first clause of the sentence)",
    "functional-language": "cache MPEP 2173.05(g); live",
    "prior-art-date": "paraphrase; span exact in 35 U.S.C. 102 (law.cornell.edu)",
    "prior-art-exception": "paraphrase; spans exact in 35 U.S.C. 102 (law.cornell.edu)",
    "priority": "paraphrase (lead-in); span exact in cache MPEP 211.05, subsection I",
    "possession": "cache MPEP 2163, subsection I; live", "description-presumed": "cache MPEP 2163.04; live",
    "enablement": "paraphrase; span exact in cache MPEP 2164.08 (the MPEP sets 'undue experimentation' in quotes)",
    "enablement-burden": "cache MPEP 2164.04; live",
    "indefiniteness": "cache MPEP 2173.02, subsection I; live (follows 'Instead,')",
    "indefiniteness-examination": "cache MPEP 2173.02, subsection I; live",
    "breadth-not-indefiniteness": "cache MPEP 2173.04; live", "amend-ambiguous": "cache MPEP 2173.02 (opening); live",
    "means-plus-function": "35 U.S.C. 112(f) at law.cornell.edu; also quoted in cache MPEP 2181",
    "mpf-presumption": "cache MPEP 2181, subsection I; live; Williamson not read",
    "mpf-structure": "cache MPEP 2181, subsection I; live; Williamson not read",
    "no-exception-recited": "cache MPEP 2106.04; live; subsection not confirmed",
    "practical-application": "cache MPEP 2106.04; live; subsection not confirmed",
    "significantly-more": "cache MPEP 2106.05, subsection I; live",
    "eligibility-burden": "cache MPEP 2106.07; live (exact after 'In particular,')",
    "step-2b-support": "cache MPEP 2106.07(a), subsection III (lane APPLY, same matcher, 8 Dec 2026)",
    "double-patenting": "cache MPEP 804 (II.B); live", "terminal-disclaimer": "cache MPEP 804.02 (subsection II); live",
    "complete-reply": "cache 37 CFR 1.111; eCFR", "abeyance": "cache 37 CFR 1.111; eCFR",
    "amendment-avoids": "cache 37 CFR 1.111; eCFR", "drawings-show": "cache 37 CFR 1.83; eCFR",
    "drawing-corrections": "paraphrase; span exact in cache 37 CFR 1.121; eCFR",
    "no-new-matter": "35 U.S.C. 132(a) at law.cornell.edu; quoted in cache MPEP 608.04",
    "reasons-stated": "35 U.S.C. 132(a) at law.cornell.edu (exact span)",
    "particular-part": "cache 37 CFR 1.104; eCFR",
    "pertinence-explained": "live eCFR 37 CFR 1.104(c)(2), as of 2026-12-07 (lane FIG2, word for word)", "restriction": "cache MPEP 803 (before subsection I); live",
    "finality": "cache MPEP 706.07(a) (first sentence); live",
    "broadest-reasonable": "cache MPEP 2111; live (including the MPEP's inner quotation)",
    "dependent-claims": "35 U.S.C. 112(d) at law.cornell.edu; quoted in cache MPEP 608.01(n)",
    "written-description": "35 U.S.C. 112(a) at law.cornell.edu", "definiteness": "35 U.S.C. 112(b) at law.cornell.edu",
    "eligibility": "35 U.S.C. 101 at law.cornell.edu",
}
# sha256 of each text as checked (written once by lane APPLY; NOT computed from the live text, so an edit
# to a rule no longer matches and the rule is unverified until re-checked).
_CHECKED_SHA: dict[str, str] = {}  # filled from data/rules-checked.json below

DATA = Path(__file__).with_name("data")
AUTHORITY = DATA / "authority"


def _load_checked() -> dict:
    p = DATA / "rules-checked.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


_CHECKED = _load_checked()  # key -> {"text_sha256", "revision", "date"}
VERIFIED: dict[str, dict] = {
    k: {"checked_by": "model", "by": _CHECKED[k].get("by") or "lane RULES (model), re-matched by lane APPLY",
        "date": "2026-12-08", "how": _C.get(k) or _CHECKED[k].get("how", ""), "revision": _CHECKED[k].get("revision", ""),
        "text_sha256": _CHECKED[k]["text_sha256"]}
    for k in RULES if k in _CHECKED
}
VERIFY_NOTE = ("rule sentences were checked against their authority by a model, not a person (lane RULES, "
               "8 December 2026); accepted for now under the same accepted-risk decision as the judge")


def verified(key: str) -> dict | None:
    """The verification record for a rule, if it is for the rule's CURRENT text; else None."""
    rec = VERIFIED.get(key)
    if not rec or key not in RULES:
        return None
    if rec.get("text_sha256") and rec["text_sha256"] != text_sha(RULES[key].text):
        return None
    return rec


def mark_verified(key: str, note: str, checked_by: str = "model") -> None:
    if key not in RULES:
        raise KeyError(key)
    VERIFIED[key] = {"checked_by": checked_by, "by": checked_by, "date": "", "how": note, "revision": "",
                     "text_sha256": text_sha(RULES[key].text)}


def pinned(key: str) -> dict | None:
    """The pinned authority extract for a rule: {"text", "source", "section", "revision", "read", "sha256"}."""
    p = AUTHORITY / f"{key}.txt"
    if not p.exists():
        return None
    raw = p.read_text(encoding="utf-8")
    head, _, body = raw.partition("\n---\n")
    meta = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
    return {**meta, "text": body, "body_sha256": text_sha(body)}


_MARKS = set("‘’“”`´\"'�§")


def fold_map(s: str) -> tuple[str, list[int]]:
    """``s`` folded for matching a rule against its authority, with the index in ``s`` of each folded character.

    As the pincite matcher folds: HTML entities and spacing; every quotation mark, and the section sign, to one
    mark (the local cache lost some of them to U+FFFD); dashes; case; no space before , . ; : ) ; and a comma or
    period just inside a closing quotation mark (US style) is dropped."""
    import html
    import re
    s = re.sub(r"\s+", " ", html.unescape(s).replace(" ", " "))
    out, idx = [], []
    n = len(s)
    for i, ch in enumerate(s):
        nxt = s[i + 1] if i + 1 < n else ""
        if ch == " " and (nxt in ",.;:)" or not out or out[-1] == " "):
            continue
        if ch in ",." and nxt in _MARKS:
            continue
        # U+FFFD in the local cache stands for a lost quotation mark OR a lost dash, so an en or em dash
        # folds to the same mark as quotation marks (an ASCII hyphen does not)
        c = "'" if ch in _MARKS or ch in "–—" else "-" if "‐" <= ch <= "―" else ch.lower()
        out.append(c)
        idx.append(i)
    return "".join(out).strip(), idx


def fold(s: str) -> str:
    return fold_map(s)[0]


# ------------------------------------------------------------------ the pack
PACK_FILE = DATA / "us-patent-prosecution-0.3.5.json"
PACK_ID = "us-patent-prosecution"
PACK_VERSION = "0.3.5"
PACK_SHA256 = "ef0fe9b23a9bcab5ac5775e8aa341543f6ad3012b44414d1663aa068d1004b45"

# Grounds as matter.json names them (lane LOAD) -> the pack's situations.
SHORT_TO_PACK = {"102": ("102",), "103": ("103",), "112a": ("112a-written-description", "112a-enablement"),
                 "112b": ("112b",), "101": ("101",), "odp": ("double-patenting",), "objection": ("objection",),
                 "other": ()}
# A pack ground name written in matter.json -> (short ground, basis).
PACK_TO_SHORT = {"double-patenting": ("odp", ""), "112a-written-description": ("112a", "112a-written-description"),
                 "112a-enablement": ("112a", "112a-enablement"), "103-official-notice": ("103", "103-official-notice"),
                 "103-design-choice": ("103", "103-design-choice"), "103-ranges": ("103", "103-ranges"),
                 "112b": ("112b", ""), "101": ("101", ""), "objection": ("objection", ""), "102": ("102", ""),
                 "103": ("103", ""), "priority": ("other", "priority"), "restriction": ("other", "restriction"),
                 "claim-interpretation": ("other", "claim-interpretation"), "final": ("other", "final")}
# Short forms accepted for the optional "basis" field.
BASIS_ALIASES = {"written-description": "112a-written-description", "wd": "112a-written-description",
                 "enablement": "112a-enablement", "official-notice": "103-official-notice",
                 "design-choice": "103-design-choice", "ranges": "103-ranges"}

SHORT_TO_PACK_ALL = ("112a-written-description", "112a-enablement", "112b", "101", "102", "103", "double-patenting",
                     "objection", "any")
NOT_PACK = {
    "acknowledged-allowable": {
        "grounds": ("objection",), "premises": [], "side_premises": [], "critical_questions": (),
        "description": "The reply acknowledges that the claim would be allowable if rewritten in independent form, "
                       "and keeps it in dependent form while its base claim is argued. Not an argument; not in the "
                       "pack.", "authority": [], "pack": None,
    },
    "falls-with": {
        "grounds": tuple(SHORT_TO_PACK_ALL), "premises": [], "side_premises": [], "critical_questions": (),
        "description": "A derivative item: it stands or falls with the items it follows. Not in the pack.",
        "authority": [], "pack": None,
    },
    # held-in-abeyance (operator ruling, 8 Dec 2026) is a pack scheme from 0.3.4 on: no stand-in here.
}
# What 37 CFR 1.111(b) allows, printed whenever a reply holds a matter in abeyance (a rare move, by operator ruling).
ABEYANCE_ALLOWS = ("37 CFR 1.111(b) allows a request that objections or requirements as to form not necessary to "
                   "further consideration of the claims be held in abeyance until allowable subject matter is "
                   "indicated; a rejection is never held in abeyance (MPEP 804, subsection I.B.1), nor, unless the "
                   "Office action says otherwise, an objection to the drawings (37 CFR 1.85(a))")


def load_pack(path: str | Path | None = None) -> dict:
    """Read a pack file. Returns its id, version, sha256, schemes, grounds and types."""
    p = Path(path) if path else PACK_FILE
    raw = p.read_bytes()
    d = json.loads(raw.decode("utf-8"))
    grounds, dropped = {}, []
    for g, gd in d.get("grounds", {}).items():  # an "interview" move is dropped at load: never offered or printed
        gd = dict(gd)
        if "moves" in gd:
            keep = [mv for mv in gd["moves"] if "interview" not in str(mv).lower()]
            dropped += [f"{g}: {mv}" for mv in gd["moves"] if mv not in keep]
            gd["moves"] = keep
        grounds[g] = gd
    return {"id": d["id"], "version": d["version"], "sha256": hashlib.sha256(raw).hexdigest(), "path": str(p),
            "schemes": d.get("schemes", {}), "grounds": grounds, "types": d.get("types", {}),
            "dropped_moves": dropped}


# ------------------------------------------------------------------ how each critical question is used
# The pack's critical questions are not rewritten (the pack file stays byte-identical). A small data file made for
# one pack version tags each one (lane RULES proposal D.5, applied by lane APPLY):
#   test        put to the `sufficient` judge, with the answer that defeats the argument ("fails_if")
#   advice      strategy, never a test: returned to the author as a note on the report (info), never judged
#   other-kind  already judged by another kind with better inputs ("kind"): not asked again inside `sufficient`
#   structural  a requirement code checks from a named field (e.g. a terminal disclaimer's ownership statement)
CQ_TAGS_FILE = DATA / "cq-tags-us-patent-prosecution-0.3.5.json"
CQ_TAGS_VALUES = ("test", "advice", "other-kind", "structural")


def load_cq_tags(path: str | Path | None = None) -> dict:
    p = Path(path) if path else CQ_TAGS_FILE
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"pack": {}, "tags": {}}


CQ_TAGS = load_cq_tags()
_CQ_TAGS_BY_VERSION: dict = {}


def cq_tags_for(pack_version: str) -> dict:
    """The tag file for a pack version: CQ_TAGS when it is that version's, else the data file named for the
    version when one ships, else none (every question of another version is then an untagged test)."""
    if CQ_TAGS.get("pack", {}).get("version") == pack_version:
        return CQ_TAGS
    if pack_version not in _CQ_TAGS_BY_VERSION:
        _CQ_TAGS_BY_VERSION[pack_version] = load_cq_tags(DATA / f"cq-tags-us-patent-prosecution-{pack_version}.json")
    return _CQ_TAGS_BY_VERSION[pack_version]


def cq_table(scheme: str, questions, pack_version: str) -> list[dict]:
    """Each critical question of a scheme with its tag. A question the tag file does not name (another pack
    version, or a new question) is a test, and says so (``untagged``)."""
    tags = cq_tags_for(pack_version)
    tagged = {} if tags.get("pack", {}).get("version") != pack_version else {
        t["question"]: t for t in tags.get("tags", {}).get(scheme, [])}
    out = []
    for q in questions:
        t = tagged.get(q)
        out.append({"question": q, "tag": t["tag"], "fails_if": t.get("fails_if", ""), "kind": t.get("kind", ""),
                    "needs": t.get("needs", ""), "note": t.get("note", "")} if t else
                   {"question": q, "tag": "test", "fails_if": "", "kind": "", "needs": "", "note": "",
                    "untagged": True})
    return out


def _slots(xs) -> list[dict]:
    return [{"types": tuple(s["types"]), "min": int(s.get("min", 1)),
             "kinds": tuple(s["kinds"]) if s.get("kinds") else None, "description": s.get("description", "")}
            for s in xs or []]


def schemes_from(pack: dict) -> dict:
    """The scheme table for a loaded pack, plus the entries patents keeps that the pack lacks."""
    listed: dict[str, list[str]] = {}
    for g, gd in pack["grounds"].items():
        for s in gd.get("schemes", []):
            listed.setdefault(s, []).append(g)
    out = {}
    for name, s in pack["schemes"].items():
        out[name] = {
            "grounds": tuple(listed.get(name, ())),
            "premises": _slots(s.get("premises")),
            "side_premises": _slots(s.get("side_premises")),
            "critical_questions": tuple(s.get("critical_questions", ())),
            "cq": cq_table(name, s.get("critical_questions", ()), pack["version"]),
            "description": s.get("description", ""),
            "authority": list(s.get("authority", [])),
            "rule": SCHEME_RULE.get(name),
            "pack": pack["version"],
        }
    for name, s in NOT_PACK.items():
        if name not in out:
            out[name] = {**s, "rule": SCHEME_RULE.get(name),
                         "cq": s.get("cq") or [{"question": q, "tag": "test", "fails_if": "no", "kind": "", "needs": "",
                                                "note": ""} for q in s["critical_questions"]]}
    return out


PACK = load_pack()
SCHEMES: dict = schemes_from(PACK)
NOT_IN_PACK = sorted(k for k, v in SCHEMES.items() if v["pack"] is None)


def use_pack(path: str | Path | None = None) -> dict:
    """Read the scheme table from another pack file (None: the shipped copy). Updates SCHEMES in place."""
    global PACK
    PACK = load_pack(path)
    SCHEMES.clear()
    SCHEMES.update(schemes_from(PACK))
    NOT_IN_PACK[:] = sorted(k for k, v in SCHEMES.items() if v["pack"] is None)
    return PACK


def basis_name(basis: str) -> str:
    b = (basis or "").strip()
    return BASIS_ALIASES.get(b, b)


def pack_grounds(ground: str, *bases: str) -> tuple[list[str], bool]:
    """The pack situations a rejection (or item) is under, and whether the basis is unrecorded.

    112(a) needs a basis (written description or enablement) per item; without one
    both are listed and the second value is True. A 103 basis adds its sub-ground.
    "any" is always included.
    """
    basis = next((basis_name(b) for b in bases if b), "")
    if ground not in SHORT_TO_PACK and ground in PACK_TO_SHORT:
        ground, b2 = PACK_TO_SHORT[ground]
        basis = basis or b2
    if ground == "112a":
        if basis in ("112a-written-description", "112a-enablement"):
            return [basis, "any"], False
        return ["112a-written-description", "112a-enablement", "any"], True
    out = list(SHORT_TO_PACK.get(ground, (ground,) if ground in PACK["grounds"] else ()))
    if basis and basis in PACK["grounds"] and basis not in out:
        out.append(basis)
    return out + ["any"], False


def fits(scheme: str, ground: str, *bases: str) -> bool:
    gs, _ = pack_grounds(ground, *bases)
    return bool(set(SCHEMES[scheme]["grounds"]) & set(gs))


def find_authority(quote: str, section: str = "") -> str:
    """Where an exact quotation is found: a pinned extract shipped with the package, or (if the environment
    names it in PATENTS_MPEP_CACHE) the local verbatim MPEP cache. Typography and spacing are folded. Returns a
    description of the copy, or "" when no copy holds it. No network.

    Terminal punctuation is folded at the end of the quotation (lane REVIEW): a quotation copied as “... reference.”
    is found whether the authority puts the period inside its own closing mark (US style, which ``fold`` drops) or
    outside it, and a quotation that leaves the period off is found as before."""
    import os
    want = fold(quote).strip(" '.,;:!?")
    if not want:
        return ""
    for f in sorted(AUTHORITY.glob("*.txt")):
        rec = pinned(f.stem)
        if rec and want in fold(rec["text"]) and (not section or section in rec.get("source", "")):
            return f"pinned extract {f.name} ({rec.get('source', '')})"
    cache = os.environ.get("PATENTS_MPEP_CACHE", "")
    p = Path(cache) / "mpep_units.jsonl" if cache else None
    if p is not None and p.exists():
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                u = json.loads(line)
                sec = u.get("sub_section", "")
                if section and not (sec == section or sec.startswith(section + "(") or sec.startswith(section + ".")):
                    continue
                if want in fold(u.get("text", "")):
                    return f"local MPEP cache, MPEP {sec}"
    return ""


def _load_findings() -> dict:
    p = AUTHORITY / "mpep-2143-findings.json"
    return json.loads(p.read_text(encoding="utf-8"))["rationales"] if p.exists() else {}


# The findings MPEP 2143 requires for each rationale A to G (pinned from the local cache): what rationale-findings
# and rationale-gap are shown, once rationale-kind has told the rationale apart.
RATIONALE_FINDINGS: dict = _load_findings()
