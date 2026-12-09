"""Item source, Denton (matter real_19658292), judge expansion second set, hand-written (Opus sub-session, 8 Dec 2026).
SUPPORTS: 30 sound items dz1..dz30 with three faults each, ids / hard flags / fault-type triples as plan_layout.py
gives for src_denton. Every source passage and every t6 shown passage is one that neither the pilot nor the first set
used. t7 swaps the name to Vladimirova or Shinde (the other prior art of the matter). Truth is by construction: every
item was read against its passage.
"""

MATTER = "real_19658292"

SUPPORTS = [
    ("dz1", MATTER, "denton", "[0025]", True,
     "Denton says its enhanced transcriptomic embedding, although it can sit in the phenomic feature space and carry "
     "phenomic information, can still be read to recover the transcriptomic information first found in the original "
     "embedding, for instance by reconstructing a transcriptomic profile with a decoder",
     [("t2", {"old": "can still be read to recover the transcriptomic information",
              "new": "can still be read to recover all of the transcriptomic information, without any loss,"}),
      ("t4", {"old": "can still be read to recover", "new": "can no longer be read to recover"}),
      ("t6", {"where": "[0024]"})]),
    ("dz2", MATTER, "denton", "[0031]", True,
     "Denton faults earlier systems for losing what is unique to each modality when they align representations, for "
     "needing reliably paired cross-modal data that is often unavailable and very hard to collect, and, with weakly "
     "paired data, for struggling to match features because cells given the same perturbation naturally vary",
     [("t3", {"old": "reliably paired cross-modal data", "new": "reliably paired single-cell cross-modal data"}),
      ("t5", {"old": "when they align representations,",
              "new": "when they align representations, because they force every modality into one shared vector,"}),
      ("t7", {"old": "Denton faults", "new": "Vladimirova faults"})]),
    ("dz3", MATTER, "denton", "[0027]", False,
     "Denton discloses that, in one or more embodiments, a machine learning model is a computer-implemented model that "
     "utilizes algorithms to learn from, and make predictions on, known data by analyzing the known data to learn to "
     "generate outputs that reflect patterns and attributes of the known data, and that in some cases it includes a "
     "neural network, a decision tree, support vector learning, Bayesian networks, a transformer-based model, a "
     "diffusion model, or a combination thereof",
     [("t2", {"old": "and that in some cases it includes a", "new": "and that it is limited exclusively to a"}),
      ("t5", {"old": "or a combination thereof", "new": "or a combination thereof, chosen to keep training costs low"}),
      ("t7", {"old": "Denton discloses", "new": "Shinde discloses"})]),
    ("dz4", MATTER, "denton", "[0028]", False,
     "Denton discloses that a neural network includes various layers such as an input layer, one or more hidden layers, "
     "and an output layer that each perform tasks for processing data, and that a neural network includes, for example, "
     "a deep neural network, a convolutional neural network, a diffusion neural network, a recurrent neural network "
     "(e.g., an LSTM), a graph neural network, a transformer, or a generative adversarial neural network",
     [("t3", {"old": "one or more hidden layers", "new": "one or more fully connected hidden layers"}),
      ("t4", {"old": "and an output layer", "new": "and two output layers"}),
      ("t6", {"where": "[0027]"})]),
    ("dz5", MATTER, "denton", "[0034]", True,
     "Denton credits its batch-correction augmentations with teaching the mapping model to attend to biology instead of "
     "batch effects, and says pairing those augmentations with its cross-modal distillation goes further still, "
     "yielding synergies that enrich the representations with pathway-related insights earlier approaches did not "
     "fully capture",
     [("t2", {"old": "to attend to biology instead of batch effects",
              "new": "to attend exclusively to biology and never to batch effects"}),
      ("t4", {"old": "to attend to biology instead of batch effects",
              "new": "to attend to batch effects instead of biology"}),
      ("t6", {"where": "[0056]"})]),
    ("dz6", MATTER, "denton", "[0044]", True,
     "Denton's phenomic teacher model runs the phenomic sample through an encoder to produce a vector in phenomic "
     "feature space, and in some versions builds that embedding with a model trained to predict cell representations "
     "from masked ones, as in the incorporated '090 Patent",
     [("t3", {"old": "with a model trained to predict", "new": "with a convolutional model trained to predict"}),
      ("t5", {"old": "in phenomic feature space,",
              "new": "in phenomic feature space, so that images from different microscopes can be compared,"}),
      ("t7", {"old": "Denton's", "new": "Shinde's"})]),
    ("dz7", MATTER, "denton", "[0058]", False,
     "Denton discloses that the transcriptomic mapping system 102 utilizes a first batch correction technique 412 for a "
     "first sample of the biological data samples to generate a first batch corrected data sample 422, and, in some "
     "embodiments, a second batch correction technique 414 for a second sample to generate a second batch corrected "
     "data sample 424",
     [("t2", {"old": "for a first sample of the biological data samples",
              "new": "for every sample of the biological data samples"}),
      ("t5", {"old": "second batch corrected data sample 424",
              "new": "second batch corrected data sample 424, so as to remove outlier samples from the dataset"}),
      ("t7", {"old": "Denton discloses", "new": "Vladimirova discloses"})]),
    ("dz8", MATTER, "denton", "[0082]", False,
     "Denton discloses that the transcriptomic mapping system 102 uses a first batch correction technique 710 to "
     "generate one or more first batch corrected data samples from the teacher dataset 704, in some embodiments "
     "additionally uses a second batch correction technique 712 to generate one or more second batch corrected data "
     "samples from the teacher dataset 704, and adds these batch corrected data samples to an augmented teacher "
     "biological dataset 722",
     [("t3", {"old": "an augmented teacher biological dataset 722",
              "new": "a labeled augmented teacher biological dataset 722"}),
      ("t4", {"old": "first batch corrected data samples from the teacher dataset 704",
              "new": "first batch corrected data samples from the student dataset 708"}),
      ("t6", {"where": "[0086]"})]),
    ("dz9", MATTER, "denton", "[0103]", True,
     "Denton's FIG. 9 environment links server devices, which host both a tech-bio exploration system and the mapping "
     "system, with client devices over a network, and Denton notes the mapping system need not stay on the servers but "
     "can run wholly or partly on other devices, such as additional client devices",
     [("t2", {"old": "on other devices, such as additional client devices",
              "new": "on any computing device whatsoever, inside or outside that environment"}),
      ("t4", {"old": "need not stay on the servers but can run", "new": "must stay on the servers and cannot run"}),
      ("t6", {"where": "[0102]"})]),
    ("dz10", MATTER, "denton", "[0104]", True,
     "Denton describes a tech-bio exploration system on the servers that can analyze data signals for treatments such "
     "as compounds or biologics together with the related relationships in genetics, proteomics, phenomics, "
     "transcriptomics and invivomics, and that offers an environment for running and managing complex drug discovery "
     "pipelines",
     [("t3", {"old": "complex drug discovery pipelines", "new": "complex GPU-accelerated drug discovery pipelines"}),
      ("t5", {"old": "transcriptomics and invivomics,",
              "new": "transcriptomics and invivomics, in order to rank candidates for regulatory filing,"}),
      ("t7", {"old": "Denton describes", "new": "Vladimirova describes"})]),
    ("dz11", MATTER, "denton", "[0109]", False,
     "Denton discloses that the tech-bio exploration system 902 can include the transcriptomic mapping system 102, "
     "which works in tandem with the tech-bio exploration system 902 to generate enhanced biological embeddings, "
     "generate augmented biological datasets, transmit them to one or more devices, and initiate one or more downstream "
     "model predictions or processes",
     [("t2", {"old": "initiate one or more downstream model predictions or processes",
              "new": "initiate every downstream model prediction or process in the drug discovery process"}),
      ("t5", {"old": "transmit them to one or more devices",
              "new": "transmit them to one or more devices for archival storage under regulatory retention rules"}),
      ("t7", {"old": "Denton discloses", "new": "Shinde discloses"})]),
    ("dz12", MATTER, "denton", "[0111]", False,
     "Denton discloses that the client device(s) 910 can include computing devices that implement or manage a compound "
     "program generation stage, a compound lead generation stage, and a compound/dose selection stage of a compound "
     "discovery process, and that the transcriptomic mapping system 102 can receive requests to utilize the mapping "
     "model 106 to generate one or more enhanced biological embeddings",
     [("t3", {"old": "computing devices that implement", "new": "handheld computing devices that implement"}),
      ("t4", {"old": "the transcriptomic mapping system 102 can receive requests",
              "new": "the transcriptomic mapping system 102 can send requests"}),
      ("t6", {"where": "[0112]"})]),
    ("dz13", MATTER, "denton", "[0114]", True,
     "Denton allows for machines dedicated to machine learning, physical computers or virtual machines, that train or "
     "run large-scale models and produce predictions and embeddings from digital biological data such as phenotype "
     "images or transcriptomic count profiles, which the mapping system can call on to generate its enhanced embeddings",
     [("t2", {"old": "which the mapping system can call on",
              "new": "which the mapping system must always call on, and never bypasses,"}),
      ("t4", {"old": "train or run large-scale models", "new": "train or run small-scale models"}),
      ("t6", {"where": "[0117]"})]),
    ("dz14", MATTER, "denton", "[0024]", True,
     "Denton's mapping model takes a transcriptomic embedding, a numeric representation in transcriptomic feature "
     "space, and converts it into a different space, producing an enhanced transcriptomic embedding that is itself a "
     "numeric representation in phenomic feature space",
     [("t3", {"old": "a numeric representation in transcriptomic feature space",
              "new": "a sparse numeric representation in transcriptomic feature space"}),
      ("t5", {"old": "converts it into a different space,",
              "new": "converts it into a different space so that it can be displayed alongside cell images,"}),
      ("t7", {"old": "Denton's", "new": "Vladimirova's"})]),
    ("dz15", MATTER, "denton", "[0086]", False,
     "Denton discloses that the transcriptomic mapping system 102 generates a third batch corrected data sample by "
     "utilizing an identity model, a feature centering model, a center scaling model, a typical variation normalization "
     "model, or a control sample centering model to adjust a student sample from the student dataset 708, the student "
     "sample being a transcriptomic embedding generated by the student model 706",
     [("t2", {"old": "to adjust a student sample from the student dataset 708",
              "new": "to adjust every student sample in the student dataset 708"}),
      ("t5", {"old": "from the student dataset 708,",
              "new": "from the student dataset 708 so as to anonymize the donor cells,"}),
      ("t7", {"old": "Denton discloses", "new": "Shinde discloses"})]),
    ("dz16", MATTER, "denton", "[0122]", False,
     "Denton discloses that, in some implementations, the series of acts 1000 includes generating the enhanced "
     "transcriptomic embeddings by generating a feature vector that retains transcriptomic interpretability, and "
     "adjusting the parameters of the mapping model by fixing the phenomic embeddings generated by the phenomic teacher "
     "machine learning model and adjusting the parameters of the mapping model to learn to map transcriptomic "
     "embeddings to the phenomic feature space",
     [("t3", {"old": "generating a feature vector that retains",
              "new": "generating a normalized feature vector that retains"}),
      ("t4", {"old": "to learn to map transcriptomic embeddings to the phenomic feature space",
              "new": "to learn to map phenomic embeddings to the transcriptomic feature space"}),
      ("t6", {"where": "[0121]"})]),
    ("dz17", MATTER, "denton", "[0123]", True,
     "Denton trains its mapping model by scoring a loss that compares, perturbation by perturbation, the enhanced "
     "transcriptomic embedding with the phenomic embedding for that same perturbation and tuning the model to improve "
     "that loss, where the comparison can be made through cosine similarity",
     [("t2", {"old": "can be made through cosine similarity",
              "new": "can be made only through cosine similarity and never through any other measure"}),
      ("t4", {"old": "with the phenomic embedding for that same perturbation",
              "new": "with the phenomic embedding for a different perturbation"}),
      ("t6", {"where": "[0122]"})]),
    ("dz18", MATTER, "denton", "[0127]", True,
     "Denton's augmentation flow can embed the perturbed cells with an embedding model, batch-correct those embeddings, "
     "have the machine learning model make a biological prediction from a corrected embedding, and tune it against "
     "ground truth, including by tuning a mapping model that carries transcriptomic embeddings into phenomic embedding "
     "space",
     [("t3", {"old": "a biological prediction", "new": "a binary biological prediction"}),
      ("t5", {"old": "tune it against ground truth,",
              "new": "tune it against ground truth so that the model can be certified for clinical use,"}),
      ("t7", {"old": "Denton's", "new": "Shinde's"})]),
    ("dz19", MATTER, "denton", "[0128]", False,
     "Denton discloses that, in some implementations, the series of acts 1100 includes utilizing the first batch "
     "correction technique by utilizing an identity model, a feature centering model, or a center scaling model, and "
     "utilizing the second batch correction technique by utilizing a typical variation normalization model or a control "
     "sample centering model",
     [("t2", {"old": "in some implementations", "new": "in every implementation"}),
      ("t5", {"old": "or a center scaling model,", "new": "or a center scaling model, because these run faster on a GPU,"}),
      ("t7", {"old": "Denton discloses", "new": "Vladimirova discloses"})]),
    ("dz20", MATTER, "denton", "[0131]", False,
     "Denton discloses that non-transitory computer-readable storage media (devices) includes RAM, ROM, EEPROM, CD-ROM, "
     "solid state drives (SSDs) (e.g., based on RAM), Flash memory, phase-change memory (PCM), other types of memory, "
     "other optical disk storage, magnetic disk storage or other magnetic storage devices, or any other medium which "
     "can be used to store desired program code means",
     [("t3", {"old": "solid state drives", "new": "encrypted solid state drives"}),
      ("t4", {"old": "(e.g., based on RAM)", "new": "(e.g., based on ROM)"}),
      ("t6", {"where": "[0130]"})]),
    ("dz21", MATTER, "denton", "[0135]", True,
     "Denton says the disclosure can be put into practice across many kinds of computer setups, from personal and "
     "laptop computers to mobile phones, tablets and routers, and also in distributed environments where local and "
     "remote computers joined over a network share the tasks, with program generators held in both local and remote "
     "memory",
     [("t2", {"old": "share the tasks", "new": "always share every task"}),
      ("t4", {"old": "held in both local and remote memory", "new": "held in remote memory but never in local memory"}),
      ("t6", {"where": "[0134]"})]),
    ("dz22", MATTER, "denton", "[0138]", True,
     "Denton notes that the example computing device of FIG. 12 can stand in for the servers or client devices "
     "described earlier and may take mobile forms such as a phone, tablet, laptop, camera or wearable, non-mobile forms "
     "such as a desktop, or be a server with cloud-based processing and storage",
     [("t3", {"old": "a server with cloud-based processing", "new": "a liquid-cooled server with cloud-based processing"}),
      ("t5", {"old": "described earlier and",
              "new": "described earlier, so that a single hardware design need only be certified once, and"}),
      ("t7", {"old": "Denton notes", "new": "Shinde notes"})]),
    ("dz23", MATTER, "denton", "[0141]", False,
     "Denton discloses that the memory 1204 may be used for storing data, metadata, and programs for execution by the "
     "processor(s), may include one or more of volatile and non-volatile memories, such as RAM, ROM, a solid-state "
     "disk, Flash, PCM, or other types of data storage, and may be internal or distributed memory",
     [("t2", {"old": "storing data, metadata, and programs",
              "new": "storing all of the data, metadata, and programs of the computing device 1200"}),
      ("t5", {"old": "may be internal or distributed memory",
              "new": "may be internal or distributed memory to allow hot-swapping during operation"}),
      ("t7", {"old": "Denton discloses", "new": "Vladimirova discloses"})]),
    ("dz24", MATTER, "denton", "[0145]", False,
     "Denton discloses that the communication interface 1210 provides one or more interfaces for communication (such "
     "as, for example, packet-based communication) between the computing device and one or more other computing "
     "devices or one or more networks, and may include a network interface controller (NIC) or network adapter for "
     "communicating with an Ethernet or other wire-based network or a wireless NIC (WNIC) or wireless adapter for "
     "communicating with a wireless network, such as a WI-FI",
     [("t3", {"old": "a network interface controller", "new": "a fiber-optic network interface controller"}),
      ("t4", {"old": "between the computing device and one or more other computing devices",
              "new": "between the computing device and no more than one other computing device"}),
      ("t6", {"where": "[0144]"})]),
    ("dz25", MATTER, "denton", "[0148]", True,
     "Denton cautions that ordinal labels such as first, second and third serve, absent a showing otherwise, to tell "
     "elements apart, and imply neither a particular order nor a particular number of elements; a second widget's "
     "second side does not mean that widget has two sides",
     [("t2", {"old": "serve, absent a showing otherwise, to tell elements apart",
              "new": "serve, in every case and without exception, only to tell elements apart"}),
      ("t4", {"old": "a second widget's second side does not mean that widget has two sides",
              "new": "a second widget's second side means that widget has two sides"}),
      ("t6", {"where": "[0149]"})]),
    ("dz26", MATTER, "denton", "[0002]", True,
     "Denton presents two linked contributions: carrying knowledge from one biological modality, such as phenomic "
     "representations, into another, such as transcriptomic ones, to raise the second modality's predictive power while "
     "keeping it interpretable, and using batch alignment of data samples as augmentations when training models, to "
     "make that distillation more robust and effective",
     [("t3", {"old": "using batch alignment of data samples", "new": "using nonlinear batch alignment of data samples"}),
      ("t5", {"old": "while keeping it interpretable,",
              "new": "while keeping it interpretable, so that regulators can audit the predictions,"}),
      ("t7", {"old": "Denton presents", "new": "Shinde presents"})]),
    ("dz27", MATTER, "denton", "[0017]", False,
     "Denton discloses that, in some embodiments, the transcriptomic mapping system utilizes a teacher-student framework "
     "to train a mapping model that generates enhanced embeddings of biological information relating to cell "
     "perturbations (e.g., chemical compound treatments, gene knockout sequences, etc.), and, in some implementations, "
     "applies a biologically inspired data augmentation approach using batch correction",
     [("t2", {"old": "in some embodiments, the transcriptomic mapping system utilizes",
              "new": "in every embodiment, the transcriptomic mapping system utilizes"}),
      ("t5", {"old": "using batch correction", "new": "using batch correction, in order to reduce sequencing costs"}),
      ("t7", {"old": "Denton discloses", "new": "Vladimirova discloses"})]),
    ("dz28", MATTER, "denton", "[0026]", False,
     "Denton discloses that a mapping model (or adapter) includes a machine learning model designed to generate "
     "enhanced biological embeddings from initial biological embeddings, imparting additional biological information "
     "that was initially not present in the initial embeddings, and that, in some embodiments, a mapping model is "
     "trained via knowledge distillation",
     [("t3", {"old": "a machine learning model designed", "new": "a lightweight machine learning model designed"}),
      ("t4", {"old": "that was initially not present in the initial embeddings",
              "new": "that was already present in the initial embeddings"}),
      ("t6", {"where": "[0028]"})]),
    ("dz29", MATTER, "denton", "[0057]", True,
     "Denton's FIG. 4 starts from a biological dataset of samples from perturbed cells, such as their transcriptomic "
     "profiles, and notes the dataset can also hold other kinds of biological data, for example phenomic, invivomic or "
     "other-omic data",
     [("t2", {"old": "can also hold other kinds of biological data",
              "new": "must always also hold every other kind of biological data"}),
      ("t4", {"old": "samples from perturbed cells", "new": "samples from unperturbed cells"}),
      ("t6", {"where": "[0058]"})]),
    ("dz30", MATTER, "denton", "[0137]", False,
     "Denton discloses that a cloud-computing model can be composed of various characteristics such as on-demand "
     "self-service, broad network access, resource pooling, rapid elasticity, and measured service, can expose service "
     "models such as SaaS, a web service, PaaS, and IaaS, and can be deployed using deployment models such as private "
     "cloud, community cloud, public cloud, and hybrid cloud",
     [("t3", {"old": "community cloud", "new": "government-certified community cloud"}),
      ("t5", {"old": "and hybrid cloud",
              "new": "and hybrid cloud, so that customer data never leaves the customer's jurisdiction"}),
      ("t7", {"old": "Denton discloses", "new": "Shinde discloses"})]),
]
