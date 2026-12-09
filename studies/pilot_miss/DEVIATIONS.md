# Deviations after PLAN.md was hashed (e7447125...)

- 2026-12-08, after the main and repeat runs: one post-hoc cut added to analyze.py, "supports miss excluding t1"
  (single judges and the gate arithmetic). Reason: 40 of the 42 single-judge supports misses (Haiku 16, Sonnet 11, Opus
  15; the two others are Haiku's, one t2 and one t7) are t1 dropped qualifiers, and the snapshot's supports line ("the author is an
  advocate: a fair restatement close to the TEXT passes", supports.2, operator ruling 8 Dec) may treat a dropped
  qualifier as fair. Labelled post hoc everywhere it appears; the planned tables are unchanged.
- 2026-12-08: analyze.py docstring made a raw string (a SyntaxWarning only; no output changed).
- Before freezing (not a deviation, recorded for completeness): sh-G06's distinctive term "track" was dropped
  because Shinde [0100] says "keeping track of"; and term checks were changed from substring to word-start matching
  ("rna" matched inside other words).
- Calls: smoke 9 + main 720 + repeat 144 = 873 judge calls; 3 non-judge key-source probes. 0 failed, 0 parse retries.
