"""Shinde items for the judge expansion (matter real_19658292; other prior art Vladimirova, Denton). Hand-written by an
Opus sub-session, 8 Dec 2026, from work/ref_shinde.txt; same construction and fault types as items_src.py (see its
docstring). No pilot pinpoint, statement or Shinde absent feature is reused; no fault is only a dropped qualifier.

EXTRA: one added fault on each existing Shinde good hx1..hx10.
SUPPORTS: hy1..hy12 (hard and ordinary alternating), three faults each.
ABSENT: 16 G, 24 a1, 24 a2, 24 a3 on Shinde's full text.
"""

M2 = "real_19658292"

EXTRA = {
    "hx1": ("t5", {"old": "white background fatty regions",
                   "new": "white background fatty regions, in order to reduce the file size of the stored slide"}),
    "hx2": ("t4", {"old": "including core needle samples taken with fine needle aspirates",
                   "new": "but not core needle samples taken with fine needle aspirates"}),
    "hx3": ("t6", {"where": "[0052]"}),
    "hx4": ("t3", {"old": "by different computers on a network", "new": "by different GPU-equipped computers on a network"}),
    "hx5": ("t2", {"old": "Shinde discloses three parallel encoding pathways",
                   "new": "Shinde discloses that every embodiment uses three parallel encoding pathways"}),
    "hx6": ("t4", {"old": "shrinking the gene expression data", "new": "expanding the gene expression data"}),
    "hx7": ("t6", {"where": "[0031]"}),
    "hx8": ("t7", {"old": "Shinde stresses", "new": "Vladimirova stresses"}),
    "hx9": ("t5", {"old": "were selected for further evaluation",
                   "new": "were selected for further evaluation, in order to keep the inference time within clinical "
                          "limits"}),
    "hx10": ("t3", {"old": "takes in whole slide images", "new": "takes in whole slide images in DICOM format"}),
}

SUPPORTS = [
    ("hy1", M2, "shinde", "[0035]", True,
     "Shinde contrasts its breast cancer recurrence prediction with commercial genomic tests, which score the expression "
     "of preset genes to steer adjuvant chemotherapy for early-stage hormone receptor-positive patients but need special "
     "tissue handling and long lab work, raising costs and delaying treatment, and says its own approach gives roughly "
     "the same prognostic information with no extra tissue sample or RNA sequencing",
     [("t2", {"old": "gives roughly the same prognostic information",
              "new": "always gives exactly the same prognostic information"}),
      ("t4", {"old": "raising costs", "new": "lowering costs"}),
      ("t6", {"where": "[0036]"})]),
    ("hy2", M2, "shinde", "[0019]", False,
     "Shinde discloses that, according to an embodiment, the TRANSCRIPT model and process is trained by providing a "
     "training dataset of paired histopathological images and corresponding bulk RNA-seq data from the same tissue "
     "samples, preprocessing the histopathological images through normalization, quality control, and patch extraction, "
     "preprocessing the RNA-seq data through normalization and batch correction, and training the model to minimize the "
     "difference between predicted gene expression values and actual gene expression values measured by bulk RNA-seq",
     [("t3", {"old": "from the same tissue samples", "new": "from the same fresh-frozen tissue samples"}),
      ("t5", {"old": "measured by bulk RNA-seq",
              "new": "measured by bulk RNA-seq, in order to calibrate the model to the sequencing platform"}),
      ("t7", {"old": "Shinde discloses", "new": "Denton discloses"})]),
    ("hy3", M2, "shinde", "[0044]", True,
     "Shinde's preprocessing includes an automatic quality check, a software routine that reads the scanned H&E slide "
     "image, processes it and hands back the target regions of interest",
     [("t2", {"old": "hands back the target regions of interest", "new": "hands back all the target regions of interest without ever missing one"}),  # replaced after check2 (was a dropped hedge)
      ("t5", {"old": "hands back the target regions of interest",
              "new": "hands back the target regions of interest, so that a pathologist can confirm the diagnosis on them"}),
      ("t7", {"old": "Shinde's", "new": "Vladimirova's"})]),
    ("hy4", M2, "shinde", "[0020]", False,
     "Shinde discloses that, according to an embodiment of the disclosure, the correlation between the predicted gene "
     "expression values and actual gene expression values was measured to be between Pearson Correlation Coefficient "
     "(PCC) 0.25 to 0.95",
     [("t3", {"old": "actual gene expression values", "new": "actual gene expression values of an external test cohort"}),
      ("t4", {"old": "0.25 to 0.95", "new": "0.45 to 0.95"}),
      ("t6", {"where": "[0021]"})]),
    ("hy5", M2, "shinde", "[0029]", True,
     "In Shinde, the gene encoder takes the refined gene expression data coming out of SCOUT and, through a sequence of "
     "transformations meant to pick up relevant biological patterns, turns it into an embedding vector whose length is "
     "fixed in advance",
     [("t2", {"old": "takes the refined", "new": "takes only the refined"}),
      ("t4", {"old": "whose length is fixed in advance", "new": "whose length varies with the number of input genes"}),
      ("t6", {"where": "[0028]"})]),
    ("hy6", M2, "shinde", "[0102]", False,
     "Shinde discloses that the required pixel size per tile is computed using the MPP and the desired physical "
     "dimensions (patch micron size)",
     [("t3", {"old": "using the MPP", "new": "using the MPP read from the slide file header"}),
      ("t5", {"old": "(patch micron size)",
              "new": "(patch micron size), so that tiles from slides scanned at different magnifications cover the same "
                     "tissue area"}),
      ("t7", {"old": "Shinde discloses", "new": "Denton discloses"})]),
    ("hy7", M2, "shinde", "[0139]", True,
     "Shinde picks the decision cutoff that catches 80% of positive cases, calibrating it on an outside validation set "
     "such as TCGA, and explains that this leans toward finding positives, in line with clinical priorities",
     [("t2", {"old": "calibrating it on an outside validation set such as TCGA",
              "new": "calibrating it on an outside validation set, which must always be TCGA"}),
      ("t5", {"old": "in line with clinical priorities",
              "new": "in line with clinical priorities, because missed recurrences carry legal liability"}),
      ("t7", {"old": "Shinde picks", "new": "Denton picks"})]),
    ("hy8", M2, "shinde", "[0146]", False,
     "Shinde discloses that uncertainty is computed as the width of the 95% CI in the scaled probability space",
     [("t3", {"old": "the width of the 95% CI", "new": "the width of the bootstrapped 95% CI"}),
      ("t4", {"old": "95% CI", "new": "90% CI"}),
      ("t6", {"where": "[0145]"})]),
    ("hy9", M2, "shinde", "[0150]", True,
     "Shinde's FIG. 6 plots its learned embeddings in two dimensions with UMAP, colouring cases of the subtype blue and "
     "the rest gray; the subtype gathers into partial clusters, which Shinde takes as evidence that the embeddings carry "
     "clinically meaningful biology, and it reads the lack of batch effects as confirming that the representation is "
     "robust and generalizes",
     [("t2", {"old": "is robust and generalizes", "new": "is robust and generalizes to all cohorts"}),
      ("t4", {"old": "colouring cases of the subtype blue and the rest gray",
              "new": "colouring cases of the subtype gray and the rest blue"}),
      ("t6", {"where": "[0151]"})]),
    ("hy10", M2, "shinde", "[0122]", False,
     "Shinde discloses that each trained encoder within the TRINITY AI architecture is capable of computing "
     "high-dimensional embedding vectors (512 dimension) that represent individual samples, and that the dimensionality "
     "of these vectors is consistent across modalities, facilitating integrated analysis",
     [("t3", {"old": "high-dimensional embedding vectors", "new": "high-dimensional L2-normalized embedding vectors"}),
      ("t5", {"old": "facilitating integrated analysis",
              "new": "facilitating integrated analysis and allowing all vectors to be stored in a single database table"}),
      ("t7", {"old": "Shinde discloses", "new": "Vladimirova discloses"})]),
    ("hy11", M2, "shinde", "[0164]", True,
     "Shinde says the computer can take input from things like a touch screen, keyboard, pen, mouse, trackball, camera "
     "or microphone, can show output on a display, can connect to a network through a communications device such as a "
     "network adapter, and can have its parts linked by a bus, crossbar or network",
     [("t2", {"old": "a communications device such as a network adapter",
              "new": "a communications device, which must be a network adapter"}),
      ("t5", {"old": "linked by a bus, crossbar or network",
              "new": "linked by a bus, crossbar or network, to keep data transfer between them fast"}),
      ("t7", {"old": "Shinde says", "new": "Denton says"})]),
    ("hy12", M2, "shinde", "[0141]", False,
     "Shinde discloses that raw probabilities (p ε [0,1]) were transformed into a scaled confidence score (s ε [0,100]) "
     "using a custom function which centers the probability distribution around the sensitivity-derived threshold",
     [("t3", {"old": "a custom function", "new": "a custom sigmoid function"}),
      ("t4", {"old": "(s ε [0,100])", "new": "(s ε [0,10])"}),
      ("t6", {"where": "[0142]"})]),
]

ABSENT = [
    # ---- G: features from unrelated mechanical / optical fields, not disclosed in any words
    ("sh2-G01", M2, "shinde", "G", "a dovetail joint cut with a jig", ["dovetail", "jig"]),
    ("sh2-G02", M2, "shinde", "G", "a riving knife behind a saw blade", ["riving", "saw"]),
    ("sh2-G03", M2, "shinde", "G", "an iris diaphragm with overlapping leaves", ["iris", "diaphragm", "leaves"]),
    ("sh2-G04", M2, "shinde", "G", "a ball bearing supporting a rotating shaft", ["bearing", "ball"]),
    ("sh2-G05", M2, "shinde", "G", "a helical compression spring", ["spring", "helical"]),
    ("sh2-G06", M2, "shinde", "G", "a set screw tightened with a hex key", ["set screw", "hex key", "allen"]),
    ("sh2-G07", M2, "shinde", "G", "a miter gauge sliding in a table slot", ["miter", "mitre", "gauge"]),
    ("sh2-G08", M2, "shinde", "G", "a rack and pinion gear drive", ["pinion", "rack", "gear"]),
    ("sh2-G09", M2, "shinde", "G", "a dust port connected to a vacuum hose", ["dust", "vacuum", "hose"]),
    ("sh2-G10", M2, "shinde", "G", "an anodized aluminum housing", ["anodiz", "aluminum", "aluminium", "housing"]),
    ("sh2-G11", M2, "shinde", "G", "a ratchet and pawl mechanism", ["ratchet", "pawl"]),
    ("sh2-G12", M2, "shinde", "G", "a focal plane shutter curtain", ["focal", "curtain"]),
    ("sh2-G13", M2, "shinde", "G", "a spirit level vial with an air bubble", ["spirit level", "vial", "bubble"]),
    ("sh2-G14", M2, "shinde", "G", "a lever-operated clamp", ["lever", "clamp"]),
    ("sh2-G15", M2, "shinde", "G", "a wing nut on a threaded rod", ["wing nut", "threaded"]),
    ("sh2-G16", M2, "shinde", "G", "a viewfinder with a diopter adjustment", ["viewfinder", "diopter", "dioptre"]),
    # ---- a1: disclosed in the same words (exact phrase from the text)
    ("sh2-a1-01", M2, "shinde", "a1", "a processor having a dual microprocessor", "a dual microprocessor"),
    ("sh2-a1-02", M2, "shinde", "a1", "a processor that is a CPU together with a TPU (tensor processing unit)",
     "a CPU and a TPU (Tensor processing unit)"),
    ("sh2-a1-03", M2, "shinde", "a1", "measuring the correlation of predicted and actual gene expression with a Pearson "
     "Correlation Coefficient (PCC)", "Pearson Correlation Coefficient (PCC)"),
    ("sh2-a1-04", M2, "shinde", "a1", "differential gene expression analysis as a gene selection approach",
     "differential gene expression analysis"),
    ("sh2-a1-05", M2, "shinde", "a1", "patch pixel dimensions as a digital property used for tile extraction",
     "Patch pixel dimensions"),
    ("sh2-a1-06", M2, "shinde", "a1", "stride parameters for tile extraction", "Stride parameters"),
    ("sh2-a1-07", M2, "shinde", "a1", "a UMAP visualization by MKI67 expression", "UMAP Visualization by MKI67 Expression"),
    ("sh2-a1-08", M2, "shinde", "a1", "a set of XGBoost models trained with varying initialization seeds",
     "XGBoost models was trained with varying initialization seeds"),
    ("sh2-a1-09", M2, "shinde", "a1", "a 95% confidence interval (CI) computed across an ensemble of models",
     "95% confidence interval (CI)"),
    ("sh2-a1-10", M2, "shinde", "a1", "a decision threshold determined to achieve 80% sensitivity",
     "decision threshold was determined to achieve 80% sensitivity"),
    ("sh2-a1-11", M2, "shinde", "a1", "bulk RNA-seq data used primarily for training",
     "Bulk RNA-seq data (primarily for training"),
    ("sh2-a1-12", M2, "shinde", "a1", "a predictive certainty score given out with the prediction",
     "predictive certainty score"),
    ("sh2-a1-13", M2, "shinde", "a1", "attention-based approaches for processing multiple regions of interest within an "
     "image", "attention-based approaches for processing multiple regions of interest"),
    ("sh2-a1-14", M2, "shinde", "a1", "a genetic model and process selection approach to choosing genes",
     "Genetic Model and process Selection"),
    ("sh2-a1-15", M2, "shinde", "a1", "predicting treatment efficacy of PARP inhibitors", "PARP inhibitors"),
    ("sh2-a1-16", M2, "shinde", "a1", "patients diagnosed with early-stage, hormone receptor-positive breast cancer",
     "hormone receptor-positive breast cancer"),
    ("sh2-a1-17", M2, "shinde", "a1", "ranking patients for clinical trial eligibility",
     "ranking patients for clinical trial eligibility"),
    ("sh2-a1-18", M2, "shinde", "a1", "a communications device taking the form of a network adapter",
     "the form of a network adapter"),
    ("sh2-a1-19", M2, "shinde", "a1", "computing the mean prediction and standard deviation across an ensemble",
     "Mean prediction, Standard deviation"),
    ("sh2-a1-20", M2, "shinde", "a1", "drug target identification as an application", "drug target identification"),
    ("sh2-a1-21", M2, "shinde", "a1", "a WSI encoder using ResNet-based models", "ResNet-based models"),
    ("sh2-a1-22", M2, "shinde", "a1", "clinical data including family history and lifestyle factors",
     "family history, lifestyle factors"),
    ("sh2-a1-23", M2, "shinde", "a1", "input peripherals such as a touch screen, keyboard, pen, mouse and trackball",
     "touch screen, keyboard, pen, mouse, trackball"),
    ("sh2-a1-24", M2, "shinde", "a1", "storing the computer program on floppy disks, optical disks or CD-ROMs",
     "floppy disks, optical disks, CD-ROMs"),
    # ---- a2: disclosed in other words (paraphrase of a named passage)
    ("sh2-a2-01", M2, "shinde", "a2", "a graphics chip working together with the main processor", ["[0048]"]),
    ("sh2-a2-02", M2, "shinde", "a2", "checking the image-to-expression model on data kept apart from training, to see "
     "how well it generalizes and to avoid overfitting", ["[0022]"]),
    ("sh2-a2-03", M2, "shinde", "a2", "further adjusting the image-to-expression model so that it works best on groups of "
     "genes that matter clinically", ["[0023]"]),
    ("sh2-a2-04", M2, "shinde", "a2", "picking genes with real biological and clinical meaning, steered by the cancer-care "
     "task at hand", ["[0027]"]),
    ("sh2-a2-05", M2, "shinde", "a2", "a coder that turns tabular patient records into a vector of preset length while "
     "coping with gaps in the records", ["[0031]"]),
    ("sh2-a2-06", M2, "shinde", "a2", "sorting patients into risk groups for later treatment planning using a recurrence "
     "score that the trained model computes from slide-image features", ["[0038]"]),
    ("sh2-a2-07", M2, "shinde", "a2", "a tumour-cell-containing tissue specimen drawn out with a fine needle as the "
     "sample analysed", ["[0040]"]),
    ("sh2-a2-08", M2, "shinde", "a2", "a digitizing device, attached to a processor and storage, that captures the glass "
     "slides of stained tissue and saves them as image files", ["[0050]"]),
    ("sh2-a2-09", M2, "shinde", "a2", "a computer having a processor, working memory and lasting storage that holds the "
     "program steps", ["[0071]"]),
    ("sh2-a2-10", M2, "shinde", "a2", "splitting the slide image into separate qualifying patches within a quality stage "
     "and then deriving features that reflect the tissue patterns", ["[0073]"]),
    ("sh2-a2-11", M2, "shinde", "a2", "a model that takes RNA sequencing data and whose expression output feeds both the "
     "gene-picking step and the encoders", ["[0074]"]),
    ("sh2-a2-12", M2, "shinde", "a2", "a figure of the gene-picking step that narrows the full predicted expression "
     "profile down to the most predictive genes for cancer prognosis", ["[0083]"]),
    ("sh2-a2-13", M2, "shinde", "a2", "machine learning applied to cancer care that combines several kinds of data, with "
     "an emphasis on analysing tissue images", ["[0002]"]),
    ("sh2-a2-14", M2, "shinde", "a2", "a two-stage pipeline in which a preparation stage cuts the slide image into pieces "
     "and encodes them, and a second stage runs the trained model to do the cancer-care task", ["[0088]"]),
    ("sh2-a2-15", M2, "shinde", "a2", "choosing patches using physical slide properties: the distance each pixel spans, "
     "the scan magnification and the wanted real-world patch size", ["[0093]", "[0094]", "[0095]"]),
    ("sh2-a2-16", M2, "shinde", "a2", "ending up, for each slide image, with a set of good patches that keeps only the "
     "areas most useful for diagnosis", ["[0111]"]),
    ("sh2-a2-17", M2, "shinde", "a2", "training a further learned model on the encoders' vectors to classify, regress or "
     "predict survival in cancer care", ["[0126]"]),
    ("sh2-a2-18", M2, "shinde", "a2", "preparing a new patient's slide image in the same or nearly the same way as in "
     "training", ["[0131]"]),
    ("sh2-a2-19", M2, "shinde", "a2", "feeding the new slide's computed features into the already-trained encoder to get "
     "its vector", ["[0133]"]),
    ("sh2-a2-20", M2, "shinde", "a2", "passing that vector to a later-stage classifier or risk model trained on slide "
     "vectors to produce the prediction", ["[0134]"]),
    ("sh2-a2-21", M2, "shinde", "a2", "placing the decision cutoff at a central reference value, for example fifty, on "
     "the rescaled scale", ["[0142]"]),
    ("sh2-a2-22", M2, "shinde", "a2", "pooling, for each test case, the unscaled and rescaled probabilities from every "
     "retained model", ["[0144]"]),
    ("sh2-a2-23", M2, "shinde", "a2", "combining several models to make predictions sturdier while giving a principled "
     "reading of how sure each prediction is", ["[0149]"]),
    ("sh2-a2-24", M2, "shinde", "a2", "a plot showing the embeddings arranged in an orderly way that follows clinical risk "
     "scores", ["[0151]"]),
    # ---- a3: disclosed by function, or only by combining nearby sentences / claims
    ("sh2-a3-01", M2, "shinde", "a3", "estimating breast cancer recurrence risk from routine slide images instead of a "
     "commercial genomic test needing extra tissue", ["[0035]", "[0036]"]),
    ("sh2-a3-02", M2, "shinde", "a3", "showing on a user interface a therapy-response score computed from received slide "
     "images", ["[0157]", "[0162]"]),
    ("sh2-a3-03", M2, "shinde", "a3", "a system that turns bulk RNA sequencing data into gene expression data with a model "
     "trained to make predicted expression match measured expression", ["claim 14", "claim 15"]),
    ("sh2-a3-04", M2, "shinde", "a3", "shrinking the set of genes passed to the gene encoder so that computation is more "
     "efficient", ["[0028]", "claim 7"]),
    ("sh2-a3-05", M2, "shinde", "a3", "a gene encoder fed by a gene-selection module that itself works on gene expression "
     "produced from RNA sequencing data", ["claim 1", "claim 4", "claim 6"]),
    ("sh2-a3-06", M2, "shinde", "a3", "both cutting each slide image into tiles of pixels and reducing the slide image's "
     "resolution to match that of a mask", ["claim 9", "claim 10"]),
    ("sh2-a3-07", M2, "shinde", "a3", "leaving artefacts and blurry or fatty areas out of the slide images and cutting "
     "them into tiles from which features are extracted", ["claim 18", "claim 19"]),
    ("sh2-a3-08", M2, "shinde", "a3", "using the spread of an ensemble's predictions to rate how reliable each prediction "
     "is", ["[0143]", "[0146]"]),
    ("sh2-a3-09", M2, "shinde", "a3", "rescaling probabilities to a 0 to 100 score in which the sensitivity-based cutoff "
     "sits at a middle point such as 50", ["[0141]", "[0142]"]),
    ("sh2-a3-10", M2, "shinde", "a3", "making three kinds of vectors, one each from numerical clinical data, slide image "
     "features and selected gene expressions", ["[0158]", "[0159]", "[0160]"]),
    ("sh2-a3-11", M2, "shinde", "a3", "showing that the learned embedding space captures estrogen and progesterone "
     "receptor patterns", ["[0153]", "[0154]"]),
    ("sh2-a3-12", M2, "shinde", "a3", "checking whether the learned representation tracks HER2 signalling by colouring "
     "it by ERBB2 expression", ["[0065]", "[0155]"]),
    ("sh2-a3-13", M2, "shinde", "a3", "reducing the embeddings to two dimensions to view how the shared representation is "
     "organized", ["[0122]", "[0150]"]),
    ("sh2-a3-14", M2, "shinde", "a3", "a processor that runs programs on data loaded from storage into temporary memory",
     ["[0163]"]),
    ("sh2-a3-15", M2, "shinde", "a3", "delivering the method as software stored on a machine-readable medium",
     ["[0190]"]),
    ("sh2-a3-16", M2, "shinde", "a3", "implementing the teachings without being tied to a particular programming "
     "language", ["[0189]"]),
    ("sh2-a3-17", M2, "shinde", "a3", "fusing slide, gene and clinical embeddings into one representation used for "
     "predicting cancer prognosis", ["[0077]", "[0078]"]),
    ("sh2-a3-18", M2, "shinde", "a3", "guiding gene selection with patient outcome data so that the chosen genes are "
     "clinically meaningful", ["[0084]", "[0027]"]),
    ("sh2-a3-19", M2, "shinde", "a3", "a slide scanner and the processor it is connected to, linked over local or wide "
     "area networks using TCP/IP", ["[0050]", "[0054]"]),
    ("sh2-a3-20", M2, "shinde", "a3", "an automated check that keeps the real tissue regions and leaves out blurry areas, "
     "fat and background", ["[0044]", "[0045]"]),
    ("sh2-a3-21", M2, "shinde", "a3", "predicting treatment response by training a further model on embeddings tagged "
     "with known outcomes", ["[0125]", "[0126]"]),
    ("sh2-a3-22", M2, "shinde", "a3", "making predictions for a new patient from the slide image alone",
     ["[0130]", "[0012]"]),
    ("sh2-a3-23", M2, "shinde", "a3", "getting molecular information straight from routine pathology slides",
     ["[0082]", "[0004]"]),
    ("sh2-a3-24", M2, "shinde", "a3", "addressing precision-oncology tasks cheaply and quickly by analysing only a "
     "patient's histology image", ["[0006]", "[0007]"]),
]
