"""Response to the non-final Office Action mailed 2026-10-29 in application 19/658,292, as a program.

Written by hand (lane REAL, 8 Dec 2026) from the strategy of the composite pipeline's draft
(<pipeline runs>/19658292-20261130-135254\\03-b\\matter\\OUT\\strategy.md and response.md):
argue all six rejections, the 112(f) interpretation and every non-art item on the claims as filed.
Every quotation is the application's, a reference's or the action's own words at the cited place;
code checks each one when it is built.

    python examples/real_run.py 19658292 [--live]

What the draft does that this program does not express is listed in GAPS at the end.
"""
from pathlib import Path

from lexpile.patentprosecution.officeaction.facts import FallsWith
from lexpile.patentprosecution.officeaction.model import ExaminerSays
from lexpile.patentprosecution.officeaction import (Absent, Argue, DefiniteAsWritten, EligibleNoException,
                     EligiblePracticalApplication, EligibleSignificantlyMore, Matter, MeansPlusFunctionSupported,
                     MissingLimitation, PrimaFacieNotMade, Recites, Teaches, WrittenDescriptionShown, Depicts)

HERE = Path(__file__).resolve().parent
m = Matter.from_json(HERE / "real_19658292" / "matter.json")
vlad, denton, shinde, action = (m.references[k] for k in ("vladimirova", "denton", "shinde", "action"))
spec = m.spec
R1, R2, R3, R4, R5, R6 = (m.rejection(f"R{i}") for i in range(1, 7))
c = m.claims


def el(x):
    n, lab = x.split(".")
    return c[int(n)].element(lab)


# ------------------------------------------------------------------ facts: the application as filed
adapter_problem = Teaches(spec.cite("Because the trained encoder(s) and the trained multimodal generative model 124 may "
                                    "have been trained independently and on different data, the representations "
                                    "114-1 – 114-N produced by the encoder(s) may not be in a form that the generative "
                                    "model can directly interpret as input or as a conditioning signal",
                                    "p. 24, ll. 17-20"))
adapter_solution = Teaches(spec.cite("The trained adapter addresses this by learning a mapping between the two spaces, "
                                     "transforming the encoder's representation into an adapted representation of the "
                                     "appropriate dimensionality and format for the generative model's conditioning "
                                     "mechanism", "p. 24, ll. 24-26"))
encoder_types = Teaches(spec.cite("Examples of types of encoders that may be used to encode input data include "
                                  "autoencoders (e.g., VAE, VQ-VAE), masked autoencoder, latent image autoencoder "
                                  "(LIAE), etc.), transformers (e.g., ViT), convolutional neural networks (CNNs), graph "
                                  "neural networks, multilayer perceptrons (MLPs), embedding tables, recurrent neural "
                                  "networks (RNNs)", "p. 23, ll. 14-18"))
encoder_per_modality = Teaches(spec.cite("as shown in FIG. 4D, a vision transformer (ViT) is used to encode H&E images, "
                                         "while respective vector-quantized variational autoencoders (VQ-VAEs) are used "
                                         "to encode cfRNA and RNA-seq data", "p. 23, ll. 6-8"))
adapter_layers = Teaches(spec.cite("The trained adapter may comprise one or more linear projection layers, non-linear "
                                   "activation layers, normalization layers, reshaping operations, and/or "
                                   "attention-based aggregation mechanisms", "p. 25, ll. 15-17"))
adapter_heads = Teaches(spec.cite("an expression projection head is used to process expression embeddings to obtain "
                                  "adapted representations of the expression data, an image projection head is used "
                                  "to process image embeddings to obtain adapted representations of the image data",
                                  "p. 25, ll. 7-10"))
module_hw = Teaches(spec.cite("A module may include processor-executable instructions that, when executed by at least "
                              "one computer hardware processor, cause the at least one computer hardware processor to "
                              "perform one or more functions of the module", "p. 48, ll. 22-24"))
foundation = Teaches(spec.cite("The multimodal foundation model comprises one or more trained encoders, one or more "
                               "trained adapters, and one or more trained generative models", "p. 14, ll. 26-28"))
no_qa_system = Absent(spec, "an intelligent question-answering system", terms=("question-answering", "question answering"))

# ------------------------------------------------------------------ facts: the references
v_score = Teaches(vlad.cite("a score that indicates a likelihood of a patient being resistant or sensitive to a drug "
                            "treatment", "[0039]"),
                  "Vladimirova's machine learning model computes a score of the likelihood that a patient is "
                  "resistant or sensitive to a drug treatment")
# lane DRAFTFIX: v_output, v_reduction and v_priority are now their quotations. Each paraphrase had been reworded
# after a refusal (reworded-after-refusal on file); the paraphrase said no more than the words, and the quotation is
# the sound form (PRACTICE 3). Was: "At operation 608 Vladimirova's prediction engine 330 may generate an output of
# the clinical prediction"; "Vladimirova's module 506 may perform dimension reduction on the input feature vectors".
v_output = Teaches(vlad.cite("prediction engine 330 may generate an output of the clinical prediction", "[0083]"))
v_reduction = Teaches(vlad.cite("data reduction and aggregation module 506 may perform dimension reduction processing on "
                                "the input feature vectors", "[0073]"))
v_aggregation = Teaches(vlad.cite("determine a subset of molecular feature vectors 524 and a subset of image feature "
                                  "vectors 520 that have common owners", "[0074]"),
                        "Vladimirova's module 506 selects molecular and image feature vectors that have common owners")
# lane FIG2: both passages name FIG. 4C, which the examiner cites for 1.f; model 450 is printed in FIG. 4C (both
# inventory reads), so these are text-first figure facts: the numeral looked up, the passage quoted. The old
# paraphrase of v_stages named stages 452, 454 and 456, which its quotation does not; the quotation is now the fact.
v_extraction = Depicts(vlad.figure("FIG. 4C"), numerals=(450,),
                       text=vlad.cite("Machine learning model 450 of FIG. 4C can be used to perform automated feature "
                                      "extraction from the biopsy images data", "[0071]"))
v_stages = Depicts(vlad.figure("FIG. 4C"), numerals=(450,),
                   text=vlad.cite("FIG. 4C illustrates an example of a machine learning model 450 that can compute "
                                  "feature vectors from a biopsy image", "[0044]"))
# lane DRAFTFIX: quotation only. Was: "Vladimirova's paragraph [0001] is a claim of priority to a U.S. provisional
# application".
v_priority = Teaches(vlad.cite("The present application claims benefit of priority to U.S. Provisional Patent "
                               "Application No. 62/739,189", "[0001]"))
d_adapter = Teaches(denton.cite("applies batch correction to the student representations", "[0090]"),
                    "In Denton [0090] batch correction is applied to the student representations before they are "
                    "fed to the adapter")
# lane DRAFTFIX: d_no_denoise ("Denton does not disclose a trained denoising model") was refused, and rightly: Denton
# [0090], which the examiner cites, says a trained model filters out batch-specific noise, and [0027]-[0028] list
# diffusion models among its trainable models. Dropped. What the cited passage does show is WHICH model filters the
# noise: the adapter f_S (mapping model 730), into which the batch-corrected student representations are fed. In
# claim 1 the trained adapter and the trained multimodal generative model are separate elements, and claim 14 requires
# the generative model to be the denoising model. The quotation (no paraphrase) carries that.
d_noise_by_adapter = Teaches(denton.cite("before feeding them into the adapter ƒ S (e.g., the mapping model 730 ). Since "
                                         "the adapter ƒ S has been trained on these augmented representations, it "
                                         "effectively integrates the distilled knowledge from the teacher modality "
                                         "(e.g., phenomics) while filtering out batch-specific noise", "[0090]"))
v_no_gated = Absent(vlad, "a gated attention network", terms=("gated attention", "gating"))
no_gated = Absent(shinde, "a gated attention network", terms=("gated attention", "gating"))
no_denoise = Absent(shinde, "a trained denoising model", terms=("denois", "diffusion"))
oa_claim18 = Teaches(action.cite("Regarding claim 18, although Vladimirova discloses the method of claim 16 and wherein "
                                 "the trained multimodal generative model comprises a trained regression model "
                                 "comprising a linear output layer configured to output a plurality of values for the "
                                 "subject mentioned above", "p. 23"),
                     "The action's paragraph regarding claim 18 says that Vladimirova discloses the method of claim 16 "
                     "and the trained regression model comprising a linear output layer “mentioned above”, with no "
                     "citation to Vladimirova within that clause")
oa_claim16 = Teaches(action.cite("Regarding claim 16, Vladimirova discloses the method of claim 1, wherein the input data "
                                 "of the one or more modalities comprises tissue image data and the data of the target "
                                 "modality comprises RNA expression data", "p. 18"),
                     "The action's paragraph regarding claim 16 maps claim 16's tissue image data and RNA expression "
                     "data limitations to Vladimirova")
oa_no_regression = Absent(action, "any passage of Vladimirova cited for a trained regression model comprising a linear "
                                  "output layer", terms=("linear output layer",))


def rec(*ids):
    return [Recites(el(x)) for x in ids]


def every(*claims):
    """Every element of the named claims, in order."""
    return [f"{n}.{e.label}" for n in claims for e in c[n].elements]


# ------------------------------------------------------------------ the response
r = m.respond(name="argue-as-filed")

# R1, 101. Step 2A Prong One (items 101-1, 101-2, 101-5, 101-3, 101-4)
indep = ("1.e", "1.f", "1.g")
r.attack(R1, EligibleNoException("101-1", *rec(*indep)))
r.attack(R1, EligibleNoException("101-2", *rec(*indep)))
r.attack(R1, EligibleNoException("101-5", *rec(*indep)))
# pass 3: the judge needs what each dependent claim inherits (claim 1 in full) and every claim the item names;
# before, only four elements of four of the eleven claims were given (input fault)
r.attack(R1, EligibleNoException("101-3", *rec(*every(1, 2, 7, 8, 13, 14, 17))))
r.attack(R1, EligibleNoException("101-4", *rec(*every(1, 3, 4, 5, 6, 9, 10, 11, 12, 15, 16, 18))))
# Step 2A Prong Two (101-6 to 101-9)
for it in ("101-6", "101-7", "101-8", "101-9"):
    r.attack(R1, EligiblePracticalApplication(it, *rec("1.f"), adapter_solution))
# Step 2B (101-10, 101-11)
oa_no_berkheimer = Absent(action, "any evidence that the claimed trained adapter is well-understood, routine or "
                                  "conventional", terms=("well-understood", "routine"))
r.attack(R1, EligibleSignificantlyMore("101-10", oa_no_berkheimer))
r.attack(R1, EligibleSignificantlyMore("101-11", oa_no_berkheimer))

# R2, 112(a) written description
r.attack(R2, WrittenDescriptionShown("112a-1", *rec("1.e", "1.f"), encoder_types, adapter_layers))
r.attack(R2, WrittenDescriptionShown("112a-2", *rec("1.e", "1.f"), encoder_per_modality, adapter_heads))
r.attack(R2, WrittenDescriptionShown("112a-3", *rec("1.b", "1.e"), module_hw))
r.attack(R2, WrittenDescriptionShown("112a-4", *rec("1.e", "1.f"), foundation, no_qa_system))
# 112a-5 and 112b-7 are derivative ("incorporating the deficiencies of claim 1 through dependency"): they fall with
# the items on claim 1
r.attack(R2, FallsWith("112a-5", with_=tuple(i.id for i in R2.items if 1 in i.claims and i.id != "112a-5")))

# R3, 112(b)
r.attack(R3, DefiniteAsWritten("112b-1", *rec("1.e"), encoder_types))
r.attack(R3, DefiniteAsWritten("112b-2", *rec("1.f"), adapter_layers))
r.attack(R3, DefiniteAsWritten("112b-3", *rec("7.a"), encoder_per_modality))
r.attack(R3, DefiniteAsWritten("112b-4", *rec("13.a"), encoder_per_modality))
r.attack(R3, DefiniteAsWritten("112b-5", *rec("13.a"), adapter_heads))
r.attack(R3, DefiniteAsWritten("112b-6", *rec("1.b"), module_hw))
r.attack(R3, FallsWith("112b-7", with_=tuple(i.id for i in R3.items if 1 in i.claims and i.id != "112b-7")))

# the draft's wording corrections (claims 3 and 7)
r.amend(3, replace=("a treatment for a subject", "a treatment for the subject"))
r.amend(7, replace=("the at least one encoder", "the at least one trained encoder"))

# the 112(f) interpretation (findings interp-1 to interp-5)
# lane FIXES (operator ruling, 8 Dec 2026: claim construction only by verbatim definition): the specification
# defines none of the five terms (its sentences on encoders and adapters say what they "may be" or give examples),
# so no construction is argued. Each finding is answered as interp-2 already was, the way the draft's fallback
# argued it: the specification links structure to the term (MPEP 2181; rule premise mpf-presumption). Pass 3's
# interp-4 and interp-5 were also crossed: interp-4 is "a respective trained encoder" and interp-5 "a respective
# trained adapter" (both claim 13); the earlier text answered the adapter under interp-4 and claim 1 under interp-5.
r.answer("interp-1", MeansPlusFunctionSupported("interp-1", *rec("1.b", "1.e"), encoder_types, module_hw))
r.answer("interp-2", MeansPlusFunctionSupported("interp-2", *rec("1.f"), adapter_layers))
r.answer("interp-3", MeansPlusFunctionSupported("interp-3", *rec("7.a"), encoder_per_modality))
r.answer("interp-4", MeansPlusFunctionSupported("interp-4", *rec("13.a"), encoder_per_modality, encoder_types))
r.answer("interp-5", MeansPlusFunctionSupported("interp-5", *rec("13.a"), adapter_heads, adapter_layers))

# R4, 102 over Vladimirova
r.attack(R4, Argue("no-anticipation-mischaracterized", el("1.d"), v_reduction, v_aggregation))
r.attack(R4, Argue("no-anticipation-mischaracterized", el("1.f"), v_extraction, v_stages))
r.attack(R4, Argue("no-anticipation-mischaracterized", el("1.g"), v_score, v_output))
r.attack(R4, Argue("no-anticipation-mischaracterized", el("19.i"), v_score, v_output))
r.attack(R4, Argue("no-anticipation-mischaracterized", el("20.h"), v_score, v_output))

# R5, 103 Vladimirova + Denton (claim 14)
# lane DRAFTFIX: was [d_no_denoise]. The side premise the scheme needs (an absence, or the examiner's acknowledgment)
# is now the examiner's own words for Vladimirova (as an Argue premise: MissingLimitation takes Absents only), copied verbatim (action p. 22); Denton is answered by the quotation
# at the place the examiner cited ([0090]).
oa_ack_14 = ExaminerSays("Vladimirova does not explicitly teach a trained denoising model", "22", "vladimirova")
r.attack(R5, Argue("no-obviousness-missing-limitation", el("14.a"), oa_ack_14, d_noise_by_adapter))
r.attack(R5, Argue("no-rationale-to-combine", R5.rationale, v_priority))

# R6, 103 Vladimirova + Shinde (claims 17, 18)
r.attack(R6, MissingLimitation(el("17.b"), [no_gated]))
r.attack(R6, MissingLimitation(el("17.c"), [no_denoise]))
r.attack(R6, MissingLimitation(el("18.c"), [no_gated, v_no_gated]))
# pass 3: the claim 18 paragraph points to an earlier mapping ("mentioned above"); show it and the paragraph that
# points to it (input fault: the judge could not see the earlier mapping)
r.attack(R6, PrimaFacieNotMade(el("18.d"), oa_no_regression, oa_claim18, oa_claim16))

GAPS = [
    "Figures (lane FIG2): v_extraction and v_stages are text-first figure facts on FIG. 4C (numeral 450). No other "
    "fact of this program rests on a figure.",
    "Own-document quotation only (operator, 8 Dec 2026): the eight facts about the application are now their "
    "quotations. Two paraphrases said more than the words quoted, and the arguments no longer have it: "
    "encoder_per_modality's \"one encoder per modality\" (p. 23, ll. 6-8 says a ViT encodes H&E images while "
    "\"respective\" VQ-VAEs encode cfRNA and RNA-seq data) and adapter_heads' \"one per modality\" (p. 25, ll. 7-10 "
    "names an expression projection head and an image projection head).",
    "Claim 12: the draft's \"one or more <u>adapted</u> representations\" correction is not expressed: the claim has "
    "two occurrences of \"the one or more\" and the draft does not say which (claims 3 and 7 are amended above).",
    "Authorities: MPEP 2106.04, 2106.05, 2173.04 and 2181 are reached through rule sentences; 2111.01 and the 112(f) "
    "memoranda are not pinned, so the program does not cite them (Authority would report them unchecked).",
    "Prior-art status of Shinde and Denton (102(a)(2) only; the draft holds a date challenge in reserve): no scheme.",
    "R4 claims 5-13, 15, 16 (\"each have their own mapping errors and are argued separately\" in the draft): only the "
    "independent-claim elements are argued here.",
    "R5: the draft's point that the rationale cites Denton [0001] boilerplate is not separately expressed.",
    "R5, claim 14 (lane DRAFTFIX, 8 Dec 2026): 'Denton does not disclose a trained denoising model' (d_no_denoise) was "
    "refused, and the refusal is right: Denton [0090] says the trained adapter f_S works 'while filtering out "
    "batch-specific noise', and [0027]-[0028] name diffusion models among its trainable models. Dropped, not "
    "reworded. The answer to 14.a is now the quotation at the place the examiner cited ([0090]): the noise filtering "
    "is done by Denton's adapter f_S (mapping model 730), and claim 1 recites the adapter and the generative model as "
    "separate elements, plus the examiner's own acknowledgment for Vladimirova (ExaminerSays, verbatim, p. 22). The "
    "sufficient and combination judges refused this argument (Denton [0027] lists 'a diffusion model'); it is kept "
    "because it is true of the mapping as cited, and the record says so. R5 is carried by the rationale point "
    "(v_priority). A new rejection citing Denton [0027] would not be answered by this response.",
    "Quotation only (lane DRAFTFIX): v_output, v_reduction and v_priority are now their quotations; each paraphrase had "
    "been reworded after a refusal, and none said more than its words except 'At operation 608' (a locator).",
    "Integrity ceiling (lane DRAFTFIX): with no judgment at all the program reads 0.9744, from its allowance classes: "
    "two action quotations whose page was placed by OCR (oa_claim18 p. 23, oa_claim16 p. 18; q 0.01 each) and two "
    "sheet-inventory lookups (450 in FIG. 4C). 0.99 is out of reach while R6's 18.d argument and the 1.f figure facts "
    "stand; neither is dropped for the figure.",
    "112(f), interp-1 to interp-5 (lane FIXES, operator ruling of 8 Dec 2026: claim construction only by verbatim "
    "definition): the draft argued that \"trained encoder\" and \"trained adapter\" are not nonce words and that to "
    "a person of ordinary skill a trained encoder is a class of structures, and that the absence of \"means\" keeps "
    "the terms outside 112(f) (March 18, 2024 memorandum; MPEP 2181, subsection I). The library will not say what a "
    "claim term means unless the specification defines it, and it does not define these terms: its nearest sentences "
    "(\"A trained encoder may be any suitable type of encoder ...\", p. 23, l. 10; \"A trained adapter may be any "
    "learned or fixed transformation ...\", p. 25, l. 12) say what they may be. The program answers each finding with "
    "the draft's fallback only: the specification discloses structure for the term (ViT and VQ-VAE encoders, "
    "projection heads and adapter layers, processor-executable modules).",
]
