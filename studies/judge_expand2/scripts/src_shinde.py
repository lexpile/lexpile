"""Shinde items for the second supports set (matter real_19658292; other prior art Vladimirova, Denton). Hand-written by
an Opus sub-session, 8 Dec 2026, from work/ref_shinde.txt, following work/writer_brief.txt. All source passages and all
t6 shown passages are ones neither the pilot nor the first set used. Shinde repeats itself across description, numbered
Examples and claims, so no t6 shown passage is a twin of its source; t2 on Examples adds exclusivity or universality,
never a bare "must" on a recited element. No fault is only a dropped qualifier.

SUPPORTS: hz1..hz22, ids, hard flags and fault-type triples as plan_layout.py gives for src_shinde.
"""

MATTER = "real_19658292"

SUPPORTS = [
    ("hz1", MATTER, "shinde", "[0003]", True,
     "Shinde explains that examining stained tissue slides such as H&E slides is still the benchmark for cancer "
     "diagnosis and prognosis, whereas genomic tests needing sequencing or specialized assays are expensive, slow "
     "and not available everywhere",
     [("t2", {"old": "is still the benchmark", "new": "is still the only accepted benchmark"}),
      ("t4", {"old": "are expensive, slow", "new": "are inexpensive, slow"}),
      ("t6", {"where": "[0005]"})]),

    ("hz2", MATTER, "shinde", "[0005]", True,
     "Shinde faults prior whole-slide-image machine learning (used for tumor classification, mutation detection and "
     "survival prediction) as mostly targeting direct phenotypic outputs, with no way to infer broad genomic profiles "
     "or predict responses to specific cancer treatments unless extensive treatment-specific data are available",
     [("t3", {"old": "extensive treatment-specific data",
              "new": "extensive, manually annotated treatment-specific data"}),
      ("t5", {"old": "mutation detection and survival prediction)",
              "new": "mutation detection and survival prediction, in order to replace pathologist review)"}),
      ("t7", {"old": "Shinde faults", "new": "Vladimirova faults"})]),

    ("hz3", MATTER, "shinde", "[0009]", False,
     "Shinde discloses a method for performing a task related to precision oncology comprising extracting the "
     "morphological and architectural features from the standard hematoxylin and eosin stained whole slide image of "
     "the biopsy tissue of the patient, extracting the features relevant to the task, and transferring that "
     "information to a trained TRINITY AI model and process that processes it and generates the output",
     [("t2", {"old": "of the biopsy tissue of the patient",
              "new": "of the biopsy tissue of the patient, never from a slide with any other stain"}),
      ("t5", {"old": "generates the output", "new": "generates the output in order to avoid costly genomic sequencing"}),
      ("t7", {"old": "Shinde discloses", "new": "Denton discloses"})]),

    ("hz4", MATTER, "shinde", "[0010]", False,
     "Shinde discloses that, for a given precision oncology task, a final prediction report is generated along with "
     "a relevant biomarker score indicating the predicted refined gene expression profile of a subset of genes",
     [("t3", {"old": "a final prediction report", "new": "a final color-coded prediction report"}),
      ("t4", {"old": "a subset of genes", "new": "the full set of genes"}),
      ("t6", {"where": "[0011]"})]),

    ("hz5", MATTER, "shinde", "[0011]", True,
     "Shinde lists, as non-exhaustive examples of precision oncology tasks, predicting how a patient will respond to "
     "treatment, picking the best therapy, treating the patient accordingly, ranking patients for clinical-trial "
     "eligibility, designing trials around probable responders, and tracking treatment response over time",
     [("t2", {"old": "as non-exhaustive examples of precision oncology tasks",
              "new": "as the complete and exclusive set of precision oncology tasks"}),
      ("t4", {"old": "around probable responders", "new": "around probable non-responders"}),
      ("t6", {"where": "[0037]"})]),

    ("hz6", MATTER, "shinde", "[0016]", True,
     "Among the clinical information Shinde feeds in are patient demographics, lifestyle and family history, comorbid "
     "conditions, earlier treatments, biomarker readings, tumor characteristics and numerical features pulled from "
     "pathology reports, the list being open-ended",
     [("t3", {"old": "biomarker readings", "new": "serum biomarker readings"}),
      ("t5", {"old": "earlier treatments,", "new": "earlier treatments recorded so that drug interactions can be flagged,"}),
      ("t7", {"old": "Shinde feeds", "new": "Vladimirova feeds"})]),

    ("hz7", MATTER, "shinde", "[0017]", False,
     "Shinde discloses that the Whole Slide Image input is converted into relevant features using one or more feature "
     "extraction architectures, which may include convolutional neural networks, vision transformers, or other "
     "foundation models",
     [("t2", {"old": "which may include", "new": "which are limited exclusively to"}),
      ("t5", {"old": "converted into relevant features",
              "new": "converted into relevant features to reduce storage requirements"}),
      ("t7", {"old": "Shinde discloses", "new": "Denton discloses"})]),

    ("hz8", MATTER, "shinde", "[0030]", False,
     "Shinde discloses that the WSI encoder model and process is configured to receive histopathological whole slide "
     "image features and produce a WSI embedding vector of predetermined dimensionality, may utilize convolutional "
     "neural networks, ResNet-based models, or vision transformers, and may incorporate attention-based approaches for "
     "processing multiple regions of interest within the image",
     [("t3", {"old": "ResNet-based models", "new": "ImageNet-pretrained ResNet-based models"}),
      ("t4", {"old": "multiple regions of interest", "new": "a single region of interest"}),
      ("t6", {"where": "[0017]"})]),

    ("hz9", MATTER, "shinde", "[0072]", True,
     "Shinde's FIG. 1 schematic splits the TRINITY AI system into five areas bounded by dashed lines (WSI processing, "
     "TRANSCRIPT, SCOUT, encoders and contrastive learning) and shows how data moves between the connected components",
     [("t2", {"old": "splits the TRINITY AI system into five areas",
              "new": "shows that every TRINITY AI system is necessarily split into five areas"}),
      ("t4", {"old": "five areas", "new": "six areas"}),
      ("t6", {"where": "[0079]"})]),

    ("hz10", MATTER, "shinde", "[0075]", True,
     "According to Shinde, the right-hand SCOUT part of the figure shows gene selection and dimensionality reduction, "
     "in which the SCOUT model refines the TRANSCRIPT gene expressions into Scout Gene Expressions that carry more "
     "predictive value",
     [("t3", {"old": "refines the TRANSCRIPT gene expressions",
              "new": "refines the normalized TRANSCRIPT gene expressions"}),
      ("t5", {"old": "that carry more predictive value",
              "new": "that carry more predictive value, in order to shorten model training"}),
      ("t7", {"old": "According to Shinde", "new": "According to Denton"})]),

    ("hz11", MATTER, "shinde", "[0079]", False,
     "Shinde discloses that FIG. 2 illustrates a schematic block diagram of the TRANSCRIPT model and process, depicting "
     "the computational pipeline for predicting gene expression profiles from histopathological images, and comprises "
     "two main sections demarcated by dashed lines: WSI PROCESSING and TRANSCRIPT PREDICTION",
     [("t2", {"old": "from histopathological images,",
              "new": "from histopathological images alone, with no other input ever used,"}),
      ("t5", {"old": "depicting the computational pipeline",
              "new": "depicting the computational pipeline, built to eliminate RNA sequencing costs,"}),
      ("t7", {"old": "Shinde discloses", "new": "Vladimirova discloses"})]),

    ("hz12", MATTER, "shinde", "[0080]", False,
     "Shinde discloses that the WSI PROCESSING section begins with raw WSI input directed to a Tile Extractor Module "
     "that segments the whole slide image into discrete tiles, which then proceed to a Feature Extractor Module that "
     "generates histopathological features represented as a Feature output",
     [("t3", {"old": "into discrete tiles", "new": "into discrete square tiles"}),
      ("t4", {"old": "segments the whole slide image into discrete tiles",
              "new": "merges discrete tiles into the whole slide image"}),
      ("t6", {"where": "[0091]"})]),

    ("hz13", MATTER, "shinde", "[0085]", True,
     "Shinde's figure places, inside a dashed box called the Gene Selection Framework, two side-by-side selection "
     "methods, differential expression analysis and genetic model selection, which complement each other and operate "
     "together to find the genes that best predict particular clinical outcomes",
     [("t2", {"old": "two side-by-side selection methods",
              "new": "only two side-by-side selection methods, and never any other"}),
      ("t4", {"old": "operate together", "new": "operate independently of each other"}),
      ("t6", {"where": "[0075]"})]),

    ("hz14", MATTER, "shinde", "[0091]", True,
     "Shinde builds its Tile Extraction Module to run in parallel and to pull tiles out carefully according to both "
     "the physical and the digital properties of the whole slide image",
     [("t3", {"old": "to run in parallel", "new": "to run in parallel on GPUs"}),
      ("t5", {"old": "properties of the whole slide image",
              "new": "properties of the whole slide image, so that scanning time is reduced"}),
      ("t7", {"old": "Shinde builds", "new": "Denton builds"})]),

    ("hz15", MATTER, "shinde", "[0123]", False,
     "Shinde discloses that the contrastively trained embeddings from the TRINITY AI model and process are utilized in "
     "downstream processing, for example, post contrastive training, embeddings from any of the three modalities can "
     "be utilized as feature inputs for downstream predictive tasks",
     [("t2", {"old": "embeddings from any of the three modalities can be utilized",
              "new": "embeddings from all three modalities must always be utilized together"}),
      ("t5", {"old": "downstream predictive tasks",
              "new": "downstream predictive tasks, in order to avoid retraining the encoders"}),
      ("t7", {"old": "Shinde discloses", "new": "Vladimirova discloses"})]),

    ("hz16", MATTER, "shinde", "[0135]", False,
     "Shinde discloses that, apart from the resultant values, a predictive certainty score is also given out to "
     "enhance interpretability and transparency of the prediction",
     [("t3", {"old": "a predictive certainty score", "new": "a percentage-based predictive certainty score"}),
      ("t4", {"old": "apart from the resultant values", "new": "instead of the resultant values"}),
      ("t6", {"where": "[0148]"})]),

    ("hz17", MATTER, "shinde", "[0152]", True,
     "Shinde's FIG. 8 colors a UMAP embedding by the proliferation marker MKI 67 and shows the TRINITY AI embeddings "
     "forming local pockets of high MKI 67 expression, which Shinde reads as biologically meaningful variation in how "
     "fast tumors proliferate",
     [("t2", {"old": "which Shinde reads as", "new": "which Shinde says can only be explained as"}),
      ("t4", {"old": "pockets of high MKI 67", "new": "pockets of low MKI 67"}),
      ("t6", {"where": "[0062]"})]),

    ("hz18", MATTER, "shinde", "[0161]", True,
     "At step 1250 of Shinde's process, the clinical, slide and gene vector embeddings that were generated are fed "
     "into a contrastive module containing a machine learning model",
     [("t3", {"old": "a machine learning model", "new": "a transformer-based machine learning model"}),
      ("t5", {"old": "containing a machine learning model",
              "new": "containing a machine learning model so that the three modalities can be fused into one diagnosis"}),
      ("t7", {"old": "Shinde's process", "new": "Denton's process"})]),

    ("hz19", MATTER, "shinde", "[0170]", False,
     "Shinde discloses that the transcript module comprises a machine learning model trained by providing a training "
     "dataset of paired histopathological images and corresponding bulk RNA-seq data from the same tissue samples, "
     "preprocessing the histopathological images through normalization, quality control, and patch extraction, "
     "preprocessing the RNA-seq data through normalization and batch correction, and training the model to minimize "
     "the difference between predicted gene expression values and actual gene expression values measured by bulk "
     "RNA-seq",
     [("t2", {"old": "dataset of paired histopathological images and corresponding bulk RNA-seq data",
              "new": "dataset of only paired histopathological images and corresponding bulk RNA-seq data, with no "
                     "other data type ever included"}),
      ("t5", {"old": "and patch extraction",
              "new": "and patch extraction, so that the model can run on a laptop"}),
      ("t7", {"old": "Shinde discloses", "new": "Vladimirova discloses"})]),

    ("hz20", MATTER, "shinde", "[0172]", False,
     "Shinde discloses that the scout module is configured to receive a comprehensive gene expression profile "
     "comprising thousands of predicted genes from the transcript module, implement multiple selection approaches "
     "including differential gene expression analysis and genetic model and process-based selection, identify a "
     "reduced subset of genes with optimal predictive value for specific clinical outcomes, and output a refined gene "
     "expression profile",
     [("t3", {"old": "multiple selection approaches", "new": "multiple unsupervised selection approaches"}),
      ("t4", {"old": "thousands of predicted genes", "new": "dozens of predicted genes"}),
      ("t6", {"where": "[0171]"})]),

    ("hz21", MATTER, "shinde", "[0173]", False,
     "Shinde discloses extracting pixels in the WSI images of the real tissue regions of interest by excluding "
     "artefacts, staining/sectioning errors, blurry and unwanted biological substances such as fatty tissue, small "
     "objects, and white background fatty regions",
     [("t2", {"old": "Shinde discloses extracting pixels",
              "new": "Shinde discloses that every embodiment extracts pixels"}),
      ("t4", {"old": "by excluding artefacts", "new": "by including artefacts"}),
      ("t6", {"where": "[0174]"})]),

    ("hz22", MATTER, "shinde", "[0188]", True,
     "Shinde says the apparatus that carries out its operations can be purpose-built, or can be a general-purpose "
     "computer that a stored program selectively activates or reconfigures, with the program kept on a "
     "computer-readable medium such as floppy, optical or magneto-optical disks, CD-ROMs, ROMs, RAMs, EPROMs, EEPROMs, "
     "or magnetic or optical cards",
     [("t3", {"old": "a general-purpose computer", "new": "a general-purpose cloud-hosted computer"}),
      ("t5", {"old": "can be purpose-built", "new": "can be purpose-built to meet hospital regulatory requirements"}),
      ("t7", {"old": "Shinde says", "new": "Denton says"})]),
]
