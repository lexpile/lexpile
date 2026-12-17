# Lexpile core

A document is an ordered list of typed sentences. Each type has rules for its
support. Inferences connect premises to conclusions. The renderer turns the
list into prose. A person reviews the support and confirms it before filing.

Lexpile 0.3.2 is pre-alpha. It uses document format v0.3. The core validator
checks structure and recorded verification status. It cannot decide whether
the sources support the argument. There is no review UI.

## Quick start

Run these commands from the repository root in an active virtual environment.
The module form works on Windows even when the console script is blocked.
Use Python's UTF-8 mode for redirected output if your terminal cannot encode
the warning symbol.

```sh
python -m pip install -e .
python -m lexpile.cli types
python -m lexpile.cli validate examples/core/oa-response-102.json
python -m lexpile.cli render examples/core/oa-response-102.json
python -X utf8 -m lexpile.cli render examples/core/oa-response-102.json --mode audit
python -m lexpile.cli render examples/core/oa-response-102.json --mode record
```

The [fictional response](../examples/core/oa-response-102.json) passes at draft.
The next check should exit 1. Two links to Smith, on `s7` and `s7a`, lack
mechanical verification.

```sh
python -m lexpile.cli validate examples/core/oa-response-102.json --level review
```

List outstanding work, inspect sentence `s10` and its sources, then ask
which statements depend on Smith.

```sh
python -m lexpile.cli query work-queue examples/core/oa-response-102.json
python -m lexpile.cli query status examples/core/oa-response-102.json s10
python -m lexpile.cli query basis examples/core/oa-response-102.json s10
python -m lexpile.cli query errata examples/core/oa-response-102.json smith
```

## How a sentence and an inference look

These two JSON fragments belong to a document. Each is a complete object.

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
- **The record.** Record mode lists the checks and confirmations for each citation, then the doubts, issues and outstanding work.

## Resolvers

Try a dry run with the [Smith text](../examples/hinge/smith.txt).

```sh
python -m lexpile.cli resolve examples/core/oa-response-102.json --texts examples/hinge
```

Six links are skipped. Plain text cannot resolve the column and line on
`s7`. The whole-source check on `s7a` verifies only that the text exists.
It does not establish that Smith lacks a hinge. The document stays unchanged.

For your own sources, supply one plain-text file per source ID, such as
`smith.txt`. The text resolver checks quotations and page or paragraph
pinpoints. The optional `caselaw` extra provides eyecite. With
`--courtlistener` and a token in `COURTLISTENER_API_TOKEN`, the resolver
looks up case citations online. This integration has not been tested against
the live service. Finding a case still leaves the pinpoint and quotation
to check against the opinion. A missing case is `unresolved`, never `failed`.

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

The optional `mcp` extra installs the dependencies for the `lexpile-mcp`
server. Configure `LEXPILE_HOME` as the directory for its documents.

Tools: `list_types`, `create_document`, `add_section`, `add_source`, `add_sentence`,
`update_sentence`, `move_sentence`, `remove_sentence`, `add_inference`,
`update_inference`, `remove_inference`, `set_verification`, `add_scope`, `add_doubt`,
`update_doubt`, `record_judgment`, `query_work_queue`, `query_status`, `query_basis`,
`query_errata`, `check_document`, `render_document`, `get_document`, `list_documents`. Each edit returns
the sentence's validation issues so the model can fix them immediately. The server
refuses to let a model mark support `confirmed` or a doubt `accepted`; those are human steps.

## Layout

- [Format specification](SPEC.md) and [core tests](../tests/test_core.py)
- [Core modules](../src/lexpile/), [schemas](../src/lexpile/schema/) and [packs](../src/lexpile/packs/)
- [Office action guide](OFFICEACTION.md) and [test setup](../CONTRIBUTING.md)
- [Apache License 2.0](../LICENSE)

## Packs

Both packs inherit the domain-neutral core pack (0.3.1).

| Pack | What it covers | Example |
| --- | --- | --- |
| us-patent-prosecution (0.3.5) | 16 grounds and 39 argument schemes. Coverage is incomplete. | [Office action response](../examples/core/oa-response-102.json) |
| philosophy (0.1.1) | A first draft for positions, premises, thought experiments, objections and replies outside law. | [Chinese room](../examples/core/chinese-room-llm.json) |

List the philosophy types and validate the worked example. Expect two warnings
about open doubts on `i3` and `p2`.

```sh
python -m lexpile.cli types --pack philosophy
python -m lexpile.cli validate examples/core/chinese-room-llm.json
```

For maintainers, these commands rewrite the patent pack and pack schema
and generate two local reports, `PATENT-SITUATIONS.md` and `PATENT-COVERAGE.md`.
The [coverage ledger](../coverage/us-patent-prosecution.json) tracks argument
schemes seen in examples, separate from test coverage.

```sh
python tools/build_patent_pack.py .
python tools/coverage_report.py .
```
