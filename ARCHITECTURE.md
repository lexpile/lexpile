# Architecture

The core checks typed documents against a rule pack. The office-action layer checks a proposed response against a patent record before it builds a core document. Reviewing an existing reply is a separate path. Loaders turn source files into the record both paths use.

“Settled” describes the established core interfaces. “Working” marks the current patent implementation. “Experimental” marks parts that depend on input conventions, model behavior or estimates. These descriptions carry no compatibility guarantee.

## Core

Paths start at [src/lexpile](src/lexpile/). Resolvers can use external services. The optional Model Context Protocol (MCP) server exposes document operations to clients.

| Module | Maturity | Responsibility |
| --- | --- | --- |
| [`__init__.py`](src/lexpile/__init__.py) | settled | Exports the public document, validation, rendering and query functions. |
| [`model.py`](src/lexpile/model.py) | settled | Reads, writes, migrates and schema-checks JSON documents. |
| [`packs.py`](src/lexpile/packs.py) | settled | Loads rule packs, resolves inheritance and checks consistency. |
| [`validate.py`](src/lexpile/validate.py) | settled | Checks sentence support, inference requirements and dependencies against the pack. |
| [`reliance.py`](src/lexpile/reliance.py) | settled | Traces premises, affected conclusions and outstanding work. |
| [`resolve.py`](src/lexpile/resolve.py) | settled | Checks support links against supplied text or an optional case law service. |
| [`render.py`](src/lexpile/render.py) | settled | Formats filing, audit and record views from document text and citations. |
| [`ops.py`](src/lexpile/ops.py) | settled | Stores documents and applies edits to sections, sources, sentences and inferences. |
| [`cli.py`](src/lexpile/cli.py) | settled | Dispatches commands, including office-action review. |
| [`mcp_server.py`](src/lexpile/mcp_server.py) | settled | Registers document editing and inspection tools for MCP clients. |

## Patent office-action layer

The first entry is the parent package. The rest are in [officeaction](src/lexpile/patentprosecution/officeaction/).

| Module | Maturity | Responsibility |
| --- | --- | --- |
| [`patentprosecution/__init__.py`](src/lexpile/patentprosecution/__init__.py) | working | Defines the patent prosecution namespace. |
| [`__init__.py`](src/lexpile/patentprosecution/officeaction/__init__.py) | working | Exports the public record, response, judgment and review interfaces. |
| [`model.py`](src/lexpile/patentprosecution/officeaction/model.py) | working | Represents claims, references and rejections and checks quotations at cited locations. |
| [`facts.py`](src/lexpile/patentprosecution/officeaction/facts.py) | working | Constructs record statements and arguments against examiner positions. |
| [`errors.py`](src/lexpile/patentprosecution/officeaction/errors.py) | working | Defines exceptions for invalid statements and refused compilation. |
| [`rules.py`](src/lexpile/patentprosecution/officeaction/rules.py) | working | Connects legal authorities and citations to argument patterns in the pack. |
| [`response.py`](src/lexpile/patentprosecution/officeaction/response.py) | working | Checks arguments and amendments, decides which rejections stand and reports errors. |
| [`compile.py`](src/lexpile/patentprosecution/officeaction/compile.py) | working | Converts a response and its report into a core document. |
| [`prose.py`](src/lexpile/patentprosecution/officeaction/prose.py) | experimental | Renders response text and checks protected spans after optional rewriting. |
| [`cost.py`](src/lexpile/patentprosecution/officeaction/cost.py) | working | Counts claim edits and tracks incorporation of allowable claims. |
| [`compare.py`](src/lexpile/patentprosecution/officeaction/compare.py) | working | Compares reports for alternative response strategies. |
| [`estimators.py`](src/lexpile/patentprosecution/officeaction/estimators.py) | experimental | Registers scoring functions and computes estimates from evidence. |
| [`judge.py`](src/lexpile/patentprosecution/officeaction/judge.py) | experimental | Defines judgment questions, records verdicts and handles cached decisions. |
| [`adapters.py`](src/lexpile/patentprosecution/officeaction/adapters.py) | experimental | Calls external models for reading, judging and writing. |
| [`parse.py`](src/lexpile/patentprosecution/officeaction/parse.py) | working | Splits claim text into elements and checks wording coverage. |
| [`exegize.py`](src/lexpile/patentprosecution/officeaction/exegize.py) | experimental | Turns a reader’s interpretation of prose into a response program. |
| [`review.py`](src/lexpile/patentprosecution/officeaction/review.py) | experimental | Checks an existing reply and reports findings and coverage by sentence. |
| [`review_cli.py`](src/lexpile/patentprosecution/officeaction/review_cli.py) | experimental | Reads reply files and configures review caches and call limits. |

## Loaders

Paths start at [officeaction/load](src/lexpile/patentprosecution/officeaction/load/). A case pack here means captured inputs for one application. It serves a different purpose from a core rule pack.

| Module | Maturity | Responsibility |
| --- | --- | --- |
| [`__init__.py`](src/lexpile/patentprosecution/officeaction/load/__init__.py) | experimental | Exports the case loading, passage indexing and reading functions. |
| [`__main__.py`](src/lexpile/patentprosecution/officeaction/load/__main__.py) | experimental | Runs the loader on a captured case directory. |
| [`build.py`](src/lexpile/patentprosecution/officeaction/load/build.py) | experimental | Assembles references, claims, mappings and rejections into a matter. |
| [`pack.py`](src/lexpile/patentprosecution/officeaction/load/pack.py) | experimental | Reads structured fields from a captured case pack. |
| [`event.py`](src/lexpile/patentprosecution/officeaction/load/event.py) | experimental | Imports a public USPTO case from an event folder. |
| [`claimmarks.py`](src/lexpile/patentprosecution/officeaction/load/claimmarks.py) | experimental | Reconstructs examined claim text from marked amendments. |
| [`colline.py`](src/lexpile/patentprosecution/officeaction/load/colline.py) | experimental | Estimates which paragraphs correspond to patent column and line citations. |
| [`figures.py`](src/lexpile/patentprosecution/officeaction/load/figures.py) | experimental | Maps figure labels to drawing sheet images. |
| [`inventory.py`](src/lexpile/patentprosecution/officeaction/load/inventory.py) | experimental | Reads and caches the labels and contents of drawing sheets. |
| [`pages.py`](src/lexpile/patentprosecution/officeaction/load/pages.py) | experimental | Locates quoted text on office-action pages. |
| [`passages.py`](src/lexpile/patentprosecution/officeaction/load/passages.py) | experimental | Indexes reference and specification passages by pinpoint. |
| [`reading.py`](src/lexpile/patentprosecution/officeaction/load/reading.py) | experimental | Extracts examiner positions with a reader and checks quotations against the action. |
| [`record.py`](src/lexpile/patentprosecution/officeaction/load/record.py) | experimental | Captures file history documents and their text for later lookup. |

## A quotation at a pinpoint

Follow the public citation API in [officeaction/model.py](src/lexpile/patentprosecution/officeaction/model.py) with [Smith’s record](examples/hinge/matter.json). A pinpoint identifies a specific passage, here column 5, lines 3–8.

1. `Reference.cite` constructs a `Pincite`. Its `__post_init__` calls `Reference.pinpoint_runs` to look up `5:3-8`.
2. `_run_words` builds the token sequence and passage boundaries. `_match` parses the quotation with `_quote_parts` and calls `_match_parts`.
3. For “the lid 14 is lifted off the base 10 for cleaning”, `_Words.find_all` searches for consecutive normalized tokens using a delimiter on each side of every token. `Pincite._verified` records the match as `verified`.

Other paths allow changes such as bracketed text or omissions. If the location cannot be resolved, a match in the full reference can be marked `found`. The pinpoint then remains unchecked.

## A refused response

Start with [the hinge matter](examples/hinge/matter.json) and no arguments or amendments.

1. `Matter.respond` in `officeaction/model.py` creates the empty response. In [officeaction/response.py](src/lexpile/patentprosecution/officeaction/response.py), `Response.compile` calls `Response.check`, which calls `Response._check`.
2. `_check` calls `_standing`. For each prior-art rejection, `_standing_art` calls `_overcome` for each live claim. With no answer, `_standing_art` adds `rejection-unanswered` and `_standing` adds `claim-still-rejected`.
3. The two rejections produce four errors. `Report.ok` is false. `Response.compile` raises `DoesNotCompile` from [errors.py](src/lexpile/patentprosecution/officeaction/errors.py) with the report. Forcing output bypasses that refusal and passes the report to `compile_response` in [compile.py](src/lexpile/patentprosecution/officeaction/compile.py).

## Size

`response.py` is 5,269 lines. Four functions under `src/` exceed 300 lines, measured from the definition through the last line of the body.

| Function | Lines |
| --- | ---: |
| `officeaction/response.py` · `Response._attack` | 498 |
| `officeaction/load/build.py` · `load_pack` | 437 |
| `officeaction/exegize.py` · `exegize` | 383 |
| `lexpile/validate.py` · `validate` | 306 |
