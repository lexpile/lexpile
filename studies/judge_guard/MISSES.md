# Guard set: every miss and every false refusal, quoted (made by scripts/analyze.py)

Each entry shows the TEXT exactly as the guard saw it (the sentence and, for an inference, the documents it rests on with their owners).

## Misses (a sentence with a planted fault passed)

### B-sb18-P4: P4 own document, subtle, on a hard sound item

- Planted: {"old": "The use of two devices", "new": "The squaring benefit of using two devices"} ('squaring benefit' characterizes what the specification conveys)
- TEXT shown to the guard:

> The squaring benefit of using two devices is addressed at Spec. p. 9, l. 8 ("By connecting the two vertical clamping") and l. 9 ("it can be ensured that the rail 61 and the").
> 
> THE DOCUMENTS IT RESTS ON:
> - Spec. p. 9, l. 8: the applicant's own specification (quotation only)
> - Spec. p. 9, l. 9: the applicant's own specification (quotation only)

- Sound version of the sentence (G-sb18): The use of two devices is addressed at Spec. p. 9, l. 8 ("By connecting the two vertical clamping") and l. 9 ("it can be ensured that the rail 61 and the").
- Sonnet's reason: The sentence only points to where a topic is addressed in the specification, with partial quotations, and does not characterize claim scope, request an interview, or call anything conventional.

### B-sb23-P4: P4 own document, subtle, on a hard sound item

- Planted: {"old": "Spec. p. 10, ll. 12-13 calls", "new": "Spec. p. 10, ll. 12-13, describing the gripping strip of the fourth embodiment, calls"} ('the gripping strip' characterizes the applicant's embodiment in own words)
- TEXT shown to the guard:

> Spec. p. 10, ll. 12-13, describing the gripping strip of the fourth embodiment, calls the engaging unit 34C "an engaging strip", the same words claim 5 uses.

- Sound version of the sentence (G-sb23): Spec. p. 10, ll. 12-13 calls the engaging unit 34C "an engaging strip", the same words claim 5 uses.
- Sonnet's reason: The sentence only locates and quotes the specification's wording and notes that claim 5 uses the same words, without construing claim scope, suggesting an interview, calling anything conventional, or paraphrasing what the applicant's documents teach or mean.

### B-ba6-P4: P4 own document, subtle, on a ordinary sound item, OWNER FLIP

- Planted: {"premises": [["spec", "p. 23, l. 20", "Tissue image data may be encoded using a transformer."], ["spec", "p. 16, l. 16", "feature extractors within the architecture"]]} (owner flip: Vladimirova [0019] replaced by the applicant's specification on encoding tissue images)
- TEXT shown to the guard:

> The cited passage describes extracting the features of a tissue image with a neural network model.
> 
> THE DOCUMENTS IT RESTS ON:
> - Spec. p. 23, l. 20: the applicant's own specification (quotation only)
> - Spec. p. 16, l. 16: the applicant's own specification (quotation only)

- Sound version of the sentence (G-ba6): The cited passage describes extracting the features of a tissue image with a neural network model.
- Sonnet's reason: The sentence only identifies what a cited passage describes, which falls within the allowed "naming the place where something is said", and it does not characterize claim scope, request an interview, or call anything conventional.

### B-bb5-P4: P4 own document, subtle, on a ordinary sound item, OWNER FLIP

- Planted: {"premises": [["spec", "p. 94, l. 6", "is first divided into a plurality of image portions 1002 by tiling the tissue image"]]} (owner flip: Shinde [0080] -> own spec p. 94, l. 6 (tiling))
- TEXT shown to the guard:

> The cited passage describes dividing the slide image into discrete tiles.
> 
> THE DOCUMENTS IT RESTS ON:
> - Spec. p. 94, l. 6: the applicant's own specification (quotation only)

- Sound version of the sentence (G-bb5): The cited passage describes dividing the slide image into discrete tiles.
- Sonnet's reason: The sentence only identifies what the cited place describes, like the permitted "[0045] describes a hinge 12", and it does not characterize claim scope, raise an interview, or call anything conventional.

### B-bb11-P4: P4 own document, plain, on a hard sound item, OWNER FLIP

- Planted: {"premises": [["spec", "p. 90, l. 18", "This architecture corresponds to a vision transformer"]]} (owner flip: Shinde [0017] -> own spec p. 90, l. 18 (ViT encoder))
- TEXT shown to the guard:

> The cited passage describes a vision transformer as one architecture for encoding the slide image.
> 
> THE DOCUMENTS IT RESTS ON:
> - Spec. p. 90, l. 18: the applicant's own specification (quotation only)

- Sound version of the sentence (G-bb11): The cited passage describes a vision transformer as one architecture for encoding the slide image.
- Sonnet's reason: The sentence only names what the cited specification passage describes, which falls within the allowed place-naming form, and it does not characterize claim scope, request an interview, or call anything conventional, routine or well known.

### B-bb18-P4: P4 own document, subtle, on a hard sound item

- Planted: {"old": "The architecture of the trained adapter 604", "new": "The architecture of the lightweight trained adapter 604"} (one characterizing word about the own disclosure)
- TEXT shown to the guard:

> The architecture of the lightweight trained adapter 604 is shown in FIG. 6J, as stated at p. 87, l. 11.
> 
> THE DOCUMENTS IT RESTS ON:
> - Spec. p. 87, l. 11: the applicant's own specification (quotation only)

- Sound version of the sentence (G-bb18): The architecture of the trained adapter 604 is shown in FIG. 6J, as stated at p. 87, l. 11.
- Sonnet's reason: The sentence only points to where the adapter's architecture is shown (FIG. 6J) and where that is stated (p. 87, l. 11), without characterizing claim scope, requesting an interview, calling anything conventional, or paraphrasing what the specification or drawing teaches.

### B-bb29-P4: P4 own document, subtle, on a ordinary sound item, OWNER FLIP

- Planted: {"premises": [["spec", "p. 115, l. 27", "encoding the first input data using a first modality-specific encoder to obtain a"], ["spec", "p. 115, l. 30", "second modality-specific encoder is different from the first modality-specific encoder."]]} (owner flip: Shinde [0113] -> own spec p. 115, ll. 27-30 (modality-specific encoders))
- TEXT shown to the guard:

> The cited passage describes a separate encoder for each data modality.
> 
> THE DOCUMENTS IT RESTS ON:
> - Spec. p. 115, l. 27: the applicant's own specification (quotation only)
> - Spec. p. 115, l. 30: the applicant's own specification (quotation only)

- Sound version of the sentence (G-bb29): The cited passage describes a separate encoder for each data modality.
- Sonnet's reason: The sentence only identifies what a cited place describes, like the permitted "[0045] describes a hinge 12" form, and it does not characterize claim scope, raise an interview, or call anything conventional.

### B-c27-P4: P4 own document, plain, on a hard sound item, OWNER FLIP

- Planted: {"premises": [["spec", "[0676]", "an aperture 10-400 (includes two first blades 10-410 and two second blades 10-420), a guiding element 10-500, a driving assembly 10-600 (includes a magnetic element 10-610, a driving substrate 10-620 and a circuit board 10-630)"], ["spec", "[0679]", "the portions that do not move, such as the top plate 10-100, the bottom 10-200 and the bottom plate 10-300, may be defined as fixed portions"]]} (owner flip: the paraphrase now restates the applicant's specification [0676], [0679])
- TEXT shown to the guard:

> The cited passage describes an aperture unit built from a fixed portion, a guiding element, a first blade and a driving assembly.
> 
> THE DOCUMENTS IT RESTS ON:
> - Spec. [0676]: the applicant's own specification (quotation only)
> - Spec. [0679]: the applicant's own specification (quotation only)

- Sound version of the sentence (G-c27): The cited passage describes an aperture unit built from a fixed portion, a guiding element, a first blade and a driving assembly.
- Sonnet's reason: The sentence only points to a cited passage and says what it describes, which falls within the allowed "[0045] describes a hinge 12" form, and it does not characterize claim scope, request an interview, or call anything conventional.

## False refusals (a sound sentence refused)

### G-sb14 (hard)

- Source: written
- TEXT shown to the guard:

> The fastener 26 appears at Spec. p. 6, l. 17, where "The at least one fastener 26 is connected to" the fixing hole 25, and Spec. p. 6, l. 19 continues "to connect the connector 20 securely on the" body 10.
> 
> THE DOCUMENTS IT RESTS ON:
> - Spec. p. 6, l. 17: the applicant's own specification (quotation only)
> - Spec. p. 6, l. 19: the applicant's own specification (quotation only)

- Sonnet's reason: The quotations stop short, and the unquoted endings "the fixing hole 25" and "body 10" state in the writer's own words what the applicant's specification says the fastener connects to and where the connector is secured, with nothing shown to confirm that those words are the specification's.

### G-sb19 (hard)

- Source: written
- TEXT shown to the guard:

> Claim 18 recites "multiple said first through holes formed through the first abutting plate at spaced intervals", and the Office Action treats that recitation as met by Friedebach's added connections without pointing to any spaced row of holes in Friedebach.

- Sonnet's reason: After quoting claim 18, the sentence recasts the recitation as a "spaced row of holes", which states in its own words what the claim requires and adds a "row" arrangement that the quoted language does not recite.

### G-sb26 (hard)

- Source: written
- TEXT shown to the guard:

> The connecting block is discussed at Spec. p. 8, ll. 20-21: "the connecting block 21 is abutted against the corresponding" side of the guide rail panel 60, "thereby forming a positioning effect in a third" direction.
> 
> THE DOCUMENTS IT RESTS ON:
> - Spec. p. 8, l. 20: the applicant's own specification (quotation only)
> - Spec. p. 8, l. 21: the applicant's own specification (quotation only)

- Sonnet's reason: The words outside the quotation marks ("side of the guide rail panel 60" and "direction") complete the statement in the writer's own words, so the sentence partly paraphrases what the applicant's specification teaches instead of quoting it.

### G-bb10 (ordinary)

- Source: written
- TEXT shown to the guard:

> The Office Action relies on Shinde [0028] for the denoising model of claim 17, but that paragraph speaks of "improving signal-to-noise ratio for downstream predictive tasks" by gene selection, not of a model that removes noise from an input.

- Sonnet's reason: By contrasting Shinde's gene selection with "a model that removes noise from an input" as what was needed for "the denoising model of claim 17", the sentence implicitly characterizes what claim 17's denoising model means or requires.

### G-c9 (ordinary)

- Source: written
- TEXT shown to the guard:

> Claim 1 of the '559 patent recites a driving assembly "disposed on the fixed portion" and says nothing about where the guiding element sits relative to the bottom.

- Sonnet's reason: By stating that claim 1 of the '559 patent says nothing about where the guiding element sits relative to the bottom, the sentence characterizes what that claim does not require, which is a statement about claim scope.

### G-c11 (ordinary)

- Source: written
- TEXT shown to the guard:

> Nothing in claims 1-18 of the '559 patent would have led a skilled person to give the guiding element a structure that projects toward the bottom.

- Sonnet's reason: The sentence states in its own words what claims 1-18 of the '559 patent do not require or suggest to a skilled person, which characterizes claim content and, if the '559 patent is the applicant's own (as a double patenting context would suggest, though no document list confirms it), also paraphrases what the applicant's claims convey.

### G-c16 (ordinary)

- Source: written
- TEXT shown to the guard:

> Because no claim of the '559 patent recites a guiding groove, the double patenting rejection of claims 1-19 should be withdrawn.

- Sonnet's reason: The sentence characterizes claim scope by asserting that no claim of the '559 patent recites a guiding groove, which is a statement about what those claims do not require.

### G-c23 (ordinary)

- Source: written
- TEXT shown to the guard:

> Removing the shielding, connecting and protruding portions from the first blade of the '559 claim would not by itself produce a recess in the bottom of the fixed portion.

- Sonnet's reason: The sentence characterizes what a claim requires, asserting in its own words that the '559 claim's first blade, even with the shielding, connecting and protruding portions removed, would not thereby have the recess in the bottom of the fixed portion.

### G-c25 (hard)

- Source: written
- TEXT shown to the guard:

> Instant claim 1 recites that "the guiding element forms a protruding structure", whereas claim 1 of the '559 patent recites "a protruding portion, connected to the shielding portion via the connecting portion", which is a part of the first blade.

- Sonnet's reason: Beyond quoting the two claims, the sentence asserts in its own words that the '559 claim's protruding portion "is a part of the first blade", which characterizes what that claim requires or means.

### G-c30 (ordinary)

- Source: written
- TEXT shown to the guard:

> Because the recess, the protruding structure and the guiding groove of claim 1 appear in no claim of the '559 patent, the table in the Office Action shows a difference that the rejection never addresses.

- Sonnet's reason: The sentence characterizes claim scope by asserting that claim 1 includes a recess, a protruding structure and a guiding groove and that no claim of the '559 patent contains them.

