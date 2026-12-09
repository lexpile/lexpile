"""Second-set supports items on Vladimirova (matter real_19658292), vz1..vz18.
Same construction as judge_expand/scripts/items_src.py: t2 added strength, t3 added attribute, t4 changed quantity /
numeral / relation, t5 added purpose or reason, t6 the statement shown with another passage of Vladimirova that does
not say it, t7 the statement attributed to another prior-art reference of the matter (Denton or Shinde). No fault is
only a dropped qualifier. Statements carry no trailing period. Every source and t6 passage is one the pilot and the
first set did not use. Truth is by construction: every item was read against the passage named.
"""

M2 = "real_19658292"

SUPPORTS = [
    ("vz1", M2, "vladimirova", "[0021]", True,
     "Vladimirova teaches that, in supervised examples, its model may learn from labelled molecular and biopsy image "
     "data of many patients, split into one group sensitive to a drug treatment and another group resistant to it, "
     "with the parameters set during training to maximize the likelihood of a correct prediction",
     [("t2", {"old": "of many patients", "new": "of all patients who have ever received the drug treatment"}),
      ("t4", {"old": "to maximize the likelihood", "new": "to minimize the likelihood"}),
      ("t6", {"where": "[0022]"})]),
    ("vz2", M2, "vladimirova", "[0022]", True,
     "Vladimirova describes an unsupervised variant in which molecular and image features that track each other "
     "closely are found, patients are sorted into groups by the values of those features, and a new patient is "
     "predicted from the treatment outcomes of the cohort whose group that patient's features fall into",
     [("t3", {"old": "a new patient", "new": "a new ovarian cancer patient"}),
      ("t5", {"old": "are found", "new": "are found, to save computing time"}),
      ("t7", {"old": "Vladimirova describes", "new": "Denton describes"})]),
    ("vz3", M2, "vladimirova", "[0023]", False,
     "Vladimirova states that with embodiments of the present disclosure, prediction of a patient's response to "
     "treatment can be made more accurately and earlier in the patient journey, and a corrective action, such as "
     "consideration of additional therapeutic options, available clinical trials, etc., can also be performed earlier",
     [("t2", {"old": "prediction of a patient's response to treatment",
              "new": "prediction of every patient's response to every treatment"}),
      ("t5", {"old": "earlier in the patient journey",
              "new": "earlier in the patient journey, so that hospitals can cut treatment costs"}),
      ("t7", {"old": "Vladimirova states", "new": "Shinde states"})]),
    ("vz4", M2, "vladimirova", "[0050]", False,
     "Vladimirova discloses that neural network 470 may include multiple neural network layers including an input "
     "layer 472, a middle layer 474, and an output layer 476, each neural network layer including a plurality of "
     "processing nodes, with each processing node configured to perform operations representing a neuron operation",
     [("t3", {"old": "a middle layer 474", "new": "a convolutional middle layer 474"}),
      ("t4", {"old": "a plurality of processing nodes", "new": "a single processing node"}),
      ("t6", {"where": "[0052]"})]),
    ("vz5", M2, "vladimirova", "[0071]", True,
     "Vladimirova explains that part of its image model, such as the first stage, can come already trained from "
     "another source, for instance from training aimed at a different image-recognition task, rather than being "
     "trained by the configuration module",
     [("t2", {"old": "part of its image model, such as the first stage,",
              "new": "every part of its image model, not just the first stage,"}),
      ("t4", {"old": "rather than being trained", "new": "after first being trained"}),
      ("t6", {"where": "[0069]"})]),
    ("vz6", M2, "vladimirova", "[0079]", True,
     "Vladimirova's method 600 covers clinical predictions such as forecasting how a patient will respond to treatment "
     "of a disease or how likely the patient is to have that disease, and in some embodiments it forecasts whether an "
     "ovarian cancer patient will resist or respond to platinum drug treatment",
     [("t3", {"old": "platinum drug treatment", "new": "intravenous platinum drug treatment"}),
      ("t5", {"old": "covers clinical predictions",
              "new": "covers, in order to reduce unnecessary chemotherapy, clinical predictions"}),
      ("t7", {"old": "Vladimirova's method 600", "new": "Denton's method 600"})]),
    ("vz7", M2, "vladimirova", "[0082]", False,
     "Vladimirova discloses that at operation 606, prediction engine 330 may process, using a machine learning model, "
     "the molecular data and the biopsy image data to perform a clinical prediction, and that the machine learning "
     "model can include a neural network model or a machine learning model based on linear regression",
     [("t2", {"old": "can include a neural network model or a machine learning model based on linear regression",
              "new": "can include only a neural network model or a machine learning model based on linear regression, "
                     "and no other kind of model"}),
      ("t5", {"old": "to perform a clinical prediction",
              "new": "to perform a clinical prediction, so as to reduce the workload of pathologists"}),
      ("t7", {"old": "Vladimirova discloses", "new": "Shinde discloses"})]),
    ("vz8", M2, "vladimirova", "[0095]", False,
     "Vladimirova reports that, among the group of lung cancer patients who were the subject of the experiment, "
     "feature vectors representing lymphocytic cell density and feature vectors representing gene expressions of T "
     "cell markers CD8A, TNF, CD4, EOMES, CTLA4, ICOS, CXCL10, and CD274 were found to have the highest correlation",
     [("t3", {"old": "lung cancer patients", "new": "non-small-cell lung cancer patients"}),
      ("t4", {"old": "the highest correlation", "new": "the lowest correlation"}),
      ("t6", {"where": "[0092]"})]),
    ("vz9", M2, "vladimirova", "[0039]", True,
     "Vladimirova explains that its prediction engine may rely on a machine learning model with parameters that turn "
     "a patient's combined molecular and biopsy image features into a score for how likely that patient is to resist, "
     "or respond to, a drug treatment",
     [("t2", {"old": "biopsy image features into", "new": "biopsy image features, and no other data of any kind, into"}),
      ("t4", {"old": "combined molecular and biopsy image features",
              "new": "molecular features alone, with no biopsy image features,"}),
      ("t6", {"where": "[0055]"})]),
    ("vz10", M2, "vladimirova", "claim 3", True,
     "Vladimirova claims that an ovarian cancer patient counts as resistant to platinum treatment when the cancer "
     "comes back or advances within a set period, and as sensitive when it neither comes back nor advances within "
     "that period",
     [("t3", {"old": "platinum treatment", "new": "high-dose platinum treatment"}),
      ("t5", {"old": "within a set period", "new": "within a set period, because early relapse signals poor survival"}),
      ("t7", {"old": "Vladimirova claims", "new": "Shinde claims"})]),
    ("vz11", M2, "vladimirova", "[0060]", False,
     "Vladimirova discloses that upon training the machine learning model, the feature vectors of a patient's "
     "molecular data and biopsy image data, of the same modals as the labelled multi-modal data, can be input to the "
     "machine learning model to generate a prediction",
     [("t2", {"old": "to generate a prediction", "new": "to generate a prediction that is always correct"}),
      ("t5", {"old": "can be input to the machine learning model",
              "new": "can be input to the machine learning model, in order to select a chemotherapy dose,"}),
      ("t7", {"old": "Vladimirova discloses", "new": "Denton discloses"})]),
    ("vz12", M2, "vladimirova", "[0027]", False,
     "Vladimirova discloses that FIG. 2 illustrates a chart 200 illustrating an improved method of prediction of "
     "platinum drug treatment response, and performing a treatment based on the prediction, in which a patient 201 is "
     "diagnosed to have a cancer, such as ovarian cancer or lung cancer, at time T0",
     [("t3", {"old": "a patient 201", "new": "an elderly patient 201"}),
      ("t4", {"old": "at time T0", "new": "at time T3"}),
      ("t6", {"where": "[0010]"})]),
    ("vz13", M2, "vladimirova", "abstract", True,
     "Vladimirova summarizes a method that takes a patient's molecular data, which include at least gene expressions, "
     "together with the patient's biopsy images, runs both through a machine learning model that was built or "
     "refreshed using the same two kinds of data from many patients, predicts how the patient will respond to a "
     "treatment, and outputs that prediction",
     [("t2", {"old": "a method that takes", "new": "a method that, in every embodiment, takes"}),
      ("t4", {"old": "from many patients", "new": "from one single other patient"}),
      ("t6", {"where": "[0006]"})]),
    ("vz14", M2, "vladimirova", "claim 16", True,
     "Vladimirova claims taking, from each of the sensitive and the resistant groups of ovarian cancer patients, "
     "molecular data and biopsy image data that come from the same subset of patients within that group, and training "
     "its model on those four subsets",
     [("t3", {"old": "biopsy image data", "new": "high-resolution biopsy image data"}),
      ("t5", {"old": "on those four subsets",
              "new": "on those four subsets, so that the sensitive and resistant classes are balanced"}),
      ("t7", {"old": "Vladimirova claims", "new": "Denton claims"})]),
    ("vz15", M2, "vladimirova", "[0018]", False,
     "Vladimirova discloses that multimodal clinical data, such as molecular data and biopsy image data of a patient "
     "having a disease to be treated, can be collected and processed using a machine learning model to perform a "
     "clinical prediction of the patient's response to a treatment, and that numerical feature vectors can be "
     "generated to represent the molecular data based on a mapping between the molecular data and pre-determined codes",
     [("t2", {"old": "based on a mapping between the molecular data and pre-determined codes",
              "new": "based only on a mapping between the molecular data and pre-determined codes, never on any other "
                     "encoding"}),
      ("t5", {"old": "can be collected", "new": "can be collected, in order to build a patient registry,"}),
      ("t7", {"old": "Vladimirova discloses", "new": "Shinde discloses"})]),
    ("vz16", M2, "vladimirova", "[0052]", False,
     "Vladimirova discloses that in Equation 2, W1i×xi represents a scaling of a particular feature vector with the "
     "associated weight, that the sum may also represent a dot-product between the feature vectors and a weight "
     "vector, and that in some examples a bias can also be added to the scaled outputs to generate the intermediate "
     "output",
     [("t3", {"old": "a particular feature vector", "new": "a particular normalized feature vector"}),
      ("t4", {"old": "a bias can also be added to the scaled outputs",
              "new": "a bias can also be multiplied with the scaled outputs"}),
      ("t6", {"where": "[0050]"})]),
    ("vz17", M2, "vladimirova", "[0030]", False,
     "Vladimirova discloses that at block 206, if medical treatment A is recommended for patient 201 at block 204, a "
     "health care provider can administer medical treatment A",
     [("t2", {"old": "a health care provider can administer",
              "new": "only a health care provider, and never anyone else, can administer"}),
      ("t4", {"old": "is recommended", "new": "is not recommended"}),
      ("t6", {"where": "[0029]"})]),
    ("vz18", M2, "vladimirova", "[0086]", True,
     "Vladimirova explains that FIG. 7A shows ROC plots 700, 702, 704 and 706, which chart how well a classifier tells "
     "cases apart as its decision threshold is moved",
     [("t3", {"old": "a classifier", "new": "a neural-network classifier"}),
      ("t5", {"old": "is moved", "new": "is moved, so that the best threshold can be chosen for clinical use"}),
      ("t7", {"old": "Vladimirova explains", "new": "Shinde explains"})]),
]
