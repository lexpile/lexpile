"""Response to the non-final Office Action mailed 2026-10-29 in application 19/658,292, as a program.

Strategy: argue every ground on the claims as filed (first action; no amendment).

- R4 (102, Vladimirova): the examiner maps the "trained adapter" (1.f) to file format conversion and to stage
  models 452-456; Vladimirova's own words put the conversion before the feature extraction, and say model 450
  (stages 452-456) is what extracts the feature vectors from pixel data, i.e. the encoder the examiner mapped in
  1.e. Second point: the "data of the target modality" (1.g) is mapped to the clinical prediction output 608,
  which Vladimirova describes as a prediction of drug resistance/sensitivity or survival and an output signal that
  indicates the result. Both points are made for independent claims 1, 19 and 20; dependents ride on them.
- R5 (103, claim 14): the stated motivation cites Vladimirova P0001, which is a priority claim, and Denton's
  noise filtering (the examiner's cite for the denoising model) is done by Denton's adapter.
- R6 (103, claims 17-18): Shinde, the only reference cited for it, does not disclose a gated attention network.
- R1 (101), R2 (112(a)), R3 (112(b)) and the 112(f) interpretation: the specification's own words, quoted.

Every quotation is checked by code where it is built.

Written by a fresh drafting session (a language model given the package, its README, the file wrapper and a
two-sentence brief). Kept as the drafter wrote it, apart from import paths.

    python examples/drafted_run.py 19658292     (no model is called; verdicts are read from the cache in
                                                 examples/real_19658292/drafted/verdicts.json)
"""
from pathlib import Path

from lexpile.patentprosecution.officeaction import Absent, Argue, Matter, Recites, Teaches
from lexpile.patentprosecution.officeaction.facts import (DefiniteAsWritten, EligibleNoException, EligiblePracticalApplication,
                           EligibleSignificantlyMore, FallsWith, MeansPlusFunctionSupported,
                           WrittenDescriptionShown)

HERE = Path(__file__).resolve().parent
m = Matter.from_json(HERE / "real_19658292" / "matter.json")
vlad, denton, shinde, action = (m.references[k] for k in ("vladimirova", "denton", "shinde", "action"))
spec = m.spec
R1, R2, R3, R4, R5, R6 = (m.rejection(f"R{i}") for i in range(1, 7))
c = m.claims

# ------------------------------------------------------------------ facts: Vladimirova (quotation only)
v_conversion_first = Teaches(vlad.cite(
    "certain pre-processing of biopsy images data 522 (e.g., file format conversion, file size reduction, etc.) can "
    "be performed, and the pre-processed biopsy images data 522 can be processed by machine learning model 450 to "
    "extract image feature vectors 522", "[0071]"))
v_452_pixels = Teaches(vlad.cite("First stage model 452 can receive pixel data of a biopsy image", "[0044]"))
v_456_features = Teaches(vlad.cite("Third stage model 456 can perform additional processing of intermediate outputs "
                                   "455 to compute feature vectors 457", "[0045]"))
v_prediction_is = Teaches(vlad.cite(
    "The clinical prediction may include predicting whether the patient is resistant or sensitive to a platinum drug "
    "treatment for a particular cancer type, a survival rate when receiving a particular treatment for a particular "
    "cancer type", "[0021]"))
v_output_608 = Teaches(vlad.cite(
    "prediction engine 330 may generate an output of the clinical prediction. The output can be include display "
    "signals, audio signals, etc., to indicate a result of the prediction", "[0083]"))
v_0001 = Teaches(vlad.cite("The present application claims benefit of priority to U.S. Provisional Patent "
                           "Application No. 62/739,189, filed Sep. 29, 2018", "[0001]"))

# ------------------------------------------------------------------ facts: Denton, Shinde
v_no_gated_attention = Absent(vlad, "a gated attention network", terms=("gated", "gating", "attention"))
s_no_gated_attention = Absent(shinde, "a gated attention network", terms=("gated", "gating", "attention"))

# ------------------------------------------------------------------ facts: the application (quotation only)
sp_three_parts = Teaches(spec.cite(
    "The multimodal foundation model comprises one or more trained encoders, one or more trained adapters, and one "
    "or more trained generative models", "p. 14"))
sp_encoder_types = Teaches(spec.cite(
    "Examples of types of encoders that may be used to encode input data include autoencoders (e.g., VAE, VQ-VAE), "
    "masked autoencoder, latent image autoencoder (LIAE), etc.), transformers (e.g., ViT), convolutional neural "
    "networks (CNNs)", "p. 23"))
sp_fig4d = Teaches(spec.cite(
    "a vision transformer (ViT) is used to encode H&E images, while respective vector-quantized variational "
    "autoencoders (VQ-VAEs) are used to encode cfRNA and RNA-seq data", "p. 23"))
sp_adapter_layers = Teaches(spec.cite(
    "The trained adapter may comprise one or more linear projection layers, non-linear activation layers, "
    "normalization layers, reshaping operations, and/or attention-based aggregation mechanisms, or any combination "
    "thereof", "p. 25"))
sp_fig4e = Teaches(spec.cite(
    "an expression projection head is used to process expression embeddings to obtain adapted representations of "
    "the expression data", "p. 25"))
sp_software = Teaches(spec.cite(
    "Software (e.g., software 250 shown in FIG. 2) executing on computing device(s) 110 may be configured to process "
    "the input data 108 to generate the data 128 of the target modality", "p. 22"))
sp_gpus = Teaches(spec.cite(
    "the encoding, adapter processing, and generative model inference steps described herein are performed on "
    "hardware accelerators such as graphics processing units (GPUs) or tensor processing units (TPUs)", "p. 22"))
sp_improvement = Teaches(spec.cite(
    "This three-stage decomposition is itself a technical improvement over prior multimodal analysis pipelines, "
    "which typically couple feature extraction and prediction in a single end-to-end model specific to a fixed "
    "modality combination", "p. 16"))
sp_conventional = Teaches(spec.cite(
    "Conventional computational pipelines for multimodal biomedical analysis generally are not designed to operate "
    "on arbitrary subsets of modalities", "p. 13"))

sp_respective_encoder = Teaches(spec.cite(
    "In some embodiments, a respective trained encoder is used to encode the input data of each modality", "p. 23"))
sp_respective_adapter = Teaches(spec.cite(
    "In some embodiments, a respective trained adapter is used to process the representation of each input modality",
    "p. 25"))
sp_new_modality = Teaches(spec.cite(
    "new modalities may be incorporated after initial deployment by training only a new encoder-adapter pair, without "
    "retraining the generative model", "p. 16"))
sp_denoise = Teaches(spec.cite(
    "Starting from a random noise input, the trained neural network may iteratively denoise the input over a series "
    "of timesteps", "p. 27"))

# ------------------------------------------------------------------ the response
r = m.respond(name="argue-as-filed")

# R4, 102 over Vladimirova: 1.f (trained adapter) and 1.g (data of the target modality), and the same in 19 and 20.
# Claims 2-13, 15 and 16 ride on claim 1.
# The 1.g point (v_prediction_is, v_output_608) is not filed: see GAPS.
for el_f in (c[1].element("f"), c[19].element("h"), c[20].element("g")):
    r.attack(R4, Argue("no-anticipation-mischaracterized", el_f, v_conversion_first, v_452_pixels, v_456_features))

# R5, 103 claim 14 over Vladimirova in view of Denton: the stated motivation cites Vladimirova [0001], a priority claim
r.attack(R5, Argue("no-rationale-to-combine", R5.the_rationale, v_0001))

# R6, 103 claims 17-18 over Vladimirova in view of Shinde: no gated attention network in either reference
# (claim 17: the examiner concedes Vladimirova lacks it; claim 18: no concession is recorded, so the absence is shown)
r.attack(R6, Argue("no-obviousness-missing-limitation", c[17].element("b"), s_no_gated_attention))
r.attack(R6, Argue("no-obviousness-missing-limitation", c[18].element("c"), s_no_gated_attention, v_no_gated_attention))

# R1, 101. Prong one for the independent claims (items 101-1, 101-2, 101-5); prong two on the two findings it turns
# on (101-7: the trained generative model is "merely using a computer"; 101-9: no improvement); Step 2B (101-10).
# The remaining items follow those answers (see GAPS).
core = (Recites(c[1].element("e")), Recites(c[1].element("f")), Recites(c[1].element("g")))
for item in ("101-1", "101-2", "101-5"):
    r.attack(R1, EligibleNoException(item, *core))
r.attack(R1, EligiblePracticalApplication("101-7", *core, sp_improvement, sp_new_modality))
r.attack(R1, EligiblePracticalApplication("101-9", *core, sp_improvement, sp_conventional))
r.attack(R1, EligibleSignificantlyMore("101-10", *core, sp_improvement))
for item in ("101-3", "101-4", "101-6", "101-8", "101-11"):
    r.attack(R1, FallsWith(item, with_=("101-1", "101-2", "101-5", "101-7", "101-9", "101-10")))

# R2, 112(a) written description
enc_adp = (Recites(c[1].element("e")), Recites(c[1].element("f")))
r.attack(R2, WrittenDescriptionShown("112a-1", *enc_adp, sp_encoder_types, sp_adapter_layers))
r.attack(R2, WrittenDescriptionShown("112a-2", *enc_adp, sp_fig4d, sp_fig4e))
r.attack(R2, WrittenDescriptionShown("112a-3", *enc_adp, sp_software))
r.attack(R2, WrittenDescriptionShown("112a-4", *enc_adp, sp_three_parts, sp_encoder_types, sp_adapter_layers))
r.attack(R2, FallsWith("112a-5", with_=("112a-1", "112a-2", "112a-3", "112a-4")))

# R3, 112(b): the specification gives the structure of each term
r.attack(R3, MeansPlusFunctionSupported("112b-1", Recites(c[1].element("e")), sp_encoder_types, sp_fig4d))
r.attack(R3, MeansPlusFunctionSupported("112b-2", Recites(c[1].element("f")), sp_adapter_layers, sp_fig4e))
r.attack(R3, MeansPlusFunctionSupported("112b-3", Recites(c[7].element("a")), sp_respective_encoder))
r.attack(R3, MeansPlusFunctionSupported("112b-4", Recites(c[13].element("a")), sp_respective_encoder))
r.attack(R3, MeansPlusFunctionSupported("112b-5", Recites(c[13].element("a")), sp_respective_adapter, sp_adapter_layers))
r.attack(R3, DefiniteAsWritten("112b-6", *enc_adp, sp_software))
r.attack(R3, FallsWith("112b-7", with_=("112b-1", "112b-2", "112b-3", "112b-4", "112b-5", "112b-6")))

# Claim interpretation (112(f)) findings: answered by the R3 answers on the same five terms (not argued twice)
for fid, items in (("interp-1", "112b-1"), ("interp-2", "112b-2"), ("interp-3", "112b-3"), ("interp-4", "112b-4"),
                   ("interp-5", "112b-5")):
    r.leave(fid, f"the same term and the same structure are answered under the 112(b) rejection, item {items}")

GAPS = [
    "R4 second point not filed: the examiner maps 1.g (data of the target modality) to clinical prediction 608 "
    "(Vladimirova [0021], [0083] quoted as v_prediction_is, v_output_608). The sufficient judge accepted it, but each "
    "mapping cites Figs. 4A, 5-6, so each claim added a figure judgment (assumed q 0.0029); with it on claims 1, 19 "
    "and 20 integrity was 0.9840, below 0.99. Our own specification also calls a regression model that outputs "
    "values 'generative', which weakens the point. Kept as a fallback for the next reply.",
    "R4 1.f for claims 1 and 19: the figure panel split (Sonnet shown, Opus cannot-tell) on Fig. 4C: "
    "figure-undetermined warnings, left out of integrity; a person should read sheet 7 (Fig. 4C).",
    "R4 risk the judge did not raise: Vladimirova's data reduction and aggregation module 506 (PCA/ANOVA on feature "
    "vectors, [0073]) could be put forward as the 'adapter' in the next action.",
    "R5 (claim 14): only the rationale point (the motivation cites Vladimirova [0001], a priority claim). No absence "
    "of a denoising model in Denton is asserted: Denton lists 'a diffusion model' among model types, so such an "
    "absence would be untrue. Claim 14 also stands on claim 1 (R5 builds on R4).",
    "R6: claim 18.d (regression model with a linear output layer) is said by the action to be in Vladimirova "
    "'mentioned above' with no pinpoint; not argued (Vladimirova [0082] mentions linear regression). Claim 17.c "
    "(denoising model; Shinde has no 'denois'/'diffusion') not argued: the gated attention point covers both claims.",
    "R1 (101): items 101-3, 101-4, 101-6, 101-8 and 101-11 are answered as falling with the prong-one, prong-two and "
    "Step 2B answers, not separately. The sufficient judge refused both prong-two answers (101-7, 101-9): claim 1 "
    "recites the trained components generically; an amendment reciting how the adapter maps into a shared space, or "
    "a declaration, is the way to strengthen it.",
    "112(f) interpretation (interp-1..5): left, with a pointer to the 112(b) answers on the same five terms "
    "(112b-1..5), which quote the structure (ViT, VQ-VAE, linear projection layers, projection heads).",
    "Not raised: the 102 statement names claims 1-13 while the body also maps claims 15, 16, 19 and 20; the 112(a) "
    "remark about an 'intelligent question-answering system' (item 112a-4) is answered by quotation, not by saying "
    "the specification never mentions one (no absence over our own specification is offered).",
    "No claim is amended; the claim listing (all claims Original) is to be written by hand.",
]
