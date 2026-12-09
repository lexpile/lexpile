# Lexpile

Law that compiles.

Lexpile is a format and a toolkit for legal writing that code can check. A document is an
ordered list of typed sentences (rule, fact, argument, conclusion) and the inferences that link
them. Each sentence must carry the support its type needs: a quotation must be found at its
pinpoint, a rule must be a pinned authority, a conclusion must rest on premises that are in the
document. A document that passes is said to compile, and it comes with a certificate that says
what was checked and how.

This repository holds two things:

| Package | What it is |
| --- | --- |
| `lexpile` | The core: the document format, rule packs, validator, renderer, reliance queries, a command line tool and an MCP server. See `docs/CORE.md` and `docs/SPEC.md`. |
| `lexpile.patentprosecution.officeaction` | The first package built on the core: a response to a US patent office action written as a short Python program. See `docs/OFFICEACTION.md`. |

## Status

Version 0.3, pre-alpha, first public release in December 2026. Read this before relying on it.

- **As a checker it is close to useful.** Citation checks are exact: a quotation is matched
  word for word at a resolved pinpoint. A response that fails does not produce a document.
- **As a drafter it is experimental.** The prose it prints is plain, and the rendering that
  lets a model style the text while code proves nothing was added or lost is not built yet.
- **The integrity figure is an estimate.** Questions of meaning are answered by a language
  model with a narrow prompt. Two of those judges have measured error rates, shipped in
  `data/measured-rates.json`. Every other rate is assumed and the report says so
  ("integrity estimate on assumed rates"). Until more rates are measured the figure is
  advisory: it is reported but does not decide whether a response compiles.
- **It is not legal advice and it does not file anything.** A registered practitioner must
  review and sign any paper.

## Install

    pip install lexpile

or, from a clone:

    pip install -e ".[dev]"
    pytest

The core needs `jsonschema`. The MCP server and the case law resolver are optional extras
(`lexpile[mcp]`, `lexpile[caselaw]`); eight core tests need them and fail without them.

## An office action response as a program

```python
from lexpile.patentprosecution.officeaction import (
    Matter, Teaches, Absent, MissingElement, DefeatsReference)

m = Matter.from_json("examples/hinge/matter.json")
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

- The record is loaded once into a `Matter`: claims split into elements, references with
  their text, the office action as rejections and element mappings.
- Facts are built from pinpoint citations and checked as they are built. A quotation that is
  not at the cited place raises an error on the spot.
- `check()` reports what still stands. Errors are compile errors.
- `compile()` produces a Lexpile document and a certificate. `prose()` prints the text.
- `exegize()` goes the other way: it reads a prose draft into a program, which then compiles
  or fails like any other.

## What compiling means

A response compiles when it has no structural error, no failed code check (a quotation not at
its pinpoint, for example), and no integrity question that the judge refused. At file level a
question nobody judged also blocks. Integrity covers two things: every citation and quotation
is good, and the response does not characterize the applicant's own specification or claims
(those are quoted, never paraphrased).

Each accepted judgment still carries some chance of being wrong, so the report gives an
integrity estimate: one figure per rejection, one for matters tied to no rejection (amendment
support, new claims, formal statements), and one for the whole paper. A figure under 0.99 is
shown as advice (`integrity-estimate-low`), not as an error. Until December 2026 the
whole-paper figure had to reach 0.99. Since most rates are assumed, that rule mostly measured
how many statements a response made, and drafters dropped true arguments to stay under it: in
application 18/792,139 the drafter left out an absence over one secondary reference and a
dependent-claim point because each would have taken the paper to about 0.984. The old rule
can be turned back on with `check(enforce_estimate=True)` once rates are measured.

Whether the arguments will persuade the examiner is a separate estimate. It is reported as
advice and never decides whether a response compiles.

## Measurements

The error rates behind "compiles" were measured with planted faults, and the full record is in this
repository: `studies/README.md` gives the results in one table and explains how to verify each run (plans
and items frozen and timestamped by outside authorities before the first model call, every model answer
kept). The working paper `papers/what-can-be-checked.pdf` reports them, together with a pre-registered null
result on predicting the examiner's next action. The library was named `patents` when it was measured.

Why the measurements decide what "compiles" means, which rates are still assumed, which studies are most needed, and how to run and contribute one: [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md). See also [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Examples

| Folder | What it shows |
| --- | --- |
| `examples/hinge` | A fictional case, used throughout the tests and the documentation. |
| `examples/core` | Two documents in the core format. |
| `examples/real_18411942` | A real application. The reply as filed compiles at draft level; the Office allowed the application. |
| `examples/drafted_19082775_response.py` | A real application, answered by a fresh drafting session (a language model given the package, its README and the file wrapper). Four strategies over the same facts; all four compile from the cached verdicts (integrity 0.9934 to 0.9978 on assumed and measured rates). |
| `examples/drafted_19658292_response.py` | A second real application, answered the same way from a two-sentence brief. It compiles (integrity 0.9967) and answers every rejection. |
| `examples/drafted_18449618_response.py` | A prosecuted application at final rejection (§103), answered by a fresh drafting session that saw the file wrapper only up to the action. No amendment; compiles (integrity 0.9918). One absence that the judge had passed twice, on two versions of the reference text, was refused on a later re-ask and withdrawn as untrue: see the drafter's notes, Round 4. Known defect in the record: the claim listing still carries words struck by an earlier amendment. |
| `examples/drafted_18695072_response.py` | A prosecuted application (§101 and §103), answered the same way without amendment; compiles (integrity 0.9912). The judge doubts most of the §101 arguments, which is advice and not a gate. |
| `examples/drafted_18646573_response.py` | A prosecuted application (§112(b) and §102), answered the same way with an amendment and a new claim; compiles (integrity 0.9912). |
| `examples/drafted_18746849_response.py` | A prosecuted application at final rejection (double patenting and §102): a terminal disclaimer and dependent claims pulled up into the independents; compiles (integrity 0.9989, almost all exact quotation). The claim listing carries struck words in four claims. |
| `examples/drafted_18792139_response.py` | A prosecuted application with five rejections (§112(b), §102, three §103); compiles (integrity 0.9912). Drafted under the earlier whole-paper 0.99 rule, which kept arguments about one secondary reference out of the paper: the drafter's notes give the figures. |
| `examples/real_19082775_response.py`, `examples/real_19658292_response.py` | Early hand-written programs for the same two applications. They do not compile under the current checks on printed text and are kept as regression fixtures, not as models. |

Run the drafted examples with `python examples/drafted_run.py <case>`. No model is called: the judge's
verdicts from the drafter's own run are read from a cache, and the report, the printed response and the
compiled document are written under `examples/real_<case>/drafted/out/`. The printed responses are plain
and repetitive; they show what the checks accept, not what a finished paper should read like.

Run the other cases with `python examples/real_run.py <case>`. Without `--live` no model is called and
the report says what was not judged. The real cases are public USPTO records. Cached judge
verdicts are included so results can be inspected without calling a model.

## Notes on this release

- The source comments and `docs/OFFICEACTION.md` were written during development and refer to
  internal work streams ("lane CONF", "ET1") and to design rulings by the author ("operator").
  They are accurate about the code and will be edited for outside readers.
- The version labels of the judge prompts (`patents-judge/0.2` and similar) keep the library's
  earlier name on purpose: measured error rates are bound to those exact prompt versions.

## License and name

Copyright 2026 Benjamin Van Adrichem. Licensed under the Apache License, Version 2.0; see
`LICENSE` and `NOTICE`.

"Lexpile" is a trademark of Benjamin Van Adrichem. The license covers the code, not the name:
a fork or a modified version must use a different name.
