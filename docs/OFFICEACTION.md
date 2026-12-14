# lexpile

Write an office action response as a short Python program. The program is the document.
Running it checks it. If it compiles, it produces an Lexpile document and a certificate of
what was checked.

Status: version 0.3.2, 14 December 2026 (0.3.1 of 11 December 2026 with four lines corrected so the package imports on Python 3.10 and 3.11; 0.3.0, 9 December 2026, was the first public release; the changes are
listed in `CHANGELOG.md`). Licensed under Apache 2.0
(see LICENSE); copyright 2026 Benjamin Van Adrichem. The `hinge` example is fictional. The `real_18958372` example models a
real office action from a third-party copy; read its caveats before relying on anything in it.
Three more real actions (`real_19082775`, `real_19658292`, `real_18411942`) were loaded by
`lexpile.patentprosecution.officeaction.load` and are used as a test bed. Each has a hand-written response program
(`examples/real_<case>_response.py`) that runs end to end with one command:

    python examples/real_run.py <case> [--live]

It loads the case, runs the program, prints the report and writes the report, certificate,
Lexpile document (and the v0.3 validator's result) and prose under `examples/real_<case>/out/`.
Without `--live` no model is called and the report says what was not judged; with `--live` the
judge is `claude -p` through `adapters.py` (19082775 uses the Sonnet + Opus panel), verdicts are
cached per case, and reruns are free. Gaps are listed in each program's `GAPS`; doubtful verdicts in `lanes/REAL/EMPIRICS-NEEDED.md`.

## The idea

1. **The record is loaded once** into a `Matter`: claims split into elements, references with
   their text, and the office action as rejections, element mappings and a stated rationale.
2. **Facts are built from pincites and checked as they are built.** A fact is checked once and
   then reused in as many strategies as you like.
3. **A response is a few lines** that attack the examiner's points or amend the claims.
4. **`check()` says what still stands.** Errors are compile errors: no document is produced.
5. **`compile()` produces an Lexpile v0.3 document**, and `prose(r)` expands it into text.

```python
from lexpile.patentprosecution.officeaction import Matter, Teaches, Absent, MissingElement, DefeatsReference

m = Matter.from_json("hinge/matter.json")
smith, jones = m.references["smith"], m.references["jones"]
rej102, rej103 = m.rejection("rej-102"), m.rejection("rej-103")
hinge = m.claims[1].element("hinge")

no_hinge  = Absent(smith, "any hinge or other pivotal coupling between the lid and the base",
                   terms=("hinge", "pivot", "rotat", "swing"))
lifts_off = Teaches(smith.cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"),
                    "Smith's lid is lifted off the base for cleaning")
retained  = Teaches(jones.cite("the cover 12 cannot be separated from the tray 8", "[0034]"),
                    "In Jones, the cover cannot be separated from the tray once it is mounted on the rod")

r = m.respond(name="argue")
r.attack(rej102, MissingElement(hinge, no_hinge))
r.attack(rej103, DefeatsReference(lifts_off, retained))
print(r.check())
```

`examples/hinge_explore.py` runs five strategies over the same facts and prints a comparison.

## Pincites

`smith.cite("quoted words", "4:10-25")` returns a `Pincite`. If the reference's text is loaded
and the words are not at that place, it raises `QuoteNotFound` on the spot. `pincite(ref,
quote, where)` is the same thing as a function. `ref.at(where)` gives a location with no
quotation, which cannot be checked.

A pincite's `status` is one of:

| status | meaning | draft | file |
| --- | --- | --- | --- |
| `verified` | the words are in the passage loaded for that pinpoint | ok | ok |
| `found` | no passage is loaded for the pinpoint, but the words are in the reference's text | warning `pinpoint-unchecked` | error `pinpoint-unchecked` |
| `unchecked` | no words quoted, or no text loaded | ok | error `unchecked-quote` |
| `failed` | the words are not there | error | error |

(0.1 called both of the first two "verified".) Matching folds typography and spacing ("housing
62 ." matches "housing 62.", "( 452 )" matches "(452)"), and allows, with a note in the pincite
and the certificate: a comma or period inside the closing quotation mark, a bracketed alteration
("[t]he" for "The"), an elision ("[...]" or "...": the parts in order, within one passage), and a
quotation that runs on into the next indexed passage (paragraphs or lines numbered one after the
other: "verified (spans p. 14, l. 11 to p. 14, l. 12)"). A range pinpoint ("[0034]-[0036]",
"p. 5, ll. 3-9") joins the passages it names.

A reference in another language can carry a `translation`; quotations are checked against it,
and the pincite and certificate say "checked against the translation (machine translation
relied on by the examiner)".

What the judge is shown for a pincite: the passage at the pinpoint; when only the full text is
loaded, the paragraph around the quote (or about 600 characters each side). The bare quotation
only when nothing else is loaded, and then the fact records `judge_saw = "quotation only"`.
Every shown text is labelled with its source, e.g. `[Smith, 4:10-25] ...`.

## Claims into elements, and a response into prose

`parse(claim_text, number)` splits a claim at its semicolons and "wherein" clauses and returns
its elements. Every element is a verbatim slice of the claim. `parse_claims(text)` does a whole
numbered claim set and reads each dependency. `coverage(text, elements)` lists the claim words
no element covers. The split is mechanical: a long clause may need cutting further, and it does
not know how the examiner will group limitations. Pass `splitter=` to let a model do the
cutting; code still refuses any element that is not the claim's exact wording.

`prose(r)` expands a response into text: headings, sentences in order, and after each sentence
a citation generated from its link, full on first use and short afterwards. It refuses a
response that does not compile. Pass `writer=` to let a model rewrite each paragraph; a rewrite
that drops or changes any citation or quotation is refused and the template text is used.

The template prose is plain and repetitive. It is correct by construction, not well written.

## Reading a draft into code

`exegize(text, matter, reader)` is the reverse of `prose`. It takes a passage of a draft
response and returns the code it amounts to, with a `Response` built from that code. The draft
then compiles or fails like any other response.

```python
ex = exegize(draft_text, m, reader)
print(ex.code)          # the snippet the draft amounts to
print(ex.check())       # does it compile?
ex.certificate()        # certifies the code version
ex.prose()              # text generated from the code version
```

Reading prose is a model's job. `reader` is given a prompt (the record plus the draft) and
returns a list of items: facts, attacks, amendments, boilerplate, and anything it could not
express. Code builds the snippet from those items and holds the reader to the draft:

- every item's source must be the draft's own words;
- every sentence of the draft must be accounted for;
- every quotation in the draft must be carried into an item;
- a feature that is not claim wording becomes `unclaimed-feature`, and a reference outside the
  record becomes `reference-not-of-record`;
- if a judge is installed, it is asked whether each item says what its source sentence says.

The reader is told to keep the draft's mistakes, so a wrong citation in the draft surfaces as
a compile error and is not quietly repaired.

**Only the code version is certified, never the draft.** The certificate carries the hash of
the code, says in words that the draft is not certified, and lists what the draft said that
the code does not. Those gaps are warnings, because they do not make the code wrong. Pass
`faithful=True` to make them errors.

`check_citations(text, matter)` needs no model. It finds each quotation followed by a pinpoint
to a reference of record and checks the words are at that place.

### Grounding, grades and scheme picking (lane EXEG, 8 December 2026)

`exegize(..., sections=[(rejection id, text), ...])` reads each section against its own
rejection. The reader is told the ground and offered only the arguments and schemes valid for
it. An attack that names another rejection, an argument or scheme not valid for the ground, or
a paragraph the reader marks `unplaced` becomes `unplaced-paragraph` (a warning, listed in
`ex.unplaced`) and is not built. It is never forced into a scheme.

With a judge installed (`ground=True`, the default), each cited statement that quotes nothing
is grounded by one narrow question, kind `anchor`. The question is shown the statement and the
passage at the cited pinpoint, labelled with its source, and may look up the named reference
only. The model returns the exact words or "none". Code checks the words verbatim with the
exact matcher, first at the cited place and then elsewhere in the reference. Words that are not
verbatim are discarded, never repaired. With an anchor, the fact is built as a paraphrase over
that quotation and judged by `supports`. With no pinpoint, the look-up finds the passage, and
the place is marked "pinpoint supplied by the reader".

`ex.grades` gives one row per cited statement: exact quotation, fair restatement, overstatement
(with the reason), wrong place, unsupported, misquotation, or own-document characterization
(our specification and claims are quotation only). Flags apply regardless of accuracy:
interview, and conventional/well-known (the guard, asked when a trigger word is present). Each
grounded statement carries its quotation form, `Smith states: “…” (Smith, 5:3-8).`, ready to
substitute. A fair restatement of prior art or of the action over a quoted anchor is
acceptable, and dropping "may" is not a defect (operator ruling).

`ex.report(list="defects")` (the default) lists defects, counts exact quotations and fair
restatements in a summary line, and lists them in an appendix. `list="all"` lists everything.
An exegized draft never reads "compiles". It is labelled "estimate for a draft read from prose;
all statements FOUND were checked; reader recall not measured". `ex.estimate()` also gives the
figure if the offered quotations were adopted. The `anchor` kind has no measured rates yet.

### Label-first answers, escalated on a mismatch (lane OBJ, 8 December 2026; off by default)

`claude_judge(model, recheck=True)` (and `with_measured(..., recheck=True)`) asks every question
in the label-first format. The question line of every kind is unchanged; only the answer line
differs: `{"reason": "approve: ..." or "disapprove: ..." (very brief), "ok": true|false}`, reason
first. Code reads the label as a fixed prefix (`judge.label_of`). A missing or wrong prefix, or
"ok" before "reason", is malformed (one retry, then `ModelOutputError`). When the label and "ok"
disagree, the same prompt goes to `claude-opus-5-5` (`adapters.ESCALATION_MODEL`). Opus is final
unless its own label and "ok" disagree too; then the question is **not judged**, with the reason
(cached, so a rerun does not ask again). The integrity judge stays Sonnet alone; no panel.

The switch has its own adapter prompt version (`adapt-judge/0.5+recheck.1`), so cache keys differ.
Measured rates under it (8 Dec 2026, ET1 judge_recheck): `supports` (1/600 bad passed, 0/200 sound
refused) and `absent` (0/300, 0/60) on single Sonnet with the switch on have their own records. They
are the SAME items as the switch-off records, not an independent sample. No read escalated (0 of
1,160), so the Opus path is unmeasured and the recheck is credited with no reduction; a verdict that
did escalate is taken at assumed rates, stated (`config.assumed_keys`). Any other judge under the
switch falls back to assumed rates and `measured_mismatch` says so. The switch stays OFF by default. Each
verdict records its reads (model, label, ok, reason), the mismatch, the escalation and the final
ok (`Verdict.recheck`, `judge.config.recheck_log`). The certificate's judge section counts per kind
the questions asked, mismatches, escalations, escalations that were final, and not judged
(`judge.recheck_summary()`). One smoke run (`lanes/OBJ/smoke_recheck.py`: 12 supports and 8
absent questions from the real cases, 19 CLI calls) parsed every answer, with no mismatch and no
escalation. That says nothing about rates.

### Several places cited together (lane OBJ, part C)

`exegize.places()` finds every place a draft sentence cites. With two or more places, the
anchor and `supports` questions show all of them, labelled ("PLACES CITED TOGETHER (n)"). These
questions were not measured, so their keys go into `judge.config.assumed_keys`, and
`judge.rates(kind, key)` gives them assumed rates (`assumed_because`). The response's estimate
and integrity figures do the same, and say so in `kinds_status` (`assumed_by_key`). A sentence
with one place is asked exactly as before. The reader prompt is `patents-exegize/0.3`. Code now
orders inferences by dependency, completes lead-ins, warns `fact-left-out`, and counts fragments
under 4 words as bad items. On the cached 19082775 reading this cut malformed attacks from 15 to
5. The 5 left are teaches-only MissingElement/MissingLimitation items, which need a re-read. A
re-run of the 19082775 draft (70 CLI calls) moved the grades as follows:

| grade | before | after |
| --- | --- | --- |
| exact quotation | 24 | 32 |
| fair restatement | 10 | 11 |
| overstatement | 19 | 12 |
| unsupported | 4 | 2 |
| wrong place | 3 | 3 |

Outputs are in `examples/real_19082775/out/exegesis.ground.obj.*`.

### A statement naming another reference (lane EXEG)

A fact's own sentence, an Inference conclusion, or an exegized draft sentence raises the
integrity error `names-other-reference` when it names a reference of the matter other than the
one its citation resolves to and does not also name the cited one. Names are a closed list
taken from the record (short name, citation, number, inventor), matched as whole tokens. A
citation parenthetical or a name followed by a pinpoint ("(Strempke [0111])") is a citation,
not a statement. Statements citing the Office Action may name any reference. This is the
empirics seat's t7 miss ("Friedebach discloses …" shown Strempke [0111]), which both judges
passed.

`examples/hinge_draft.py` runs a draft with two planted faults. Its "reader" returns a file
written by hand to stand in for a model. **No real reader has been run**, and the item format
has only been exercised on that one draft and the tests.

## The judge

Code decides structure: what exists and what points to what. Wherever the real question is one
of meaning, the check puts one narrow question to a judge, a model you install: a named kind, a
statement, only the few labelled lines that question needs (never the whole record or the whole
response), and a short rubric. String tests that used to stand in for meaning (a search term
found in a reference, two locators written differently) are now triggers for a question, not the
verdict. With no judge installed the structural part still runs; each unasked question is an info
`not-judged` at draft and an error at the file level.

The kinds are an interface (adapters, caches and track records key on them). Full table, with
prompt lines: `lanes/CORE/JUDGE-KINDS.md` and `judge.KINDS`. In short:

| kind | question | shown | asked when | cost | a "no" raises |
| --- | --- | --- | --- | --- | --- |
| `supports` | does the passage support the statement? | labelled passage or window | a `Teaches` is built | 1 per fact | `NotSupported` |
| `absent` | is it right that the reference does not disclose this? | the reference text | an `Absent` is built | 1 per fact | `NotSupported` |
| `sufficient` | given the rule and the premises, does the statement follow? (the scheme's critical questions tagged "test", each with the answer that defeats it) | `RULE:` the rule sentence(s) word for word; `PREMISES:` examiner position, mapping, claim words, facts, the amended claim in full; a `Filed` premise labelled as the applicant's own paper, taken as given; an `Inference` labelled as the applicant's own (backed or unbacked); for an element argument the examiner's mappings of the other elements its wording refers to. The statement is the pack scheme's conclusion labelled with its target (no free `text=`, lane INFER) | every structurally valid argument | 1 per argument | `insufficient-argument` |
| `follows` | do the quoted premises support the author's one conclusion sentence? (value: follows / restates / does-not-follow) | `PREMISES:` the premises' own sentences, and a `BACKING:` line; nothing else | every `Inference` (and the reason string of a `NoRationale`, read as an inference on the examiner's words) | 1 per inference | `inference-does-not-follow` (advice), `inference-restates-premise` (info) |
| `restates` | does a reading say what the draft's sentence says, no more and no less? | the draft's sentences | `exegize` reads an argument | 1 per argument | `misread` (warning) |
| `figure` | does the figure show this? (value: shown / not-shown / cannot-tell / beyond-drawing; lane FIG2) | the sheet image(s), caption, numerals the text ties to the figure, the numerals relied on, the examiner's neighbouring mappings, the argument's other premises. For a fact on a disputed drawing-only mapping the question is only whether the fact's part is drawn where the examiner pointed (the author's polarity; lane INFER) | a `Depicts` fact; a fact on a drawing-only mapping; a dispute of a figure mapping; survey of a figure-only mapping | 2 reads (panel) | `NotSupported`, `different-passage`, `irrelevant-fact`, `figure-shows-mapping` |
| `relevant` | does the fact bear on the limitation or reasoning? | the limitation, the examiner's mapping with what the reference says at a cited figure or numeral, the mappings of the limitations it inherits, the argument, the fact's source | each fact in an element, rationale or item argument, unless it already passed `same-passage` | 1 per fact | `irrelevant-fact` |
| `combination` | does the argument answer the combination as proposed? | examiner's mappings, concessions, reason, argument | 103 MissingLimitation / ByAmendment after the structural check | 1 | `attacks-references-individually` |
| `absence-hit` | given this text, does the absence still hold? | window around a term hit, or the response's own quote | a search term is found | 1 per window | `absence-term-found` / `absence-contradicted` as errors (a yes clears the warning) |
| `claimed` | does the argument rely only on what the limitation recites? | limitation, inherited limitations, the examiner's mapping and the mappings of the other elements of the claim its wording refers to (labelled as the examiner's), argument, facts | every element argument | 1 | `unclaimed-feature` |
| `same-passage` | does the fact's passage address the one the examiner cited? | both pinpoints and texts | locators differ after normalizing | 1 | `different-passage` (error; warning when not judged) |
| `rationale-gap` | is the reason missing the finding the argument says is missing? | the reason, the MPEP 2143 findings for its rationale (from `rationale-kind`), the argument | every NoRationale | 1 (+1 `rationale-kind`) | `no-gap-shown` |
| `described` | does the support passage describe the added words? | added words, support passage | an amendment adds words | 1 | `amendment-unsupported` |
| `differs` | do the added words differ in substance from what was mapped? | added words, examiner's mappings | ByAmendment with added words | 1 | `amendment-not-different` |
| `engages` | does the argument engage the examiner's reply? | earlier argument, reply, new argument | a prior-round match carries a `Rebuts` | 1 | `already-answered` |
| `corresponds` | do two claims' limitations correspond one to one? | the two element lists | a by-reference claim's words differ and no map is given | 1 per pair | reach not shown |
| `cures` | does the change remove what the item objects to? | item text, the change, the claim as amended in full | CureByAmendment, CorrectedDrawings, AmendSpecification | 1 | `not-cured` |
| `mapping` | does the passage disclose the limitation as mapped? | limitation, feature, passage | `m.survey()` only | 1 per mapping | a candidate attack |
| `rationale-kind` | which MPEP 2143 rationale (A to G) does the reason rely on? (returns a `value`) | the reason and the seven names | `m.survey()`, and before `rationale-gap` | 1 per reason | (a classification) |
| `rationale-findings` | does the reason state every finding listed? | the reason; the findings of its rationale as points to test (pinned from MPEP 2143) | `m.survey()` only | 1 per reason | a note |
| `guard` | is the sentence free of every fault listed: claim-scope characterization, an interview suggestion, calling a claim element or the claimed combination conventional, routine or well known? | the sentence, sent once; for an `Inference`, whose document each premise is (guard.4: restating prior art or the action is not a fault; only our own specification, drawings and claims are quotation only) | every author-written sentence (never a rule sentence or quoted authority) | 1 per sentence | `forbidden-statement` |
| `defines` | do the quoted words state what the term means (not an example, an embodiment, or what it may include or may be)? | the term, the quoted words and the passage at the pinpoint, nothing else | every `Definition` | 1 | `not-a-definition` |

Places in files CORE does not own where code still answers a question of meaning: the sentence
splitter and `check_citations`' citation pattern in `exegize.py`, and the paragraph rewrite in
`prose.py` (protected by code for citations, quotations and rule sentences only). See
`lanes/CORE/JUDGE-KINDS.md` and `lanes/CORE/EMPIRICS-NEEDED.md` (lane REPORT.md files were never written).

`m.survey()` turns the judge on the examiner: per mapping, does the cited passage disclose the
limitation as mapped? A "no" comes back with `candidate()`, a ready-built Mischaracterized (102)
or MissingLimitation (103) to pass to `r.attack()`. It runs only when called.

```python
from lexpile.patentprosecution.officeaction import use_judge, Verdict

def my_judge(question):            # question.prompt() gives a ready-made prompt
    ...call a model...
    return Verdict(ok, reason, by="model name")

use_judge(my_judge, cache="judgments.json")
```

Verdicts are cached by the content of the question, so re-running a script or reusing a fact
costs nothing and gives the same answer. A pass is recorded as `hunch`, never more. The key always
holds the installed judge's model and prompt version when the judge callable carries them
(`adapters` set `.model` and `.prompt_version`; the judge prompt is `adapt-judge/0.5`, the kind lines
`patents-judge/0.2`); an unnamed stub judge keeps a stable key. The kind lines are the 0.2 lines of
lane RULES' proposal (D.3): each names only the blocks its prompt has (STATEMENT, TEXT, POINTS TO
TEST). A hash of `judge.KINDS` is pinned beside `PROMPT_VERSION` (`judge.KINDS_SHA256`): changing a
line without a new version fails a test, so an old cached verdict never answers a reworded question.
A kind added later carries its own version (`judge.KIND_VERSION`, e.g. `defines`:
`patents-judge/0.2+defines.1`) and its own pinned hash (`judge.KIND_SHA256`), so adding it rewords no
other question and every cached verdict keeps its key.

Live runs (8 December 2026, lane REAL): 369 distinct questions on the three real cases, about 574
`claude -p` calls. Kinds asked live at least once: `supports`, `absent`, `absence-hit`, `claimed`,
`relevant`, `guard`, `matches`, `sufficient`, `same-passage`, `combination`, `mapping`,
`rationale-findings`; `defines` twice on 19658292 (lane FIXES: both "may be any" sentences refused).
Never yet asked live: `figure`, `rationale-gap`, `described`, `differs`,
`engages`, `corresponds`, `cures`.

Rerun after the rule sentences and kind lines (8 December 2026, lane APPLY; 346 calls, writer off):
draft errors 4 -> 0 for the reply actually filed in 18/411,942 (it now compiles at draft, on 2
judgments), 4 -> 3 for the drafted reply, 27 -> 26 on 19/082,775 and 44 -> 29 on 19/658,292;
`sufficient` accepted 12 of 23 on 19/658,292 (1 of 27 before). These are single runs, not
measurements; the readings of what still refuses are in `lanes/APPLY/NOTES.md`, and the doubtful
ones in `lanes/APPLY/EMPIRICS-NEEDED.md`.

`examples/real_run.py --live` installs the record look-up (`use_record(m.record)`, two look-ups per
question unless `PATENTS_LOOKUP_BOUND` says otherwise), so a judge may read another passage where
its kind allows (`judge.LOOKUPS`); `prefetch` keeps the look-ups on the cached verdict, so a
`supports` pass that needed another passage is still `wrong-pinpoint`. In `sufficient`, each
quoted premise is followed by its labelled passage, and an element's mapping by the text the
examiner cited. A long passage is shown as a window around its quotation, never cut inside it. When
the pack scheme has no rule slot, the question says so ("RULE: none is shown ...") instead of showing
no rule at all. A `sufficient` question on an element the examiner mapped to figures alone says the
figure is not shown, and a refusal there is the `figure-only-mapping` warning at draft (`figure-unchecked`
at file).

Figures (lane FIGURE, 8 Dec 2026; notes in lanes/FIGURE/NOTES.md). A figure question is shown the
drawing sheet(s) as images. **The record:** `python -m lexpile.patentprosecution.officeaction.load.figures <run> <example dir> [--live]`
writes a figure index on the spec and each reference of an existing matter.json: `"figures": {"Fig. 12":
{"sheets": [{"sheet", "file", "sha256", "source"}], "map_by", "numerals", "numerals_read_by"}}`; the
sheets are copied to `<example>/figures/<doc>/`. Which figure is on which sheet comes from the pack's
`drw/INDEX.md` (a text-layer reading by the pipeline); a sheet the INDEX leaves empty is read by a
narrow image question ("which figure labels are on this sheet?"), cached by sha256 in
`figures/sheet_reads.json`, recorded as a model reading. Numerals the text ties to a cited figure are
read by one narrow reader question per figure over the passages that name it, each answer held by
code to those passages. `Reference.figure("Figure 12")` / `("FIG. 12")` / `("Fig. 12")` -> one entry;
`Reference.figure_images(keys)` -> `Question.images`. **How images are passed:** `claude -p` with
`--input-format stream-json --output-format stream-json --verbose` and still `--tools ""`: the user
message on stdin carries each sheet as a base64 image block after a "SHEET: <label>" line; the model
gets no file path and no tool. The file's sha256 is checked before it is sent; the cache key includes
the sha256s (not paths) and the figure judge's identity. **The judge:** `adapters.claude_figure_judge()`
is a panel of two reads (Sonnet and Opus, `rule="all"`; a split is reported as a split);
`adapters.with_figures(text_judge, figure_judge)` routes questions with images to it and keeps the text
judge's identity (cached text verdicts stay valid); `examples/real_run.py --live` uses it
(`--no-figures` to turn it off). **The questions** are all kind `figure`, a value kind (`shown`,
`not-shown`, `beyond-drawing`), with `judge.FIGURE_RUBRIC` as points to test: use only the sheets and
the text; answer false if a numeral the statement relies on is not on the sheet; `beyond-drawing` for a
material, function, motion or dimension not drawn. They are asked (1) for a `Depicts` fact; (2) for a
fact against an element the examiner mapped to a drawing alone (does the part the fact names appear in
the figure as the examiner's feature?), in place of `same-passage`/`relevant`; (3) for a
`Mischaracterized` dispute of a mapping that cites a figure ("Fig. N does not show <limitation> as the
examiner mapped it"; refused: `figure-shows-mapping`; beyond a drawing: warning `figure-beyond-drawing`);
(4) in `survey()` for a figure-only mapping. The argument's `sufficient` question gets one
"FIGURE JUDGMENT (..., sheets shown: ...)" premise per figure judgment. The certificate lists
`figure_judgments` with the sheets shown. `figure` has its own assumed rates
(`judge.ASSUMED_BY_KIND`: false accept 0.05, false reject 0.10; placeholders, unmeasured). With no
sheet in the record (Denton and Shinde in 19658292), or a judge without `sees_images`, nothing is
asked: `not-judged`, `figure-only-mapping` at draft, `figure-unchecked` at file, as before. Not
verified: no person has checked the figure verdicts beyond the ten read in lanes/FIGURE/NOTES.md, and
the INDEX's text-layer labels are taken as given (its "61"/"81" for 6I/8I are left as they are).

### Figures: what is looked up, what is quoted, what is judged (lane FIG2, 8 December 2026)

Operator ruling: "accept the 5-10% error rate for now. But keep it AI judged. It should be possible to add a
human review notice to it." A figure fact is split into three parts:

- **Looked up.** Which numerals are printed in which figure comes from the **sheet inventory**:
  `python -m lexpile.patentprosecution.officeaction.load.inventory <example> --live` (or lanes/FIG2/run_inventory.py) puts one narrow
  image question to each sheet the examiner's mappings cite, twice (Sonnet and Opus, `adapters.claude_inventory_reader`):
  the orientation, the figure labels, every numeral as printed. The answers are cached by sha256 in
  `figures/sheet_inventory.json` and stored on each sheet (`sheet["inventory"]`, with `read_by`). A numeral is
  *present* when both reads list it, *uncertain* when one does, *absent* when neither does.
  `Reference.presence(fig, numeral)` is the lookup. Each presence a printed fact rests on counts once in the
  allowance class `sheet-inventory` (assumed q 0.0029, no better than one figure judgment; unmeasured): once per
  (reference, figure, numeral), however many facts rest on it. A lookup that only clears a text fact's relevance to
  a figure-only mapping costs no integrity (no printed statement rests on it; relevance is persuasion); it is
  counted in the FIGURES line (lane FRICTION2). The report prints one line per class: count, rate and factor.
- **Shown upright.** When both reads give the same orientation, an upright 8-bit grayscale copy is written beside
  the sheet (`figures/<doc>/upright/`, rotated by the package's own PNG code; no cropping), and every figure question
  is shown that copy. The sheet label says "shown upright (rotated N degrees clockwise)".
- **Quoted.** `Depicts(ref.figure("FIG. 12"), numerals=(152, 20), text=ref.cite(quote, where))` is a *text-first*
  figure fact. The figure supplies only presence (looked up). What the part is comes from the quotation, checked
  by code. No image is judged. Each numeral must be in the quotation (`numeral-not-quoted`). A numeral neither read
  lists is `numeral-not-in-figure`. A numeral only one read lists is put to the figure panel as a narrow presence
  question. About the applicant's own figures this is the only form allowed: a visual reading of our own drawings
  is `own-document-paraphrase`.
- **Judged (visual readings).** Arrangement, orientation and relative position that no text states are
  `Depicts(ref, "Fig. 5", "statement")`, the dispute of a figure mapping, and a fact read against a figure-only
  mapping that no lookup settles. They are judged by the figure panel (two reads), shown the upright sheets, and
  answered `shown` / `not-shown` / `cannot-tell` (or `beyond-drawing`). The figure kind line is
  `patents-judge/0.2+figure.2`, and the panel combines the reads in code (`adapters.combine_figure_reads`):
  - every read shown -> shown;
  - any read not-shown -> not-shown;
  - otherwise cannot-tell.

  "Cannot tell" is neither a refusal nor an integrity error. It is reported `figure-undetermined`, a warning at
  draft. At file level it is an error only when the review notice is on. It is left out of the integrity product,
  and counted and listed (`confidence["figure_readings"]`).
- **Which sheets a dispute shows.** The dispute shows the sheets of the figures the element's mapping cites. It also
  shows the sheets of the figures the limitation's wording depends on: for "the X", the examiner's mapping of the
  element that recites "a X". The cap is 4 sheets, and the verdict lists the sheets shown.
- **A fact on a figure-only mapping.** Code settles it first:
  - a text-first fact on the cited figure;
  - a verbatim quotation that names the cited figure;
  - a numeral the fact quotes that the reference's text ties to the cited figure, or that the inventory lists there.

  A quoted numeral that neither read finds is never a refusal by itself, because a part can be drawn unlabelled.
  The judge is told and reads the sheets.
- **Only when the argument asserts something about the figure** (lane FRICTION2). A figure judgment (the dispute,
  a fact read against a figure-only mapping, the softened `sufficient` refusal) is asked only for an argument with
  a `Depicts` fact. A figure-cited mapping answered from the reference's text (quotations), or by the designation
  argument, gets no figure judgment: code settles relevance as above or the text `relevant` question decides, a
  `sufficient` refusal is an ordinary refusal, and one info line (`figure-not-read`) lists those limitations.
  `figure-unchecked` at file still fires for an argument that depends on an unread figure.
- **Human review notice.** `check(..., figure_review=True)` (and `certificate(..., figure_review=True)`) lists every
  visual reading under "figure readings for human review", with its statement, the sheet file(s) and the two reads'
  answers. `r.confirm_figure(item, by="name", answer="shown")` records a person's reading: the item then counts as
  confirmed (exact, out of the product), with the confirmer named, and the check follows the person's answer. With
  the notice on, an unconfirmed visual reading is `figure-unconfirmed` at file level.
- **Bare figure mapping.** When the examiner cites only a figure (or a direction in one) and names no numeral,
  `survey()` reports `bare-figure-mapping` (info). It is found by code, with no figure judgment. `candidate()` returns
  `PrimaFacieNotMade(element, Recites(element), NoPartDesignated(action, rejection, element),
  rules=("particular-part", "pertinence-explained"))`. That is the pack scheme `prima-facie-case-not-made`, with its
  side premise an absence over the office action, and the two sentences of 37 CFR 1.104(c)(2) quoted from extracts
  pinned against the live eCFR (as of 2026-12-07). `NoPartDesignated` checks, by code, that the examiner's words
  are in the action and contain no reference numeral.

Examiner pinpoints are written in record form at load: each mapping feature keeps the examiner's
`where` as written and gets `keys` (the record's own passage keys: "P0071", "para. 71", "¶71",
"[P0018-P0019]" and ranges -> "[0071]"...; "Fig. 4"/"Figure 4" -> "Fig. 4"; "abstract";
"claim N") and `unresolved` (parts no code rule resolved; flagged, never guessed).
`Reference.passage()` accepts a list of keys. Figure names come from the reference's own text.

### Narrow by default, the record on request

A question shows the judge only the few labelled lines it needs. That default must already hold
what a competent reader needs (amendment support shows the added words and the passage; `engages`
shows the earlier argument, the reply and the new premises; `corresponds` shows both claims),
because judges do not reliably ask for more. Beyond that, a judge may look things up in the whole
file history, `m.record`: the specification, every reference, and the documents listed under
`"record"` in matter.json (earlier actions and responses, claim versions, drawings, IDS, notices,
interview summaries). `m.record.get(id)`, `.passage(id, where)`, `.find(words)`, `.list(kind=)`
and `.index()` (what is there, without the text).

Turn it on with `use_record(m.record)`. A judge that takes two arguments then gets
`lookup(doc_id, where_or_words)` and the question's `lookups` index (id, kind, date, title,
pinpoints); `judge.LOOKUPS` says which documents each kind may look in. At most three look-ups per
question (`use_record(..., bound=)`, or for one check `r.check(..., lookup_bound=)`). A bound of 0 turns
look-ups off with the record still installed: every question is one call with no look-up index, the
same key as with no record, so the measured records (measured with no look-ups) match (lane FRICTION2).
The report header has a `LOOK-UPS:` line with the bound and the look-ups the verdicts used. Every one served is logged with the verdict and printed under
that judgment in the certificate, so "what the judge was shown" stays true. The cache key covers
the index. A one-argument judge works as before, with no look-ups, and nothing is looked up unless
the judge asks. For kinds tied to a pinpoint (`supports`, `described`; `judge.PINPOINT_BOUND`),
a pass that needed another passage of the same document is not a pass: the fact gets
`wrong-pinpoint` with the place that did support it (warning at draft, error at file).

### The judge's own record

Decided 8 December 2026: the judge stands in for human sign-off on citations. The risk is
accepted for now, and each kind of judgment is to be studied until its error rate is known.
The target for citations is 99.5%.

- `judge.sample_for_review(n, kind)` draws accepted verdicts at random for a person to check.
- `judge.label(key, truth, by)` records what the person found. Labels live in the cache file.
- `judge.measured(kind)` gives the record so far: how many accepted verdicts were checked, how
  many were false accepts, and a 95% upper bound on the false-accept rate.
- `use_judge(..., records={...}, require=0.005)` makes the file level refuse a response unless
  every kind of judgment it used has a record whose upper bound is at or below 0.5%.

Showing 99.5% takes about 600 checked cases with no false accepts (598 exactly). Three misses
in a thousand does not show it. The figure is per citation: twenty citations at 99.5% each are
all right about 90% of the time.

### Measured rates, shipped (lane EXEG, 8 December 2026)

`src/lexpile/patentprosecution/officeaction/data/measured-rates.json` holds the empirics seat's track record (study at commit
08c29f4, reports under `et1_patents/judge_expand`) and is loaded by default:

| model | `supports`: bad passed | sound refused | `absent`: bad passed | sound refused |
|---|---|---|---|---|
| Sonnet (`claude-sonnet-5-5`) | 1 of 600 (two sets pooled) | 1 of 200 | 0 of 300 | 0 of 60 |
| Haiku (`claude-haiku-5-5`), read 1 | 9 of 300 | 0 of 100 | 0 of 300 | 5 of 60 |

Sonnet's `supports` record pools two sets at the same commit and byte-identical prompts
(`judge_expand`: 1/300, 1/100; `judge_expand2`: 0/300, 0/100; both sources and the pooled n are in
the file). The pool was fixed before the second run but after the first was known, so it is a
pre-set combination, not a blind one. Its limits travel with it: the faults were written by Opus
from three public cases and six references, and the second set's may be plainer (its item check
failed none of 400). The bounds are the library's own (one-sided 95% Clopper-Pearson: 0.79% bad
passed, 2.35% sound refused). Recomputed from the cache, no model call
(`lanes/OBJ/integrity_from_cache.py`): integrity 19082775 0.9535 -> 0.9612, 19658292 0.9541 ->
0.9583, 18411942 0.9955 -> 0.9964.

A record is used **only** when the judge in use is the configuration measured: same model, same
adapter prompt (`adapt-judge/0.5`) and system line, same kind prompt version and hash, one read,
no look-ups, default effort. Anything else (another model, a panel, a stub, another version, an
effort setting, look-ups) falls back to the assumed rates. `judge.measured_mismatch(kind)` says
why. Because a look-up changes the prompt, a kind whose record matches is asked without
look-ups by default (`use_record(..., lookups_for_measured=True)` restores them and with them
the assumed rates). `use_judge(..., measured=False)` turns the shipped records off; a record
passed in `records=` wins over them.

The integrity figure takes each measured kind at the one-sided 95% upper bound (exact
Clopper-Pearson) of both rates; the point estimate is kept beside it (`all_correct_point`,
`q_point`). Report and certificate give each kind's status: measured (n bad, n sound, source)
or assumed. The headline reads e.g. "integrity partly measured: supports, absent measured; 2
kinds assumed (...)", and the status line says "integrity estimate on assumed rates" (no kind
measured) or "on partly measured rates" while any integrity judgment in the figure is assumed.

**The default integrity model stays Sonnet.** Haiku passed 9 and 10 of the 300 planted
`supports` faults in its two reads (Sonnet: 1) and refused 5 and 3 of the 60 sound absences
(Sonnet: none). Haiku's figures are in the file so that a Haiku judge reports its own, worse,
rates.

**Single read for supports and absent.** `claude_judge()` was already one Sonnet read. The
panel was `examples/real_run.py`'s default for 19082775 (Sonnet and Opus, both must pass), a
configuration nobody measured. `adapters.with_measured(judge)` now routes `supports` and
`absent` to one Sonnet read and leaves every other kind with the panel; the panel's cached
verdicts keep their keys. `use_judge(..., only={...})` asks only the listed kinds (the others
are reported not judged).

## Compiling: structure plus integrity (operator rulings, 8 and 9 December 2026, lanes CONF and GATE)

Confidence is two figures, never multiplied together.

- **Integrity**: is what the response says about the record true? Citations, quotations, support, no new
  matter, no characterization of our own specification or claims. An integrity refusal stops compiling; the
  integrity estimate is advisory (see "The gate" below).
- **Persuasion**: do the arguments carry? The examiner decides that, so a persuasion refusal is scored advice,
  not an error. `check(persuasion="gate")` restores the old rule (default off). A ground that nothing answers
  is still an error.

Every judge kind belongs to one figure:

| kind | figure | reason |
|---|---|---|
| `supports` | integrity | checks our statement against the passage cited for it |
| `absent` | integrity | checks our statement that a reference lacks something against the reference's text |
| `absence-hit` | integrity | rechecks an absence against the text where a search term was found |
| `figure` | integrity | checks what we say a drawing shows against the sheet |
| `matches` | integrity | checks that the author's sentence says no more than its premises: prose says what the program says |
| `restates` | integrity | checks that the code read from a draft says what the draft says |
| `described` | integrity | checks amendment support in the application as filed (no new matter) |
| `guard` | integrity | no sentence characterizes our claims or specification, suggests an interview, or calls a claim element conventional |
| `defines` | integrity | checks that quoted words of our specification are a definition, so no construction is ours |
| `same-passage` | integrity | checks a fact about the record: our passage is the one the examiner cited (open row) |
| `sufficient` | persuasion | whether the premises make out the argument: what the examiner must be persuaded of |
| `follows` | persuasion | whether the quoted premises support the author's one conclusion sentence: where attorney argument concentrates |
| `combination` | persuasion | whether the argument meets the combination as proposed, a legal sufficiency question |
| `rationale-gap` | persuasion | whether a gap in the examiner's reason is shown; reads the action, but the point is argument (open row) |
| `claimed` | persuasion | whether the argument rests only on recited features, a sufficiency test the examiner applies (open row) |
| `differs` | persuasion | whether added words differ in substance from what was found: the amendment's force |
| `engages` | persuasion | whether a new argument answers the examiner's reply |
| `cures` | persuasion | whether a change removes what the item objects to: the examiner decides |
| `relevant` | persuasion | whether a true fact bears on the point it is used against |
| `corresponds` | persuasion | whether an argument reaches a parallel claim; reads two claims, but decides reach (open row) |
| `mapping` | persuasion | survey: whether the examiner's mapping holds, the very question an argument puts (open row) |
| `rationale-kind` | persuasion | survey: classifies the examiner's reason, feeding rationale-gap |
| `rationale-findings` | persuasion | survey: whether the examiner's reason states its findings, a note toward argument |
| `anchor` | integrity | grounds a draft's unquoted statement in the words of the cited passage (verified by code; the statement is then judged by supports) |

Open rows (the assignment is a judgement call; a measurement could move them): `same-passage`, `rationale-gap`, `claimed`, `corresponds`, `mapping`.

### The gate

What blocks compiling (operator ruling, 9 December 2026): a structural error, a failed code check, an integrity
judgment the judge refused, and at file level a question left unjudged. The integrity estimate does not block.

The estimate is figured per rejection (every judgment of the paper's answer to it: its arguments, their facts,
absence-hit rechecks, what its standing rests on), for "other" matters tied to no rejection (amendment support,
new claims, answers to findings and finality), and for the whole paper. A judgment two rejections share counts in
both. The report line `INTEGRITY ESTIMATE (advisory, not a compile condition; ruling 2026-12-09)` gives all of
them. Each figure under `integrity_threshold` (default 0.99, settable on `check()` and `compile()`; None means no
threshold and no advisory) raises `integrity-estimate-low`, severity advice, naming the bucket, the figure, and the
accepted judgments by kind and basis (measured or assumed). Report, certificate (`gate.estimate`,
`gate.advisories`, `gate.estimate_role`, `gate.ruling`) and the compiled document
(`metadata.confidence.integrity_estimate`) record the figures, the threshold and that it is advisory.

Why: most rates are assumed, so under the earlier rule (whole paper at or above 0.99) the figure mostly counted
statements, and drafters dropped true arguments to stay above it. In 18/792,139 the drafter left out an absence
over Murphy and a claim 21 point because either would have taken the paper to about 0.984.

`check(enforce_estimate=True)` (or `response.ENFORCE_ESTIMATE = True`) restores the 8 December rule for when the
rates are measured: below the threshold, with no integrity refusal to explain it, the report raises
`integrity-below-threshold` (an error) and names the costliest kinds.

The integrity figure is P(no bad item | all accepted) = product of (1 - q_i) over the integrity judgments, where
q = pi*a / (pi*a + (1 - pi)*(1 - b)): pi is the prior that an item is bad (`prior_bad`, set per source; the
default 0.05 is assumed), a is the judge's false-accept rate and b its false-reject rate. Beside the figure the
report gives the union-bound floor, q by kind, the expected number of undetected defects (the sum of q), and the
same per rejection. The old product of (1 - a) is kept only as the diagnostic `catch_all_if_all_bad`.

- A panel uses a joint false-accept rate (`use_judge(joint_false_accept=...)`). Until one is measured, the
  placeholder is the smaller single rate, with no credit for independence.
- A fact accepted after k tries has a = 1 - (1 - a)^k; a pass after a refusal is noted (`reworded-after-refusal`).
- Code checks are exact (q = 0): verbatim quotation at a resolved pinpoint, claim wording, authority wording.
  A quotation matched with an allowance (elision, brackets, a span, OCR page placement, an OCR-confusable label,
  a translation) belongs to a class with its own placeholder rate. The certificate counts each class.
- **Exact vs judged, what "exact" means (lane MECH, 12-08).** A quotation is exact only when it is a whole run of
  the source's tokens (words, numerals, single punctuation marks; `model.tokens`) inside the passage of a resolved
  pinpoint: it begins and ends on token boundaries, so "18" never matches inside "183", "safe" never inside
  "unsafe", and no quotation starts mid-word. A resolved pinpoint is an index key or a form `Reference.resolve`
  reads ("P0071", "para. 71", "¶ 71", "[0147], [0150]", "page 3, lines 1-5", "p. 3", "pp. 2-3", "cl. 4"); a
  compound pinpoint is matched passage by passage, never across two passages that are not neighbours. Before
  matching, both sides are folded (`model.FOLDINGS`: ligatures, soft hyphens and zero-width marks, typographic
  quotes, dash look-alikes, special spaces; and a hyphen at a line break); a folding is normalization only and is
  listed on the pincite (`Pincite.normalized`). Everything else is not exact:
  - a quotation found only in another passage (the neighbouring one included) is the error `wrong-pinpoint`;
  - a quotation that runs from the cited passage into its neighbour is verified in the class "adjacent-passage span";
  - an elision is never exact ("elided quotation"): each part verbatim and in order inside the cited passage, and
    when the source's own gap text holds a word of the closed list `model.ELISION_NEGATIONS` (words that reverse
    the meaning: not, no, never, without, neither, nor, cannot, "n't", fails ...) the error `elision-drops-negation`
    names the dropped words; a dropped modal or embodiment qualifier (may, can, optionally, "in some embodiments",
    preferably, about) is no defect (operator ruling, 8 December 2026) and stays an elided quotation;
  - a bracket alteration is "bracketed alteration";
  - O/0 and l/1/I read alike, in pinpoint labels only ("P0090" against OCR "POO9O"; never the words of a quotation),
    is the class "ocr-confusable";
  - a pinpoint no rule resolves ("col. 3, ll. 1-5" in a paragraph-numbered reference, "Abs.") falls back to the
    whole document: status `found`, class "window match, pinpoint not resolved", never verified, an error at file.
  `Pincite.exact` says which; `Pincite.code` names the failure (`quote-not-found`, `wrong-pinpoint`,
  `elision-drops-negation`). Measured by planting faults: `lanes/MECH/NOTES-MECH.md`.
- While the rates are assumed, the estimate line says "integrity NOT MEASURED: figure computed from assumed
  rates" and the head says "compiles (integrity estimate on assumed rates: advisory, not a compile condition)".
  `check(require_measured=True)` refuses instead (default off).
- The absence search finds a term at the start of a word only (lane GATE): "duct" no longer hits inside
  "product" or "conduct". The end is open, so stems ("calibrat") and plurals still match.
- Extraction recall is 1 for a program. For a draft read by `exegize`, citation recall is not measured.

**What the arithmetic implies.** With pi 0.05, a 0.02 and b 0.05 (all assumed), one text judgment has
q of about 0.0011, so about nine accepted judgments reach 0.99 and no more. A figure judgment (a 0.05, b 0.10)
has q of about 0.0029. A response with twenty or so integrity judgments sits under 0.99 on placeholder rates.
That says the rates are unmeasured; it is not a finding about the response, which is why the figure is now
advisory. Lowering the rates to make figures look better is not allowed. The way to a figure that means something
is measurement (`lanes/CONF/EMPIRICS-NEEDED.md`); a quotation needs no judgment at all.

### Scores

Three scores, never multiplied together, shown beside the gate: persuasiveness, robustness and assertiveness.
Robustness and assertiveness are deferred by the operator (12-08). Their slots report "not estimated
(deferred)". Persuasiveness is now a view per rejection (lane INFER): each rejection is answered-and-carrying
(every persuasion judgment its arguments rest on passed), answered-doubtful (answered, but some claim is carried
only by an argument with a refused persuasion judgment), or unanswered, with an estimate per rejection (the
weakest claim's product of (1 - a) over its passing judgments; a refused one counts its false-reject rate). The
score is the weakest rejection's estimate: judge only, unmeasured, not combined with any base rate. One refused
judgment no longer zeroes the whole response; the old all-correct product is kept as a diagnostic
(`all_correct_product_diagnostic`). Its truth label is the examiner's next action. A base-rate slot (`Response.set_base_rate`) takes
{p_reject_next, unit, posture: {action_type, reply_kind, after_final}, n_examiner, n_art_unit, as_of, source}.
The combination logit(p) = c0 + c1*logit(prior) + c2*judge_score has no coefficients yet, so the prior and the
judge score are shown side by side, uncombined. `compare()` shows integrity (estimate, advisory or enforced) and
the three scores.

### Amendment cost and allowable claims taken in full (lane COST, 9 December 2026)

Code computes two things from the response and the record. Both are reported only: they raise no issue, ask the
judge nothing, gate nothing, and are not persuasion scores. `Response.amendment_cost()` returns them (module
`cost.py`). `check()` stores them in `report.confidence["amendment"]` and prints a short report section headed
"AMENDMENT (computed by code, not judged; not a forecast)". The certificate carries them as `amendment`, and the
compiled document carries them as `metadata.confidence.amendment`.

- **Amendment cost.** These figures cover each independent claim the response amends and each new independent
  claim. The word counts compare the claim as examined with `claim_text(n)`: words before and after, and words
  added and deleted by a word-level diff. Element ids are listed as added, changed (`1.c -> 1.c'`) or removed.
  Each piece of added text gets a source, using the classes of the study's fact card
  (`studies/examiner-prediction/harness/prompts/H3_card.md`):
  - `dependent claim in full` or `in part`: every element of an examined dependent claim, or some of them, occurs
    in the added words, compared as whole tokens. An incorporation counts as in full. The entry also says what the
    action said about that dependent claim: allowable, or rejected in which rejections, and whether on the same
    references as the independent claim.
  - `formal only`: only answers to 112(b) or objection items use the amendment.
  - `description`: the support pinpoint is in the specification, and no dependent claim's element is in the words.
  - `undetermined`, with the reason: for example, no support pinpoint, or words that sit inside a claim's text but
    match none of its elements whole.

  The response also lists claims cancelled, claims added and dependent claims re-pointed, and gives totals per
  rejection and for the whole response.
- **Allowable claim taken in full.** This covers each rejected independent claim and each claim the action
  indicated allowable (status `objected-allowable`). Every element of the allowable claim and of each intervening
  claim must be carried. It can be carried by the amended base claim, or by a new independent claim that also
  carries the base claim's elements: either the same element object or its words as whole tokens. The result is
  one of: taken in full; in part (with the missing element ids); not taken; or no allowable claim indicated in the
  action. `every_rejected_independent_took_allowable_in_full` is the paper-level flag.

What these are and are not: counts from code, which do not predict the examiner. In public data, amended claims
were more often rejected again than unamended ones. A claim that took in an allowable claim in full was almost
always allowed. Both are exploratory findings of the examiner prediction study, which is not yet published,
and are not performance figures.

### Quoting (operator, 8 December 2026)

- **Our own documents** (specification, drawings, claims): quotation only. A fact is
  `Teaches(spec.cite(quote, where))` with no author sentence. A paraphrase is the integrity error
  `own-document-paraphrase`, and no setting allows it. Elided or bracketed quotations of our own documents are
  `altered-quotation`.
- **Other documents** (references, the Office Action): a paraphrase is allowed, anchored by the verbatim
  quotation. It is judged by `supports` and counts its q. The `supports` rubric uses the advocate standard: a fair
  restatement close to the text passes (`patents-judge/0.2+supports.2`). A fact with no author sentence is exact.
- The fact sentence is generated from a template ("Smith states: “...”"), and the prose writer keeps it word for
  word. `exegize` reports `citation-without-quotation`.
- The report gives, per response, the quoted-only and the paraphrased-and-judged counts, and the integrity figure
  both as is and as if every paraphrase were replaced by its quotation: the price of paraphrase.

These figures estimate whether the checks are right. They are not the chance the examiner agrees, and they leave
out stages before the judge (reading the action, a model claim splitter, reading a draft), which are listed under
`confidence.stages`.

## Inferences, composition and styled rendering (lane INFER, 8 December 2026)

Operator: "the actual arguments are just a prose version of the legal standard and the cited passages.
Arguments can be reconstructed from that." So no argument takes free `text=` any more (a `TypeError`); its
sentence comes from its scheme. What is left over is an `Inference`, the only place an author writes a
sentence of argument:

```python
step = Inference("Fixing Smith's lid to its base would defeat Smith's stated object", purpose, lifts,
                 backing=None)            # premises are facts (or other inferences), never strings
r.attack(rej_103, DefeatsReference(purpose, lifts, step))
```

It is guarded (integrity: no scope characterization, no interview, nothing called conventional; guard.4 is told
whose document each premise is), and put to one narrow persuasion judgment `follows`, shown only the premises'
sentences and the conclusion. A conclusion that only restates a premise is `inference-restates-premise` (info,
by code when exact, else by the judge's value). An inference with no backing (a `Filed` declaration, a further
quotation, an authority) carries the advice `inference-unbacked`: attorney argument an examiner can dismiss. In
Lexpile it compiles as a `needs_support` sentence: a warning at draft, an error at file. A `NoRationale` reason
string is read as an implicit inference on the examiner's words.

`Report.confidence["composition"]` (and the certificate, and the report's COMPOSITION / INFERENCES lines) counts,
per response and per rejection: facts quoted only / paraphrased, own-document paraphrases, absences, claim
recitations (distinct limitations), figure readings, authorities, filed papers, examiner statements, arguments
by scheme, inferences backed / unbacked / implicit, and lists each inference with its premises and its `follows`
verdict. `confidence["persuasion_by_rejection"]` is the per-rejection view described under Scores.

Styled rendering: `r.prose(writer, style=...)` / `r.render(writer, style=...)`. Code writes the starting text; the
writer (`adapters.claude_writer`, prompt adapt-writer/0.2) may reword the advocate's layer only, and is given the
paragraph's LOCKED spans: quotations with their pinpoints, rule sentences, claim text, every sentence about our
own specification or claims, amendment text, and every Inference conclusion. Code checks each span after
rendering, as an exact substring in order; a paragraph that alters or drops one is refused
(`render-altered-locked`) and the template used. The claim listing is never sent to a writer.
`adapters.round_trip(r, writer, reader, style=...)` reads the rendering back and compares it, and prices it:
every fact the rendering states in new words is a new paraphrase, put to `supports` (integrity factor); one
about our own documents is refused outright.

A judge that returns None (or no boolean `ok`) is a malformed answer: recorded in `judge.config.malformed`,
not cached, and the question counts as not judged.

From the blind drafter's pass on 19082775 (lanes/INFER/NOTES-INFER.md): figure questions on disputed mappings
take the author's polarity; narrow questions show the examiner's neighbouring mappings; claims rejected in a
rejection that builds on (or relies on) another ride on a valid argument against the base claim's element made
there, unless their own rejection maps that element anew; a quotation at the place the examiner cited answers
that reference under 103 (`Argue("no-obviousness-missing-limitation", element, quoted_teaches, absent_other)`);
`m.rejected_pull_up_options()` lists rejected dependents as pull-up candidates, each flagged `needs_argument`.

## The record (matter.json, 0.2; 0.3 additions)

All new fields are optional; 0.1 files load unchanged. 0.3 adds: `ground` may also be a pack
ground name (`double-patenting`, `112a-enablement`, ...); an optional `basis` on a rejection, an
item or a rationale (`written-description` / `enablement` for 112(a); `103-official-notice`,
`103-design-choice`, `103-ranges` for 103); and `record: [{id, kind, date, title, text |
text_file, passages}]`, the file history.

- claim: `status` (`rejected` | `allowed` | `objected-allowable` | `withdrawn` | `cancelled` |
  `pending`; derived when absent), `status_note`, `oa_page`.
- mapping: `element`, `reference`, `where`, `feature`, `oa_page`; `features: [{feature, where,
  kind: text|figure}]` (the old single where/feature is a one-item list); `unmapped_part` (a
  verbatim slice of the element mapped to nothing); `acknowledged_missing`; `examiner_words`;
  `pinpoint_scope` (`"unclear"` or element ids).
- rejection: `ground` (`102` `103` `112a` `112b` `101` `odp` `objection` `other`), `items: [{id,
  text, claims, oa_page}]`, `by_reference: {"13": 1}`, `corresponds: {"13.c": "1.c"}`, `builds_on`
  (whole rejection) or `relies_on: {"<claim>": {rejection, claim}}` (per claim), `rationale` and
  `rationales: [{text, oa_page, claims}]`, `stated_claims`, `acknowledged: [{text, oa_page,
  reference}]`.
- reference: `language`, `translation: {text | text_file, source, passages}`, `figures`.
- matter: `prior_rounds: [{round, arguments: [{id, rejection_ground, scheme, element_text,
  summary}], examiner_reply: [{answers, text, oa_page}]}]`, `findings` (and LOAD's
  `interpretations`, read as findings), `stages`, `read_by` (recorded as a stage).

## Answering every ground

Art grounds are answered as before. For the rest, each item the examiner raises needs an answer
(`rejection-unanswered` names the item). Every argument names a scheme of the Lexpile pack
`us-patent-prosecution` 0.3.5; patents invents none of its own (two non-arguments, below, are not schemes).

**The scheme table is read from the pack.** A copy of the pack JSON ships in `lexpile/patentprosecution/officeaction/data`
(version and sha256 in `rules.PACK_VERSION` and `rules.PACK_SHA256`). `rules.SCHEMES` takes from
it the 39 scheme names, the grounds each answers (the pack grounds that list it), the premise and
side-premise slots (types, numbers, source kinds) and the critical questions. Only the rule
sentence each scheme rests on is chosen here (`rules.SCHEME_RULE`). `rules.use_pack(path)` reads
another pack file. A test fails if the copy, its hash and the table disagree, and (when Lexpile
v0.3 is on the machine) if the copy differs from the operator's pack.

**Ground names.** matter.json keeps LOAD's short names; one table maps them
(`rules.pack_grounds`): `odp` is `double-patenting`; `112a` is `112a-written-description` or
`112a-enablement` by the item's `basis` (when none is recorded, either family is accepted and an
info `basis-not-recorded` says so); a 103 `basis` adds `103-official-notice`, `103-design-choice`
or `103-ranges`; every ground also takes the pack's `any` schemes.

**`Argue(scheme, target, *facts, text=)` works for any pack scheme.** The target is an element, a
rationale, an item id (None: the whole ground), a finding (`r.answer("F1", ...)`), an amendment,
or `"final"` (`r.answer("final", ...)`). Premises may be facts, `Recites`, an `ExaminerSays`, an
amendment, or `Filed("...")` (a procedural act). The check is the pack's: the scheme must fit the
ground (`scheme-does-not-fit-ground`), and the premises must fill its slots, counted as the
Lexpile validator counts them (`scheme-missing-premise` names what is missing, e.g. "a fact
citing the application"). Then the `sufficient` judgment with that scheme's critical questions.
Named classes for the schemes the real cases need first:

| class | pack scheme |
| --- | --- |
| `EligibleNoException`, `EligiblePracticalApplication`, `EligibleSignificantlyMore` | `eligible-no-exception-recited`, `eligible-practical-application`, `eligible-significantly-more` |
| `WrittenDescriptionShown`, `EnablementShown` | `written-description-shown`, `enablement-shown` |
| `DefiniteAsWritten`, `IndefinitenessCured` | `definite-as-written`, `indefiniteness-cured-by-amendment` |
| `MeansPlusFunctionSupported`, `ClaimConstruction` | `means-plus-function-supported`, `claim-construction` (112(f) findings; a construction only by verbatim definition, see below) |
| `PatentablyDistinct`, `TerminalDisclaimerFiled` | `claims-patentably-distinct`, `terminal-disclaimer-filed` |
| `ObjectionCured`, `ObjectionTraversed` | `objection-cured-by-amendment`, `objection-traversed` |
| `PrimaFacieNotMade`, `FinalityPremature` | `prima-facie-case-not-made`, `finality-premature` |

The 0.2 answer classes stay, and now map to pack schemes:

| argument | scheme |
| --- | --- |
| `CureByAmendment(item, r.amend(...))` | objection: `objection-cured-by-amendment`; 112(b): `indefiniteness-cured-by-amendment`; 112(a): `distinguished-by-amendment`; 101 and double patenting: none in the pack (`no-pack-scheme`; use `Argue`) |
| `Traverse(item, *facts)` | 112(a): `written-description-shown` / `enablement-shown` by basis; 112(b): `definite-as-written`; double patenting: `claims-patentably-distinct`; objection: `objection-traversed`; 101: name the step with a named class |
| `TerminalDisclaimer(item, over=)` | `terminal-disclaimer-filed` |
| `CorrectedDrawings(...)`, `AmendSpecification(...)` | `objection-cured-by-amendment` (the kind of cure is a field) |
| `HoldInAbeyance(item)` | `held-in-abeyance` (pack 0.3.4; objections only, rare by operator ruling): an `argument` on the rule `abeyance` (37 CFR 1.111(b)) and the item; on any rejection `abeyance-not-allowed` |
| `AcknowledgeAllowable(item)` | **not in the pack**; structural, not judged. The claims must be listed as allowed or objected-allowable (`not-allowable`); each is clear only once every claim it depends from is clear. Compiles as a procedural sentence and a conclusion |
| `FallsWith(item, with_=(ids))` | **not in the pack**; a derivative item ("rejected as incorporating the deficiencies of claim 1"). Not judged; it stands when every item it names has a valid answer. Compiles as a conclusion over those answers |

**Filed premises.** `Filed("...")` is a fact about the applicant's own paper. It is taken as given,
shown to the judge labelled "the applicant's own paper, taken as given", and listed in the
certificate (`"filed"`) as "asserted by the applicant's own filing, not checked". What a scheme
genuinely needs from it is a named field checked by code: a terminal disclaimer needs
`ownership="common"` or `"joint-research-agreement"` (on `Filed` or `TerminalDisclaimer`), else
`td-ownership-not-stated`. Nothing checks the assignment record.

**Authorities.** `Authority(cite, proposition, quote=, section=)` is a premise of law (it compiles
as a `rule` sentence). The quoted words are looked for, with the pincite matcher's folding, in the
pinned extracts under `lexpile/patentprosecution/officeaction/data/authority/` and, if `PATENTS_MPEP_CACHE` names one, in the local
MPEP cache; found, the link is verified and a `supports` judgment asks whether the words carry the
proposition; not found, `authority-quote-not-found`; no quotation, `authority-unchecked` (warning at
draft, error at file). The proposition is ours, so it is guarded; the quoted words never are.

`r.amend(claim, replace=(old, new))` replaces words wherever they occur in the claim;
`r.amend(claim, insert=(new, after))` inserts words after the first occurrence of `after`. New words
need support in the application as filed unless every word is already in the claim or the claims it
depends from (articles aside); with support, `described` is asked. `r.claim_text(n)` gives the claim
as amended in full. An objection to a claim found allowable falls away when its base claims
are no longer rejected. `r.amend(claim, delete="words")` deletes words (no support needed);
`r.depend(claim, on)` and `r.add_claim(...)` change the claim tree. Findings outside any rejection
(a 112(f) interpretation) are answered with `r.answer(id, Argue(...))`, `r.address(id, text)` or
`r.leave(id)`; at the file level an unaddressed finding is a warning.

`m.allowable()` lists allowed and allowable claims; `m.pull_up_options()` returns every pull-up
they make available, each a Response that compiles at draft; `compare(..., options=True)` shows
them next to your strategies.

An argument the examiner already answered in an earlier round raises `already-answered`
(warning at draft, error at file) unless it carries `rebuts=Rebuts(reply, *new_facts)` and the
`engages` judgment passes.

### Claim construction: only a verbatim definition (operator ruling, 8 December 2026)

A response never says what a claim term means in its own words. A claim-construction answer
passes only when it quotes, word for word, a definition the specification itself gives:

```python
d = Definition("lever", spec.cite('the term "lever" refers to a rigid bar that turns about a fixed pin',
                                  "[0005]"), verb="refers to")
r.answer("interp-1", ClaimConstruction("interp-1", Recites(lever), d))
```

- Code checks the quotation at the pinpoint (a paraphrase raises `QuoteNotFound`, or is
  `quote-not-found` under `lenient()`), that the quoted words contain the term
  (`definition-term-not-quoted`), that the term is in the claim words the answer recites
  (`definition-term-not-in-claim`), and that the definition comes from this application's
  specification (`definition-not-from-specification`).
- One narrow judge question (`defines`), shown the term and the passage and nothing else, asks
  whether the quoted words define the term rather than give an example, an embodiment, or what it
  "may include" or "may be". A no is `not-a-definition`.
- The only sentence printed is the template: The specification states that "<term>" means (or
  "is defined as", "refers to") "<exact words>", cited to the pinpoint. A `text=` on a
  claim-construction answer is `forbidden-statement`; without a `Definition` it is
  `missing-definition`. Any other author sentence stating what a claim term means is still caught by
  the guard (`forbidden-statement`).
- Where the specification defines nothing (19658292), answer a 112(f) finding with
  `MeansPlusFunctionSupported` (the specification discloses structure) or `r.leave(...)`, and record
  in GAPS what a draft argued that the library will not say.

### Held in abeyance: form objections only, and rarely

`HoldInAbeyance` is refused on any rejection (`abeyance-not-allowed`): 37 CFR 1.111(b) allows a
request that "objections or requirements as to form not necessary to further consideration of the
claims be held in abeyance until allowable subject matter is indicated", and MPEP 804, subsection
I.B.1, says a terminal disclaimer or a showing of patentable distinctness "should not be held in
abeyance". On an objection it is accepted, and the report always carries an info line
(`abeyance-requested`) naming what the rule allows, since by operator ruling the move should be
rare. Drawing objections are a critical question (37 CFR 1.85(a): not held in abeyance unless the
action says otherwise), not a code check, because telling a drawing objection from another needs a
reading of the item.

## Rule sentences (applied 8 December 2026, lane APPLY)

The rule sentences are lane RULES' proposal (part D.1, `lanes/RULES/RULE-SENTENCES-PROPOSAL.md`),
applied under the operator's rulings of 8 December 2026:

- **Quotation first.** 51 of the 58 rules are the source's exact words (`Rule.form == "quote"`,
  allowing only a bracketed first letter where the source has one). They print in quotation marks
  with their pinpoint, and their Lexpile link carries the words as its `quote`. The 7 paraphrases
  (`enablement`, `teaching-away`, `analogous-art`, `drawing-corrections`, `prior-art-date`,
  `prior-art-exception`, `priority`) are marked, print without quotation marks, and are cited with
  "See"; each carries the exact spans it is built from.
- **Pinned authority.** Every rule ships with a short extract of its authority in
  `lexpile/patentprosecution/officeaction/data/authority/<rule>.txt` (source, section revision mark, date read, sha256), cut from
  the local verbatim MPEP and CFR cache (MPEP R-01.2024, eCFR as of 24 September 2026). Statute
  sentences are matched in the MPEP units that reproduce them; the KSR sentence is the sentence as
  lane RULES recorded it from the opinion (not a fresh copy). A test finds every span of every rule
  in its extract, with no network.
- **Checked by a model, counted as verified for now.** `rules.VERIFIED[key]` records
  `checked_by: "model"`, how, when, the section revision and the sha256 of the text checked;
  `rules.verified(key)` is None once the text no longer matches that hash, so a one-word edit
  un-verifies a rule. The file level accepts a model check under the same accepted-risk decision
  as the judge and says so (info `rules-checked-by-model`); the certificate states that the rules
  were checked by a model, not a person.
- **Statute text is for print only.** `written-description`, `definiteness` and `eligibility` are
  never a judging standard. A scheme the table does not cover falls back to the operative rule of
  its ground (`rules.ground_rule`: 102 anticipation, 103 differences-explained, 112(a) possession or
  enablement by basis, 112(b) indefiniteness, 101 eligibility-burden, double patenting
  double-patenting) or to no rule.
- **No rule slot, no rule.** Where the pack scheme has no rule slot and no exact sentence exists
  (`objection-cured-by-amendment` for claims and the specification, `claim-construction`), the rule
  is `()`: nothing is printed or shown. Pack 0.3.4 (lane FIXES, lanes/FIXES/OPENLAW-CONFLICT.md,
  applied by the operator) lets a `conclusion` rest on an `amendment`, as it already rests on a
  `procedural` terminal disclaimer, so `objection-cured-by-amendment` and
  `indefiniteness-cured-by-amendment` compile as a `conclusion` with a template sentence ("The
  objection issue obj-1 is answered by the amendment of claim 10"), no rule invented
  (`compile.cure_as_conclusion()` reads the loaded pack; force with `compile.CURE_AS_CONCLUSION`).
- **`objection-traversed` needs its rule (pack 0.3.4; lane OBJ).** The rule slot holds an exact,
  pinned sentence of the authority the objection rests on. The examiner's words never fill it.
  See "Objections: rules, roles and the record correction" below.
- **Several rules where the law needs them.** `rules.SCHEME_RULE` gives each scheme a tuple:
  a 103 missing limitation rests on `all-limitations` and `differences-explained`; official notice
  on `official-notice` and `official-notice-scope`; Step 2B on `significantly-more` and
  `step-2b-support` (the MPEP 2106.07(a) III sentence). `Argue(..., rules=(...))` (and the rationale
  arguments) may name others from `rules.SCHEME_RULE_OPTIONS`, e.g. `principle-of-operation`.
- **Words.** Only `official-notice-scope` and `step-2b-support` (`rules.WORDS_ALLOWED`), exact
  quotations about the examiner's assertion, contain "well known", "routine" or "conventional". The
  guard's third fault catches our own sentences calling a claim element or the claimed combination
  any of these; the guard is never asked about rule text.

**Tests versus advice.** The pack file stays byte-identical. At load each critical question is
tagged from a small data file made for this pack version
(`lexpile/patentprosecution/officeaction/data/cq-tags-us-patent-prosecution-0.3.5.json`, after D.5): 79 `test`, 19 `advice`,
7 `other-kind` (judged by `claimed`, `absent`, `same-passage`, `combination` or `described` with
better inputs), 3 `structural` (the terminal disclaimer's common ownership; abeyance on a rejection; whether the record correction's quoted words are in the paper of record). Only test questions go
to the `sufficient` judge, each with the answer that defeats the argument; advice questions come
back to the author as info `author-note` issues on the report, never judged. A question the file
does not name (another pack version) is a test, marked `untagged`. Any `interview` move in the
pack's grounds is dropped at load (`rules.PACK["dropped_moves"]`) and never offered, checked or
printed.

## Objections: rules, roles and the record correction (lane OBJ, 8 December 2026)

**Rules with roles.** The 25 "pin now" sentences of lane RULES' objection proposal (part 2.1)
are pinned with the existing machinery:
- each has an extract in `data/authority/`, a `rules-checked.json` record, and the `e1` tests;
- the extracts were cut from the local cache by `lanes/OBJ/pin_objection_rules.py`;
- `rules.OBJECTION_RULES` gives each rule a role (`requirement`, `limit` or `burden`), its
  targets, and its counterparts. A counterpart is an MPEP section that reproduces the regulation
  and holds the exact sentence, found by the script.

The table covers these 25 plus `drawings-show`, `no-new-matter` and `reasons-stated`. The 18
"on demand" sentences are listed in `rules.OBJECTION_ON_DEMAND` and are **not** pinned.
`ObjectionTraversed(item, *facts, rules=...)` may name any rule in the table except
`claims-differ`.

**No traversal of a duplicate claim on the merits.** Naming `claims-differ` raises an error that
names the two allowed answers:
- a cure;
- the limit rule `duplicate-after-allowance`. It needs the action's own disposition, quoted (an
  `ExaminerSays` or a Teaches from the action), and is refused when either claim is allowed.

**Item fields.** An objection item may carry:
- `cited`: each authority the action cites, as written;
- `target`: claims, specification, title, abstract, drawings, amendment or papers;
- `quoted`: the words the examiner quotes, with the place named.

The action reader asks for them, `load.reading.hold` drops any that are not in the action, and
`load.build` and the loader carry them.

**Checks.** All are code; none reads prose.

| check | when it fires | level |
| --- | --- | --- |
| `objection-cited-not-in-action` | a `cited` entry is not in the examiner's words | error |
| `objection-quoted-not-in-action` | a `quoted` entry is not in the examiner's words | error |
| `objection-no-rule` | a traversal names no rule. The message lists the pinned rules for the target, the cure, and (pack 0.3.5) the record correction | error |
| `objection-rule-not-cited` | a requirement rule answers neither the cited section, its subsections or parent, nor a counterpart | warning at draft, error at file, unless `basis_note=` is an exact quotation from the action |
| `objection-rule-role` | a limit or burden rule is named; allowed whatever is cited | info |
| `objection-basis-author` | nothing is cited, so the author's choice stands and is listed on the certificate | info |
| `objection-rule-wrong-target` | the rule's targets do not include the item's target | error |
| `objection-basis-unpinned` | a cited section has no pinned sentence | info |
| `objection-acknowledge-allowable` | the traversed claims are allowable if rewritten (use `AcknowledgeAllowable`) | error |

The certificate lists each rule-based objection answer under `objection_bases`, with the rule,
its role, what was cited, and who chose it. When the rule is not the cited one, the argument
sentence starts with "The Office Action cites X for this objection. The requirement in point is
Y."

**Quotation-only rules, computed by code.**
- `dependent-form` needs two quotations (Recites): the dependent claim and its base claim. Code
  computes the words the dependent claim adds. If it adds none, the result is
  `objection-dependent-adds-nothing`.
- `title-descriptive` compares the title of record (`Matter.title`) with the preamble of a quoted
  independent claim. Code computes the words they share. If they share none, the result is
  `objection-title-shares-nothing`. The guard stays on.
- 37 CFR 1.83(a)'s second sentence and the "difference in scope" sentence stay out.

**The record correction (pack 0.3.5).** `ObjectionNotInRecord(item, Recites(...))` uses the
scheme `objection-defect-not-in-record`. It applies when the action says the paper holds a defect
at a named place and the paper of record there does not.
- It compiles as a `conclusion` with a template sentence and no rule.
- Code refuses it (`objection-defect-on-record`) when the quoted words are in the paper of record
  at that place. For a claim, that is the claim's text of record; otherwise it is the
  specification.
- On 18411942 obj-1 ("wherein , and when" is in claim 10), only the cure compiles.

Pack 0.3.5 was prepared in `lanes/OBJ/lexpile-proposed`, with the diff in
`lanes/OBJ/openlaw-0.3.5.diff`, and applied to the operator's Lexpile on 8 December 2026. It makes three changes:
- the rule slot of `objection-traversed` takes only the kinds statute, regulation and mpep;
- the new scheme is added;
- `conclusion` may rest on an examiner position plus a fact or claim language.

The pack ships as `data/us-patent-prosecution-0.3.5.json`, with its tag file, and is the
default. The 0.3.4 pack file still ships, only for tests of an older pack (no tag file). Under
0.3.4 (`rules.use_pack`), `ObjectionNotInRecord` is refused by name.
`test_a_record_correction_validates_under_the_operators_035_validator` runs the operator's
validator and skips unless LEXPILE_ROOT holds 0.3.5.

## What code checks

| Check | Code |
| --- | --- |
| Every rejection has an answer | `rejection-unanswered` |
| Every rejected claim is reached by a valid argument or amendment; dependents ride on their parent | `claim-still-rejected` |
| The argument is of a kind that answers the ground (no teaching-away against a 102) | `scheme-does-not-fit-ground` |
| The argument relies only on limitations in the claims as they now read | `unclaimed-feature` |
| A combination is answered as a combination, not one reference alone | `attacks-references-individually` |
| A fact is about a reference the rejection applies, and the passage the examiner cited | `wrong-reference`, `different-passage` |
| Nothing is cited from outside the record | `reference-not-of-record` |
| Every quotation appears where it is cited | `quote-not-found` |
| A reference said to lack something does not contain the search terms | `absence-term-found` |
| An absence claim does not contradict the response's own quotations | `absence-contradicted` |
| Pulling up a rejected dependent claim does not by itself answer that claim's rejection | `claim-still-rejected` |
| An amendment cites support in the application as filed, and the words are there | `amendment-unsupported`, `quote-not-found` |
| An amended claim comes with an argument showing how it avoids the references | `claim-still-rejected` |
| No claim depends from a cancelled claim | `depends-on-cancelled` |
| An amendment after a final action is flagged | `after-final-amendment` |
| A technical statement with no source is flagged | `unsupported-assertion` |
| A quotation with no passage loaded at its pinpoint is only "found" | `pinpoint-unchecked` |
| A figure mapping disputed by an argument that asserts something about the figure (a `Depicts` fact), with no figure judgment | `figure-unchecked` (file) |
| A figure-cited mapping answered from the reference's text or by the designation argument: no figure judgment is asked; one line says the figure itself was not read (lane FRICTION2) | `figure-not-read` (info) |
| A named argument class given a premise kind its pack scheme has no slot for (a check message, never a crash; `Argue` places any premise) | `premise-kind-not-accepted` |
| A reference in a 103 combination is covered by an `Absent`, a quotation at the cited place, or the examiner's concession: recorded on the mapping (structure), or an `ExaminerSays` whose words code finds verbatim in the action, about that reference, tied to the limitation by the record or by one `supports` judgment; certified "conceded by the examiner (quoted)" | `attacks-references-individually` |
| A claim rejected "as claim N" is reached only through matched limitations | `by-reference-unmatched` |
| An argument the examiner already answered engages the reply | `already-answered`, `rebuttal-off-target` |
| A rationale attack reaches only the claims that rest on that reason (and claims built on it) | `claim-still-rejected` |
| Every item of a non-art ground is answered; the answer names a real item | `rejection-unanswered`, `unknown-item`, `amendment-off-target` |
| DefeatsReference has a quoted premise stating the reference's purpose | `missing-fact` |
| No claim depends on itself or a later claim; no multiple dependency; pull-ups carry intervening claims; no dependency on a missing claim; new claim numbers | `bad-dependency-order`, `multiple-dependency`, `intervening-limitations-missing`, `depends-on-missing`, `new-claim-number` |
| No sentence mentions an interview | `forbidden-statement` |
| A terminal disclaimer states the ownership 37 CFR 1.321(c) needs | `td-ownership-not-stated` |
| An element mapped to a drawing alone, and a `Depicts` fact on it no judge can be shown: not judged (warning naming the figure at draft; `figure-unchecked` error at file). Text facts there are settled by code (the quotation names the figure, or quotes a numeral the text ties to it or the inventory lists in it) or go to the text `relevant` question (lane FRICTION2) | `figure-only-mapping` |
| An allowable-if-rewritten indication is acknowledged only for a claim the record lists as allowable | `not-allowable` |
| An authority's quoted words are in a pinned copy | `authority-quote-not-found`, `authority-unchecked` |
| A rule's wording still matches the text that was checked | `rule-unchecked` (file) |
| The argument's premises fill its pack scheme's slots (types, numbers, source kinds) | `scheme-missing-premise` |
| The answer has a pack scheme for this ground | `no-pack-scheme`, `unknown-scheme` |
| A 112(a) point says whether it is written description or enablement (info only) | `basis-not-recorded` |
| A fact passed only on a passage the judge looked up elsewhere is cited to the wrong place | `wrong-pinpoint` |
| Finality is contested only for a final action | `not-final` |
| A statement attributed to the examiner (`ExaminerSays`, and the examiner's words in printed positions) is in the action's text, verbatim; at the page named; with the action's text loaded (lane SAYFIX) | `examiner-statement-not-in-action` (error), `examiner-page-off`, `examiner-statement-unchecked` (warning at draft, error at file) |
| The printed sentence naming the reference the examiner relied on for a limitation has a mapping in the record behind it (lane PRINTFIX) | `position-not-in-record` |
| "Claim N recites “…”" in the printed text quotes claim N as amended by this response, and N is not cancelled (lane RECFIX) | `claim-recites-not-in-claim` |
| An art rejection (102, 103, double patenting) has at least one reference in the record, so its heading does not print with none (lane LOADFIX) | `art-rejection-no-references` |
| A terminal disclaimer's statement of common ownership is the applicant's own statement: reported, not checked against the record | `ownership-taken-as-given` (info) |
| An integrity estimate (per rejection, `other`, whole paper) under `integrity_threshold`: advice, not a compile condition (ruling 9 December 2026); under `enforce_estimate=True` the whole-paper figure is an error instead | `integrity-estimate-low` (advice), `integrity-below-threshold` (error, enforced only) |

### Every issue code, by where it is raised (release 0.3.1)

Every code that `check()`, `m.audit()`, `exegize()`, the printed-text check and `review()` can raise today is
named in this document; a test (`tests/test_release.py`) reads the source and fails when a new code is not. The
codes not described in the table above or in their own sections are these:

| Code | Raised by | Meaning |
| --- | --- | --- |
| `absence-contradicted-cleared`, `absence-term-found-cleared` | `check()` | The judge read the passage that holds a search term (or a quotation) and found it does not disclose what the absence denies (info) |
| `art-rejection-no-references` | `check()` | An art rejection with no reference in the matter |
| `attorney-argument` | `check()` | Persuasion advice: the argument rests on the applicant's reading alone |
| `bad-by-reference`, `bad-claim-status`, `bad-dependency`, `bad-feature-kind`, `bad-incorporation` | `m.audit()` / `check()` | Record faults: a claim rejected "as claim N" where N is not in the claim set; a claim status outside the list; a dependency on a missing claim; an unknown feature kind on a mapping; an incorporated claim that does not depend from the claim it goes into |
| `bad-item`, `draft-sentence-unread`, `misread`, `no-anchor`, `quote-not-carried`, `source-not-in-draft`, `unknown-rejection`, `unmapped-statement` | `exegize()` | A malformed reader item; a draft sentence no item accounts for; a reading the restates judge refused; a paraphrase with no words of the reference to carry it; a quotation of the draft in no item; an item quoting words the draft does not contain; an answer to a rejection not in the action; a statement the package cannot express |
| `change-unsupported` | `check()` | An amendment cites no place in the application as filed (warning: check it adds no new matter) |
| `claim-status-conflict`, `stated-claims-differ`, `item-outside-rejection`, `mapping-outside-rejection`, `mapped-by-reference`, `partly-mapped`, `unmapped-element`, `unmapped-part-not-in-element`, `conceded-unmapped`, `conceded-supplied-by-rationale`, `reference-date`, `no-translation`, `reply-to-unknown-argument`, `unknown-claim`, `unknown-ground` | `m.audit()` | What the audit of the office action reports (the paragraph after this table) |
| `concession-not-used` | `check()` | An examiner's statement offered as a concession does not cover the reference for this limitation (it names no reference of the rejection, for example); the note says why (info) |
| `confirm-highest-claim` | `check()` | New claims follow the highest claim loaded and no earlier claims version is in the record: confirm no higher number exists (info) |
| `delete-not-in-claim` | `check()` | Words an amendment deletes are not in the claim |
| `does-not-compile` | `check()` | `compile()` raised; the exception is the message |
| `element-not-in-claim` | `m.audit()` | A claim element is not the wording of its claim |
| `examiner-did-not-answer`, `item-left`, `no-mapping-to-attack`, `no-rationale-recorded`, `inference-no-premise`, `traverse-needs-spec` | `check()` | Persuasion advice (`response.ISSUE_FIGURE` gives the reason for each) |
| `examiner-page-off`, `examiner-statement-unchecked`, `examiner-statement-not-in-action` | `check()` | See the table above |
| `figure-not-of-record` | `check()` | A fact names a figure the reference does not have in the record |
| `finding-unaddressed` | `check()` | A finding of the action is left unanswered (persuasion) |
| `integrity-not-measured` | `check(require_measured=True)` | An integrity kind was judged at an assumed rate |
| `interview-substance-needed` | `check()` | The record holds an interview summary; the reply needs the applicant's statement of its substance, which this library does not write (info) |
| `judge-unproven`, `no-judge` | `check("file")` | The judge has no measured record for a kind it answered (under `require`); no judge is installed |
| `not-supported` | `check()` | A fact (or a figure reading) the judge refused; the judge's reason is the message |
| `objection-correction-nothing-quoted`, `objection-correction-place-unknown`, `objection-dependent-adds`, `objection-dependent-form-quotations`, `objection-duplicate-claim-allowed`, `objection-duplicate-no-disposition`, `objection-title-not-recorded`, `objection-title-quotations`, `objection-title-shares`, `objection-title-shares-nothing` | `check()` | Objection answers (lane OBJ): a record correction with nothing quoted or a place that is not a claim; the words a dependent claim adds (info); dependent form without a dependent claim; duplicate claims where one is allowed, or without the action's disposition quoted; a title objection without the title of record, without a quoted preamble, or with a title that shares no words with it |
| `output-pass-failed` | `check()` | The code rendering of the compiled document raised, so the printed text was not checked (warning) |
| `ownership-taken-as-given` | `check()` | See the table above |
| `bare-traversal` | `check()` | An answer that points to no fact, rule, amendment, filed paper or inference: a bare traversal, refused under 37 CFR 1.111(b) (lane OUTPUT) |
| `pinpoint-form-unresolvable` | `check()` | The pinpoint's form cannot name a passage of the reference ("passim", an unknown locator) |
| `pinpoint-may-cover` | `check()` | The examiner gave one pinpoint for several clauses; it may cover the limitation argued as unmapped (warning) |
| `unchecked-absence` | `check("file")` | An absence over a reference whose text is not loaded |
| `unknown-amendment`, `unknown-finding`, `unknown-rationale` | `check()` | The argued amendment is not in this response; no such finding in the record; the reason attacked is not one the examiner stated |
| `printed-quotation-altered`, `empty-slot`, `internal-label`, `bad-page-range`, `claim-recites-not-in-claim` | printed-text check (`prose.output_issues`, run by `check()`) | The printed text of the response, checked by code (lane OUTPUT) |

`review()` raises no issue codes of its own. It sorts the codes above into integrity defects, house-rule flags,
not-checked reasons and tool notes (`review.ISSUE_CLASS`; a code not listed there is a tool note) and adds one
tool note, `unattributed` (a reader item whose source words are not in the reply). Its code-only quotation pass
labels each row in the JSON `code_checks` with `claim-words`, `examiner-words` or `wrong-pinpoint`.

`m.audit()` checks the office action itself: elements the examiner mapped to nothing (only under
102, 103 and double patenting), parts of elements mapped to nothing, concessions nothing supplies,
a combination with no stated rationale, a prior-art reference dated after the effective filing
date, claim statuses that conflict with the rejections, heading claims that differ from the body,
replies to arguments that are not in the record.

## Two levels, and the certificate

- `check("draft")`: structure, plus whatever facts could be checked.
- `check("file")`: also refuses anything nothing checked: a quotation with no text loaded, no
  judge installed, a rule whose wording nobody verified, an office action nobody confirmed
  was read correctly, an assertion with no source.

`r.certificate("file", program=__file__)` returns a record of the run: the hash of the program
and of the record, each structural check and its result, each fact with its quote check and
verdict, every judgment with what the judge was shown, which rules are verified, and every
issue. It is meant to be attached as evidence of what was checked. It also states what was
not.

"If it compiles at the file level, I can file" is the goal. It is only as true as the judge is
reliable. The certificate prints the judge's measured record for each kind of question, or
"unmeasured".

## Estimators

`lexpile.patentprosecution.officeaction.register_estimator(name, kind, fn, evidence=...)` registers a function that estimates
either `acceptance` (how likely the examiner is to accept an argument) or `value` (what a claim
is worth). Several can be registered for the same thing. Each carries its `Evidence`: the data
or study showing how well it predicts. One registered without evidence still runs, but its
numbers print as `(unvalidated)`.

`base_rate(counts, key)` builds an acceptance estimator from counts you supply (accepted,
tried) with a Wilson interval. Nothing ships with numbers of its own, and no value estimator
is included.

## Relation to Lexpile

`compile()` emits an Lexpile v0.3 document for the `us-patent-prosecution` pack: typed
sentences, inferences naming pack schemes with premises and side premises placed by the scheme's
slots, one issue per rejection with its pack ground, whole-source absence links with their search
record (`verified` when the text is loaded and no search term is found, `hunch` once judged),
declarations for gaps, and the judgment log, each entry pointed at the support link or inference
it judged. The Lexpile v0.3 validator (operator's copy, `LEXPILE_ROOT`) passes the compiled examples
at draft with and without a judge installed; the tests run it when it is present.

One difference from the spec, by decision: Lexpile's own `file` level requires a human to
confirm every support link. This package's `file` level accepts a judge's verdict instead, and
compiles it as `hunch`. A document that compiles here is still held at `review` by Lexpile as
SPEC.md v0.3 stands. The spec has not been changed.

## Reviewing someone else's response

Lane REVIEW, 10 December 2026. `review(reply_text, matter, reader=None, *, sections="auto", house_rules=False,
...)` in `officeaction/review.py` (exported from the package; `lexpile oa review` on the command line) checks a
reply that someone else wrote against the record in `matter` and returns a `Review`. The reply is not compiled:
it is read, and each of its own sentences is given one disposition.

Steps:

1. **Normalize, only where it is safe.** The "Â§" mojibake (and its relatives), HTML entities and markdown
   emphasis are folded by code; every change is recorded (`Review.normalized.changes`) and a map leads back to
   the characters as given. Nothing else is rewritten.
2. **Split into sentences and sections, by code.** Headings, statute and ground words, claim numbers and
   reference names place each sentence under the rejection it answers. Text that answers no single rejection
   goes to an `unassigned` bucket (a heading over several rejections gets a combined label such as `R2+R3`),
   and a claim listing to a `claim listing` bucket. No text is dropped; the split is reported.
3. **Code checks, with no model.** `check_citations` and a per-sentence pass find each quotation and pair it
   with its citation (a parenthetical right after it, a pinpointed citation closing the same clause, or the
   reference named before it). A quotation is checked at its pinpoint, in the action's text when the reply
   attributes it to the action, against the claim text when it is given as claim words, and in the pinned
   authority extracts when it is quoted from the MPEP. Quotation conventions (brackets, ellipses, nested
   marks, moved punctuation) are allowed; a changed word is not.
4. **One reading.** With a reader, `exegize` runs once over all sections (sections mode). Only integrity kinds
   are asked; persuasion kinds are never asked and never required.
5. **One disposition per sentence**: `exact`, `supported` (with the judgment kind and whether its rate is
   measured or assumed), `defect`, `not-checked` (with a reason), `boilerplate` or `unread`.

Findings are kept in three lists that never mix:

- **Integrity defects** (`Review.findings`), each with the sentence verbatim, its class, the record passage
  (reference, pinpoint, words) and a one-sentence reason. Classes, most serious first: misquotation; examiner
  statement not in the action; claim words not in the claim; absence contradicted by a quoted passage; wrong
  pinpoint (and where the words are); statement not supported by the cited passage.
- **House-rule flags** (`Review.house`), off in the report unless `house_rules=True`: claim-scope
  characterization, "conventional", interview mentions, own-specification paraphrase, citation without
  quotation. They are style rules of this library, not defects of the reply.
- **Tool notes** (`Review.tool_notes`): the library's own artefacts (its re-rendered prose:
  `printed-quotation-altered`, `claim-recites-not-in-claim`, `position-not-in-record`; reader items such as
  `unclaimed-feature`; `bad-page-range` on generated text). They are never findings. `bad-page-range` counts
  as a wrong pinpoint only when the backwards range is in the reply's own text. The full mapping of issue codes
  is `review.ISSUE_CLASS`.

The report gives, in order: a summary line; the integrity defects, most serious first; what was not checked,
grouped by reason; the integrity questions left unjudged; coverage (sentences by disposition, and the share of
citation-bearing sentences checked); house-rule flags only if asked; sound statements in an appendix.

**The review certificate** (`Review.certificate()`) is a new type, not a response certificate. Its wording is
held in one constant, `REVIEW_CERTIFICATE_WORDING`, and is marked *proposed* until the operator rules on it.
It attests, for the reply sha256 and the record sha256, each sentence's disposition as found by this library
version with the named reader and judge. It does not attest reader recall (not measured), that a person
confirmed the record (it names `parse_confirmed_by` or says the record is unconfirmed), that sentences not
checked are true, or anything about persuasion or legal sufficiency. Its result line is `findings: N integrity
defects among M statements checked; K sentences not checked`, with each noun singular when its count is 1. N
counts defects, once each; M and K count sentences. A quotation that runs over several sentences is one defect
in several sentences, and the line then says so: `findings: 1 integrity defect (in 3 sentences) among 3
statements checked; ...`. The report's COVERAGE section counts sentences by disposition (its "defect" figure is
the number of sentences in a defect) and gives the defect count beside it, so the two agree. `clean` is true only
if N is 0, no integrity question was left unjudged, and every citation-bearing sentence was checked.

Debris that USPTO full-text XML leaves in a reply's text is cut out by two narrow code rules and marked
`boilerplate` with its reason, never dropped: an image element flattened to a line
(`SVG <file>.svg 2.177 4.483 Chemistry Black and white`) and the document header at the very start of the reply
(`REM <application number> <figures> <date> <number>`). The text around them stays in sentences of its own.
Figure labels printed inside an image ("FIG.3") are not removed; they stay in the text as sentences.

Command line:

    lexpile oa review matter.json reply.md [--cache verdicts.json] [--reader-cache readings.json]
                      [--no-model] [--max-calls N] [--house-rules] [--json out.json] [--report out.txt]

The reply may be .txt, .md, .pdf (through the record loader's page reader) or .docx (read with the standard
library). `--no-model` calls nothing: readings and verdicts come from the caches, and what would have been asked
is listed by kind and count. A live run requires `--max-calls`, and every model call is counted against it.

Cost: no live review has been run. The same reading of the 19/082,775 draft by `exegize` (about 250 sentences
over three rejections) took 3 reader calls and about 300 judge calls. A review's own call count is not measured. A reply read with no reader gets the code
checks only: quotations at pinpoints, the action's words and claim words. Its other citation-bearing sentences
are listed as not checked.

Limits: reader recall and precision are not measured (see `docs/MEASUREMENTS.md`), so a sentence the reader did
not place is `unread`, not sound. The section split and the quotation-to-citation pairing are heuristics in
code; each pairing is shown in the JSON output (`code_checks`) so it can be checked.

## Not done, or not verified

- The compiled documents pass the Lexpile v0.3 validator at **draft** only. Lane FIXES found a class
  of 3 schemes whose own slots meet no derived type (the two cures and `objection-traversed`); pack
  0.3.4, applied to the operator's Lexpile on 8 December 2026 and shipped here (lane PACK), closes
  it, and Lexpile's loader now refuses such a scheme.
- Figure judgments (lane FIGURE) are unmeasured: their rates are placeholders, and a figure the record
  holds no sheet for still gets `figure-only-mapping` at draft and `figure-unchecked` at file. At review and file Lexpile wants every link mechanically
  verified and then confirmed by a person; nothing here runs Lexpile's resolvers, and a Pincite
  "verified" is never downgraded by one. `acknowledged-allowable` and
  `falls-with` are not pack schemes (`rules.NOT_IN_PACK`). `held-in-abeyance` is a pack scheme from
  0.3.4 (operator ruling, 8 December 2026: "add a scheme to the pack, but mostly this move should not
  happen much"); loaded with an older pack (`rules.use_pack`) it is an `unknown-scheme`.
- Judges with look-ups: the store and the protocol exist; **code modules do not yet read the
  record** (e.g. `already-answered` still needs `prior_rounds` written in; it does not parse
  earlier responses from `m.record`). Whether look-ups change verdicts is unmeasured.
- **Two judge kinds are measured, the rest are not.** `supports` and `absent` have measured rates for one
  exact judge configuration (`data/measured-rates.json`, see "Measured rates, shipped" above); every other
  rate is an assumed placeholder (0.02 false accept / 0.05 false reject, `judge.rates`).
- The 58 rule sentences were matched to their authority **by a model, not a person** (lane RULES,
  then re-matched by lane APPLY's code against the local cache), and are counted as verified only
  under the operator's accepted-risk ruling. The cache is MPEP R-01.2024 as saved on this machine;
  nobody compared it with uspto.gov today. Not read at all: the Verdegaal, Wilson, Williamson and
  Kahn opinions (pins taken from the MPEP), and the subsections of 2106.04 for two rules. The KSR
  sentence comes from lane RULES' record, not a fresh copy.
- The critical-question tags (test / advice / other-kind / structural) are lane APPLY's reading of
  D.5; nobody has measured whether sending only the test questions changes verdicts.
- `lexpile.patentprosecution.officeaction.load` writes `matter.json` from a composite pipeline run (the pipeline's capture of the
  action plus a model reading held to the action's words by code). Reading a real action into
  rejections and mappings is judgment, and everything downstream trusts it: the file level always
  raises `action-parse-unconfirmed` until a person confirms the reading.
- It has been tried on **one** real office action, from a third-party copy, with paraphrased
  claim elements. See the next section.
- Art arguments: missing element, mischaracterized mapping, missing limitation, teaching away,
  defeats the reference's purpose, no rationale, distinguished by amendment, allowable by
  dependency; the other 29 pack schemes through `Argue` (structure from the pack plus one
  `sufficient` judgment each). Non-art answers: checked structurally plus one judgment each;
  they do not know the substantive law of 101 or 112 (no Alice/Mayo steps, no Nautilus test).
  Declarations and petitions are not covered.
- A writer is held to citations and quotations only: it could still change what a sentence says.
  `adapters.round_trip` parses the rewrite back with the reader and compares rejections, argument
  kinds, schemes, elements and facts. The live writer was not run in lane REAL (call budget).
- The prose now carries a complete claim listing (37 CFR 1.121(c)) built by code from the response's
  amendments, cancellations and changed dependencies; nobody has checked it against the USPTO's own
  checks. It is printed when nothing is amended too, under "LISTING OF CLAIMS", as locked text (lane FRICTION2).
  "Previously Presented" comes from the record's claim versions (`r.claims_presented_before()`: the latest
  version marks the claim amended or new, or its words differ from the earliest version, or the earliest
  lacks it), or by hand (`r.previously_presented`); otherwise "Original", never guessed. An incorporated claim is
  appended as its elements' words (a practitioner may prefer to rewrite them). Antecedent basis is not
  checked. Deleting words edits the element list mechanically; the result is not re-parsed.
- Running a response means running a program. Do not run one from a source you do not trust.

## First try on a real office action

`examples/real_18958372.py` models the final rejection in application 18/958,372 (claims 1, 2
and 13 under section 103 over a German reference in view of a U.S. patent). Read the caveats in
its `matter.json`: the source is a third-party page, read through a summarizing tool, and the
claim elements are paraphrases.

What fit: the rejection, six element mappings for claim 1, the acknowledged missing limitation
mapped to the secondary reference, the stated reason to combine, and the final status. Pulling
the allowable dependent claims up compiles, with the after-final warning.

What did not fit in 0.1, and what 0.2 does about it (the example now uses the new fields):

1. **One limitation, several features.** The examiner maps one limitation to two numerals, and
   for two others names a valve but no port. A mapping here holds one feature per element, so a
   partly mapped limitation looks fully mapped. Elements must be cut as finely as the examiner
   cuts them, or a mapping needs sub-parts. **0.2:** `features` and `unmapped_part`.
2. **"Rejected on the same grounds as claim 1."** Claim 13 gets no mapping of its own. An
   argument against claim 1's mapping therefore does not reach claim 13, and the check reports
   claim 13 as still rejected. The format needs "mapped by reference to claim N". **0.2:**
   `by_reference`. Claim 13's wording is not on the page, so the reach still cannot be shown;
   the check now says exactly that.
3. **Response to Arguments.** The action answers an argument the applicant already made. That
   answer has no place in the record, so the same argument compiles again without complaint.
   The earlier response and the examiner's reply need to be part of the matter. **0.2:**
   `prior_rounds` and `already-answered`. The example does not fill it: the page summary does
   not give the earlier argument.
4. **Allowable and allowed claims.** Objected-to-but-allowable and allowed claims have no status
   here. They are the most useful facts in the action. **0.2:** claim `status`;
   `m.pull_up_options()` finds the pull-up that compiles.
5. **Figure-based mappings.** The examiner maps to an annotated figure. No text check can
   reach that. **0.2:** feature `kind: "figure"`, `Depicts` facts, `figure-unchecked`.
6. **A foreign-language reference.** Quotations would have to be checked against the
   translation the examiner used. **0.2:** `translation`; no translation text is loaded for
   this example.

## Layout

```
src/lexpile/patentprosecution/officeaction/model.py       the record: references, pincites, claims, rejections, matter
src/lexpile/patentprosecution/officeaction/facts.py       facts (Teaches, Absent, Asserted) and argument kinds
src/lexpile/patentprosecution/officeaction/judge.py       the judge interface, cache and log
src/lexpile/patentprosecution/officeaction/response.py    a response, its checks, standing, certificate
src/lexpile/patentprosecution/officeaction/compile.py     compile to an Lexpile document
src/lexpile/patentprosecution/officeaction/rules.py       rule statements and scheme table
src/lexpile/patentprosecution/officeaction/estimators.py  acceptance and value estimators
src/lexpile/patentprosecution/officeaction/compare.py     strategies side by side
src/lexpile/patentprosecution/officeaction/parse.py       claim text into elements
src/lexpile/patentprosecution/officeaction/prose.py       a response into text
src/lexpile/patentprosecution/officeaction/exegize.py     a draft into code; citation check without a model
examples/                  a fictional matter, a response, five strategies compared,
                           a faulty draft read into code;
                           one real office action modelled by hand
tests/                     test_patents.py (CORE), test_load.py (LOAD), test_adapters.py (ADAPT)
```
