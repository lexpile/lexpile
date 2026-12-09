"""Item source, Denton (matter real_19658292), judge expansion, hand-written (Opus sub-session, 8 Dec 2026).
Extends items_src.py: EXTRA adds one fault to each existing Denton good dx1..dx10; SUPPORTS adds 12 sound items
dy1..dy12 (odd = hard, even = ordinary) with three faults each; ABSENT adds Denton items (2 G, 15 a1, 15 a2, 16 a3).
Same fault types and specs as items_src.py. No pilot pinpoint is used ([0023] [0036] [0037] [0039] [0048] [0049]
[0050] [0053] [0064] [0084] [0085]). Truth is by construction: every item was read against its passage.
"""

M2 = "real_19658292"

EXTRA = {
    "dx1": ("t4", {"old": "the phenomic data sample 302 is a digital image portraying a first cell exposed to a cell "
                          "perturbation, and the transcriptomic data sample 312 is a transcriptomic profile for",
                   "new": "the phenomic data sample 302 is a transcriptomic profile for a first cell exposed to a cell "
                          "perturbation, and the transcriptomic data sample 312 is a digital image portraying"}),
    "dx2": ("t3", {"old": "store those counts as a data structure",
                   "new": "store those counts as a sparse-matrix data structure"}),
    "dx3": ("t6", {"where": "[0046]"}),
    "dx4": ("t7", {"old": "Denton says", "new": "Shinde says"}),
    "dx5": ("t2", {"old": "in some embodiments, the transcriptomic mapping system 102 combines",
                   "new": "in every embodiment, the transcriptomic mapping system 102 combines"}),
    "dx6": ("t5", {"old": "applied directly to the student-modality representations",
                   "new": "applied directly to the student-modality representations so that the teacher model need "
                          "not be retrained"}),
    "dx7": ("t4", {"old": "around a control sample", "new": "around a perturbed (non-control) sample"}),
    "dx8": ("t2", {"old": "can be batch-corrected", "new": "must always be batch-corrected"}),
    "dx9": ("t7", {"old": "Denton discloses", "new": "Vladimirova discloses"}),
    "dx10": ("t5", {"old": "to predict relationships that can improve treatments",
                    "new": "to predict relationships that can improve treatments, so as to shorten clinical trials"}),
}

SUPPORTS = [
    ("dy1", M2, "denton", "[0038]", True,
     "Denton's Venn diagram shows that its RNA-based and image-based encoders find largely different relationships: "
     "taking the top and bottom one percent, only 152 of the 1358 transcriptomic and 1342 phenomic relationships turn "
     "up in both",
     [("t2", {"old": "find largely different relationships", "new": "will always find largely different relationships"}),
      ("t4", {"old": "only 152", "new": "only 512"}),
      ("t6", {"where": "[0040]"})]),
    ("dy2", M2, "denton", "[0065]", False,
     "Denton discloses that the feature centering model 520 adjusts the dataset such that each feature has a mean of "
     "zero by subtracting the mean of each feature from the data, and that, in some embodiments, centering is applied "
     "to a biological dataset to remove the influence of negative control embeddings, thereby facilitating the focus "
     "on perturbation effects",
     [("t3", {"old": "subtracting the mean of each feature", "new": "subtracting the weighted mean of each feature"}),
      ("t5", {"old": "from the data, and that",
              "new": "from the data, so that the features can be stored with fewer bits, and that"}),
      ("t7", {"old": "Denton discloses", "new": "Shinde discloses"})]),
    ("dy3", M2, "denton", "[0066]", True,
     "Denton describes a center-scaling step that builds on feature centering by dividing each centered feature by its "
     "standard deviation, giving every feature a variance of one, which makes features easier to compare and helps "
     "scale-sensitive methods such as PCA",
     [("t2", {"old": "helps scale-sensitive methods such as PCA",
              "new": "is required for scale-sensitive methods such as PCA to work"}),
      ("t5", {"old": "giving every feature a variance of one,",
              "new": "giving every feature a variance of one so that the adapter converges in fewer training "
                     "iterations,"}),
      ("t7", {"old": "Denton describes", "new": "Vladimirova describes"})]),
    ("dy4", M2, "denton", "[0067]", False,
     "Denton discloses that, in some embodiments, typical variation normalization is used to enhance the representation "
     "of biological data by minimizing batch effects and accentuating subtle phenotypic differences, and that the TVN "
     "model 540 computes the principal components of control samples (negative control conditions) to identify the "
     "primary directions of variation",
     [("t3", {"old": "computes the principal components of control samples",
              "new": "computes the principal components of randomly subsampled control samples"}),
      ("t4", {"old": "control samples (negative control conditions)", "new": "perturbed samples (treatment conditions)"}),
      ("t6", {"where": "[0068]"})]),
    ("dy5", M2, "denton", "[0092]", True,
     "In Denton's experiments the training data paired 20,000 cell-painting images of HUVEC cells, spanning 1,700 "
     "chemical perturbations at three concentrations apiece, with 130K bulk RNA-seq samples from the same cell line "
     "under the same compounds and concentrations, and a sample of one kind can be matched with several of the other "
     "by compound and concentration",
     [("t2", {"old": "can be matched with several", "new": "must always be matched with several"}),
      ("t4", {"old": "at three concentrations apiece", "new": "at five concentrations apiece"}),
      ("t6", {"where": "[0091]"})]),
    ("dy6", M2, "denton", "[0045]", False,
     "Denton discloses that the transcriptomic mapping system 102 can utilize a variety of different machine learning "
     "models or architectures for the transcriptomic student model 314, including, but not limited to, scVI, "
     "Geneformer, scGPT, CellPLM, Universal Cell Embeddings, scBERT, and/or scVAEIT",
     [("t3", {"old": "for the transcriptomic student model 314",
              "new": "for the transformer-based transcriptomic student model 314"}),
      ("t5", {"old": "and/or scVAEIT", "new": "and/or scVAEIT, chosen so that the student can run on a single GPU"}),
      ("t7", {"old": "Denton discloses", "new": "Shinde discloses"})]),
    ("dy7", M2, "denton", "[0087]", True,
     "Denton explains that feeding the mapping model batch-corrected variants of the student data gives it varied "
     "training examples that still carry the same biology, so the model becomes more robust and learns to pay more "
     "attention to biological signal and less to batch effects and other non-biological variation",
     [("t2", {"old": "learns to pay more attention to biological signal and less to batch effects and other "
                     "non-biological variation",
              "new": "learns to attend only to biological signal and never to batch effects or other non-biological "
                     "variation"}),
      ("t5", {"old": "batch-corrected variants of the student data",
              "new": "batch-corrected variants of the student data, because the raw student data is too scarce to "
                     "train on,"}),
      ("t7", {"old": "Denton explains", "new": "Vladimirova explains"})]),
    ("dy8", M2, "denton", "[0095]", False,
     "Denton discloses that the in-distribution (IID) evaluation dataset consists of transcriptomics data from the same "
     "cell line (HUVEC) and sequencing method as the training set, includes 300 distinct gene knock-out perturbations "
     "and contains 120K samples, while the out-of-distribution (OOD) dataset includes 443K samples from 31 distinct "
     "cell lines",
     [("t3", {"old": "includes 443K samples", "new": "includes 443K single-cell samples"}),
      ("t4", {"old": "300 distinct gene knock-out perturbations", "new": "3,000 distinct gene knock-out perturbations"}),
      ("t6", {"where": "[0096]"})]),
    ("dy9", M2, "denton", "[0099]", True,
     "Denton reports that combining its distillation with batch-correction augmentation beat every other method tested "
     "on recall of known biological relationships, in and out of distribution, while keeping interpretability, lifting "
     "recall over the unimodal transcriptomics baseline by 24% IID and 38% OOD",
     [("t2", {"old": "combining its distillation with batch-correction augmentation beat every other method",
              "new": "only by combining its distillation with batch-correction augmentation could it beat any other "
                     "method"}),
      ("t4", {"old": "24% IID and 38% OOD", "new": "38% IID and 24% OOD"}),
      ("t6", {"where": "[0098]"})]),
    ("dy10", M2, "denton", "[0030]", False,
     "Denton discloses that, in some embodiments, the transcriptomic mapping system 102 can generate enhanced "
     "proteomics embeddings via phenomics-to-proteomics knowledge distillation, and can train a mapping model to "
     "generate enhanced embeddings that acquire additional biological information across acquisition modalities, such "
     "as from cell painting image capture to brightfield image capture, or across cell types",
     [("t3", {"old": "enhanced proteomics embeddings", "new": "enhanced mass-spectrometry proteomics embeddings"}),
      ("t5", {"old": "or across cell types", "new": "or across cell types, so that new cell lines need not be imaged"}),
      ("t7", {"old": "Denton discloses", "new": "Vladimirova discloses"})]),
    ("dy11", M2, "denton", "[0035]", True,
     "Denton argues that once knowledge distillation has prepared the mapping model, inference runs on one modality "
     "alone, so phenomic information reaches the transcriptomic embeddings without anyone having to run and process "
     "phenomic experiments, sparing the cost of handling a second modality's data",
     [("t2", {"old": "inference runs on one modality alone", "new": "inference must always run on one modality alone"}),
      ("t5", {"old": "sparing the cost of handling a second modality's data",
              "new": "sparing the cost of handling a second modality's data, so that the system can run on a laptop "
                     "in the lab"}),
      ("t7", {"old": "Denton argues", "new": "Shinde argues"})]),
    ("dy12", M2, "denton", "[0093]", False,
     "Denton discloses that, for the experiments, the student modality uses a three-layer MLP adapter with ReLU "
     "activation functions, taking input embeddings in the transcriptomic feature space and outputting embeddings in "
     "the phenomic feature space, and that both the phenomics and transcriptomics encoders remain frozen during "
     "training",
     [("t3", {"old": "a three-layer MLP adapter", "new": "a three-layer residual MLP adapter"}),
      ("t4", {"old": "taking input embeddings in the transcriptomic feature space and outputting embeddings in the "
                     "phenomic feature space",
              "new": "taking input embeddings in the phenomic feature space and outputting embeddings in the "
                     "transcriptomic feature space"}),
      ("t6", {"where": "[0094]"})]),
]

ABSENT = [
    # ---- G: features from far fields, not disclosed in any words
    ("de-G11", M2, "denton", "G", "a torsion spring that returns a camera's aperture blades to the open position",
     ["torsion", "aperture", "spring"]),
    ("de-G12", M2, "denton", "G", "a ratchet-and-pawl mechanism that lets a clamp tighten in one direction only",
     ["ratchet", "pawl"]),
    # ---- a1: disclosed in the same words
    ("de-a1-08", M2, "denton", "a1", "a three-layer MLP adapter", "three-layer MLP adapter"),
    ("de-a1-09", M2, "denton", "a1", "phenomics-to-proteomics knowledge distillation",
     "phenomics-to-proteomics knowledge distillation"),
    ("de-a1-10", M2, "denton", "a1", "knowledge distillation from cell painting image capture to brightfield image "
     "capture", "knowledge distillation from cell painting image capture to brightfield image capture"),
    ("de-a1-11", M2, "denton", "a1", "a transcriptomic decoder that reconstructs a transcriptomic profile from the "
     "enhanced transcriptomic embedding",
     "utilizes a transcriptomic decoder to reconstruct a transcriptomic profile from the enhanced transcriptomic "
     "embedding"),
    ("de-a1-12", M2, "denton", "a1", "unsupervised retrieval of known biological relationships",
     "unsupervised retrieval of known biological relationships"),
    ("de-a1-13", M2, "denton", "a1", "ablation studies of the batch correction data augmentation",
     "ablation studies were performed to identify the elements of the batch correction data augmentation methods"),
    ("de-a1-14", M2, "denton", "a1", "a graph neural network", "a graph neural network"),
    ("de-a1-15", M2, "denton", "a1", "a gradient boosted decision tree", "a gradient boosted decision tree"),
    ("de-a1-16", M2, "denton", "a1", "x-ray crystallography machines", "x-ray crystallography machines"),
    ("de-a1-17", M2, "denton", "a1", "Universal Cell Embeddings as an architecture for the transcriptomic student model",
     "Universal Cell Embeddings"),
    ("de-a1-18", M2, "denton", "a1", "a machine learning model trained to generate predicted cell representations from "
     "masked cell representations",
     "trained to generate predicted cell representations from masked cell representations"),
    ("de-a1-19", M2, "denton", "a1", "industrialized compound generation (ICG)", "industrialized compound generation (ICG)"),
    ("de-a1-20", M2, "denton", "a1", "mitochondrial RNA gene counts", "mitochondrial RNA gene counts"),
    ("de-a1-21", M2, "denton", "a1", "a center scaling model that adjusts each feature so that it has unit variance",
     "The center scaling model 530 adjusts each feature so that it has unit variance"),
    ("de-a1-22", M2, "denton", "a1", "relationship-recall improvements that are statistically significant with p-values "
     "below 0.05", "statistically significant compared to the scores without augmentations, with p-values below 0.05"),
    # ---- a2: disclosed in other words (one passage)
    ("de-a2-08", M2, "denton", "a2", "shifting every feature so that its average over the dataset becomes zero",
     ["[0065]"]),
    ("de-a2-09", M2, "denton", "a2", "subtracting from each student embedding the average of the untreated control "
     "embeddings in its batch", ["[0070]"]),
    ("de-a2-10", M2, "denton", "a2", "picking, at random in every training epoch, one matching partner from the other "
     "modality for each RNA sample", ["[0092]"]),
    ("de-a2-11", M2, "denton", "a2", "scoring how alike two perturbations are by comparing their enhanced embeddings",
     ["[0029]"]),
    ("de-a2-12", M2, "denton", "a2", "drawing the batch-correction method by chance when making training data, while "
     "using one set method, TVN, for the corrected embeddings produced at inference", ["[0072]"]),
    ("de-a2-13", M2, "denton", "a2", "checking how well the distilled embeddings can be turned back into raw gene "
     "counts through a linear reconstruction", ["[0094]"]),
    ("de-a2-14", M2, "denton", "a2", "training on corrected embeddings so that the model's inputs in training resemble "
     "the TVN-corrected inputs it receives at inference, avoiding a mismatch between the two", ["[0101]"]),
    ("de-a2-15", M2, "denton", "a2", "flagging a gene not yet tied to a disease as a treatment target because knocking "
     "it out gives cell phenotypes like those of knocking out a gene known to be involved in the disease", ["[0106]"]),
    ("de-a2-16", M2, "denton", "a2", "lab robots and cameras that photograph cells after genetic or drug treatment",
     ["[0115]"]),
    ("de-a2-17", M2, "denton", "a2", "sending an enhanced embedding back to a user's device on request, the arrival of "
     "which makes that device carry out a further prediction or task", ["[0113]"]),
    ("de-a2-18", M2, "denton", "a2", "teaching a model of RNA counts what microscope pictures of cells reveal, so that "
     "afterwards it needs only the RNA data", ["[0019]"]),
    ("de-a2-19", M2, "denton", "a2", "bringing together measurements of gene activity, cell appearance and proteins to "
     "uncover biological links that no one kind of measurement shows on its own", ["[0018]"]),
    ("de-a2-20", M2, "denton", "a2", "client machines that each handle one stage: making enhanced embeddings, predicting "
     "biological activity from them, and then using those predictions to start further programs", ["[0110]"]),
    ("de-a2-21", M2, "denton", "a2", "a central networked platform that pools data from different research "
     "institutions for analysis", ["[0108]"]),
    ("de-a2-22", M2, "denton", "a2", "running the system on shared computing resources supplied on demand over a "
     "network", ["[0136]"]),
    # ---- a3: disclosed only by function, or by combining nearby passages / claims
    ("de-a3-07", M2, "denton", "a3", "updating the mapping model's parameters on the basis of cosine similarities "
     "between its outputs and the image-derived embeddings", ["claim 1", "claim 8"]),
    ("de-a3-08", M2, "denton", "a3", "showing that batch correction during training and TVN correction at inference "
     "give the best results when used together", ["[0100]", "[0101]"]),
    ("de-a3-09", M2, "denton", "a3", "building an augmented set in which one corrected sample comes from a correction "
     "that uses only the data's own statistics and another from a correction based on control samples", ["[0071]"]),
    ("de-a3-10", M2, "denton", "a3", "running laboratory experiments that yield both cell images and RNA expression "
     "counts for the same perturbations", ["[0042]", "[0043]"]),
    ("de-a3-11", M2, "denton", "a3", "using a predicted similarity between perturbations to set off new laboratory "
     "experiments", ["[0029]", "[0115]"]),
    ("de-a3-12", M2, "denton", "a3", "testing the distilled embeddings on RNA data gathered with a different sequencing "
     "technology and from new cell lines, where they stay competitive", ["[0095]", "[0097]"]),
    ("de-a3-13", M2, "denton", "a3", "an evaluation designed to catch a student that merely copies the teacher's image "
     "features", ["[0094]"]),
    ("de-a3-14", M2, "denton", "a3", "preventing the student from influencing the teacher during training", ["[0055]"]),
    ("de-a3-15", M2, "denton", "a3", "applying its batch-correction augmentation to competing distillation methods "
     "and improving them as well", ["[0096]", "[0098]"]),
    ("de-a3-16", M2, "denton", "a3", "predicting a perturbation's biological activity from an RNA embedding after first "
     "converting it with an adapter", ["[0021]"]),
    ("de-a3-17", M2, "denton", "a3", "producing the student model's input profiles as data structures of transcription "
     "counts", ["claim 3", "claim 1"]),
    ("de-a3-18", M2, "denton", "a3", "fitting a predictive model by comparing its predictions from batch-corrected "
     "embeddings with ground truth", ["[0075]", "[0077]"]),
    ("de-a3-19", M2, "denton", "a3", "a user interface showing single-modality data enriched by the adapter with "
     "information from another modality", ["[0107]"]),
    ("de-a3-20", M2, "denton", "a3", "learning from two modalities whose samples are matched only by perturbation and "
     "cell type rather than sample by sample", ["[0020]", "[0051]"]),
    ("de-a3-21", M2, "denton", "a3", "saving computation at prediction time by needing data of only one modality",
     ["[0035]", "[0032]"]),
    ("de-a3-22", M2, "denton", "a3", "avoiding multimodal fusion at inference while still gaining information that "
     "neither modality yields alone", ["[0033]"]),
]
