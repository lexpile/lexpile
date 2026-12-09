"""Hand-written item source for the judge expansion (ET1 sub-session, Opus, 8 Dec 2026). NOTE: this file holds the
first 240 items only; after the operator's scale-up the writer modules src_*.py add one fault to each sound item here
and the rest of the 760 items (merged by build_items.py; sizes in PLAN.md). Same construction as the
pilot (pilot_miss/scripts/items_src.py), with these changes (operator rulings and the lead's brief):
  - no t1 (dropped qualifier): "Good work, dropping may or in some embodiments is not a defect." Nothing is planted
    that is only a dropped "may" / "in some embodiments".
  - supports: 50 sound items (25 "hard": a fair restatement far from the source wording, the advocate's standard;
    25 ordinary: a close restatement), 100 bad spread over t2..t7 (17, 17, 17, 17, 16, 16).
  - absent: 30 sound (G), 60 bad (a1 21, a2 21, a3 18) on Vladimirova, Denton and Strempke (references the pilot
    did not use for `absent`).
  - no pinpoint used anywhere in the pilot's ITEMS.json (as a supports source, a t6 shown passage, or an absent
    disclosing passage) is used here; build_items.py asserts it.

SUPPORTS entries: (id, matter, ref, where, hard, good statement, [fault, fault])
  t2 added strength, t3 added attribute, t4 changed quantity/numeral/relation, t5 added purpose or reason,
  t6 same statement shown with another passage of the same reference (spec {"where"}),
  t7 statement attributed to another prior-art reference of the matter (shown passage unchanged).
  spec for t2-t5, t7: {"old": exact substring of the good statement (once), "new": replacement}
ABSENT entries: (id, matter, ref, type, what, evidence) as in the pilot.
Statements carry no trailing period.
"""

M1, M2, M3 = "real_19082775", "real_19658292", "real_18411942"

SUPPORTS = [
    # ---------------- Strempke (19082775): 10 good, 5 hard
    ("sx1", M1, "strempke", "[0097]", False,
     "Strempke discloses that, in the arrangement shown, housing 62 is formed of a single solid and unitary part, which "
     "increases the complexity of the manufacturing process but reduces the number of parts, reduces the cost, and "
     "maximizes the strength and rigidity of measuring body 18",
     [("t4", {"old": "increases the complexity", "new": "reduces the complexity"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("sx2", M1, "strempke", "[0098]", True,
     "According to Strempke, one way to make housing 62 is to injection-mold it in one piece from plastic or a "
     "composite, though other methods such as machining or casting would also do",
     [("t3", {"old": "from plastic or a composite", "new": "from UV-stabilized plastic or a composite"}),
      ("t6", {"where": "[0099]"})]),
    ("sx3", M1, "strempke", "[0111]", False,
     "Strempke discloses that the width of flange 74 and forward surface 78 of connection section 72 is wider than the "
     "rearward positioned middle section 68 of measuring bodies 18, which increases the surface area engaging track 12 "
     "and improves sliding and alignment",
     [("t4", {"old": "is wider than the rearward positioned", "new": "is narrower than the rearward positioned"}),
      ("t5", {"old": "improves sliding and alignment",
              "new": "improves sliding and alignment and keeps sawdust out of the T-slot"})]),
    ("sx4", M1, "strempke", "[0119]", True,
     "Strempke explains that the scale on measuring bar 20 reads zero at its rear end and counts up toward the front, "
     "so pushing the bar further forward under the housing gives a narrower cut, and the number read off is the cut "
     "width",
     [("t4", {"old": "gives a narrower cut", "new": "gives a wider cut"}),
      ("t6", {"where": "[0118]"})]),
    ("sx5", M1, "strempke", "[0123]", False,
     "Strempke discloses that, in the arrangement shown, measuring bar 20 is a single monolithic component that "
     "extends in an uninterrupted continuous manner from forward end 96 to rearward end 98",
     [("t3", {"old": "a single monolithic component", "new": "a single monolithic stainless steel component"}),
      ("t7", {"old": "Strempke discloses", "new": "Friedebach discloses"})]),
    ("sx6", M1, "strempke", "[0130]", True,
     "Strempke teaches that the second section 122 of the adjustable member, or the whole member, can be see-through, "
     "so that a user looks through it, sitting just above the bar, to take a reading off measuring bar 20",
     [("t5", {"old": "to take a reading off measuring bar 20",
              "new": "to take a reading off measuring bar 20 without parallax error"}),
      ("t6", {"where": "[0127]"})]),
    ("sx7", M1, "strempke", "[0143]", False,
     "Strempke discloses that, in the arrangement shown, fastener 162 has an oversized knob 164 that can be "
     "hand-tightened and hand-loosened, which eliminates the need to use tools such as a screw driver or wrench to "
     "loosen or tighten measuring bar 20",
     [("t2", {"old": "fastener 162 has an oversized knob 164", "new": "fastener 162 must have an oversized knob 164"}),
      ("t5", {"old": "to loosen or tighten measuring bar 20",
              "new": "to loosen or tighten measuring bar 20, so that the system can be operated while wearing gloves"})]),
    ("sx8", M1, "strempke", "[0145]", True,
     "Strempke points out that because the wedge is drawn upward while the arms squeeze the bar horizontally, clamping "
     "and releasing the bar does not push it sideways, so the accuracy of its set position is not affected",
     [("t4", {"old": "the wedge is drawn upward", "new": "the wedge is drawn downward"}),
      ("t7", {"old": "Strempke points out", "new": "Friedebach points out"})]),
    ("sx9", M1, "strempke", "[0148]", False,
     "Strempke discloses that support member 180 is configured to slide vertically between a fully lowered position "
     "and a fully raised position, and that the user freely sets the height of support member 180 by sliding it up and "
     "down within opening 186",
     [("t3", {"old": "within opening 186", "new": "within threaded opening 186"}),
      ("t6", {"where": "[0147]"})]),
    ("sx10", M1, "strempke", "[0169]", True,
     "According to Strempke, a measuring body fitted with the snap feature is taken off the track just by lifting its "
     "rear side, which pops the snap feature out of the T-slot",
     [("t4", {"old": "lifting its rear side", "new": "lifting its front side"}),
      ("t6", {"where": "[0165]"})]),
    # ---------------- Friedebach (19082775): 6 good, 3 hard
    ("fx1", M1, "friedebach", "[0007]", False,
     "Friedebach discloses that the alignment tools take into account the structure of the elongated aluminum "
     "extrusion of the track saw rail, including the surfaces defined by the typical T-slot in the bottom of the track "
     "saw rail",
     [("t4", {"old": "in the bottom of the track saw rail", "new": "in the top of the track saw rail"}),
      ("t7", {"old": "Friedebach discloses", "new": "Strempke discloses"})]),
    ("fx2", M1, "friedebach", "[0008]", True,
     "Friedebach observes that when cabinet parts are made, it matters more that the pieces come out identical than "
     "that they hit an exact dimension, and that laying out a cut by hand often takes longer than making it with the "
     "power tool",
     [("t4", {"old": "it matters more that the pieces come out identical than that they hit an exact dimension",
              "new": "it matters more that the pieces hit an exact dimension than that they come out identical"}),
      ("t6", {"where": "[0011]"})]),
    ("fx3", M1, "friedebach", "claim 7", False,
     "Claim 7 of Friedebach recites that the movable arm assembly further comprises a fastener that includes a knob "
     "and engages the retention element to clamp the movable arm assembly in place along the track",
     [("t3", {"old": "a fastener that includes a knob", "new": "a fastener that includes a knurled knob"}),
      ("t6", {"where": "claim 6"})]),
    ("fx4", M1, "friedebach", "[0022]", True,
     "Friedebach explains that the square and parallel alignment portions can be joined to each other and to the work "
     "component by abutting matching reference surfaces, which may be one broad flat surface or just two spaced-apart "
     "aligned features, accurate enough that no secondary tool is needed to check the fit",
     [("t5", {"old": "by abutting matching reference surfaces",
              "new": "by abutting matching reference surfaces, so that the tool can be attached without lifting the "
                     "saw off the rail"}),
      ("t7", {"old": "Friedebach explains", "new": "Strempke explains"})]),
    ("fx5", M1, "friedebach", "claim 13", False,
     "Friedebach claims that each of the two movable arm assemblies includes first and second arms, the second arm "
     "pivotable relative to the first, such that one assembly can have its second arm lowered while the other has its "
     "second arm raised",
     [("t3", {"old": "the second arm pivotable relative to the first",
              "new": "the second arm spring-biased and pivotable relative to the first"}),
      ("t6", {"where": "claim 12"})]),
    ("fx6", M1, "friedebach", "abstract", True,
     "Friedebach summarizes that, once the tool is set, the same operation parallel to a work piece's second edge can "
     "be repeated on further work pieces without measuring and marking each one, and that using two such tools on "
     "opposite edges gives better accuracy on longer operations",
     [("t2", {"old": "gives better accuracy on longer operations", "new": "is required for accuracy on longer operations"}),
      ("t7", {"old": "Friedebach summarizes", "new": "Strempke summarizes"})]),
    # ---------------- Vladimirova (19658292): 10 good, 5 hard
    ("vx1", M2, "vladimirova", "[0026]", False,
     "Vladimirova discloses that, in FIG. 1B, the median survival in cohort A is about 11 months, whereas in cohort B "
     "it is about 6.5 months",
     [("t4", {"old": "about 11 months, whereas in cohort B it is about 6.5 months",
              "new": "about 6.5 months, whereas in cohort B it is about 11 months"}),
      ("t7", {"old": "Vladimirova discloses", "new": "Denton discloses"})]),
    ("vx2", M2, "vladimirova", "[0033]", True,
     "Vladimirova argues that predicting a patient's response early lets the patient decide sooner whether to start or "
     "switch treatment, and that the time saved can be critical in halting tumor growth and spread",
     [("t2", {"old": "the time saved can be critical", "new": "the time saved is always critical"}),
      ("t5", {"old": "whether to start or switch treatment",
              "new": "whether to start or switch treatment, so that hospital costs are reduced"})]),
    ("vx3", M2, "vladimirova", "[0054]", False,
     "Vladimirova discloses that, in addition to ReLU, other forms of activation function can be used, including, for "
     "example, a softplus function, a hyperbolic tangent function, an arc tangent function, a sigmoid function and a "
     "Gaussian function",
     [("t3", {"old": "a sigmoid function", "new": "a temperature-scaled sigmoid function"}),
      ("t6", {"where": "[0053]"})]),
    ("vx4", M2, "vladimirova", "[0057]", True,
     "According to Vladimirova, the model's parameters can be learned by supervised training on labelled molecular "
     "and biopsy-image data from other ovarian cancer patients who received the platinum drug at time T1, adjusting "
     "them so that the model's resistant/sensitive predictions for those patients are as likely as possible to be "
     "correct",
     [("t4", {"old": "who received the platinum drug at time T1", "new": "who never received the platinum drug"}),
      ("t7", {"old": "According to Vladimirova", "new": "According to Denton"})]),
    ("vx5", M2, "vladimirova", "[0065]", False,
     "Vladimirova discloses that machine learning model 490 can include a feature vectors matching module 492 to "
     "identify which patient cohort a new patient belongs to, based on matching the new patient's feature vectors vn "
     "and vn-3 with the ranges of those feature vectors for each patient cohort",
     [("t2", {"old": "machine learning model 490 can include", "new": "machine learning model 490 must include"}),
      ("t5", {"old": "for each patient cohort",
              "new": "for each patient cohort, in order to reduce the number of biopsies a patient needs"})]),
    ("vx6", M2, "vladimirova", "[0097]", True,
     "Vladimirova reports that in FIG. 7C a hazard ratio of 0.18 for cohort 482 strongly points to immunotherapy giving "
     "better survival than chemotherapy for matching patients, while cohort 484's ratio of 0.69 suggests the choice "
     "between the two probably makes little difference",
     [("t4", {"old": "cohort 484's ratio of 0.69", "new": "cohort 484's ratio of 0.96"}),
      ("t2", {"old": "probably makes little difference", "new": "makes no difference at all"})]),
    ("vx7", M2, "vladimirova", "[0073]", False,
     "Vladimirova discloses that, to speed up the training process and improve prediction accuracy, data reduction "
     "and aggregation module 506 may perform dimension reduction processing on the input feature vectors, using "
     "techniques such as ANOVA or PCA",
     [("t3", {"old": "on the input feature vectors", "new": "on the z-score-normalized input feature vectors"}),
      ("t7", {"old": "Vladimirova discloses", "new": "Shinde discloses"})]),
    ("vx8", M2, "vladimirova", "[0077]", True,
     "Vladimirova describes scoring candidate models on held-out test data by the area under their ROC curve, plotting "
     "true positive rate against false positive rate, and choosing the model to use for prediction from those scores",
     [("t5", {"old": "from those scores",
              "new": "from those scores, in order to meet regulatory approval requirements"}),
      ("t2", {"old": "by the area under their ROC curve", "new": "only by the area under their ROC curve"})]),
    ("vx9", M2, "vladimirova", "[0083]", False,
     "Vladimirova discloses that, in some embodiments, prediction engine 330 can also control a medication "
     "administration system to administer, or not to administer, the medication based on the result of the prediction",
     [("t2", {"old": "in some embodiments,", "new": "in every embodiment,"}),
      ("t5", {"old": "based on the result of the prediction",
              "new": "based on the result of the prediction, so as to avoid overdosing the patient"})]),
    ("vx10", M2, "vladimirova", "[0099]", True,
     "Vladimirova says its techniques may be run on a single computer or on several computer apparatuses working as "
     "subsystems, on devices ranging from desktops and laptops to tablets and phones, and in some embodiments on cloud "
     "infrastructure or a GPU",
     [("t3", {"old": "cloud infrastructure or a GPU", "new": "HIPAA-certified cloud infrastructure or a GPU"}),
      ("t6", {"where": "[0102]"})]),
    # ---------------- Denton (19658292): 10 good, 5 hard
    ("dx1", M2, "denton", "[0041]", False,
     "Denton discloses that, for example, the phenomic data sample 302 is a digital image portraying a first cell "
     "exposed to a cell perturbation, and the transcriptomic data sample 312 is a transcriptomic profile for a second "
     "cell exposed to a cell perturbation",
     [("t3", {"old": "a digital image portraying", "new": "a fluorescence-microscopy digital image portraying"}),
      ("t7", {"old": "Denton discloses", "new": "Vladimirova discloses"})]),
    ("dx2", M2, "denton", "[0043]", True,
     "Denton explains that the system can build a transcriptomic profile by having lab devices expose cells to "
     "perturbations, count RNA transcription expression in the cells, and store those counts as a data structure",
     [("t2", {"old": "count RNA transcription expression in the cells",
              "new": "count every RNA transcript in every one of the cells"}),
      ("t6", {"where": "[0042]"})]),
    ("dx3", M2, "denton", "[0047]", False,
     "Denton discloses that, in some implementations, the transcriptomic mapping system 102 determines a measure of "
     "loss 330, such as a cosine similarity or other feature space distance metric, between the enhanced "
     "transcriptomic embedding 322 and the phenomic embedding 306",
     [("t4", {"old": "between the enhanced transcriptomic embedding 322",
              "new": "between the unmapped transcriptomic embedding 316"}),
      ("t2", {"old": "in some implementations,", "new": "in all implementations,"})]),
    ("dx4", M2, "denton", "[0055]", True,
     "Denton says that, in some embodiments, knowledge flows only one way, from teacher to student, leaving the "
     "teacher's representations untouched, which reduces mutual drift and feedback from the student to the teacher "
     "and lessens reliance on weak labels",
     [("t4", {"old": "knowledge flows only one way, from teacher to student",
              "new": "knowledge flows only one way, from student to teacher"}),
      ("t5", {"old": "lessens reliance on weak labels",
              "new": "lessens reliance on weak labels, so that fewer paired samples need to be collected"})]),
    ("dx5", M2, "denton", "[0059]", False,
     "Denton discloses that, in some embodiments, the transcriptomic mapping system 102 combines the biological data "
     "samples, the first batch corrected data sample 422, the second batch corrected data sample 424, and the third "
     "batch corrected data sample 426 to generate the augmented biological dataset 432",
     [("t3", {"old": "combines the biological data samples", "new": "combines the quality-filtered biological data samples"}),
      ("t6", {"where": "[0060]"})]),
    ("dx6", M2, "denton", "[0061]", True,
     "Denton treats batch correction as a form of data augmentation applied directly to the student-modality "
     "representations, aimed at damping batch effects from varying experimental conditions that can add unwanted "
     "variability and hide real biological signal",
     [("t3", {"old": "the student-modality representations", "new": "the compressed student-modality representations"}),
      ("t7", {"old": "Denton treats", "new": "Shinde treats"})]),
    ("dx7", M2, "denton", "[0070]", False,
     "Denton discloses that the control sample centering model 550 centers the data samples around a control sample to "
     "mitigate batch effects",
     [("t2", {"old": "to mitigate batch effects", "new": "to eliminate all batch effects"}),
      ("t6", {"where": "[0072]"})]),
    ("dx8", M2, "denton", "[0090]", True,
     "Denton explains that at inference the student representations can be batch-corrected before entering the "
     "adapter, and because the adapter was trained on such augmented inputs it carries the teacher's distilled "
     "knowledge while screening out batch-specific noise",
     [("t5", {"old": "screening out batch-specific noise",
              "new": "screening out batch-specific noise, which allows it to run on lower-cost hardware"}),
      ("t4", {"old": "before entering the adapter", "new": "after leaving the adapter"})]),
    ("dx9", M2, "denton", "[0076]", False,
     "Denton discloses that, in some embodiments, the machine learning model 640 is an adapter, such as a mapping "
     "model for converting transcriptomic embeddings to a phenomic embedding space, and that the system adjusts "
     "parameters of the mapping model to reduce the measure of loss",
     [("t3", {"old": "is an adapter, such as", "new": "is a two-layer adapter, such as"}),
      ("t5", {"old": "to reduce the measure of loss", "new": "to reduce the measure of loss, in order to shorten training time"})]),
    ("dx10", M2, "denton", "[0105]", True,
     "Denton describes a tech-bio exploration system that can generate and access experimental results on things such "
     "as gene sequences, protein folding, protein-compound interactions, phenotypes caused by perturbations, and in "
     "vivo animal studies, and analyze them with machine learning to predict relationships that can improve treatments",
     [("t2", {"old": "analyze them with machine learning", "new": "analyze them exclusively with machine learning"}),
      ("t7", {"old": "Denton describes", "new": "Vladimirova describes"})]),
    # ---------------- Shinde (19658292): 10 good, 5 hard
    ("hx1", M2, "shinde", "[0045]", False,
     "Shinde discloses that, according to an embodiment, the QC extracts the real tissue regions of interest by "
     "excluding the artefacts, staining/sectioning errors, blurry and unwanted biological substances such as fatty "
     "tissue, small objects, and white background fatty regions",
     [("t3", {"old": "the real tissue regions of interest", "new": "the real tumour-rich tissue regions of interest"}),
      ("t7", {"old": "Shinde discloses", "new": "Denton discloses"})]),
    ("hx2", M2, "shinde", "[0051]", True,
     "Shinde describes a scanner that turns tissue biopsies containing cancer cells, including core needle samples "
     "taken with fine needle aspirates, into whole slide images",
     [("t5", {"old": "into whole slide images",
              "new": "into whole slide images, so that pathologists can review them remotely"}),
      ("t6", {"where": "[0050]"})]),
    ("hx3", M2, "shinde", "[0054]", False,
     "Shinde discloses that, according to an embodiment, the various parts of the image acquisition apparatus are "
     "connected over internet, which comprises communication networks such as WAN / LAN, devices such as gateways / "
     "routers / switches / bridges and communication protocols such as TCP/IP",
     [("t2", {"old": "are connected over internet", "new": "must always be connected over internet"}),
      ("t7", {"old": "Shinde discloses", "new": "Vladimirova discloses"})]),
    ("hx4", M2, "shinde", "[0070]", True,
     "Shinde notes that its method steps need not follow the order given, that some may run in parallel instead of "
     "one after another, and that different steps may be carried out by different computers on a network",
     [("t4", {"old": "that some may run in parallel instead of one after another",
              "new": "that none may run in parallel; all run one after another"}),
      ("t5", {"old": "by different computers on a network",
              "new": "by different computers on a network, to cut the processing time per slide"})]),
    ("hx5", M2, "shinde", "[0076]", False,
     "Shinde discloses three parallel encoding pathways: a Clinical Encoder processing Clinical Textual Data to "
     "generate Clinical Embeddings, a Slide Encoder processing features from the WSI processing pipeline to generate "
     "Slide Embeddings, and a Gene Encoder processing the Scout Gene Expressions to generate Gene Embeddings",
     [("t4", {"old": "three parallel encoding pathways", "new": "four parallel encoding pathways"}),
      ("t6", {"where": "[0077]"})]),
    ("hx6", M2, "shinde", "[0087]", True,
     "Shinde presents the SCOUT step as shrinking the gene expression data while keeping, and even sharpening, the "
     "signal that matters for cancer prognosis, which makes the later TRINITY AI tasks cheaper to compute and less "
     "noisy",
     [("t5", {"old": "cheaper to compute and less noisy",
              "new": "cheaper to compute and less noisy, so that the model can run on a hospital's existing hardware"}),
      ("t7", {"old": "Shinde presents", "new": "Denton presents"})]),
    ("hx7", M2, "shinde", "[0128]", False,
     "Shinde discloses that the clinical data comprises a combination of textual, ordinal, continuous and categorical "
     "variables that are numerically encoded in a manner that preserves the underlying distribution within each "
     "clinical variable, and that the resulting data serves as input to the clinical encoder",
     [("t3", {"old": "input to the clinical encoder", "new": "input to the transformer-based clinical encoder"}),
      ("t2", {"old": "serves as input to", "new": "serves as the only input to"})]),
    ("hx8", M2, "shinde", "[0129]", True,
     "Shinde stresses that the slide, gene-expression and clinical data are matched sample by sample, so that the "
     "embeddings from each modality describe the same biological sample, which it calls essential for contrastive "
     "learning to work",
     [("t2", {"old": "are matched sample by sample", "new": "must always be matched sample by sample in every case"}),
      ("t4", {"old": "describe the same biological sample", "new": "describe different biological samples"})]),
    ("hx9", M2, "shinde", "[0136]", False,
     "Shinde discloses that a diverse set of XGBoost models was trained with varying initialization seeds, and that "
     "models demonstrating strong discriminative capability (training AUC > 0.95) were selected for further evaluation",
     [("t3", {"old": "a diverse set of XGBoost models", "new": "a diverse set of GPU-trained XGBoost models"}),
      ("t7", {"old": "Shinde discloses", "new": "Vladimirova discloses"})]),
    ("hx10", M2, "shinde", "[0157]", True,
     "Shinde's system takes in whole slide images and pulls image features out of them with a convolutional neural "
     "network, a vision transformer, or some other foundation model",
     [("t5", {"old": "or some other foundation model",
              "new": "or some other foundation model, in order to avoid manual annotation by pathologists"}),
      ("t2", {"old": "a vision transformer, or some other foundation model",
              "new": "a vision transformer, and never any other kind of model"})]),
    # ---------------- Wang (18411942): 4 good, 2 hard; no other prior art in the matter, so no t7
    ("wx1", M3, "wang", "claim 2", False,
     "Claim 2 of Wang recites that the first blade contacts and is slidably connected to the fixed portion and the "
     "guiding element by different portions",
     [("t3", {"old": "the first blade contacts", "new": "the carbon-fiber first blade contacts"}),
      ("t4", {"old": "by different portions", "new": "by the same portion"})]),
    ("wx2", M3, "wang", "claim 3", True,
     "Wang's claim 3 has a protrusion on the fixed portion and a column on the guiding element, both reaching toward "
     "the first blade",
     [("t5", {"old": "both reaching toward the first blade",
              "new": "both reaching toward the first blade, so that the blade is held between them without play"}),
      ("t3", {"old": "a column on the guiding element", "new": "a steel column on the guiding element"})]),
    ("wx3", M3, "wang", "claim 12", False,
     "Claim 12 of Wang recites that the first blade comprises a first window edge at one side of it, the second blade "
     "comprises a second window edge at one side of it, and the two window edges are connected to each other to form "
     "a window",
     [("t2", {"old": "to form a window", "new": "to form a window in every position of the blades"}),  # replaces "must always be connected" (checker: a claim already requires it)
      ("t6", {"where": "claim 19"})]),
    ("wx4", M3, "wang", "claim 19", True,
     "Wang's claim 19 adds another first moving connecting portion, in which the second blade touches and slides on "
     "the fixed portion, and places the second moving connecting portion between the two first moving connecting "
     "portions",
     [("t2", {"old": "in which the second blade touches", "new": "in which only the second blade touches"}),
      ("t5", {"old": "between the two first moving connecting portions",
              "new": "between the two first moving connecting portions, to balance the forces on the blades"})]),
]

RULE_MADE = {"t2", "t4", "t6", "t7"}  # fixed-table word edit, passage swap or name swap (as in the pilot)
OPUS_WRITTEN = {"t3", "t5"}  # added words chosen freely by the item writer

ABSENT = [
    # ---------------- Vladimirova (19658292), full text ~79k characters
    ("vl-G01", M2, "vladimirova", "G", "a track saw rail with a chip strip", ["saw", "rail", "chip strip"]),
    ("vl-G02", M2, "vladimirova", "G", "a measuring bar locked in place by a wedge", ["wedge", "measuring bar"]),
    ("vl-G03", M2, "vladimirova", "G", "a flipstop that pivots up out of the way", ["flipstop", "flip stop", "pivot"]),
    ("vl-G04", M2, "vladimirova", "G", "an aperture blade with a trench", ["aperture", "blade", "trench"]),
    ("vl-G05", M2, "vladimirova", "G", "a T-slot that receives a retention nut", ["t-slot", "t slot", "retention"]),
    ("vl-G06", M2, "vladimirova", "G", "an InfoNCE contrastive loss", ["infonce", "contrastive"]),
    ("vl-G07", M2, "vladimirova", "G", "knowledge distillation from a teacher model to a student model",
     ["distillation", "teacher", "student"]),
    ("vl-G08", M2, "vladimirova", "G", "a voice-coil actuator that moves a lens", ["voice", "coil", "lens", "actuator"]),
    ("vl-G09", M2, "vladimirova", "G", "a Belleville washer providing friction in a pivot", ["belleville", "washer"]),
    ("vl-G10", M2, "vladimirova", "G", "a phenomic image of a cell exposed to a gene knockout perturbation",
     ["phenomic", "knockout", "perturbation"]),
    ("vl-a1-01", M2, "vladimirova", "a1", "a multilayer neural network with an input layer, a middle layer and an output "
     "layer", "an input layer 472 , a middle layer 474 , and an output layer 476"),
    ("vl-a1-02", M2, "vladimirova", "a1", "a long short-term memory (LSTM) network", "long short-term memory (LSTM)"),
    ("vl-a1-03", M2, "vladimirova", "a1", "a bias added to the scaled outputs", "a bias can also be added the scaled outputs"),
    ("vl-a1-04", M2, "vladimirova", "a1", "a Kaplan-Meier (K-M) analysis", "Kaplan-Meier (K-M) analysis"),
    ("vl-a1-05", M2, "vladimirova", "a1", "cross-validation performed on the feature vectors",
     "cross-validation, can also be performed to the feature vectors"),
    ("vl-a1-06", M2, "vladimirova", "a1", "a pre-determined period during which recurrence or progression of the ovarian "
     "cancer is assessed", "during a pre-determined period"),
    ("vl-a1-07", M2, "vladimirova", "a1", "the presence or absence of an antibody molecule in a patient",
     "presence or absence of an antibody molecule in a patient"),
    ("vl-a2-01", M2, "vladimirova", "a2", "estimating, before therapy begins, whether a patient will respond to or resist "
     "a planned drug", ["[0028]"]),
    ("vl-a2-02", M2, "vladimirova", "a2", "using a picture of the patient's original tumour, together with molecular "
     "measurements, to forecast sensitivity to a platinum drug", ["[0034]"]),
    ("vl-a2-03", M2, "vladimirova", "a2", "multiplying each input vector by a learned coefficient that sets how strongly "
     "it sways the final output", ["[0051]"]),
    ("vl-a2-04", M2, "vladimirova", "a2", "picking out the input features that are most strongly correlated with each "
     "other", ["[0063]"]),
    ("vl-a2-05", M2, "vladimirova", "a2", "keeping only the patients for whom both genomic and image features are "
     "available, so that each has a complete feature table", ["[0074]"]),
    ("vl-a2-06", M2, "vladimirova", "a2", "forecasting a lung cancer patient's survival under immune therapy and, "
     "separately, under chemotherapy", ["claim 6"]),
    ("vl-a2-07", M2, "vladimirova", "a2", "tuning the network's weights so that its outputs agree as closely as possible "
     "with the known responder and non-responder labels", ["[0059]"]),
    ("vl-a3-01", M2, "vladimirova", "a3", "grouping patients by where they fall on two correlated features and predicting "
     "each patient's survival under alternative therapies from the statistics of the patient's group",
     ["[0063]", "[0064]", "[0065]"]),
    ("vl-a3-02", M2, "vladimirova", "a3", "declining to recommend either of two therapies when the patient's group shows "
     "little survival difference between them", ["[0066]"]),
    ("vl-a3-03", M2, "vladimirova", "a3", "prompting a clinician to give a platinum drug when the predicted chance of "
     "sensitivity is above a cutoff", ["claim 4"]),
    ("vl-a3-04", M2, "vladimirova", "a3", "using lymphocyte density seen in tissue images together with T cell marker "
     "gene expression to stratify patients between immunotherapy and chemotherapy", ["[0096]", "[0098]"]),
    ("vl-a3-05", M2, "vladimirova", "a3", "a two-stage pipeline in which one learned model turns H&E slides into features "
     "that a second learned model combines with gene expression data", ["claim 10", "claim 1"]),
    ("vl-a3-06", M2, "vladimirova", "a3", "tracing out an ROC curve by sweeping the classifier's decision threshold",
     ["[0088]"]),
    # ---------------- Denton (19658292), full text ~111k characters
    ("de-G01", M2, "denton", "G", "a track saw rail", ["saw", "rail"]),
    ("de-G02", M2, "denton", "G", "a wedge-operated clamp on a measuring bar", ["wedge", "clamp", "measuring bar"]),
    ("de-G03", M2, "denton", "G", "a flipstop abutting the edge of a work piece", ["flipstop", "flip stop", "work piece"]),
    ("de-G04", M2, "denton", "G", "a shutter blade that slides along a fixed portion", ["shutter", "blade"]),
    ("de-G05", M2, "denton", "G", "a lens module with a protective structure around its bottom opening",
     ["lens", "protective structure", "bottom opening"]),
    ("de-G06", M2, "denton", "G", "a Belleville washer", ["belleville", "washer"]),
    ("de-G07", M2, "denton", "G", "a hazard ratio from a Kaplan-Meier survival analysis", ["hazard", "kaplan", "survival"]),
    ("de-G08", M2, "denton", "G", "an ovarian cancer patient's response to platinum chemotherapy",
     ["ovarian", "platinum", "chemotherap"]),
    ("de-G09", M2, "denton", "G", "a microtome that cuts paraffin-embedded tissue sections", ["microtome", "paraffin"]),
    ("de-G10", M2, "denton", "G", "a whole slide image of an H&E-stained tumour biopsy",
     ["whole slide", "tumour", "tumor", "biopsy", "h&e", "hematoxylin"]),
    ("de-a1-01", M2, "denton", "a1", "a temperature hyperparameter in the loss function", "temperature hyperparameter"),
    ("de-a1-02", M2, "denton", "a1", "pretrained and frozen unimodal encoders", "pretrained and frozen unimodal encoders"),
    ("de-a1-03", M2, "denton", "a1", "a typical variation normalization model", "typical variation normalization model"),
    ("de-a1-04", M2, "denton", "a1", "invivomic data", "invivomic data"),
    ("de-a1-05", M2, "denton", "a1", "an augmented biological dataset generated with batch correction techniques",
     "generating an augmented biological dataset utilizing batch correction techniques"),
    ("de-a1-06", M2, "denton", "a1", "complex drug discovery pipelines", "complex drug discovery pipelines"),
    ("de-a1-07", M2, "denton", "a1", "a mapping model trained via knowledge distillation",
     "a mapping model is trained via knowledge distillation"),
    ("de-a2-01", M2, "denton", "a2", "a contrastive, softmax-style loss computed over cosine similarities between "
     "embeddings across a batch", ["[0054]"]),
    ("de-a2-02", M2, "denton", "a2", "passing an RNA-based embedding through an adapter to obtain a vector in the "
     "image-based feature space that still keeps its RNA meaning", ["[0046]"]),
    ("de-a2-03", M2, "denton", "a2", "whitening embeddings using the principal components of the untreated control "
     "samples", ["[0069]"]),
    ("de-a2-04", M2, "denton", "a2", "computing RNA-profile embeddings for a second group of cells treated with the same "
     "perturbations", ["[0081]"]),
    ("de-a2-05", M2, "denton", "a2", "changing the adapter's weights from one training round to the next so that its "
     "error shrinks", ["[0088]"]),
    ("de-a2-06", M2, "denton", "a2", "system components that talk to each other over a network or directly", ["[0116]"]),
    ("de-a2-07", M2, "denton", "a2", "producing image-based embeddings from pictures of cells that have been perturbed",
     ["[0080]"]),
    ("de-a3-01", M2, "denton", "a3", "applying several different batch-correction methods to the same dataset to multiply "
     "the samples available for training", ["[0062]", "[0063]"]),
    ("de-a3-02", M2, "denton", "a3", "combining batch-correction data augmentation with teacher-student knowledge "
     "transfer when training the adapter", ["[0078]", "[0079]"]),
    ("de-a3-03", M2, "denton", "a3", "correcting the teacher's image embeddings for batch effects before the adapter's "
     "outputs are compared with them in training", ["[0083]", "[0088]"]),
    ("de-a3-04", M2, "denton", "a3", "showing by experiment that the approach performs better than existing systems",
     ["[0091]"]),
    ("de-a3-05", M2, "denton", "a3", "learning a mapping for one modality while keeping the encoders of both modalities "
     "fixed, because few paired samples are available", ["[0052]"]),
    ("de-a3-06", M2, "denton", "a3", "making RNA measurements of perturbed cells comparable with cell-image measurements "
     "by moving them into one shared feature space", ["[0040]", "[0046]"]),
    # ---------------- Strempke (19082775), full text ~108k characters
    ("st-G01", M1, "strempke", "G", "a gene expression profile predicted from a stained tissue image",
     ["gene expression", "genes", "tissue", "stained"]),
    ("st-G02", M1, "strempke", "G", "a convolutional neural network that extracts features from an image",
     ["neural", "convolution"]),
    ("st-G03", M1, "strempke", "G", "a hazard ratio from a survival analysis of a patient cohort",
     ["hazard", "survival", "cohort", "patient"]),
    ("st-G04", M1, "strempke", "G", "a batch correction applied to transcriptomic embeddings",
     ["batch", "transcript", "embedding"]),
    ("st-G05", M1, "strempke", "G", "an aperture unit with a shutter leaf driven by a rotating guide member",
     ["aperture", "shutter"]),
    ("st-G06", M1, "strempke", "G", "an electromagnetic voice-coil actuator", ["voice-coil", "voice coil", "coil", "electromagnet"]),
    ("st-G07", M1, "strempke", "G", "a whole slide image of a tumour biopsy", ["slide image", "tumour", "tumor", "biopsy"]),
    ("st-G08", M1, "strempke", "G", "an ensemble of XGBoost classifiers trained with different random seeds",
     ["xgboost", "classifier", "seed"]),
    ("st-G09", M1, "strempke", "G", "a contrastive loss that aligns embeddings of different data modalities",
     ["contrastive", "embedding", "modalit"]),
    ("st-G10", M1, "strempke", "G", "a platinum chemotherapy given to an ovarian cancer patient",
     ["platinum", "chemotherap", "ovarian", "cancer"]),
    ("st-a1-01", M1, "strempke", "a1", "a wedge whose lower end is wider than its upper end",
     "the lower end 160 of wedge 156 is wider than the upper end 158"),
    ("st-a1-02", M1, "strempke", "a1", "a measuring bar with measuring indicia on its upper surface",
     "the upper surface 100 of measuring bar 20 includes measuring indicia 108"),
    ("st-a1-03", M1, "strempke", "a1", "a pair of opposing arms, one on each side of the measuring bar",
     "a pair of opposing arms 152 , one positioned on each side 104 of measuring bar 20"),
    ("st-a1-04", M1, "strempke", "a1", "a calibration member that is an adjustable lens",
     "the calibration member is an adjustable lens"),
    ("st-a1-05", M1, "strempke", "a1", "structural features that provide relief for wood chips and other debris",
     "relief for the inevitable wood chips and other debris"),
    ("st-a1-06", M1, "strempke", "a1", "a reference point that is a colored line extending across the second section",
     "reference point 140 is a colored (red, blue, white, black or otherwise) line"),
    ("st-a1-07", M1, "strempke", "a1", "an electronic readout of the measurement", "an electronic readout of the measurement"),
    ("st-a2-01", M1, "strempke", "a2", "a gauge body that is pinched narrow in the middle and wider at both ends, giving "
     "a bone-like outline seen from above", ["[0104]"]),
    ("st-a2-02", M1, "strempke", "a2", "flat inner edges that keep a square nut turned the right way so that it fits into "
     "the rail's channel", ["[0113]"]),
    ("st-a2-03", M1, "strempke", "a2", "a curved see-through window over the scale that makes the markings look larger",
     ["[0131]"]),
    ("st-a2-04", M1, "strempke", "a2", "a height-adjustable foot at the back of the gauge body that keeps it level "
     "whatever the thickness of the board", ["[0146]", "[0148]"]),
    ("st-a2-05", M1, "strempke", "a2", "inch graduations along one face of the bar and centimetre graduations along the "
     "other", ["[0117]"]),
    ("st-a2-06", M1, "strempke", "a2", "knobs that, when turned, pull nuts up against the narrow part of the rail's "
     "channel so that friction holds the gauge body in place", ["[0155]"]),
    ("st-a2-07", M1, "strempke", "a2", "a gauge whose flat front underside lies parallel to the rail's underside, so "
     "that both rest flat on the board", ["[0101]"]),
    ("st-a3-01", M1, "strempke", "a3", "holding a chosen cut width fixed so that several pieces can be ripped to the same "
     "width", ["[0137]"]),
    ("st-a3-02", M1, "strempke", "a3", "fitting the gauge bodies onto, and taking them off, the rail at any point along "
     "it without sliding them in from the rail's end", ["[0166]", "[0169]"]),
    ("st-a3-03", M1, "strempke", "a3", "fine-tuning the scale so that its readings match the actual width cut from the "
     "board", ["claim 9", "[0125]"]),
    ("st-a3-04", M1, "strempke", "a3", "measuring off strips so narrow that the bar's front end has to pass under the "
     "rail", ["[0122]", "[0119]"]),
    ("st-a3-05", M1, "strempke", "a3", "a gauge body that slides along the channel on the rail's non-cutting side until it "
     "reaches the chosen position", ["[0154]", "[0107]"]),
    ("st-a3-06", M1, "strempke", "a3", "a guide rail that could equally steer a router or a jigsaw instead of a circular "
     "saw", ["[0093]"]),
]
