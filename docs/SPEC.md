# Lexpile Document Format — Specification v0.3 (draft)

Status: working draft. Sections marked **OPEN** are deliberately unresolved. Changes from v0.2 are listed in §14.

## 1. Purpose

A Lexpile document is an argumentative document authored as an **ordered list of typed
sentence objects**. Scope: rigorous thinking in general, with law as a core archetype the
format must satisfy. Each sentence declares what kind of statement it is, and each type must
carry the kind of support that type needs. Prose for human readers is **rendered from** the
list; the list is the source of truth.

Primary authors are AI agents. Humans review, confirm, and sign.

Design commitments:

1. **Objects first.** The list is authored directly. Parsing existing prose into objects
   is a secondary use, not the core.
2. **One type per object.** A compound sentence ("Smith lacks a hinge, so claim 1 is
   novel") is split into separate objects.
3. **Supporting citations are never typed into text.** Citations are generated from support
   links, so a rendered citation always matches what was verified.
4. **Two verification tiers.** Mechanical checks (source exists, quote matches) can be
   marked verified. Whether a source *supports* a sentence is judgment: it stays a
   `hunch` until a human confirms it.
5. **Domain rules live in packs**, not in the core. The core engine knows nothing about law.
6. **Gaps are declared, not hidden.** A sentence or step that cannot yet be supported is
   marked as such, or a doubt is raised against it. Either blocks filing.

### 1.1 What kind of checking this is

The model is a **type checker for arguments**, by analogy with the Lean proof assistant, and
closest to Lean's *blueprint* layer (a readable document plus a dependency graph whose nodes
carry a status).

| Lean | Lexpile |
| --- | --- |
| Small trusted kernel | Small domain-neutral validator; domain rules live in packs |
| `sorry` (visible, counted, blocks completion) | `needs_support` declarations and open doubts; both block `file` |
| `#print axioms` | `basis` query: every support link, assumption and gap a sentence rests on |
| A node's own `sorry` versus a `sorry` it depends on | `status` query: own state versus inherited state |
| Mathlib | Packs, and a shared library of verified rule statements (planned) |
| Tactics with checker feedback | Agents drafting through MCP, with issues returned after each edit |

The limit: Lean checks that each step *follows*. Lexpile checks an argument's **shape and
provenance** mechanically. Whether a source supports a sentence, and whether a step is
persuasive, remain judgments.

### 1.2 Three layers of checking

1. **Structure (mechanical, built):** types, required support, required premises, scopes,
   references, cycles.
2. **Inference form (mechanical, started):** an inference names a *scheme* the pack declares.
   The scheme says how many premises and side premises of which types the step needs. A
   missing slot is reported at that step. Matching what the premises *say* to each other
   is not attempted.
3. **Reliance (judgment, not built):** whether each source supports its sentence and each
   step holds. How a panel of models should do this is an open experiment.
   Whatever does it writes its results as judgments (§8) and doubts (§7), never above `hunch`.

## 2. Document

A document is a JSON object:

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `lexpile` | string | yes | Format version, `"0.3"` |
| `id` | string | yes | Stable document id |
| `title` | string | yes | Human title |
| `pack` | string | yes | Pack id and version, e.g. `"us-patent-prosecution@0.3"` |
| `metadata` | object | no | Free-form |
| `sections` | array | no | Ordered headings: `{ "id", "heading" }` |
| `sources` | array | yes | Source registry (§4) |
| `sentences` | array | yes | Ordered sentence objects (§3). **Order is list position.** |
| `inferences` | array | no | Reasoning steps (§3.2) |
| `scopes` | array | no | Reasoning under an assumption (§6) |
| `doubts` | array | no | Recorded doubts and how each was resolved (§7) |
| `judgments` | array | no | Append-only log of model and human judgments (§8) |
| `issues` | array | no | What the document must answer (§7a) |

## 3. Sentence object

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | string | yes | Unique within the document; never reused |
| `type` | string | yes | A type defined by the document's pack |
| `text` | string | yes | One statement, no citations |
| `section` | string | no | Id of a section |
| `support` | array | no | Support links (§5) |
| `challenges` | array of ids | no | Sentences this one disputes (the opponent's stated positions) |
| `declaration` | string | no | `asserted` (default), `needs_support`, or `assumed` (§3.4) |
| `attributed_to` | string | no | Whose position this reports, when it is not the author's own |
| `scope` | string | no | Id of the scope this sentence sits inside (§6) |
| `resolves` | array of ids | no | Issues this sentence disposes of (§7a) |
| `para` | string | no | Paragraph label; a new paragraph starts where it changes (§13) |
| `attrs` | object | no | Values for attributes the type declares in the pack (§10.5) |
| `provenance` | object | no | Who wrote, typed and confirmed it (§9) |

Sentences may appear in any order (a conclusion may lead, as in CREAC).

### 3.1 Groups (decided, not yet in the schema)

A **group** bundles atomic sentence objects for writing and rendering, without merging them
for checking. Only conjunctive lists become groups. A disjunctive or collective list is a
single object. An exhaustive list ("only A and B") becomes its members plus an explicit
"nothing else" object, which is an absence claim (§5.5).

### 3.2 Inferences

Following the Argument Interchange Format, a statement and the reasoning step that supports
it are separate objects. An inference has no text of its own.

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Unique across sentences and inferences |
| `conclusion` | yes | Id of the sentence this step concludes |
| `premises` | yes | Ids of the sentences it rests on (at least one) |
| `side_premises` | no | Conditions that make the step hold (§3.3) |
| `scheme` | no | The argument scheme it instantiates. Must be declared by the pack (§10.2) |
| `declaration` | no | `asserted` (default) or `needs_support`: the author marks the step as a known gap |
| `verification` | no | Judgment on the step itself, same statuses as §5.2 |
| `provenance` | no | As for sentences |

A sentence may be the conclusion of several inferences (independent arguments for the same
point). Its type's premise requirements must be met by **at least one inference on its own**:
premises are not pooled. The graph of conclusions, premises and side premises must be acyclic.

### 3.3 Side premises

A side premise is a condition the step depends on that is not one of its main reasons:
"the reference, read as a whole, does not disclose this element", "this list is complete".
Each side premise is an ordinary sentence and needs its own support. Side premises do not
count toward a type's premise requirements; schemes say which ones a step needs. A sentence
may not be both a premise and a side premise of the same inference.

### 3.4 Declarations

| Declaration | Meaning | Effect |
| --- | --- | --- |
| `asserted` | The author puts it forward as true | Must meet its type's requirements |
| `needs_support` | A known gap | Requirements are not checked; warning while drafting, error at `file` |
| `assumed` | Taken as given, for the sake of argument | Requirements are not checked; must be the assumption of a scope (§6), otherwise warning while drafting and error at `file`; never rendered in the filing |

### 3.5 What one sentence object is (draft rules)

1. One object fills one slot: a single premise, conclusion or connective.
2. One object has one type and one support set; if either would differ, split.
3. Conditionals and definitions stay whole.
4. Conjunctive lists become atomic objects plus a group; disjunctive and collective lists
   stay single objects.
5. Rendering may merge adjacent objects into one prose sentence, provided every rendered
   clause traces back to an object.

6. **Each object reads correctly on its own.** It names what it is about; it does not point
   at a neighbouring object with "this", "that" or "it". Add only what is needed for that.
   The validator gives `leans-on-context` advice (English only, never an error).

Rule 3 also covers a report of someone else's position ("Searle answers that…"): it stays whole.

Rules 1, 2, 3, 5 and 6 are working rules adopted on 7 December 2026. No one has tested how consistently people and
models apply them.

## 4. Sources

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Referenced by support links |
| `kind` | yes | A source kind defined by the pack |
| `citation` | yes | Full citation as it should render on first use |
| `short` | no | Short form for later citations |
| `uri` | no | Where a resolver can fetch it |
| `version` | no | Point-in-time pin |

## 5. Support links

| Field | Required | Meaning |
| --- | --- | --- |
| `source` | yes | Id of a source in the registry |
| `locator` | depends on pack | Where in the source (§5.1) |
| `quote` | depends on pack | Exact words relied on |
| `quote_context` | no | `{ "prefix", "suffix" }`: the words just before and after the quote, so it can be found again in a changed source |
| `whole_source` | no | `true` when the sentence is about the source as a whole (§5.5) |
| `search` | with `whole_source` | How the whole source was searched (§5.5) |
| `group` | no | Links sharing a group are relied on together |
| `signal` | no | Citation signal for this link |
| `verification` | no | Status record (§5.2) |

**Each link must support its sentence on its own** (7 December 2026). Each link is checked and confirmed separately. If one
source fails, a sentence with another link is weakened, not lost. Where two passages are
needed together and the sentence cannot sensibly be split, give both links the same `group`:
a group counts as one link. A link may carry its own `signal` ("See also", "Cf."), which
overrides the type's signal when rendering; a new citation sentence starts where the signal
changes.

### 5.1 Locator schemes

| Scheme | Fields | Example |
| --- | --- | --- |
| `section` | `section` | MPEP § 2131 |
| `col-line` | `col`, `lines` | col. 4, ll. 10–25 |
| `paragraph` | `para` | ¶ [0034] |
| `page` | `page` | at 5 |
| `pinpoint` | `text` | free-form fallback |

### 5.2 Verification status

| Status | Tier | Meaning |
| --- | --- | --- |
| `unchecked` | — | Nothing checked yet (default) |
| `unresolved` | mechanical | The resolver could not find or reach the source. **Not evidence that the citation is wrong.** |
| `verified` | mechanical | Every applicable mechanical check passed (§5.3) |
| `failed` | mechanical | A mechanical check failed |
| `hunch` | judgment | A model judged the source supports the sentence |
| `confirmed` | judgment | A human confirmed the source supports the sentence |
| `rejected` | judgment | A human or model judged it does not support the sentence |

Progression: `unchecked` → `verified` → `hunch` → `confirmed`. `failed` and `rejected` are
always errors. `unresolved` is a warning at `draft` and blocks `review`.

Optional `verification.by`, `verification.at` (ISO timestamp), `verification.note`.

Changing a sentence resets the verification of its support links (decided; not yet built).

### 5.3 Mechanical checks

`verification.checks` records the mechanical checks separately, each `pass`, `fail`, `na`
or `unresolved`:

| Check | Question |
| --- | --- |
| `exists` | Does the source exist? |
| `identity` | Does the citation name the source it points to (right case name for the reporter cite)? |
| `locator` | Does the pinpoint exist in the source? |
| `quote` | Do the quoted words appear there? |

A `verified` link with a check that did not pass is an error, as is any link with a failed check. A link that a person or model has judged (`hunch`, `confirmed`) while a check is `unresolved` gets a warning: the support was judged, but the tool could not check it. A tool may give
the checks and let the status be derived: any `fail` → `failed`; otherwise any `unresolved`
→ `unresolved`; otherwise `verified`.

### 5.4 Resolvers

A resolver runs the mechanical checks on a link and records the result, with its name and a
timestamp. Resolvers never judge support. `run_resolvers` applies these rules:

- Only links still in the mechanical tier are touched. A link already judged is skipped
  unless a recheck is asked for; then its checks are refreshed, it is marked `failed` if a
  check now fails, and otherwise it keeps its judgment status.
- When a quote is found, the words around it are stored in `quote_context`.

Two resolvers exist:

| Resolver | Works on | Checks |
| --- | --- | --- |
| Text | Any source for which a plain-text copy is supplied as `<source id>.txt` | `exists`; `quote` (see below); `locator` for page pinpoints when the text has page markers (`*631`, `[Page 631]`) and for `[0034]`-style paragraph numbers. Column-line and section pinpoints are `unresolved`: they cannot be checked from plain text |
| Case law | Sources of kind `case` | Parses the citation (eyecite); `exists` and `identity` from CourtListener's citation lookup. Not found is `unresolved`. Pinpoint and quote are `unresolved` unless opinion text is supplied to the text resolver |

Draft quotation rules: typographic differences are ignored (curly quotes, dash
variants, spacing); an ellipsis splits a quote into fragments that must appear in order; a
bracketed alteration stands for up to 80 characters of the source; everything else,
including capitalization and final punctuation, must match.

The text resolver takes text from anywhere: a file you saved, or the output of another tool
(for example a USPTO MCP server returning a patent's full text).

### 5.5 Whole-source support and absence claims

Some sentences cannot be confirmed from one passage: "Smith does not disclose a hinge". Their
support link sets `whole_source: true` and carries a `search` record instead of a locator:

| Field | Required | Meaning |
| --- | --- | --- |
| `method` | yes | How the source was searched (full reading, text search, figure review) |
| `terms` | no | Search terms used |
| `by` | no | Who or what ran the search |
| `at`, `note` | no | When; anything else |

A pack type demands this with a support requirement of `"search": true`. A pinpoint link
does not satisfy it.

### 5.6 Citation rendering

The pack's `citation_templates` map a locator scheme to a pattern, e.g.
`"{cite}, col. {col}, ll. {lines}"`, where `{cite}` is the source's `citation` on first use
and its `short` form afterwards. A source whose citation contains `{pin}` has the locator's
pinpoint substituted there. A whole-source link renders the bare citation.

## 6. Scopes

A scope holds reasoning done **under an assumption**: "even if the latch were a hinge…",
arguments in the alternative.

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Unique among scopes |
| `assumptions` | yes | Ids of sentences inside the scope, each declared `assumed` |
| `conclusion` | no | Id of the sentence, **outside** the scope, that the scope establishes |
| `label` | no | Human description |

A sentence joins a scope through its own `scope` field.

**Visibility rule.** A sentence inside a scope may be cited as a premise or side premise only
by (a) an inference whose conclusion is in the same scope, or (b) an inference whose
conclusion is the scope's `conclusion`. Anything else is a `scope-leak` error: what was shown
under an assumption does not hold outside it. Sentences inside a scope may cite anything
outside it.

Assumptions are not rendered in the filing. Other sentences inside a scope are rendered in
place; the author must word them so they read correctly.

**OPEN:** nested scopes are not supported. Case splits with a required "the cases are
exhaustive" step are not built. Whether in-scope sentences need a rendered lead-in.

## 7. Doubts

A doubt records a concern about part of the document, and what became of it. It replaces
free-floating notes, escalations, and rejected review verdicts.

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Unique among doubts |
| `target` | yes | `{ "kind": "sentence" \| "inference" \| "support" \| "doubt", "id", "index"? }`. For `support`, `id` is the sentence and `index` the link number |
| `text` | yes | The concern. It may be vague |
| `kind` | no | `undermine` (support is inadequate), `undercut` (the step does not follow), `rebut` (the conclusion is contradicted), or `unspecified` |
| `status` | yes | See below |
| `raised_by` | no | `{ "kind": "model" \| "human" \| "tool", "name" }` |
| `target_fingerprint` | no | Hash of the target when the doubt was raised |
| `resolved_by` | no | Who closed it |
| `resolution` | no | `{ "note", "sentences": [ids that answer it], "at" }` |

Lifecycle:

| Status | Meaning | Needs |
| --- | --- | --- |
| `open` | Not yet investigated | — |
| `sustained` | The doubt is right; the document must change | — |
| `refuted` | The doubt has been answered | A note or answering sentences |
| `addressed` | The flaw was fixed | A note saying how |
| `accepted` | A residual risk is knowingly accepted | A note, and a **human** `resolved_by` |

Rules:

- An `open` or `sustained` doubt is a warning while drafting and an **error at `file`**.
- A closed doubt stays in the document as part of the record.
- At `file`, every closed doubt must have been closed by a human. A model may answer a
  doubt; a human confirms the closure. This mirrors `hunch` → `confirmed`.
- If the target's fingerprint no longer matches, the doubt is flagged `stale-doubt`.
- A doubt may target another doubt. It may not target itself.

## 7a. Issues

An issue is something the document must answer: one ground of rejection, one question.

| Field | Required | Meaning |
| --- | --- | --- |
| `id`, `title` | yes | |
| `ground` | no | A situation the pack declares (§10.4) |
| `raised_by` | no | Sentences that state the issue (for example the examiner's position) |
| `note` | no | |

A sentence disposes of an issue by listing it in `resolves`. Only a derived sentence or an
act may do so (§10.6). An issue nothing resolves is `unresolved-issue`: a warning while
drafting, an error at `file`. The tool cannot tell whether the issues listed are all the
issues there are; that list is the author's.

## 8. Judgment log

`judgments` is an append-only list recording each judgment a model or person made about a
support link, an inference or a sentence:

| Field | Required | Meaning |
| --- | --- | --- |
| `target` | yes | As for doubts |
| `by` | yes | `{ "kind", "name" }` |
| `answer` | yes | What was concluded |
| `shown` | no | The exact passage the judge was shown |
| `span` | no | The supporting words the judge pointed to |
| `flag` | no | Whether it raised a concern |
| `prompt_version`, `at` | no | For reproducing the judgment |

The log is evidence of what was checked and by what. It has no effect on validation.

## 9. Provenance

`provenance` may hold `author`, `typed_by`, `type_confirmed_by`: each `{ "kind":
"model" | "human" | "tool", "name": string }`, plus `created` (ISO timestamp).

## 10. Packs

Pack fragment in pseudocode. Angle brackets, alternatives and ellipses mark placeholders.

```text
{
  "id": "us-patent-prosecution",
  "version": "0.3.5",
  "extends": "core",
  "source_kinds": { "<kind>": { "description": "..." } },
  "citation_templates": { "<locator scheme>": "..." },
  "schemes": { "<scheme>": { ... } },
  "types": {
    "<type>": {
      "description": "...",
      "exportable": true,
      "signal": "See",
      "requires": [ <requirement>, ... ],
      "forbids": [ "support" | "challenges" | "inference" ],
      "protocol": { "test": "...", "examples": ["..."], "near_misses": ["..."] }
    }
  }
}
```

A pack inherits everything from the pack it `extends` and may override types and schemes.

### 10.1 Requirements

| Requirement | Meaning |
| --- | --- |
| `{"support": {"kinds": [...], "min": n, "locator": bool, "quote": bool, "search": bool}}` | At least `n` support links to sources of those kinds. Each must carry a locator / quote if set. With `search`, each must be a whole-source link with a search record (§5.5) |
| `{"premises": {"types": [...], "min": n}}` | Some inference concluding at this sentence has at least `n` premises of those types |
| `{"any_of": [ <requirement>, ... ]}` | At least one listed requirement holds |

### 10.2 Schemes

JSON fragment inside the pack’s `schemes` object.

```json
"no-anticipation-missing-element": {
  "description": "...",
  "premises": [ { "types": ["rule"], "min": 1, "description": "..." } ],
  "side_premises": [ { "types": ["absence"], "min": 1, "description": "..." } ],
  "critical_questions": [ "..." ]
}
```

An inference's `scheme` must name a scheme the pack declares; anything else is an
`unknown-scheme` error. The validator checks the slot counts. `core` declares `default`, a
scheme with no slots, for steps that fit nothing more specific. `critical_questions` are for
reviewers and are not checked.

A slot may carry `kinds`: it then counts only sentences that cite a source of one of those
kinds. Example: the patent pack's `objective-indicia` scheme needs a fact that cites a
declaration, because an attorney's statement is not evidence.

A scheme does not name the type of its conclusion, but its premise slots must be able to
satisfy the premise requirements (§3.2) of at least one `derived` type of the pack, counting
each slot at its `min` and leaving side premises out (§3.3). A pack whose scheme meets no
derived type is rejected when loaded: a step written exactly to that scheme could never
validate. When a step reaches its result by an act rather than by applying a rule (an
objection answered by amendment), the pack lets the result type rest on the act, as the
patent pack's `conclusion` rests on a `procedural` terminal disclaimer or on an `amendment`;
it does not invent a rule for the scheme to cite. Likewise, when the record itself shows the
result (an objection naming words the paper of record does not contain), the patent pack's
`conclusion` may rest on an `examiner_position` together with a `fact` or `claim_language`
(two `any_of` requirements; neither alone concludes anything), and no rule is cited.

### 10.3 Type protocols

Every type carries a `protocol`: a one-question **test** for when the type applies, with
examples and near-misses. Protocols exist so that people and models assign types the same
way, and so that agreement can be measured.

### 10.4 Situations (grounds)

A pack may declare `grounds`: a map of the situations a document in the domain answers. Each ground has a `title`, its `authority`, what the other side must show (`examiner_must_show`), the `moves` open in reply, the `schemes` that answer it, how it is reviewed, and a `verified` note saying how far the entry was checked against primary authority. Every scheme a ground names must exist. A scheme may carry `ground` and `authority`.

Grounds are a map for the writer and the reviewer. The validator does not yet check that every ground raised in a document is answered; it checks the issues the author lists.

See the [patent pack](../src/lexpile/packs/us-patent-prosecution.json) for its grounds. The [pack tools](CORE.md#packs) generate a local summary in `PATENT-SITUATIONS.md`.

### 10.6 Kinds

A type may declare a `kind`: what a sentence of that type rests on.

| Kind | Rests on | In the reliance basis |
| --- | --- | --- |
| `sourced` | A support link | Its links |
| `derived` | An inference | What its premises rest on |
| `posited` | Nothing: the author's starting point | Listed as `posited:<id>` |
| `stipulated` | Nothing: a definition or an imagined case | Not listed |
| `act` | Nothing: it records something done | Not listed |
| `non_assertive` | Nothing | Not listed |

The pack loader checks that a `sourced` type has a support requirement, a `derived` type a
premises requirement, and that `posited`, `stipulated` and `non_assertive` types have none.
`kind` is optional. A type without one is treated as posited when it has nothing behind it.

### 10.5 Type attributes

A pack type may declare `attributes`: named fields with a closed list of values, set on a
sentence through `attrs`. A value listed under `needs_answer` means the sentence must be
relied on by an inference or challenged by another sentence; if not, the validator reports
`unanswered` (warning while drafting, error at `file`).

JSON fragment inside a type definition.

```json
"attributes": { "mapping": { "values": ["mapped", "uncharted", "mischaracterized", "assumed"],
                             "needs_answer": ["uncharted", "mischaracterized", "assumed"] } }
```

An attribute the type does not declare, or a value outside its list, is an error.

A type may be marked `standalone`: a sentence of that type draws no `unused-premise` advice when nothing rests on it.

## 11. Reliance queries

The inference graph records what each conclusion was directly derived from. Four queries
read it.

| Query | Answers |
| --- | --- |
| `basis <sentence>` | The minimal sets of leaves the sentence rests on, one set per independent line of argument. Leaves: `support:<sentence>#<n>`, `assumed:<sentence>`, `gap:<sentence or inference>`, `posited:<sentence>` (asserted with no support and no argument behind it) |
| `status <sentence>` | `own`: the sentence's own state. `inherited`: the weakest state on its strongest line of argument. `held_back_by`: what is responsible when the two differ |
| `errata <source>` | If the source failed: which sentences **fall** (every line of argument uses it) and which are only **weakened** (another complete line remains) |
| `work-queue` | Everything between the document and `file`, premises before the conclusions that rest on them |

States, weakest first: `failed`, `rejected`, `doubted`, `needs_support`, `unresolved`,
`unchecked`, `assumed`, `verified`, `hunch`, `confirmed`. A sentence with nothing to check
has no state.

## 12. Validation

The validator returns issues `{ code, severity, message, sentence?, inference?, doubt?, attack? }`.

Failures are labelled with the ASPIC+ attack they correspond to:

| `attack` | Meaning | Typical codes |
| --- | --- | --- |
| `undermine` | A premise lacks adequate support | `missing-support`, `missing-locator`, `missing-quote`, `missing-search`, `support-failed`, `needs-support`, `unscoped-assumption` |
| `undercut` | The inference is missing, incomplete, or does not hold | `missing-premise`, `unknown-scheme`, `scheme-missing-premise`, `scheme-missing-side-premise`, `scope-leak`, `inference-needs-support`, `inference-rejected` |
| `rebut` | A conclusion is contradicted | only through a doubt of kind `rebut`; not detected automatically |

**Readiness levels** (`check --level`):

| Level | Passes when |
| --- | --- |
| `draft` | No structural errors. Declared gaps and open doubts are warnings |
| `review` | `draft`, and every support link on an exportable sentence is mechanically `verified` |
| `file` | `review`, and every such link is `confirmed` by a human; nothing is `needs_support`; no assumption stands outside a scope; no doubt is open; every closed doubt was closed by a human |

## 13. Rendering

- **Filing**: exportable sentences in order, grouped by section, with citations generated
  from support links. Assumed sentences are omitted. Within a section, a new paragraph
  starts where the sentences' `para` label changes.
- **Record**: the verification record. For every citation: which mechanical checks ran and
  passed, the status, and who set it. Then every doubt and how it was closed, every issue and
  what resolves it, and whatever still stands between the document and `file`. It reports
  what the document records; it does not claim that any court or office rule is met.
- **Audit**: every sentence with its id, type, declaration, scope, support, checks,
  verification status, inferences, provenance and issues; then all inferences, scopes,
  doubts with their resolutions, and the size of the judgment log.

The renderer is **template-only**. **OPEN:** a model-written renderer.

## 14. Changes from v0.2

| Change | Section |
| --- | --- |
| Doubts as first-class objects with a lifecycle | §7 |
| Declarations (`needs_support`, `assumed`), `attributed_to`, and scopes | §3.4, §6 |
| Side premises; whole-source support with a search record; `absence` type in the patent pack | §3.3, §5.5 |
| `scheme` must be declared by the pack; slot counts checked; `default` scheme | §10.2 |
| Named mechanical checks; `unresolved` status | §5.2, §5.3 |
| `quote_context` (stored; re-anchoring not built) | §5 |
| Type protocols | §10.3 |
| Judgment log | §8 |
| Reliance queries: `basis`, `status`, `errata`, `work-queue` | §11 |
| Resolvers: text and case law (added after the first v0.3 draft) | §5.4 |
| `file` level also requires no gaps, no open doubts, human-closed doubts | §12 |

The CLI’s `migrate` subcommand upgrades a v0.2 document. Nothing is removed. A `scheme` that the
pack does not declare, accepted silently in v0.2, is now reported.
For the input and output options, run this from the repository root after
[setup](CORE.md#quick-start).

```sh
python -m lexpile.cli migrate --help
```

## 15. OPEN questions

Outline blocks, rule coverage, the renderer contract, the verification record,
the evaluation plan and SACM export remain open.
