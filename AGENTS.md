# Reading Lexpile

Start with the [offline demo](README.md#two-minute-offline-demo) and [module map](ARCHITECTURE.md).
From the clone root in a fresh Python 3.10+ environment, run the demo and focused tests together.

```sh
python -m pip install -e .
python -m lexpile.cli validate examples/core/oa-response-102.json
python -m lexpile.cli oa review examples/hinge/matter.json examples/hinge/draft.txt --no-model
python -m pip install pytest
python -m pytest -q tests/test_review.py tests/test_conf.py
```

The review reports a misquotation in S7 and leaves five sentences unread. Its exit status is 0.
The full suite also needs the `mcp` and `caselaw` extras. See [Tests](README.md#tests).
[conftest.py](tests/conftest.py) changes the persuasion and integrity settings outside [test_conf.py](tests/test_conf.py).

## Decisions

- [Core validation](src/lexpile/validate.py) checks document and pack rules. [Resolution](src/lexpile/resolve.py) checks source links separately.
- In [officeaction](src/lexpile/patentprosecution/officeaction/), `model.py` checks pinpoints and `review.py` checks existing prose.
- `response.py` decides whether a response compiles. `compile.py` builds the document. Forced output can coexist with errors.
- `judge.py` defines questions and verdicts. `adapters.py` makes model calls. Reading, scoring, loading and writing are experimental.

## Evidence and failures

- [Measurements](docs/MEASUREMENTS.md) distinguishes measured and assumed rates. The [study table](studies/README.md#results-in-one-table) includes missed pinpoints and false refusals.
- The [working paper](papers/what-can-be-checked.md) reports a null result on predicting the next action. The [manifest](studies/MANIFEST.sha256) lists file hashes.
- [Round 4](examples/real_18449618/drafted/NOTES-DRAFT.md) records a false absence claim that passed twice.
- [19/082,775](examples/real_19082775_response.py) and [19/658,292](examples/real_19658292_response.py) are intentionally failing response programs.
