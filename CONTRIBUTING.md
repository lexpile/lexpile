# Contributing to Lexpile

Use only public data in new contributions. For real cases, use published applications and their
public file wrappers. Keep client matters, confidential material, credentials
and private paths out of examples, prompts, logs and caches.

Existing example records and study archives retain capture paths from the
machine that fetched them. We leave these records as captured because the
study archives are hashed evidence.

The most useful contributions, in order, are

1. **A reproducible study.** The [measurements guide](docs/MEASUREMENTS.md)
   lists measured and assumed rates, open questions and how to submit a study.
2. **A response to a public office action.** Report true statements the checks
   refused, false statements the renderer printed and errors in the loaded
   record. Five of the seven drafted cases have notes. See
   [18/449,618](examples/real_18449618/drafted/NOTES-DRAFT.md) for an example.
3. **A fix with a test.** Keep judge prompts and their version labels unchanged
   in a fix. A changed prompt needs its own version and new measurements.
   Old rates and cached verdicts belong to the configuration that produced them.

## Test in a clean environment

From the repository root, use Python 3.10 or newer. Create a fresh environment
for each setup. Activate it in your shell before installing anything.
[CI](.github/workflows/ci.yml) runs both suites on Ubuntu and Windows with
Python 3.10 through 3.13. It also checks the installed wheel and the README
demo on both systems and verifies the evidence manifest on Ubuntu.

```sh
python -m venv .venv
```

For a **minimal run**, install the checkout and pytest.

```sh
python -m pip install -e . pytest
```

For a **full run**, start with a separate fresh environment.
Install the editable project with the `test` extra defined in
[pyproject.toml](pyproject.toml). Use `".[test]"` in place of the dot in the minimal
install above and omit the separate pytest argument. This extra includes pytest, MCP, eyecite,
PyMuPDF and pypdf. The `dev` extra includes the same test dependencies.

In either environment, run the suite before opening a pull request.

```sh
python -m pip check
python -m pytest -q -rs
```

Report your Python version, setup and skip reasons. A minimal run can skip MCP,
case citation and PDF tests. Check for missing dependencies if those skip in
a full run. A separate test needs a local MPEP corpus that the repository
does not include. [The test fixture](tests/conftest.py) disables the integrity
threshold and treats persuasion refusals as errors outside
[`test_conf.py`](tests/test_conf.py). Use that module to test shipped defaults.

The [hand-written response programs](docs/OFFICEACTION.md#public-records)
for 19082775 and 19658292 deliberately fail. Preserve the failures. The
runner writes output even after errors and can overwrite checked-in reports.
Run it in a disposable copy. Keep the report and exit status with the output.

## Preserve published evidence

[The SHA-256 manifest](studies/MANIFEST.sha256) covers files in both
[studies](studies/README.md) and [papers](papers/). Preserve the original
bytes, including line endings. Add corrections as separate records. Include
new files in the manifest and check it from the repository root. Investigate
a mismatch before changing any recorded hash.

```python
from hashlib import sha256
from pathlib import Path

entries = Path("studies/MANIFEST.sha256").read_text(encoding="utf-8").splitlines()
for entry in entries:
    expected, name = entry.split("  ", 1)
    if sha256(Path(name).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Hash mismatch in {name}")
print(f"Verified {len(entries)} files")
```

A match confirms the bytes listed in the manifest. It cannot establish when
a study ran or whether its conclusions follow.

Contributions are accepted under the [Apache License 2.0](LICENSE).
