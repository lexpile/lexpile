# PLAN: planted citation faults, re-run at commit 59e5288 (ET1 sub-session, 2026-12-08)

Written before any fault is run. No model call, no network, no judge installed (`judge.config.judge is None` asserted
as in the first run). Library: `snap\` here, a copy of `judge_recheck\snap\` (git archive of commit
59e5288b7eb29e8d1446912299c9f57571f61783; `__version__` read from `snap\src\patents\__init__.py`). `python -B`,
library imported from `snap\src`. First run: `..\mech_faults\` (PLAN sha256 bc6b0599..., library copy of 15:29,
version 0.3.0), read only.

## Same as the first run
- Fault generators, seed 20261208, entry points E1 (ref.cite strict), E2/E2p (Teaches), E3 (check_citations,
  reader=None), E4 (response check, draft and file), outcome buckets, catch definition, Clopper-Pearson intervals:
  all as in `..\mech_faults\PLAN.md` and the scripts copied from there.
- Ground truth "is a fault" is the first run's own folding check on the reference text. Before running, the passage
  text of every reference of the three matters is compared between the two snapshots; if it is identical the first
  run's labels carry over unchanged.

## Two runs
1. REPLAY (the primary comparison): the first run's 202 base items and its planted items, byte for byte (read from
   `..\mech_faults\faults_results.json`), are put through the same entry points on the new library. This keeps the
   planted faults identical regardless of any change in which base citations verify. The E4 control (the unplanted
   base) is re-run on the new library, as the first run did on its own.
   - Full replay base: all 202 old bases. Common base: the old bases whose unplanted citation still verifies at the
     pinpoint at the new commit with no allowance other than a trailing comma/period (the first run's usability
     rule). Both are reported; base items that no longer verify are listed with the library's note.
2. FRESH (the full new base): `collect_base.py`, `faults.py`, `make_tables.py` re-run as is on the new snapshot (same
   seed). The new base count and the old base count are reported, with why they differ if they do; the planted set
   is compared with the first run's (same items or not).

## Pre-stated reading
- Per fault class (a, b_next, b_prev, c, d1, d2, d3, e1, e2, f1, f3, f4, f5, g, h2, j5, j6, k7, k8): caught k/n old vs
  new, at E1 (primary), and also E2, E3, E4 draft, E4 file.
- Per should-pass class (f2, h1, i1-i7, j1-j4, k1): refused k/n old vs new (error, plus warning where noted), and the
  count passing only by whole-document fallback, old vs new.
- Real-citation verification: verified / found (fallback) / failed among the unmodified real candidates, old vs new.
- Each hole of the first report marked by the numbers at E1: closed (now caught / no longer refused in every item, or
  all but items whose label is itself doubtful, listed), partly closed (rate moved but items remain), still open
  (unchanged or worse). For any still open or newly worse class: the file and line in the new snapshot, and two
  example items (citation, planted text, what the check returned).
- Regressions: any fault class caught less often than before; any should-pass class refused more often.
- An ellipsis that drops a modal ("may", "can"): stated as numbers only. The f5 generator drops "not" only; a
  separate code-only probe on the same base items (same seed, built like f5 but at "may"/"can"/"could"/"might") is
  reported apart and is not part of the old/new comparison, since the first run had no such class.

## Adaptations
If an interface changed so a script no longer runs, the copy here is changed minimally; every change is listed in
the hand-back. Known before running: the new library adds the failure codes "wrong-pinpoint" and
"elision-drops-negation" (both QuoteNotFound subclasses at E1); the E4 citation-code list gains
"elision-drops-negation" so the response-level check is read the same way. `make_tables.py` writes its fresh-run
tables to TABLES_full.md / RESULTS_full.json; the old-vs-new tables are TABLES.md / RESULTS.json (compare.py).
