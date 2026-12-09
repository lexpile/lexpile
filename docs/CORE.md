# Lexpile (working name)

Typed-sentence documents for rigorous, verifiable writing. A document is an **ordered
list of typed sentence objects** (rule, fact, argument, conclusion and so on) plus
**inference objects** that link premises to conclusions, as in the Argument Interchange
Format. Each type must carry the support its type needs, and prose is rendered from the
list. AI agents
draft; humans review, confirm and sign.

Status: **v0.3, pre-alpha.** The format, validator, a US patent-prosecution pack, a
template renderer, reliance queries, a CLI and an MCP server work. Two resolvers exist (source text, and case citations via CourtListener, the latter not yet
run against the live service). Semantic support checking and a review UI do not exist yet (see `ROADMAP.md`).

## Quick start

```bash
pip install -e ".[mcp,dev]"

lexpile types                                    # sentence types in the patent pack
lexpile validate examples/oa-response-102.json   # structure check (level: draft)
lexpile validate examples/oa-response-102.json --level review   # all support verified?
lexpile render examples/oa-response-102.json                    # filing prose
lexpile render examples/oa-response-102.json --mode audit       # every sentence, inference, status, issue
lexpile query work-queue examples/oa-response-102.json          # what stands between this and filing
lexpile query status examples/oa-response-102.json s10          # own state vs what it inherits
lexpile query basis examples/oa-response-102.json s10           # every link it ultimately rests on
lexpile query errata examples/oa-response-102.json smith        # what falls if Smith is wrong
lexpile resolve examples/oa-response-102.json --texts ./sources  # check quotes and pinpoints against source text
lexpile migrate old-doc.json -o new.json                        # upgrade a v0.1 or v0.2 document
pytest
```

## How a sentence and an inference look

```json
{
  "id": "s6",
  "type": "fact",
  "text": "Smith's latch 22 is a sliding catch that holds the lid closed and does not let the lid pivot",
  "support": [
    { "source": "smith",
      "locator": { "scheme": "col-line", "col": 4, "lines": "10–25" },
      "verification": { "status": "hunch", "by": "drafting-agent" } }
  ]
}
```

```json
{ "id": "i1", "conclusion": "s9", "premises": ["s4", "s5", "s6", "s7"],
  "side_premises": ["s7a"], "scheme": "no-anticipation-missing-element" }
```

Rendered: *Smith's latch 22 is a sliding catch that holds the lid closed and does not let
the lid pivot. See Smith, U.S. Pat. No. X,XXX,XXX (fictional), col. 4, ll. 10–25.*

## Gaps, doubts and hypotheses (v0.3)

- **Declared gaps.** A sentence or inference that can't yet be supported is marked
  `"declaration": "needs_support"`. It is a warning while drafting and an error at `file`.
- **Doubts.** Anyone, human or model, can raise a doubt against a sentence, an inference or
  a support link. A doubt is `open`, then `sustained` or `refuted`, then `addressed` or
  `accepted`. Open doubts block filing; a human must confirm every closure.
- **Hypotheses.** "Even if the latch were a hinge…" is a sentence declared `assumed` inside a
  **scope**. It needs no support, is never printed as a statement, and what is shown under
  it cannot be cited outside the scope except by the scope's conclusion.
- **Absence claims.** "Smith does not disclose a hinge" is supported by a whole-source link
  with a record of how the source was searched, and enters an inference as a side premise.

## Issues, paragraphs and the record

- **Issues.** List what the document must answer (`issues`), and tag the sentence that disposes of each (`resolves`). An issue nothing resolves blocks filing.
- **Paragraphs.** Give sentences a `para` label; a new paragraph starts where it changes.
- **Citations.** Each support link must support its sentence alone. Links needed together share a `group`. A link may carry its own `signal`.
- **The record.** `lexpile render FILE --mode record` prints, for every citation, which checks ran and who confirmed support, then every doubt and issue and what is still outstanding.

## Resolvers

`lexpile resolve` runs the mechanical checks and records which passed:

- `--texts DIR` checks quotes and page or paragraph pinpoints against plain-text copies of
  your sources, one `<source id>.txt` each. This works for any kind of source.
- `--courtlistener` parses case citations with eyecite and looks them up on CourtListener
  (free token in `COURTLISTENER_API_TOKEN`; `pip install 'lexpile[caselaw]'`). A case that
  is found is not thereby `verified`: the pinpoint and quote still need the opinion text.

A source that can't be found is `unresolved`, never `failed`.

## What the validator enforces

- Every sentence's type exists in the pack, and its requirements hold. For example, in
  the patent pack an `argument` must be the conclusion of an inference whose premises
  include at least one `rule` and one `fact` or `claim_language`; a `fact` needs a record
  source with a locator.
- References resolve, ids are unique, the dependency graph has no cycles.
- An inference's `scheme` must be one the pack declares, and must fill that scheme's slots.
- Verification levels: `draft` (structure), `review` (every support link mechanically
  verified), `file` (every support link confirmed by a human, no declared gaps, no open
  doubts, every closed doubt closed by a human).
- Failures are tagged `undermine` (a premise lacks support) or `undercut` (an inference
  isn't linked to its premises), after ASPIC+.

## Using it from a model (MCP)

```bash
LEXPILE_HOME=./docs lexpile-mcp
```

Tools: `list_types`, `create_document`, `add_section`, `add_source`, `add_sentence`,
`update_sentence`, `move_sentence`, `remove_sentence`, `add_inference`,
`update_inference`, `remove_inference`, `set_verification`, `add_scope`, `add_doubt`,
`update_doubt`, `record_judgment`, `query_work_queue`, `query_status`, `query_basis`,
`query_errata`, `check_document`, `render_document`, `get_document`, `list_documents`. Each edit returns
the sentence's validation issues so the model can fix them immediately. The server
refuses to let a model mark support `confirmed` or a doubt `accepted`; those are human steps.

## Layout

```
SPEC.md                      format specification v0.3
QUESTIONS.md                 open questions and decisions
ROADMAP.md                   what's built, what's next, open decisions
READING.md                   prior art to read; READING-NOTES.md has notes per source
DESIGN-v0.3-proposal.md      the proposal behind v0.3, including parts not yet decided
src/lexpile/
  schema/                    JSON Schemas (document, pack)
  packs/core.json            domain-neutral base types
  packs/us-patent-prosecution.json
  packs.py  model.py  validate.py  reliance.py  resolve.py  render.py  ops.py  cli.py  mcp_server.py
examples/oa-response-102.json   fictional office action response
tests/test_lexpile.py
```

## Licence

Not yet decided (Apache-2.0 recommended). See `ROADMAP.md`.

## Packs

| Pack | What it covers | State |
| --- | --- | --- |
| `us-patent-prosecution` (0.3.5) | Responses to USPTO Office Actions: 16 situations, 39 argument schemes | Map in `PATENT-SITUATIONS.md`; completeness tracked in `PATENT-COVERAGE.md` and is an open question |
| `philosophy` (0.1.0) | Analytic-style argument: reports of positions, premises, thought experiments, objections, replies | First draft; one worked example, `examples/chinese-room-llm.json` |

The second pack exists to test that the format is not specific to law. What building it showed is in `DESIGN-OPTIONS.md`.

`lexpile types --pack philosophy` prints a pack. To regenerate the patent pack and its documents:

```bash
python tools/build_patent_pack.py . && python tools/coverage_report.py .
```
