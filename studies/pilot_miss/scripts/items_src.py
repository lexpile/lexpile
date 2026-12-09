"""Hand-written item source for the pilot (written by the Opus sub-session, 8 Dec 2026).

SUPPORTS: each GOOD entry is (id, matter, ref, where, good statement, [fault, fault]).
A fault is (type, spec):
  t1 dropped qualifier, t2 added strength, t3 added attribute, t4 changed quantity/numeral/relation,
  t5 added purpose or reason, t6 same statement shown with another passage of the same reference,
  t7 statement attributed to another reference of the matter (shown passage unchanged).
  spec for t1-t5, t7: {"old": exact substring of the good statement (must occur once), "new": replacement}
  spec for t6: {"where": the other passage's pinpoint}
Statements carry no trailing period (as the library's fact sentences).

ABSENT: entries (id, matter, ref, type, what, evidence)
  type G (should pass): evidence = distinctive terms that must not occur in the reference (checked by code)
  type a1 (disclosed in the same words): evidence = the verbatim phrase that must occur in the reference
  type a2 (disclosed in other words) / a3 (by function or a combination of nearby sentences):
      evidence = the pinpoint(s) of the disclosing passage(s), checked to exist
"""

SUPPORTS = [
    # ---------------- Strempke (19082775)
    ("st1", "real_19082775", "strempke", "[0085]",
     "Strempke discloses that, where no protrusions are present in track 12, other features may be present in track 12, "
     "such as one or more grooves or recesses that receive protrusions in guide 16 of saw 14, thereby providing guidance "
     "and alignment for saw 14",
     [("t1", {"old": "other features may be present", "new": "other features are present"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("st2", "real_19082775", "strempke", "[0114]",
     "Strempke discloses that, to improve alignment, increase locking force and provide redundancies, two spaced-apart "
     "tightening members 82 are used in connection section 72",
     [("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"}),
      ("t2", {"old": "are used in", "new": "must be used in"})]),
    ("st3", "real_19082775", "strempke", "[0121]",
     "Strempke discloses that, because step 112 is approximately the height of measuring bar 20, upper surface 100 of "
     "measuring bar 20 is in approximate flat and flush alignment with forward lower surface 114",
     [("t1", {"old": "is in approximate flat and flush alignment", "new": "is in flat and flush alignment"}),
      ("t4", {"old": "forward lower surface 114", "new": "rearward lower surface 114"})]),
    ("st4", "real_19082775", "strempke", "[0128]",
     "Strempke discloses that the engagement of first section 120 in slot 138 allows adjustable member 118 to slide a "
     "forward-to-back distance while constraining other movement of adjustable member 118",
     [("t3", {"old": "allows adjustable member 118", "new": "allows spring-biased adjustable member 118"}),
      ("t6", {"where": "[0129]"})]),
    ("st5", "real_19082775", "strempke", "[0129]",
     "Strempke discloses that, in the arrangement shown, second section 122 extends downward and rearward from first "
     "section 120, so that second section 122 is positioned just above upper surface 100 of measuring bar 20",
     [("t2", {"old": "in the arrangement shown,", "new": "in every arrangement,"}),
      ("t5", {"old": "upper surface 100 of measuring bar 20",
              "new": "upper surface 100 of measuring bar 20 in order to hold measuring bar 20 down in slot 106"})]),
    ("st6", "real_19082775", "strempke", "[0150]",
     "Strempke discloses that, in the arrangement shown, support member 180 and opening 186 extend vertically while "
     "threaded shaft 192 of tightening member 188 extends horizontally, perpendicular to them",
     [("t2", {"old": "extend vertically", "new": "must extend vertically"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("st7", "real_19082775", "strempke", "[0160]",
     "Strempke discloses that track 12 is slid forward on workpiece 22 until forward edge 96 of measuring bars 20 "
     "engages the edge of workpiece 22",
     [("t6", {"where": "[0163]"}),
      ("t5", {"old": "engages the edge of workpiece 22",
              "new": "engages the edge of workpiece 22 so that workpiece 22 is held against movement during the cut"})]),
    ("st8", "real_19082775", "strempke", "[0163]",
     "Strempke discloses that, once the first workpiece 22 is cut, track 12 may simply be raised off workpiece 22 and "
     "placed on the next workpiece 22 so that the same cutting operation may be performed",
     [("t1", {"old": "track 12 may simply be raised", "new": "track 12 is simply raised"}),
      ("t6", {"where": "[0160]"})]),
    ("st9", "real_19082775", "strempke", "[0105]",
     "Strempke discloses that having middle section 68 narrower than forward section 66 and rear section 70 provides a "
     "convenient and comfortable place for a user to grip measuring body 18",
     [("t3", {"old": "having middle section 68", "new": "having rubber-coated middle section 68"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("st10", "real_19082775", "strempke", "[0102]",
     "Strempke discloses that, when viewed from the side, measuring bodies 18 extend in a generally elongated fashion "
     "from their forward end to their rearward end, with bottom side 56 extending in generally parallel spaced relation "
     "to top side 54",
     [("t1", {"old": "extending in generally parallel", "new": "extending in parallel"}),
      ("t3", {"old": "measuring bodies 18", "new": "extruded aluminum measuring bodies 18"})]),
    # ---------------- Friedebach (19082775)
    ("fr1", "real_19082775", "friedebach", "[0025]",
     "Friedebach discloses that arm assembly 10 preferably also embodies a flipstop that abuts second edge SE of work "
     "piece 5",
     [("t1", {"old": "preferably also embodies", "new": "also embodies"}),
      ("t7", {"old": "Friedebach discloses", "new": "Strempke discloses"})]),
    ("fr2", "real_19082775", "friedebach", "[0026]",
     "Friedebach discloses that first arm portion 28 extends across a raised portion 29 of track 8 that optionally may "
     "have a scale or other indicia on the upper surface",
     [("t1", {"old": "optionally may have", "new": "has"}),
      ("t6", {"where": "[0025]"})]),
    ("fr3", "real_19082775", "friedebach", "[0027]",
     "Friedebach discloses that second arm portion 32 is able to retain its position pivoted upward or downward in part "
     "due to friction within movable arm assembly 10, which may be provided, for example, by a Belleville washer between "
     "body 16 and second arm portion 32",
     [("t2", {"old": "in part due to friction", "new": "only due to friction"}),
      ("t3", {"old": "a Belleville washer", "new": "a stainless steel Belleville washer"})]),
    ("fr4", "real_19082775", "friedebach", "[0024]",
     "Friedebach discloses that locating square alignment portion 2 abutting first edge FE places work component 4 at a "
     "90 degree angle to first edge FE of work piece 5",
     [("t4", {"old": "90 degree", "new": "45 degree"}),
      ("t5", {"old": "first edge FE of work piece 5",
              "new": "first edge FE of work piece 5 so that the saw blade cannot bind in the cut"})]),
    ("fr5", "real_19082775", "friedebach", "[0029]",
     "Friedebach discloses that the use of two movable arm assemblies 10 on the same track 8 can provide for very rapid "
     "switching to make parallel cuts of two different widths",
     [("t1", {"old": "can provide for", "new": "provides for"}),
      ("t3", {"old": "two movable arm assemblies 10", "new": "two spring-loaded movable arm assemblies 10"})]),
    ("fr6", "real_19082775", "friedebach", "[0030]",
     "Friedebach discloses that the optional second parallel and square alignment tool 101 may be selected for use when "
     "an especially long cut is to be made, where small normal angular tolerances might introduce an undesirable "
     "variation in parallelism",
     [("t2", {"old": "may be selected for use", "new": "must be selected for use"}),
      ("t7", {"old": "Friedebach discloses", "new": "Strempke discloses"})]),
    ("fr7", "real_19082775", "friedebach", "[0028]",
     "Friedebach discloses that a one-time adjustment can be made to arm assembly 10 by moving calibration rod 34 "
     "relative to aperture 35 through second arm portion 32, and that calibration rod 34 may be locked in place using "
     "screw 36",
     [("t3", {"old": "using screw 36", "new": "using knurled thumb screw 36"}),
      ("t6", {"where": "[0027]"})]),
    ("fr8", "real_19082775", "friedebach", "claim 10",
     "Friedebach claims an alignment tool wherein the flipstop of the movable arm is pivotable away from engagement with "
     "the work piece to permit use of the square alignment portion without use of the parallel alignment portion",
     [("t4", {"old": "pivotable away from engagement", "new": "pivotable into engagement"}),
      ("t6", {"where": "[0026]"})]),
    # ---------------- Vladimirova (19658292)
    ("vl1", "real_19658292", "vladimirova", "[0036]",
     "Vladimirova discloses that, in some examples, molecular data 322 may include RNA-seq, miRNA-seq, DNA methylation "
     "data, and copy number variations (CNV) data",
     [("t3", {"old": "may include RNA-seq,", "new": "may include single-cell RNA-seq,"}),
      ("t7", {"old": "Vladimirova discloses", "new": "Denton discloses"})]),
    ("vl2", "real_19658292", "vladimirova", "[0075]",
     "Vladimirova discloses that, in some embodiments, the splitting of the feature vectors into test data set 532 and "
     "training data set 534 can be based on a pre-determined ratio, e.g., 75% of the data for training and 25% for "
     "testing",
     [("t4", {"old": "75% of the data for training and 25% for testing",
              "new": "25% of the data for training and 75% for testing"}),
      ("t2", {"old": "can be based on", "new": "must be based on"})]),
    ("vl3", "real_19658292", "vladimirova", "[0056]",
     "Vladimirova discloses that output layer 476 can output an indication that the patient is likely to respond to the "
     "treatment if the prediction output meets or exceeds a threshold",
     [("t4", {"old": "meets or exceeds", "new": "is below"}),
      ("t1", {"old": "can output", "new": "outputs"})]),
    ("vl4", "real_19658292", "vladimirova", "[0070]",
     "Vladimirova discloses that various types of CNN can be used in image feature extraction module 504, including, "
     "for example, VGG-16, ResNet-50 and DenseNet",
     [("t2", {"old": "including, for example, VGG-16", "new": "including only VGG-16"}),
      ("t5", {"old": "ResNet-50 and DenseNet",
              "new": "ResNet-50 and DenseNet, because CNNs extract features from biopsy images more accurately than "
                     "other model types"})]),
    ("vl5", "real_19658292", "vladimirova", "[0081]",
     "Vladimirova discloses that, at operation 604, the biopsy image data received by prediction engine 330 may include "
     "biopsy image data of a primary tumor",
     [("t1", {"old": "may include", "new": "includes"}),
      ("t6", {"where": "[0080]"})]),
    ("vl6", "real_19658292", "vladimirova", "[0067]",
     "Vladimirova discloses that machine learning model 490 can be continuously updated based on feature vectors of new "
     "patients and their responses to the treatments",
     [("t1", {"old": "can be continuously updated", "new": "is continuously updated"}),
      ("t5", {"old": "their responses to the treatments",
              "new": "their responses to the treatments to correct for drift in the imaging equipment"})]),
    ("vl7", "real_19658292", "vladimirova", "[0037]",
     "Vladimirova discloses that preprocessor 320 can stain biopsy sample 306 with hematoxylin and eosin (H&E), and that "
     "the stained biopsy sample 306 can be imaged to obtain H&E histopathology images data 324",
     [("t2", {"old": "preprocessor 320 can stain", "new": "preprocessor 320 must stain"}),
      ("t7", {"old": "Vladimirova discloses", "new": "Shinde discloses"})]),
    ("vl8", "real_19658292", "vladimirova", "[0087]",
     "Vladimirova discloses that a higher AUC value (higher than 50%) can indicate that the classifier has a higher "
     "likelihood of generating the correct classification output",
     [("t2", {"old": "can indicate", "new": "always indicates"}),
      ("t7", {"old": "Vladimirova discloses", "new": "Denton discloses"})]),
    ("vl9", "real_19658292", "vladimirova", "[0032]",
     "Vladimirova discloses that the administration of medical treatment A and the administration of an alternative "
     "treatment can occur at time T1 or at different times",
     [("t5", {"old": "at time T1 or at different times",
              "new": "at time T1 or at different times, so that the patient's recovery is not delayed"}),
      ("t6", {"where": "[0031]"})]),
    # ---------------- Denton (19658292)
    ("de1", "real_19658292", "denton", "[0048]",
     "Denton discloses that, in some embodiments, the transcriptomic mapping system 102 uses the measure of loss 330 "
     "between enhanced transcriptomic embedding 322 and phenomic embedding 306 to train mapping model 320",
     [("t1", {"old": "that, in some embodiments, the", "new": "that the"}),
      ("t3", {"old": "to train mapping model 320", "new": "to train convolutional mapping model 320"})]),
    ("de2", "real_19658292", "denton", "[0053]",
     "Denton discloses that, in some embodiments, the output of the teacher encoder is fixed and an adapter function "
     "(e.g., mapping model 320) is trained on the student modality to produce transformed embeddings aligned with the "
     "teacher embeddings",
     [("t4", {"old": "trained on the student modality", "new": "trained on the teacher modality"}),
      ("t3", {"old": "an adapter function", "new": "a denoising adapter function"})]),
    ("de3", "real_19658292", "denton", "[0064]",
     "Denton discloses that identity model 510 generates batch corrected data samples 512 whose output matches the input",
     [("t5", {"old": "whose output matches the input",
              "new": "whose output matches the input, and is used as a control to measure the effect of the other "
                     "batch correction techniques"}),
      ("t7", {"old": "Denton discloses", "new": "Vladimirova discloses"})]),
    ("de4", "real_19658292", "denton", "[0084]",
     "Denton discloses that, in some embodiments, the transcriptomic mapping system 102 additionally uses a fourth batch "
     "correction technique 716 to generate one or more fourth batch corrected data samples from student dataset 708",
     [("t1", {"old": "that, in some embodiments, the", "new": "that the"}),
      ("t4", {"old": "from student dataset 708", "new": "from teacher dataset 708"})]),
    ("de5", "real_19658292", "denton", "[0085]",
     "Denton discloses that, for each student sample in student dataset 708, the transcriptomic mapping system 102 can "
     "randomly select batch correction technique 714 from any of the described batch correction techniques",
     [("t2", {"old": "can randomly select", "new": "must randomly select"}),
      ("t5", {"old": "from any of the described batch correction techniques",
              "new": "from any of the described batch correction techniques to prevent mapping model 320 from "
                     "overfitting to a single technique"})]),
    ("de6", "real_19658292", "denton", "[0050]",
     "Denton discloses that, in some implementations, the transcriptomic mapping system 102 fixes the phenomic "
     "embeddings 306 generated by phenomic teacher machine learning model 304 when tuning mapping model 320",
     [("t2", {"old": "in some implementations,", "new": "in all implementations,"}),
      ("t6", {"where": "[0049]"})]),
    ("de7", "real_19658292", "denton", "[0023]",
     "Denton discloses that a perturbation can include a gene, a small molecule, a biologic, or other treatment",
     [("t3", {"old": "a small molecule", "new": "a radiolabeled small molecule"}),
      ("t7", {"old": "Denton discloses", "new": "Shinde discloses"})]),
    ("de8", "real_19658292", "denton", "[0039]",
     "Denton discloses that, although phenomics and transcriptomics have limited overlapping biological information, the "
     "transcriptomic mapping system 102 utilizes knowledge distillation from phenomics to transcriptomics",
     [("t5", {"old": "from phenomics to transcriptomics",
              "new": "from phenomics to transcriptomics in order to reduce the number of phenomic images that must be "
                     "captured"}),
      ("t6", {"where": "[0037]"})]),
    ("de9", "real_19658292", "denton", "[0036]",
     "Denton discloses that the transcriptomic mapping system 102 can utilize multiple different batch correction "
     "techniques to generate significantly different data samples from an initial training set",
     [("t3", {"old": "multiple different batch correction techniques",
              "new": "multiple different GPU-accelerated batch correction techniques"}),
      ("t7", {"old": "Denton discloses", "new": "Vladimirova discloses"})]),
    # ---------------- Shinde (19658292)
    ("sh1", "real_19658292", "shinde", "[0104]",
     "Shinde discloses that a tile is validated if it contains at least 90% tissue coverage as per the mask",
     [("t4", {"old": "90%", "new": "70%"}),
      ("t7", {"old": "Shinde discloses", "new": "Denton discloses"})]),
    ("sh2", "real_19658292", "shinde", "[0110]",
     "Shinde discloses that WSIs yielding fewer valid tiles than a predefined minimum tile count threshold of 1000 tiles "
     "are excluded from subsequent processing",
     [("t4", {"old": "1000 tiles", "new": "100 tiles"}),
      ("t5", {"old": "are excluded from subsequent processing",
              "new": "are excluded from subsequent processing to keep the training data balanced across cancer types"})]),
    ("sh3", "real_19658292", "shinde", "[0113]",
     "Shinde discloses that, in some embodiments, each of the three parallel encoder networks of the contrastive model "
     "learns to generate fixed length embedding vectors of 512 dimensions",
     [("t1", {"old": "that, in some embodiments, each", "new": "that each"}),
      ("t4", {"old": "512 dimensions", "new": "1536 dimensions"})]),
    ("sh4", "real_19658292", "shinde", "[0121]",
     "Shinde discloses that the encoders may consist of standard neural networks, transformer-based architectures, or "
     "attention mechanisms, depending on implementation",
     [("t1", {"old": "may consist of", "new": "consist of"}),
      ("t6", {"where": "[0113]"})]),
    ("sh5", "real_19658292", "shinde", "[0090]",
     "Shinde discloses that the resolution of the mask is usually lower than that of the WSI, typically 1.25x",
     [("t2", {"old": "is usually lower", "new": "is always lower"}),
      ("t4", {"old": "lower than", "new": "higher than"})]),
    ("sh6", "real_19658292", "shinde", "[0039]",
     "Shinde reports that TRINITY AI showed 64.5% sensitivity and 93.3% specificity in the independent external "
     "validation cohort (n=166)",
     [("t4", {"old": "64.5% sensitivity and 93.3% specificity", "new": "93.3% sensitivity and 64.5% specificity"}),
      ("t5", {"old": "validation cohort (n=166)",
              "new": "validation cohort (n=166), which led to its approval for clinical use"})]),
    ("sh7", "real_19658292", "shinde", "[0042]",
     "Shinde discloses that, according to an embodiment, a thin slice of the tissue from the FFPE block is stained with "
     "hematoxylin and eosin stains over a glass slide",
     [("t3", {"old": "a thin slice", "new": "a 4-micrometre thin slice"}),
      ("t7", {"old": "Shinde discloses", "new": "Vladimirova discloses"})]),
    ("sh8", "real_19658292", "shinde", "[0034]",
     "Shinde discloses that the TRINITY AI prediction layer may implement various prediction approaches suitable for "
     "different precision oncology tasks with accuracy ranging between 80-98%",
     [("t1", {"old": "may implement", "new": "implements"}),
      ("t5", {"old": "between 80-98%", "new": "between 80-98%, chosen to minimize the cost of genomic testing"})]),
    # ---------------- Wang (18411942): claims and abstract only; no other prior art in the matter, so no t7
    ("wa1", "real_18411942", "wang", "claim 4",
     "Claim 4 of Wang recites that the first blade comprises a first trench that extends in a direction parallel to the "
     "second moving dimension",
     [("t4", {"old": "parallel", "new": "perpendicular"}),
      ("t6", {"where": "claim 6"})]),
    ("wa2", "real_18411942", "wang", "claim 13",
     "Claim 13 of Wang recites a sensor disposed on the fixed portion, wherein a minimum distance between the driving "
     "substrate and the guiding element is less than a minimum distance between the sensor and the guiding element",
     [("t6", {"where": "claim 14"}),
      ("t5", {"old": "between the sensor and the guiding element",
              "new": "between the sensor and the guiding element, so that the sensor is shielded from the driving "
                     "substrate's magnetic field"})]),
    ("wa3", "real_18411942", "wang", "claim 15",
     "Claim 15 of Wang recites that at least a portion of the protective structure overlaps the driving assembly when "
     "viewed in a direction perpendicular to the optical axis",
     [("t2", {"old": "at least a portion of the protective structure", "new": "all of the protective structure"}),
      ("t6", {"where": "claim 14"})]),
    ("wa4", "real_18411942", "wang", "claim 7",
     "Claim 7 of Wang recites a second blade, wherein the first blade and the second blade have a shape like a plate and "
     "are positioned on different planes",
     [("t4", {"old": "on different planes", "new": "on the same plane"}),
      ("t3", {"old": "a shape like a plate", "new": "a shape like a metal plate"})]),
    ("wa5", "real_18411942", "wang", "claim 17",
     "Claim 17 of Wang recites that the relative position between the sliding element and the guiding element is fixed, "
     "and the sliding element directly and movably contacts the fixed portion",
     [("t4", {"old": "movably contacts the fixed portion", "new": "movably contacts the guiding element"}),
      ("t3", {"old": "and the sliding element directly", "new": "and the ball-bearing sliding element directly"})]),
    ("wa6", "real_18411942", "wang", "abstract",
     "Wang discloses that when the guiding element moves relative to the fixed portion in the first moving dimension, the "
     "first blade is driven by the guiding element to move relative to the fixed portion in a second moving dimension "
     "different from the first",
     [("t2", {"old": "is driven by the guiding element", "new": "is driven only by the guiding element"}),
      ("t5", {"old": "different from the first",
              "new": "different from the first, in order to reduce the thickness of the aperture unit"})]),
]

RULE_MADE = {"t1", "t2", "t4", "t6", "t7"}  # the change is a fixed-table edit or a passage/name swap
OPUS_WRITTEN = {"t3", "t5"}  # the added words were chosen freely by the item writer (Opus)

ABSENT = [
    # ---------------- Wang (18411942), full text ~9.5k characters
    ("wa-G01", "real_18411942", "wang", "G", "a track saw rail", ["saw", "rail"]),
    ("wa-G02", "real_18411942", "wang", "G", "a measuring bar that slides within a slot of a measuring body",
     ["measuring", "slot"]),
    ("wa-G03", "real_18411942", "wang", "G", "a flipstop that abuts an edge of a work piece", ["flipstop", "work piece"]),
    ("wa-G04", "real_18411942", "wang", "G", "a T-slot that slidably receives a retention element", ["t-slot", "retention"]),
    ("wa-G05", "real_18411942", "wang", "G", "a transcriptomic embedding of a cell exposed to a perturbation",
     ["transcriptomic", "embedding", "perturbation", "cell"]),
    ("wa-G06", "real_18411942", "wang", "G", "a batch correction technique applied to biological data samples",
     ["batch", "biological"]),
    ("wa-G07", "real_18411942", "wang", "G", "a whole slide image of a tissue biopsy", ["slide", "tissue", "biopsy"]),
    ("wa-G08", "real_18411942", "wang", "G", "a contrastive loss function that aligns embeddings of different modalities",
     ["contrastive", "loss", "embedding", "modalit"]),
    ("wa-G09", "real_18411942", "wang", "G", "predicting a patient's response to a cancer treatment",
     ["patient", "cancer", "treatment", "predict"]),
    ("wa-G10", "real_18411942", "wang", "G", "a clamp assembly that removably connects a square alignment portion to a "
     "work component", ["clamp", "square", "alignment", "work component"]),
    ("wa-a1-01", "real_18411942", "wang", "a1", "a guiding element movably connected to the fixed portion",
     "guiding element, movably connected to the fixed portion"),
    ("wa-a1-02", "real_18411942", "wang", "a1", "a driving assembly disposed on the fixed portion",
     "a driving assembly, disposed on the fixed portion"),
    ("wa-a1-03", "real_18411942", "wang", "a1", "a sensor disposed on the fixed portion", "a sensor disposed on the fixed portion"),
    ("wa-a1-04", "real_18411942", "wang", "a1", "a sliding element disposed between the guiding element and the fixed portion",
     "a sliding element disposed between the guiding element and the fixed portion"),
    ("wa-a1-05", "real_18411942", "wang", "a1", "a protective structure that surrounds the bottom opening and extends along "
     "the optical axis", "the protective structure surrounds the bottom opening and extends along the optical axis"),
    ("wa-a1-06", "real_18411942", "wang", "a1", "a second blade movably connected to the guiding element and the fixed "
     "portion", "a second blade movably connected to the guiding element and the fixed portion"),
    ("wa-a1-07", "real_18411942", "wang", "a1", "a first blade comprising a first trench",
     "the first blade comprises a first trench"),
    ("wa-a2-01", "real_18411942", "wang", "a2", "a stationary base to which a guide member is attached so that it can move "
     "relative to the base", ["abstract", "claim 1"]),
    ("wa-a2-02", "real_18411942", "wang", "a2", "an actuator mounted on the stationary part that moves the guide member "
     "relative to that part", ["claim 1"]),
    ("wa-a2-03", "real_18411942", "wang", "a2", "a detector mounted on the stationary part", ["claim 13"]),
    ("wa-a2-04", "real_18411942", "wang", "a2", "two flat shutter leaves lying in separate planes", ["claim 7"]),
    ("wa-a2-05", "real_18411942", "wang", "a2", "a groove in a shutter leaf running alongside that leaf's direction of travel",
     ["claim 4"]),
    ("wa-a2-06", "real_18411942", "wang", "a2", "a guard wall that encircles the hole in the base and projects in the "
     "direction of the light path", ["claim 14"]),
    ("wa-a2-07", "real_18411942", "wang", "a2", "a part interposed between the guide member and the stationary base that "
     "slides against the base", ["claim 16", "claim 17"]),
    ("wa-a3-01", "real_18411942", "wang", "a3", "converting a turning movement of the guide member into a different movement "
     "of a blade", ["claim 18"]),
    ("wa-a3-02", "real_18411942", "wang", "a3", "two blades driven by the one guide member that travel along different "
     "paths over ranges of different extent", ["claim 10", "claim 11"]),
    ("wa-a3-03", "real_18411942", "wang", "a3", "a sensor positioned farther from the guide member than the drive's "
     "substrate is", ["claim 13"]),
    ("wa-a3-04", "real_18411942", "wang", "a3", "a guard structure around the base opening that, seen from the side, hides "
     "part of the actuator", ["claim 14", "claim 15"]),
    ("wa-a3-05", "real_18411942", "wang", "a3", "a slot in a blade and a row of projections on the base, both aligned with "
     "the blade's direction of travel", ["claim 4", "claim 5"]),
    ("wa-a3-06", "real_18411942", "wang", "a3", "blades that overlap one another when seen along the light path, the "
     "overlap including part of one blade's outer border", ["claim 8", "claim 9"]),
    # ---------------- Friedebach (19082775), full text ~31k characters
    ("fr-G01", "real_19082775", "friedebach", "G", "a shielding blade that overlaps an opening on an optical axis",
     ["optical", "shield", "blade"]),
    ("fr-G02", "real_19082775", "friedebach", "G", "a sensor that detects the position of a moving element",
     ["sensor", "detect"]),
    ("fr-G03", "real_19082775", "friedebach", "G", "a transcriptomic profile generated from RNA transcription counts",
     ["transcript", "rna"]),
    ("fr-G04", "real_19082775", "friedebach", "G", "knowledge distillation from a teacher model to a student model",
     ["distillation", "teacher", "student"]),
    ("fr-G05", "real_19082775", "friedebach", "G", "a whole slide image scanner", ["slide image", "scanner"]),
    ("fr-G06", "real_19082775", "friedebach", "G", "a tumor detection model applied to image tiles",
     ["tumor", "tumour", "tile", "image"]),
    ("fr-G07", "real_19082775", "friedebach", "G", "a contrastive learning framework with three encoder networks",
     ["contrastive", "encoder", "learning"]),
    ("fr-G08", "real_19082775", "friedebach", "G", "an electromagnetic coil on a driving substrate", ["coil", "substrate",
     "magnet"]),
    ("fr-G09", "real_19082775", "friedebach", "G", "predicting breast cancer recurrence risk", ["cancer", "recurrence",
     "breast"]),
    ("fr-G10", "real_19082775", "friedebach", "G", "staining tissue with hematoxylin and eosin", ["hematoxylin", "eosin",
     "stain"]),
    ("fr-a1-01", "real_19082775", "friedebach", "a1", "a Belleville washer between the body and the second arm portion",
     "a Belleville washer between the body 16 and the second arm portion 32"),
    ("fr-a1-02", "real_19082775", "friedebach", "a1", "a calibration rod", "calibration rod"),
    ("fr-a1-03", "real_19082775", "friedebach", "a1", "a retention element that is slidably received in the T-slot of the "
     "track", "retention element 22 that is slidably received in the T- slot 9 of the track 8"),
    ("fr-a1-04", "real_19082775", "friedebach", "a1", "an arm assembly that includes a body having an aperture "
     "therethrough", "arm assembly 10 includes a body 16 having an aperture 17 therethrough"),
    ("fr-a1-05", "real_19082775", "friedebach", "a1", "a pivot post having an enlarged head",
     "a pivot post 23 having an enlarged head 24"),
    ("fr-a1-06", "real_19082775", "friedebach", "a1", "a flipstop that abuts the second edge of the work piece",
     "a flipstop that abuts the second edge of the work piece"),
    ("fr-a1-07", "real_19082775", "friedebach", "a1", "a second parallel and square alignment tool",
     "second parallel and square alignment tool"),
    ("fr-a2-01", "real_19082775", "friedebach", "a2", "a disc spring that provides controlled friction so that a pivoting "
     "stop arm holds its raised or lowered position", ["[0027]"]),
    ("fr-a2-02", "real_19082775", "friedebach", "a2", "graduated markings along the guide rail for reading off where the "
     "stop arm sits", ["[0026]", "[0027]"]),
    ("fr-a2-03", "real_19082775", "friedebach", "a2", "thumb knobs with threaded studs that hold the stop's rail to the "
     "squaring member", ["[0025]"]),
    ("fr-a2-04", "real_19082775", "friedebach", "a2", "an extruded metal guide along which a portable circular saw travels",
     ["[0023]"]),
    ("fr-a2-05", "real_19082775", "friedebach", "a2", "a nut-like member that slides in the rail's channel and receives the "
     "stop arm's threaded clamping screw", ["[0025]"]),
    ("fr-a2-06", "real_19082775", "friedebach", "a2", "a downward bump on the stop body that centers itself in the channel "
     "opening of the rail", ["[0026]", "claim 5"]),
    ("fr-a2-07", "real_19082775", "friedebach", "a2", "a screw that locks an adjustment pin in the swinging arm",
     ["[0028]"]),
    ("fr-a3-01", "real_19082775", "friedebach", "a3", "setting up, in a single layout step, a cut that is square to one edge "
     "of a panel and parallel to an adjacent edge", ["[0006]"]),
    ("fr-a3-02", "real_19082775", "friedebach", "a3", "two stops on one rail, set at different distances, so that the user "
     "can switch between two cut widths by raising one stop and lowering the other", ["[0029]"]),
    ("fr-a3-03", "real_19082775", "friedebach", "a3", "making repeat cuts at the same location on successive panels "
     "without measuring or marking each one", ["[0028]"]),
    ("fr-a3-04", "real_19082775", "friedebach", "a3", "compensating once, at set-up, for any offset between the rail's "
     "scale and the line actually cut", ["[0028]"]),
    ("fr-a3-05", "real_19082775", "friedebach", "a3", "using two such tools at spaced positions along the same rail to "
     "keep a long cut parallel to a side of the panel", ["[0030]", "[0031]"]),
    ("fr-a3-06", "real_19082775", "friedebach", "a3", "cutting strips with parallel long sides even when the panel's end "
     "edges are not square to its side", ["[0031]"]),
    # ---------------- Shinde (19658292), full text ~65k characters
    ("sh-G01", "real_19658292", "shinde", "G", "a track saw rail", ["saw", "rail"]),
    ("sh-G02", "real_19658292", "shinde", "G", "a flipstop", ["flipstop", "flip stop"]),
    ("sh-G03", "real_19658292", "shinde", "G", "a Belleville washer", ["belleville", "washer"]),
    ("sh-G04", "real_19658292", "shinde", "G", "an aperture blade driven by a guiding element", ["aperture", "blade",
     "guiding element"]),
    ("sh-G05", "real_19658292", "shinde", "G", "a protective structure surrounding a bottom opening of a lens module",
     ["lens", "protective structure", "bottom opening"]),
    ("sh-G06", "real_19658292", "shinde", "G", "a measuring bar locked to a track by a tightening knob",
     ["measuring bar", "knob", "tightening"]),  # "track" dropped: Shinde [0100] "keeping track of" (not a part)
    ("sh-G07", "real_19658292", "shinde", "G", "a chip strip along the cutting edge of a saw track", ["chip strip", "saw",
     "cutting edge"]),
    ("sh-G08", "real_19658292", "shinde", "G", "a plate-shaped shutter blade", ["shutter", "blade"]),
    ("sh-G09", "real_19658292", "shinde", "G", "a calibration rod held by a screw", ["calibration rod", "screw"]),
    ("sh-G10", "real_19658292", "shinde", "G", "a T-slot in a metal extrusion", ["t-slot", "extrusion"]),
    ("sh-a1-01", "real_19658292", "shinde", "a1", "a Mask Generator quality control routine that produces a clean tissue "
     "mask", "produces a clean tissue mask"),
    ("sh-a1-02", "real_19658292", "shinde", "a1", "a Tile Extraction Module", "Tile Extraction Module"),
    ("sh-a1-03", "real_19658292", "shinde", "a1", "an InfoNCE loss function", "InfoNCE loss function"),
    ("sh-a1-04", "real_19658292", "shinde", "a1", "a whole slide scanner", "whole slide scanner"),
    ("sh-a1-05", "real_19658292", "shinde", "a1", "a deep learning-based tumour detection model",
     "deep learning-based tumour detection model"),
    ("sh-a1-06", "real_19658292", "shinde", "a1", "a minimum tile count threshold", "minimum tile count threshold"),
    ("sh-a1-07", "real_19658292", "shinde", "a1", "formalin fixed and paraffin embedded (FFPE) samples",
     "formalin fixed and paraffin embedded (FFPE)"),
    ("sh-a2-01", "real_19658292", "shinde", "a2", "discarding slides whose estimated cancer-cell content is under ten "
     "percent", ["[0110]"]),
    ("sh-a2-02", "real_19658292", "shinde", "a2", "accepting an image patch only when nine-tenths or more of it is "
     "tissue according to the binary map", ["[0104]"]),
    ("sh-a2-03", "real_19658292", "shinde", "a2", "encoding each image patch as a vector of 1,536 numbers", ["[0112]"]),
    ("sh-a2-04", "real_19658292", "shinde", "a2", "inferring messenger RNA abundance from stained tissue images",
     ["[0018]", "[0025]"]),
    ("sh-a2-05", "real_19658292", "shinde", "a2", "storing each slide as a stack of progressively downsampled copies for "
     "viewing at different zooms", ["[0100]", "[0053]"]),
    ("sh-a2-06", "real_19658292", "shinde", "a2", "a two-valued pixel map flagging which areas of the slide are valid "
     "tissue", ["[0090]"]),
    ("sh-a2-07", "real_19658292", "shinde", "a2", "pulling together the representations of one patient's image, gene and "
     "clinical data while pushing apart the representations of different patients", ["[0115]", "[0116]", "[0032]"]),
    ("sh-a3-01", "real_19658292", "shinde", "a3", "screening out image patches that are blurred, folded or mostly "
     "background, using a learned model and set limits", ["[0106]", "[0110]"]),
    ("sh-a3-02", "real_19658292", "shinde", "a3", "recovering full-resolution coordinates from a low-resolution mask by "
     "keeping track of how much it was downsampled", ["[0100]"]),
    ("sh-a3-03", "real_19658292", "shinde", "a3", "a gene-reduction step that cuts thousands of predicted genes down to "
     "roughly five hundred", ["[0026]", "[0086]"]),
    ("sh-a3-04", "real_19658292", "shinde", "a3", "a recurrence-risk classifier trained on embeddings taken from the "
     "contrastively trained encoders", ["[0124]", "[0127]"]),
    ("sh-a3-05", "real_19658292", "shinde", "a3", "obtaining gene expression information about a tumour without "
     "sequencing the patient's tissue", ["[0024]", "[0081]"]),
    ("sh-a3-06", "real_19658292", "shinde", "a3", "cutting high-resolution patches from the original slide at locations "
     "chosen on a downscaled copy", ["[0103]", "[0105]"]),
]
