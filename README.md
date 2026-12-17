# Lexpile

[![CI](https://github.com/lexpile/lexpile/actions/workflows/ci.yml/badge.svg)](https://github.com/lexpile/lexpile/actions/workflows/ci.yml)

Lexpile is a Python library for writing and checking legal documents. It links each fact, rule and conclusion to its sources or premises. Its US patent office-action tools check an existing reply against the record or let you write a response as a Python program.

A draft can compile with unanswered questions, so read the report for what was checked, what a model judged and what remains for a practitioner to verify.

## Two-minute offline demo

Start at the root of a clone in a fresh Python 3.10+ environment. For an offline install, pip needs local copies of the build and runtime dependencies. The module form works on Windows when the console script is blocked.

```sh
python -m pip install -e .
python -m lexpile.cli validate examples/core/oa-response-102.json
python -m lexpile.cli oa review examples/hinge/matter.json examples/hinge/draft.txt --no-model
```

Expected output (excerpts from the two checks)

> examples/core/oa-response-102.json: passes at level 'draft' (0 errors, 0 warnings)
>
> findings: 1 integrity defect among 4 statements checked; 5 sentences not checked (citation-bearing sentences checked 4 of 4; integrity questions left unjudged 0; clean: no)
>
> --no-model: no model was called
>
> [misquotation] S7: “Smith explains that “the lid 14 is hinged for easy removal”. Smith, col. 5, ll. 3–8.”

The first check validates a [core document](examples/core/oa-response-102.json). The second catches a planted misquotation in a separate [fictional reply](examples/hinge/draft.txt). At 5:3–8 in the [record](examples/hinge/matter.json), [Smith](examples/hinge/smith.txt) says the lid “is lifted off the base 10 for cleaning”. The review checks four statements and leaves five sentences unread. **Review exits 0 even when it finds a defect.**

## Status

[0.3.2](CHANGELOG.md) is pre-alpha. Record extraction, model judgments, scoring and prose generation are experimental. Quotation checks normalize text and allow some changes, including omissions. A review can miss statements. The shipped review reader has no established recall rate. No live review has been run, so its model call count is unknown. The review certificate wording is provisional. See the [roadmap](ROADMAP.md).

- **Draft** checks response structure, citations and arguments. Code errors and adverse integrity judgments block compilation. Unjudged integrity questions can remain.
- **File** also blocks on unjudged integrity questions. The patent checker accepts a model verdict on support as a `hunch`. [Core filing validation](docs/CORE.md) requires human confirmation of every support link. Neither level establishes that the supplied record is complete. Lexpile gives no legal advice and files nothing. A registered practitioner must review and sign any filing.
- **Estimates** are advisory by default. Most rates behind the integrity estimate are assumed. Persuasiveness is scored separately. An [earlier threshold](examples/real_18792139/drafted/NOTES-DRAFT.md) led a drafter to omit arguments.

## Tour

- [Check a reply](docs/OFFICEACTION.md#reviewing-someone-elses-response) or [validate a core document](docs/CORE.md). The [module map](ARCHITECTURE.md) traces a quotation check and a refusal.
- [Write a response](docs/OFFICEACTION.md). Compilation normally refuses a failed response. The [real-case runner](examples/real_run.py) forces output for inspection, so even a failed response can have a document that passes core validation. Read the response report. Use `Response.certificate` separately for the certificate.
- [Inspect the evidence](#measurements) or [browse the examples](examples/).

## Measurements

The error rates behind "compiles" were measured with planted faults, and the full record is in this
repository: [the study index](studies/README.md#results-in-one-table) gives the results in one table and explains how to verify each run (plans
and items frozen and timestamped by outside authorities before the first model call, every model answer
kept). The working paper [What Can Be Checked](papers/what-can-be-checked.pdf) ([text](papers/what-can-be-checked.md)) reports them, together with a pre-registered null
result on predicting the examiner's next action. The library was named `patents` when it was measured.

[Warranted Reliance](papers/warranted-reliance.pdf) builds on those results and three later studies to ask
when a practitioner can rely on automated checks. It proposes a study to measure how often accepted responses
still contain material defects.

In the [ordered-reader pilot](studies/ordered_reader/REPORT.md), a model scored two readers against 286 reference rows from five convenience-sampled replies. Recall was 26.9% for the existing reader and 38.1% for the prototype. A post hoc audit of pinpoint scoring changed those figures to 43.7% and 59.4%. The small sample and scoring disagreements limit what these results tell us about other replies.

Why the measurements decide what "compiles" means, which rates are still assumed, which studies are most needed, and how to run and contribute one: [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md). See also [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Examples

The [hinge case](examples/hinge/) is fictional. The [core examples](examples/core/) are JSON documents.

The `real_` folders hold public USPTO records. [Application 18/411,942](examples/real_18411942/) includes the reply as filed. Two hand-written programs deliberately remain as failing regression cases. [19/082,775](examples/real_19082775_response.py) has unsupported examiner positions. [19/658,292](examples/real_19658292_response.py) misstates claim language. Both have reversed ranges.

The `drafted_` programs are model-written responses to those records. The [drafted runner](examples/drafted_run.py) replays cached verdicts. Four of seven cases have cache misses even though all ten strategies compile at draft level. The printed responses are plain and repetitive. The writer checks protected spans but cannot prove that a rewrite adds or loses nothing. In [18/695,072](examples/drafted_18695072_response.py), the judge doubts most arguments under §101. Compare [four strategies](examples/drafted_19082775_response.py) or read [Round 4](examples/real_18449618/drafted/NOTES-DRAFT.md), where a false absence claim passed twice before the judge rejected it.

## Install options

The editable install above uses the clone. To install the wheel in a separate environment, run `python -m pip install lexpile`. Wheel users need the [example files](examples/) separately. Keep their directory structure for the demo.

The core depends on `jsonschema`. The `mcp` and `caselaw` extras add the Model Context Protocol server and case law resolver.

## Tests

After the editable install, run the review and default response checks from the clone root.

```sh
python -m pip install pytest
python -m pytest -q tests/test_review.py tests/test_conf.py
```

For the full install, start in a separate fresh environment.

```sh
python -m pip install -e ".[test]"
```

Run the whole suite in either environment.

```sh
python -m pip check
python -m pytest -q -rs
```

On Windows with Python 3.11.18, the minimal install plus pytest gave **798 passed, 10 skipped**. Four tests need MCP, four need eyecite and one needs PyMuPDF. The full install gave **807 passed, 1 skipped**. Both runs skipped a rules test that needs a local copy of the Manual of Patent Examining Procedure. [The test fixture](tests/conftest.py) changes the persuasion and integrity settings outside the default-policy tests.

## License and name

Copyright 2026 Benjamin Van Adrichem. Licensed under the Apache License, Version 2.0. See
[LICENSE](LICENSE) and [NOTICE](NOTICE).

"Lexpile" is a trademark of Benjamin Van Adrichem. The license covers the code. A fork or a modified version must use a different name.
