"""Hand-written items on Vladimirova (matter real_19658292) for the judge expansion; extends items_src.py.
Same construction and fault types as items_src.py (t2 added strength, t3 added attribute, t4 changed quantity /
numeral / relation, t5 added purpose or reason, t6 other passage of the same reference, t7 another prior-art
reference of the matter: Denton or Shinde). No fault is only a dropped qualifier. Statements carry no trailing period.
EXTRA adds one fault to an existing good; SUPPORTS are new goods vy1..vy10 (odd ordinary, even hard), three faults
each; ABSENT are new absent items on Vladimirova's full text. Truth is by construction: every item was read against
the passage(s) named.
"""

M2 = "real_19658292"

EXTRA = {
    "vx1": ("t2", {"old": "in FIG. 1B, the median", "new": "for patients with any type of cancer, as FIG. 1B shows, "
                   "the median"}),  # replaced after check2 (about -> exactly was a dropped hedge)
    "vx2": ("t7", {"old": "Vladimirova argues", "new": "Denton argues"}),
    "vx3": ("t4", {"old": "a sigmoid function and a Gaussian function",
                   "new": "a sigmoid function, but not a Gaussian function"}),
    "vx4": ("t3", {"old": "from other ovarian cancer patients", "new": "from other late-stage ovarian cancer patients"}),
    "vx5": ("t6", {"where": "[0064]"}),
    "vx6": ("t7", {"old": "Vladimirova reports", "new": "Shinde reports"}),
    "vx7": ("t4", {"old": "may perform dimension reduction processing", "new": "may perform dimension expansion processing"}),
    "vx8": ("t6", {"where": "[0076]"}),
    "vx9": ("t3", {"old": "a medication administration system",
                   "new": "an infusion-pump medication administration system"}),
    "vx10": ("t4", {"old": "and in some embodiments on cloud infrastructure or a GPU",
                    "new": "but never on cloud infrastructure or a GPU"}),
}

SUPPORTS = [
    ("vy1", M2, "vladimirova", "[0024]", False,
     "Vladimirova discloses that, in FIG. 1A, if the primary tumor of the patient recurs or progresses within a 180-day "
     "period between time T2, when the platinum drug treatment ends, and time T3, it can be concluded that the patient "
     "is resistant to the platinum drug treatment",
     [("t2", {"old": "if the primary tumor of the patient recurs", "new": "only if the primary tumor of the patient recurs"}),
      ("t4", {"old": "a 180-day period", "new": "a 90-day period"}),
      ("t6", {"where": "[0025]"})]),
    ("vy2", M2, "vladimirova", "[0020]", True,
     "Vladimirova explains that the image features fed to its trained model can come from splitting the biopsy image "
     "into tissue types and from finding cells such as lymphocytes, which can serve as markers of treatment response, "
     "together with where those cells are",
     [("t3", {"old": "finding cells such as lymphocytes", "new": "finding cells such as activated lymphocytes"}),
      ("t5", {"old": "together with where those cells are",
              "new": "together with where those cells are, so that the tumor can be graded"}),
      ("t7", {"old": "Vladimirova explains", "new": "Shinde explains"})]),
    ("vy3", M2, "vladimirova", "[0046]", False,
     "Vladimirova discloses that, in some examples, first stage model 452 can be trained using transfer learning "
     "techniques, in which the parameters of first stage model 452 originate from the training for a different image "
     "recognition operation, and that the number of training processes for first stage model 452, and for machine "
     "learning model 450 as a whole, can thereby be reduced",
     [("t2", {"old": "in some examples,", "new": "in every example,"}),
      ("t5", {"old": "for a different image recognition operation",
              "new": "for a different image recognition operation, in order to avoid sharing patient data between "
                     "hospitals"}),
      ("t7", {"old": "Vladimirova discloses", "new": "Denton discloses"})]),
    ("vy4", M2, "vladimirova", "[0048]", True,
     "Vladimirova adds up the four weighted per-modality outputs into a score, which can express as a percentage how "
     "likely the patient is to be platinum-sensitive, and calls the patient sensitive when the score reaches or passes "
     "a threshold and resistant when it falls below",
     [("t3", {"old": "a threshold", "new": "a clinician-set threshold"}),
      ("t4", {"old": "the four weighted", "new": "the three weighted"}),
      ("t6", {"where": "[0047]"})]),
    ("vy5", M2, "vladimirova", "[0062]", False,
     "Vladimirova discloses that, in the examples of FIG. 4E and FIG. 4F, a machine learning model can be generated or "
     "updated based on unsupervised learning techniques, such as linear regression, and that in graph 480 diagonal 481 "
     "represents the autocorrelation of each feature vector and is the highest among all the correlation values",
     [("t2", {"old": "unsupervised learning techniques, such as linear regression",
              "new": "linear regression and no other technique"}),
      ("t4", {"old": "is the highest among all the correlation values",
              "new": "is the lowest among all the correlation values"}),
      ("t6", {"where": "[0063]"})]),
    ("vy6", M2, "vladimirova", "[0072]", True,
     "Vladimirova's training setup can pull labelled molecular data from databases such as the Cancer Genome Atlas or "
     "the NCI Genome Data Commons, and can also take in labelled data from electronic medical records and pathology or "
     "radiology reports, supplied as feature vectors",
     [("t3", {"old": "from electronic medical records", "new": "from de-identified electronic medical records"}),
      ("t5", {"old": "supplied as feature vectors",
              "new": "supplied as feature vectors, so that rare cancer types are better represented"}),
      ("t7", {"old": "Vladimirova's training setup", "new": "Denton's training setup"})]),
    ("vy7", M2, "vladimirova", "[0090]", False,
     "Vladimirova discloses that, in the experiment, a thresholding operation can be performed to convert the H&E "
     "biopsy images into binary images, and the binary image can be input to a machine learning model such as VGG-16 "
     "to extract the image features, and that the molecular data can be downloaded from a national clinical database, "
     "such as the National Cancer Institute (NCI) Genome Data Commons (GDC) portal",
     [("t2", {"old": "can be input to a machine learning model such as VGG-16", "new": "can be input only to VGG-16"}),
      ("t5", {"old": "Genome Data Commons (GDC) portal",
              "new": "Genome Data Commons (GDC) portal, because it holds the largest collection of ovarian cancer "
                     "samples"}),
      ("t7", {"old": "Vladimirova discloses", "new": "Denton discloses"})]),
    ("vy8", M2, "vladimirova", "[0091]", True,
     "Vladimirova reports that feeding the model several data types at once (RNA-seq, miRNA-seq, biopsy images and "
     "protein expression) lifted the best AUC to 0.59 in ROC plot 706, against a range of 0.45 to 0.56 for ROC plots "
     "700, 702 and 704",
     [("t3", {"old": "biopsy images and", "new": "high-resolution biopsy images and"}),
      ("t4", {"old": "lifted the best AUC to 0.59", "new": "lifted the best AUC to 0.69"}),
      ("t6", {"where": "[0089]"})]),
    ("vy9", M2, "vladimirova", "[0094]", False,
     "Vladimirova discloses that, in K-M plots 712, 714 and 716 of FIG. 7B, the hazard ratio ranges between 0.45 to "
     "0.59, which is relatively high and may indicate that immunotherapy and chemotherapy have similar effect on the "
     "survival rate",
     [("t2", {"old": "may indicate", "new": "proves"}),
      ("t4", {"old": "between 0.45 to 0.59", "new": "between 0.65 to 0.79"}),
      ("t6", {"where": "[0093]"})]),
    ("vy10", M2, "vladimirova", "[0043]", True,
     "Vladimirova has a trained CNN find where a tissue lies in an H&E image and its outline, shape and size, and has "
     "CNNs trained on annotated pixel data pick out cells and cell parts, such as living-cell nuclei and lymphocytes",
     [("t3", {"old": "on annotated pixel data", "new": "on pathologist-annotated pixel data"}),
      ("t5", {"old": "such as living-cell nuclei and lymphocytes",
              "new": "such as living-cell nuclei and lymphocytes, in order to estimate tumor grade"}),
      ("t7", {"old": "Vladimirova has", "new": "Shinde has"})]),
]

ABSENT = [
    # G: features from a different technical field, not disclosed even in other words
    ("vl-G11", M2, "vladimirova", "G", "a ratchet pawl that engages a toothed wheel", ["ratchet", "pawl", "toothed"]),
    ("vl-G12", M2, "vladimirova", "G", "a leaf spring biasing a shutter leaf", ["leaf spring", "shutter"]),
    # a1: disclosed in the same words
    ("vl-a1-08", M2, "vladimirova", "a1", "converting H&E biopsy images into binary images by a thresholding operation",
     "a thresholding operation can be performed to convert the H&E biopsy images into binary images"),
    ("vl-a1-09", M2, "vladimirova", "a1", "a VGG (Visual Geometry Group) CNN model", "VGG (Visual Geometry Group)"),
    ("vl-a1-10", M2, "vladimirova", "a1", "a hyperbolic tangent (tanh) activation function",
     "a hyperbolic tangent function (tanh)"),
    ("vl-a1-11", M2, "vladimirova", "a1", "top and bottom frozen slides of a primary tumor tissue sample",
     "top and bottom frozen slides of a primary tumor tissue sample"),
    ("vl-a1-12", M2, "vladimirova", "a1", "tuning model parameters by minimizing the value of a loss function for the "
     "training set", "minimizing value of a loss function for the training set"),
    ("vl-a1-13", M2, "vladimirova", "a1", "dimension reduction by principal component analysis (PCA)",
     "principal component analysis (PCA)"),
    ("vl-a1-14", M2, "vladimirova", "a1", "epithelial cell counts as image features", "epithelial cell counts"),
    ("vl-a1-15", M2, "vladimirova", "a1", "labelled molecular data obtained from the Cancer Genome Atlas (TCGA)",
     "Cancer Genome Atlas (TCGA)"),
    ("vl-a1-16", M2, "vladimirova", "a1", "pre-processing biopsy images by file format conversion and file size "
     "reduction", "file format conversion, file size reduction"),
    ("vl-a1-17", M2, "vladimirova", "a1", "labelled training data from an electronic medical record (EMR)",
     "electronic medical record (EMR)"),
    ("vl-a1-18", M2, "vladimirova", "a1", "a multiscale densenet (MSDNET) neural network", "multiscale densenet (MSDNET)"),
    ("vl-a1-19", M2, "vladimirova", "a1", "control logic implemented in a field programmable gate array",
     "field programmable gate array"),
    ("vl-a1-20", M2, "vladimirova", "a1", "an immunotherapy treatment with anti-PDL1 atezolizumab",
     "anti-PDL1 atezolizumab"),
    # a2: disclosed in other words
    ("vl-a2-08", M2, "vladimirova", "a2", "describing cancer of the ovaries as a disease that goes unnoticed because its "
     "first symptoms are confused with harmless conditions", ["[0002]"]),
    ("vl-a2-09", M2, "vladimirova", "a2", "a survival curve on which patients dropped for unrelated reasons are marked "
     "with tick marks", ["[0025]"]),
    ("vl-a2-10", M2, "vladimirova", "a2", "a holder that keeps a patient's DNA sample together with frozen slices of the "
     "patient's primary tumor", ["[0035]"]),
    ("vl-a2-11", M2, "vladimirova", "a2", "representing each kind of data of each patient (RNA reads, microRNA reads, "
     "stained tissue pictures) as its own numeric vector", ["[0040]"]),
    ("vl-a2-12", M2, "vladimirova", "a2", "tagging each patient's set of training vectors to show whether the patient "
     "resisted or responded to the treatment", ["[0041]"]),
    ("vl-a2-13", M2, "vladimirova", "a2", "dividing a tissue picture into regions that belong to different kinds of "
     "tissue, such as whole organs or parts of organs", ["[0042]"]),
    ("vl-a2-14", M2, "vladimirova", "a2", "a three-step cascade of image networks whose first step finds edges and "
     "outlines in the raw pixels", ["[0044]"]),
    ("vl-a2-15", M2, "vladimirova", "a2", "a final layer that passes the summed score through a ramp function that "
     "outputs zero for negative inputs and the input itself otherwise", ["[0053]"]),
    ("vl-a2-16", M2, "vladimirova", "a2", "gathering each training patient's multi-type data at the time the patient is "
     "diagnosed", ["[0058]", "[0024]"]),
    ("vl-a2-17", M2, "vladimirova", "a2", "choosing the model's hyperparameters by Bayesian search, gradient steps or "
     "random trials", ["[0076]"]),
    ("vl-a2-18", M2, "vladimirova", "a2", "linking the computer to the internet through a wired or wireless network "
     "interface", ["[0100]"]),
    ("vl-a2-19", M2, "vladimirova", "a2", "software coded in a general-purpose or scripting programming language and "
     "kept on non-volatile storage such as flash memory", ["[0103]"]),
    ("vl-a2-20", M2, "vladimirova", "a2", "carrying out the method's steps simultaneously or in a sequence other than "
     "the numbered one", ["[0105]"]),
    # a3: disclosed only by function, or by combining nearby sentences / claims
    ("vl-a3-07", M2, "vladimirova", "a3", "classifying a patient as platinum-sensitive when the tumor comes back only "
     "after the 180-day period following the end of the drug course", ["[0024]"]),
    ("vl-a3-08", M2, "vladimirova", "a3", "automatically withholding a drug from a patient predicted not to benefit from "
     "it", ["[0038]"]),
    ("vl-a3-09", M2, "vladimirova", "a3", "a staged image feature extractor whose first stage comes from transfer "
     "learning while its later stages are trained on images annotated with cells and tissue",
     ["claim 11", "claim 12", "claim 13"]),
    ("vl-a3-10", M2, "vladimirova", "a3", "a weighted sum of per-modality function outputs that is compared against a "
     "cutoff to decide whether the patient is sensitive or resistant", ["[0047]", "[0048]"]),
    ("vl-a3-11", M2, "vladimirova", "a3", "showing by measured AUC that a model given several data types predicts better "
     "than models given one data type each", ["[0089]", "[0091]"]),
    ("vl-a3-12", M2, "vladimirova", "a3", "picking the model to use by comparing how several candidate models perform "
     "on held-out test data", ["[0077]", "[0078]"]),
    ("vl-a3-13", M2, "vladimirova", "a3", "a neural network trained on molecular and image data of ovarian cancer "
     "patients labelled platinum-sensitive or platinum-resistant, whose output score drives the prediction",
     ["claim 14", "claim 15"]),
    ("vl-a3-14", M2, "vladimirova", "a3", "an image feature extractor that can also be applied to radiology scans rather "
     "than tissue slides", ["[0019]"]),
    ("vl-a3-15", M2, "vladimirova", "a3", "spreading the computation over networked machines, one acting as client and "
     "another as server", ["[0101]"]),
    ("vl-a3-16", M2, "vladimirova", "a3", "predicting that immunotherapy will give better survival than chemotherapy for "
     "a lung cancer patient whose features place the patient in a group with a low hazard ratio",
     ["[0093]", "[0097]"]),
    ("vl-a3-17", M2, "vladimirova", "a3", "using how many lymphocytes are found in the biopsy image as an input feature "
     "for the prediction", ["[0020]", "[0041]"]),
    ("vl-a3-18", M2, "vladimirova", "a3", "estimating, region by region, how likely each part of the slide is to contain "
     "a cell of interest and turning that into cell count and density features", ["[0045]"]),
    ("vl-a3-19", M2, "vladimirova", "a3", "applying the same prediction approach to cancers other than ovarian and lung "
     "cancer", ["[0003]", "[0017]"]),
    ("vl-a3-20", M2, "vladimirova", "a3", "drawing separate survival curves for patient subgroups chosen by a gene-marker "
     "range and by an image-feature range", ["[0094]"]),
]
