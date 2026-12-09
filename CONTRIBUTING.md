# Contributing to Lexpile

Lexpile is young and its claims rest on measurements. The most useful contributions are, in order:

1. **An empirical study** of one of the library's checks, published so that others can verify it.
   What is measured, what is still assumed, which studies are most needed and how to run and submit
   one: [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md).
2. **A drafted response on a public application, with its frictions**: what the checks refused that
   was true, what printed that was false, what the loader got wrong. See the notes beside each drafted
   example (`examples/real_<case>/drafted/NOTES-DRAFT.md`).
3. **Code**: a fix with a test. Run `python -m pytest tests` before sending a pull request. Do not
   change a judge prompt or its version label in a fix: measured rates are keyed on them, and a changed
   prompt has no measured rate until it is studied again.

Use public material only: published applications and their public file wrappers. Nothing from a client
matter, nothing confidential.

Contributions are accepted under the Apache License 2.0 (see `LICENSE`).
