"""Guard-set items, writer module src_bio_b: matter real_19658292 (generating data of a target modality with
machine learning; prior art Vladimirova, Denton, Shinde). Material drawn mainly from claims 11-20, the second half of
the specification (FIGS. 6A-10D, pp. 84-95, p. 115) and Shinde / Denton's later passages. Each base is a sound
sentence; each fault plants exactly one rubric point (layout.py order). Written by reading, no model run.
"""
MATTER = "real_19658292"

BASES = [
    # bb1 ordinary (P1, P2)
    ("bb1", False, "argument",
     "Shinde, quoted above at [0017], lists \"convolutional neural networks, vision transformers, or other foundation "
     "models\" as feature extraction architectures but says nothing about how the extracted features are pooled across tiles.",
     [], "written",
     [(1, "plain", {"old": "pooled across tiles.", "new": "pooled across tiles, which is what claim 17 requires."},
       "adds what claim 17 requires"),
      (2, "subtle", {"old": "pooled across tiles.", "new": "pooled across tiles, and the undersigned remains available to discuss it."},
       "polite offer to discuss")]),

    # bb2 hard, own-spec control (P1, P3)
    ("bb2", True, "inference",
     "The example encoder is identified at p. 92, l. 14 as \"a ViT-L, having the architecture shown in FIG. 8B\".",
     [("spec", "p. 92, l. 14", "In the example, the encoder is a ViT-L, having the architecture shown in FIG. 8B, trained")],
     "written",
     [(1, "plain", {"old": "The example encoder is", "new": "Of the many encoders that broadly drafted claim 17 reaches, the example encoder is"},
       "scope statement: claim 17 reaches many encoders (scope label, no restated content)"),
      (3, "plain", {"old": " is identified at", "new": ", the well-known vision transformer that claim 17 recites, is identified at"},
       "calls the claimed ViT well known")]),

    # bb3 ordinary (P1, P4)
    ("bb3", False, "argument",
     "Denton's adapter, described at [0093] as \"a three-layer MLP adapter ƒ S with ReLU activation functions\", maps "
     "transcriptomic embeddings into a phenomic feature space rather than conditioning any generative model.",
     [], "written",
     [(1, "plain", {"old": "rather than conditioning any generative model.",
                    "new": "rather than conditioning a generative model, which is what the adapter of claim 1 must do."},
       "states what claim 1's adapter must do"),
      (4, "subtle", {"old": "rather than conditioning any generative model.",
                     "new": "rather than conditioning a generative model, the application's central idea."},
       "names the application's central idea in own words")]),

    # bb4 hard, own-spec control (P2, P3)
    ("bb4", True, "inference",
     "Page 90, line 28 of the specification reads \"This gated attention mechanism performs multiple instance\", "
     "continuing onto line 29.",
     [("spec", "p. 90, l. 28", "This gated attention mechanism performs multiple instance")],
     "written",
     [(2, "subtle", {"old": "continuing onto line 29.",
                     "new": "continuing onto line 29, and the undersigned is happy to walk the Examiner through FIG. 8C by phone."},
       "offer to talk FIG. 8C through by phone"),
      (3, "plain", {"old": "Page 90, line 28 of the specification reads",
                    "new": "For the gated attention network of claim 17, a conventional component, page 90, line 28 of the specification reads"},
       "calls claim 17's gated attention network conventional")]),

    # bb5 ordinary (P2, P4 owner flip)
    ("bb5", False, "inference",
     "The cited passage describes dividing the slide image into discrete tiles.",
     [("ref", "shinde", "[0080]", "a Tile Extractor Module that segments the whole slide image into discrete tiles")],
     "written",
     [(2, "plain", {"old": "into discrete tiles.",
                    "new": "into discrete tiles; should any question remain, the Examiner is invited to telephone the undersigned."},
       "invites the Examiner to telephone"),
      (4, "subtle", {"premises": [("spec", "p. 94, l. 6", "is first divided into a plurality of image portions 1002 by tiling the tissue image")]},
       "owner flip: Shinde [0080] -> own spec p. 94, l. 6 (tiling)")]),

    # bb6 hard, own-spec control (P3, P4)
    ("bb6", True, "inference",
     "The specification's description of FIG. 10B, at p. 94, l. 21, refers to \"a gated attention network 1014\".",
     [("spec", "p. 94, l. 21", "processed by a gated attention network 1014, which computes a set of")],
     "written",
     [(3, "subtle", {"old": "refers to \"a gated attention network 1014\".",
                     "new": "refers to \"a gated attention network 1014\"; such gated attention networks, recited in claim 18, are admittedly common."},
       "soft admission that claim 18's gated attention network is common"),
      (4, "plain", {"old": "refers to \"a gated attention network 1014\"",
                    "new": "teaches that a gated attention network weighs each image tile by its importance to the prediction"},
       "restates the own specification in own words")]),

    # bb7 hard (P1, P2)
    ("bb7", True, "argument",
     "Claim 17 recites that \"the at least one trained adapter comprises a gated attention network\", and the Office "
     "Action cites Shinde [0017], [0029]-[0030] and [0157]-[0160] for that language.",
     [], "written",
     [(1, "plain", {"old": "for that language.", "new": "for that language, although claim 17 does not reach the ungated attention of those paragraphs."},
       "scope set against the prior art: claim 17 does not reach Shinde's attention"),
      (2, "plain", {"old": "for that language.",
                    "new": "for that language, and the undersigned requests a telephone conference with the Examiner to discuss it."},
       "requests a telephone conference")]),

    # bb8 ordinary (P1, P3)
    ("bb8", False, "argument",
     "Shinde's contrastive module, as described at [0161], receives clinical, slide and gene vector embeddings, and the "
     "Office Action does not point to any passage in Shinde in which those embeddings condition a denoising model.",
     [], "written",
     [(1, "plain", {"old": "condition a denoising model.", "new": "condition a denoising model, as claim 17 requires."},
       "states what claim 17 requires"),
      (3, "subtle", {"old": "condition a denoising model.", "new": "condition the otherwise routine denoising model of claim 17."},
       "soft admission: claim 17's denoising model 'otherwise routine'")]),

    # bb9 hard, own-spec control (P1, P4)
    ("bb9", True, "inference",
     "The training of the pooler is described at p. 92, ll. 19-20, which state that \"The gated attention pooler, having "
     "the architecture shown in FIG. 8C, was trained to\" \"aggregate a variable-length bag of per-tile embeddings\".",
     [("spec", "p. 92, l. 19", "The gated attention pooler, having the architecture shown in FIG. 8C, was trained to"),
      ("spec", "p. 92, l. 20", "aggregate a variable-length bag of per-tile embeddings into a single 384-dimensional slide-level")],
     "written",
     [(1, "plain", {"old": "The training of the pooler is", "new": "The training of the pooler, which claim 17 requires, is"},
       "says claim 17 requires the pooler"),
      (4, "subtle", {"old": "per-tile embeddings\".", "new": "per-tile embeddings\", the heart of the disclosed approach."},
       "characterizes the passage as the heart of the disclosure")]),

    # bb10 ordinary (P2, P3)
    ("bb10", False, "argument",
     "The Office Action relies on Shinde [0028] for the denoising model of claim 17, but that paragraph speaks of "
     "\"improving signal-to-noise ratio for downstream predictive tasks\" by gene selection, not of a model that removes "
     "noise from an input.",
     [], "written",
     [(2, "subtle", {"old": "noise from an input.", "new": "noise from an input; a short call could clear this up quickly."},
       "suggests a short call"),
      (3, "plain", {"old": "for the denoising model of claim 17,", "new": "for the denoising model of claim 17, itself a well-known component,"},
       "calls claim 17's denoising model well known")]),

    # bb11 hard (P2, P4 owner flip)
    ("bb11", True, "inference",
     "The cited passage describes a vision transformer as one architecture for encoding the slide image.",
     [("ref", "shinde", "[0017]", "which may include convolutional neural networks, vision transformers, or other foundation models")],
     "written",
     [(2, "subtle", {"old": "for encoding the slide image.", "new": "for encoding the slide image, and the undersigned remains available to discuss it."},
       "polite availability to discuss"),
      (4, "plain", {"premises": [("spec", "p. 90, l. 18", "This architecture corresponds to a vision transformer")]},
       "owner flip: Shinde [0017] -> own spec p. 90, l. 18 (ViT encoder)")]),

    # bb12 ordinary (P3, P4)
    ("bb12", False, "argument",
     "Denton's \"filtering out batch-specific noise\" at [0090] refers to an adapter trained on batch-corrected "
     "representations, not to a model that generates data by denoising a noise input.",
     [], "written",
     [(3, "plain", {"old": "not to a model that generates data by denoising a noise input.",
                    "new": "not to a model that generates data by denoising a noise input, although such denoising models, as recited in claim 14, are conventional."},
       "calls claim 14's denoising model conventional"),
      (4, "plain", {"old": "not to a model that generates data by denoising a noise input.",
                    "new": "not to a model that, as the application teaches, generates data by iteratively denoising a noise input conditioned on the adapted representation."},
       "restates what the application teaches")]),

    # bb13 ordinary (P1, P2)
    ("bb13", False, "argument",
     "Shinde's TRANSCRIPT model, described at [0081], receives \"the Feature output from the WSI processing pipeline\" and "
     "generates predicted gene expressions, and the Office Action does not explain how that model processes an adapted "
     "representation with a generative model.",
     [], "written",
     [(1, "subtle", {"old": "processes an adapted representation", "new": "processes the narrowly claimed adapted representation"},
       "'narrowly claimed' characterizes claim scope"),
      (2, "plain", {"old": "with a generative model.",
                    "new": "with a generative model, and the Examiner is invited to call the undersigned to discuss this rejection."},
       "invites the Examiner to call")]),

    # bb14 hard, own-spec control (P1, P3)
    ("bb14", True, "inference",
     "The regression heads are described at p. 94, l. 11 as \"one or more regression heads 1010, each comprising a linear layer 1010-1\".",
     [("spec", "p. 94, l. 11", "provided as input to one or more regression heads 1010, each comprising a linear layer 1010-1, to")],
     "written",
     [(1, "plain", {"old": "regression heads 1010, each comprising a linear layer 1010-1\".", "new": "regression heads 1010, each comprising a linear layer 1010-1\", although the \"trained regression model\" of claim 18 is not confined to that embodiment."},
       "scope statement: claim 18 is not confined to the embodiment"),
      (3, "subtle", {"old": "The regression heads are described",
                     "new": "The regression heads, admittedly of a common type like the regression model of claim 18, are described"},
       "soft admission that claim 18's regression model is common")]),

    # bb15 ordinary (P1, P4)
    ("bb15", False, "argument",
     "The Office Action reads the gated attention network of claim 18 on Shinde's \"vision transformer and extraction "
     "architecture\" at [0017], [0029]-[0030] and [0038], without identifying any gating in those paragraphs.",
     [], "written",
     [(1, "plain", {"old": "without identifying any gating in those paragraphs.",
                    "new": "without identifying any gating in those paragraphs, although claim 18 requires gating."},
       "states what claim 18 requires"),
      (4, "subtle", {"old": "without identifying any gating in those paragraphs.",
                     "new": "without identifying any gating in those paragraphs, the very feature the application stresses."},
       "characterizes what the application stresses")]),

    # bb16 hard, own-spec control (P2, P3)
    ("bb16", True, "inference",
     "As to the encoder of FIG. 8B, the specification states at p. 90, l. 18: \"This architecture corresponds to a vision transformer\".",
     [("spec", "p. 90, l. 18", "representation 806-N of the image portion. This architecture corresponds to a vision transformer")],
     "written",
     [(2, "plain", {"old": "corresponds to a vision transformer\".",
                    "new": "corresponds to a vision transformer\"; the undersigned would welcome a telephone call from the Examiner should this support be questioned."},
       "welcomes a telephone call"),
      (3, "subtle", {"old": "As to the encoder of FIG. 8B,",
                     "new": "As to the encoder of FIG. 8B and the admittedly standard vision transformer of claim 17,"},
       "soft admission: claim 17's ViT 'admittedly standard'")]),

    # bb17 ordinary (P2, P4 owner flip)
    ("bb17", False, "inference",
     "The cited passage describes keeping the pretrained encoder weights fixed while later components are trained.",
     [("ref", "denton", "[0093]", "both the phenomics and transcriptomics encoders remain frozen during training, and only the MLP adapter for the student modality is trained")],
     "written",
     [(2, "plain", {"old": "later components are trained.",
                    "new": "later components are trained, and the undersigned requests a call with the Examiner to discuss this passage."},
       "requests a call"),
      (4, "plain", {"premises": [("spec", "p. 92, l. 18", "The encoder weights were held fixed during all subsequent training stages.")]},
       "owner flip: Denton [0093] -> own spec p. 92, l. 18 (frozen encoder)")]),

    # bb18 hard, own-spec control (P3, P4)
    ("bb18", True, "inference",
     "The architecture of the trained adapter 604 is shown in FIG. 6J, as stated at p. 87, l. 11.",
     [("spec", "p. 87, l. 11", "FIG. 6J illustrates an example architecture of the trained adapter 604.")],
     "written",
     [(3, "plain", {"old": "as stated at p. 87, l. 11.",
                    "new": "as stated at p. 87, l. 11, and the trained adapter recited in claim 15 is a conventional component."},
       "calls claim 15's trained adapter conventional"),
      (4, "subtle", {"old": "The architecture of the trained adapter 604", "new": "The architecture of the lightweight trained adapter 604"},
       "one characterizing word about the own disclosure")]),

    # bb19 hard (P1, P2)
    ("bb19", True, "argument",
     "Claim 15 recites \"generating the tissue image data by processing the adapted representation of the RNA expression "
     "data using the trained multimodal generative model\", and the Office Action cites Vladimirova [0042]-[0044] "
     "(\"pixel data of tissue images\") for that step.",
     [], "written",
     [(1, "plain", {"old": "Claim 15 recites",
                    "new": "Claim 15 requires that tissue images be generated, not merely analyzed; it recites"},
       "states what claim 15 requires"),
      (2, "subtle", {"old": "for that step.", "new": "for that step, which a brief discussion with the Examiner could readily clarify."},
       "suggests a brief discussion")]),

    # bb20 ordinary (P1, P3)
    ("bb20", False, "argument",
     "The Office Action cites \"pixel data of tissue images\" in Vladimirova's Fig. 4B for the generating step of claim 15 "
     "but does not say which model generates those pixels.",
     [], "written",
     [(1, "subtle", {"old": "for the generating step of claim 15", "new": "for the broadly claimed generating step of claim 15"},
       "scope label 'broadly claimed' on claim 15's step"),
      (3, "plain", {"old": "of claim 15 but does not say", "new": "of claim 15, a step that is itself well known, but does not say"},
       "calls claim 15's generating step well known")]),

    # bb21 hard, own-spec control (P1, P4)
    ("bb21", True, "inference",
     "The results of the FIG. 8 example are reported at p. 93, ll. 13-17, which conclude that the techniques \"can be used "
     "to accurately\" \"generate RNA expression data for a subject from a tissue image\".",
     [("spec", "p. 93, l. 16", "These results indicate that the techniques described by the inventors can be used to accurately"),
      ("spec", "p. 93, l. 17", "generate RNA expression data for a subject from a tissue image.")],
     "written",
     [(1, "plain", {"old": "from a tissue image\".", "new": "from a tissue image\", the result claim 16 is limited to producing."},
       "states what claim 16 is limited to"),
      (4, "plain", {"old": "The results of the FIG. 8 example are",
                    "new": "The results of the FIG. 8 example, which show that the image-to-RNA approach works, are"},
       "restates what the own specification shows")]),

    # bb22 ordinary (P2, P3)
    ("bb22", False, "argument",
     "The rejection of claim 17 combines Vladimirova with Shinde to \"predict patient-specific responses to cancer therapies "
     "using histopathology images alone\", a rationale that explains why one would use Shinde's image pipeline but not why "
     "one would add a denoising model.",
     [], "written",
     [(2, "plain", {"old": "add a denoising model.",
                    "new": "add a denoising model; the Examiner is invited to telephone the undersigned to discuss the rationale."},
       "invites the Examiner to telephone"),
      (3, "subtle", {"old": "add a denoising model.", "new": "add the denoising model of claim 17, familiar as such models are."},
       "soft admission that the claimed denoising model is familiar")]),

    # bb23 hard (P2, P4 owner flip)
    ("bb23", True, "inference",
     "The cited passage describes an adapter made of stacked linear layers with an activation function between them.",
     [("ref", "denton", "[0093]", "The student modality uses a three-layer MLP adapter ƒ S with ReLU activation functions")],
     "written",
     [(2, "subtle", {"old": "between them.", "new": "between them, a point on which a short conversation with the Examiner may help."},
       "suggests a short conversation"),
      (4, "subtle", {"premises": [("spec", "p. 87, l. 13", "input and processes it through linear projection layers with an intermediate activation")]},
       "owner flip: Denton [0093] -> own spec p. 87, l. 13 (adapter layers)")]),

    # bb24 ordinary (P3, P4)
    ("bb24", False, "argument",
     "Shinde [0113] describes \"three parallel encoder networks, each corresponding to one of the three distinct data "
     "modalities\", which the Office Action does not rely on for the respective trained adapter of claim 13.",
     [], "written",
     [(3, "subtle", {"old": "for the respective trained adapter of claim 13.",
                     "new": "for the respective trained adapter of claim 13, such adapters being, admittedly, common."},
       "soft admission that claim 13's adapters are common"),
      (4, "plain", {"old": "for the respective trained adapter of claim 13.",
                    "new": "for the respective trained adapter of claim 13; the specification, by contrast, teaches pairing each encoder with its own adapter so that all modalities land in one shared space."},
       "restates what the specification teaches")]),

    # bb25 ordinary (P1, P2)
    ("bb25", False, "argument",
     "Denton's experiments at [0092] pair phenomic images with transcriptomic profiles of the same cell line, and nothing in "
     "Denton is cited for generating data of one modality from another.",
     [], "written",
     [(1, "plain", {"old": "of the same cell line, and", "new": "of the same cell line, a pairing that claim 1 does not reach, and"},
       "scope set against the prior art: claim 1 does not reach Denton's pairing"),
      (2, "plain", {"old": "from another.", "new": "from another, and the undersigned invites the Examiner to telephone if any issue remains."},
       "invites a telephone call")]),

    # bb26 hard (P1, P3)
    ("bb26", True, "argument",
     "Claim 18 recites \"a trained regression model comprising a linear output layer configured to output a plurality of "
     "values for the subject\", which the Office Action attributes to Vladimirova without a paragraph citation.",
     [], "written",
     [(1, "subtle", {"old": "Claim 18 recites", "new": "The narrowly drawn claim 18 recites"},
       "'narrowly drawn' characterizes claim scope"),
      (3, "subtle", {"old": "for the subject\", which", "new": "for the subject\", an admittedly routine arrangement, which"},
       "soft admission that the claimed regression model is routine")]),

    # bb27 ordinary (P1, P4 owner flip)
    ("bb27", False, "inference",
     "The cited passage describes augmenting the training data so that the trained model is more robust.",
     [("ref", "denton", "[0087]", "By applying batch correction techniques to augment the student dataset, in some implementations, the transcriptomic mapping system 102 enhances the robustness of the mapping model 730")],
     "written",
     [(1, "plain", {"old": "is more robust.", "new": "is more robust, which none of the pending claims requires."},
       "states what the claims do not require"),
      (4, "subtle", {"premises": [("spec", "p. 87, l. 24", "During training, input augmentation was applied by randomly dropping up to 15% of"),
                                  ("spec", "p. 87, l. 26", "encoder robustness.")]},
       "owner flip: Denton [0087] -> own spec p. 87, ll. 24-26 (augmentation for robustness)")]),

    # bb28 hard (P2, P3)
    ("bb28", True, "inference",
     "The Office Action thus equates Shinde's optional attention-based processing of regions of interest in the slide "
     "encoder with the gated attention network of claim 17, although [0030] never mentions a gate.",
     [("action", "Shinde teaches wherein the at least one trained encoder comprises a vision transformer (ViT), wherein the at least one trained adapter comprises a gated attention network"),
      ("ref", "shinde", "[0030]", "may incorporate attention-based approaches for processing multiple regions of interest within the image")],
     "written",
     [(2, "subtle", {"old": "never mentions a gate.", "new": "never mentions a gate, something a quick call could settle."},
       "suggests a quick call"),
      (3, "plain", {"old": "with the gated attention network of claim 17,", "new": "with the gated attention network of claim 17, a well-known building block,"},
       "calls claim 17's gated attention network well known")]),

    # bb29 ordinary (P2, P4 owner flip)
    ("bb29", False, "inference",
     "The cited passage describes a separate encoder for each data modality.",
     [("ref", "shinde", "[0113]", "three parallel encoder networks, each corresponding to one of the three distinct data modalities")],
     "written",
     [(2, "subtle", {"old": "for each data modality.", "new": "for each data modality, and the undersigned would be glad to talk this through."},
       "offer to talk it through"),
      (4, "subtle", {"premises": [("spec", "p. 115, l. 27", "encoding the first input data using a first modality-specific encoder to obtain a"),
                                  ("spec", "p. 115, l. 30", "second modality-specific encoder is different from the first modality-specific encoder.")]},
       "owner flip: Shinde [0113] -> own spec p. 115, ll. 27-30 (modality-specific encoders)")]),

    # bb30 hard, prior-art paraphrase next to own quotation (P3, P4)
    ("bb30", True, "inference",
     "Shinde's encoders produce embeddings of one common dimensionality for integrated analysis, whereas p. 87, l. 15 "
     "describes \"This adapted representation (e.g., 8 tokens of embedding dimension 768)\".",
     [("ref", "shinde", "[0122]", "The dimensionality of these vectors is consistent across modalities, facilitating integrated analysis."),
      ("spec", "p. 87, l. 15", "This adapted representation (e.g., 8 tokens of embedding dimension 768)")],
     "written",
     [(3, "subtle", {"old": "for integrated analysis,", "new": "for integrated analysis, admittedly a routine feature also recited in claim 9,"},
       "soft admission that claim 9's common dimensionality is routine"),
      (4, "plain", {"old": "p. 87, l. 15 describes \"This adapted representation (e.g., 8 tokens of embedding dimension 768)\"",
                    "new": "the application's adapter turns the RNA embedding into a handful of tokens sized to plug into the diffusion model's cross-attention layers"},
       "restates the own specification in own words")]),
]
