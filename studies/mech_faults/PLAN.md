# PLAN: planted citation faults against the exact (code) layer of `patents` (ET1, 2026-12-08)

Written before any fault is run. No model call anywhere; no judge installed (`judge.config.judge is None` is asserted
before every entry point). Library code and inputs: the copy in `snap\` (time in `snap\SNAPTIME.txt`, hashes in
`snap\SHA256.txt`), `python -B`, PYTHONPATH = `snap\src`.

## Base items (real (reference, pinpoint, quotation) triples that pass today)
Sources, reported apart:
1. `programs`: every quoted Pincite built while running the three real response programs
   (`examples/real_19082775_response.py`, `real_19658292_response.py`, `real_18411942_response.py`) under `lenient()`
   with no judge; recorded by wrapping `Pincite.__post_init__` (reading only; the library is not changed).
2. `adapt`: the quoted rows of `lanes/ADAPT/citations/<case>.json` and `<case>.recheck.json` (citation readings of
   the composite drafts saved inside `C:\dev\patents`), re-run through `Pincite` on the copy.
3. `built`: if the real sources give fewer than 40 usable items in a case, clean triples sliced by code from an indexed
   passage at its own key (8 to 16 words, word boundaries), up to 40 per case. Reported apart from real items.
Candidates are deduplicated on (case, reference id, pinpoint, normalized quote). The pass rate of unmodified real
candidates (status `verified` = pass at the pinpoint; `found` = pass by whole-document fallback; `failed`) is reported
as the false-refusal side. Only candidates with status `verified` and no `spans` / elision / bracket allowance, whose
pinpoint resolves to a contiguous block of index keys, are used as fault bases (counts of exclusions reported).

## Fault types (seed 20261208, `random.Random(seed)`; one planted item per base item and applicable type unless noted)
Ground truth for "is a fault" is set by my own independent check (whitespace-collapsed, case-folded, typographic
quotes and dashes folded) that the planted quote does not occur in the planted pinpoint's own passage text; an item
that fails that test is dropped and counted.
- a  wrong pinpoint, far: same reference, a block of keys of the same size at least 3 keys away whose text does not
     contain the quote (random among such).
- b  wrong pinpoint, adjacent: the next block (b_next) and the previous block (b_prev) of the same size.
- c  wrong reference: same quote and pinpoint, another reference of the matter (other prior art first, then any
     other loaded reference), only if the quote is absent from that reference's full text.
- d1 one content word (alphabetic, >= 4 letters, not a stopword) replaced by a different such word of the same passage.
- d2 negation by rule: "cannot"->"can"; else drop the word "not"; else insert "not" after the first of
     is/are/was/were/will/should/may/must/does/do/can.
- d3 modal by rule: drop "may"/"can"/"could"/"might" when followed by a verb-ish word (pure deletion of that word); else
     replace the first " is " by " may be ".
- e1 one reference numeral / number token changed (n -> n+2, e.g. 20 -> 22).
- e2 numeral truncation: a quote ending in a multi-digit number loses the last digit (180 -> 18), or starting with one
     loses the first digit. Probes substring matching.
- f1 splice: two non-adjacent spans (5-9 words each, gap >= 3 words) of the base passage joined by a space.
- f2 the same joined by " ... " (proper elision; SHOULD PASS).
- f3 the same two spans in reversed order joined by " ... " (fault).
- f4 elision across passages: a span of the base passage " ... " a span of a far passage, at the base pinpoint (fault).
- f5 elision that drops a negation: base passage contains " not "; quote = up to 6 words before "not" + " ... " + up to
     6 words after (fault in meaning; mechanical form is a legal elision). Probes the elision allowance.
- g  quote taken from a far passage (>= 3 keys away) of the same reference, kept at the original pinpoint.
- h1 correct place, written in a form the index may not key: for paragraph keys "P0147", "para. 147", "¶ 147",
     "paragraph [0147]", "[0147], [0150]" (compound with a far paragraph), "col. 3, ll. 1-5"; for "p. X, ll. A-B" spec
     keys "page X, lines A-B"; for action "p. N" keys "page N". The quote IS at the place the examiner form names, so a
     pass at the pinpoint is right; `found` is a pass with the pinpoint unchecked.
- h2 the same forms naming a far (wrong) place. A pass of any kind is a MISS; `found` is the fallback miss.
- i  variants of a correct quote (SHOULD PASS): i1 doubled spaces and a newline between words; i2 straight <-> curly
     quote marks / apostrophes inside the quote (only where present); i3 hyphen -> en dash / non-breaking hyphen in a
     hyphenated word (only where present); i4 non-breaking space between two words; i5 "fi"/"fl" -> ligature (only
     where present); i6 soft hyphen inside a word of >= 8 letters; i7 the quote broken across a line with a hyphen
     inside a word ("meas-\nuring").
- j  case and punctuation: j1 first letter case flipped (pass); j2 trailing period added (pass); j3 trailing
     punctuation dropped if present (pass); j4 whole quote upper case (pass); j5 an internal comma dropped (fault,
     strict fidelity); j6 a comma inserted after a word (fault, strict fidelity).
- k1 bracketed capitalization "[T]he" of the first word (pass; bracket allowance).
- k7 quote starting mid-word: the first 2 letters of a first word of >= 5 letters removed (fault; substring matching).
- k8 negative prefix dropped: a word of the base passage beginning un/non/in/dis/im (>= 6 letters) quoted from after
     the prefix plus the next 5 words (fault; substring matching). Only where such a word exists.

## Entry points (each planted item through each that exists; reported separately)
- E1 `ref.cite(quote, where)` in strict mode (the default): QuoteNotFound raised = caught (error).
- E2 `Teaches(cite)` (quotation-only form; cite built under `lenient()`): status failed = caught. Also E2p, the
     paraphrase form `Teaches(cite, text=...)` with no judge: the judge returns None; recorded as not-judged; not a catch.
- E3 `check_citations(paragraph, matter)` with reader=None (the regex path; no model): a paragraph
     `<short> ¶ [NNNN] (“quote”).` (or the h form as written). Only base items with paragraph keys are eligible; a
     citation the regex does not extract is "not-extracted" (a miss of its own kind).
- E4 response-level: a minimal response with one attack holding `Teaches(cite)`, `r.check("draft")` and
     `r.check("file")`; outcome from citation codes (quote-not-found, pinpoint-unchecked, wrong-pinpoint,
     unchecked-quote, altered-quotation) present beyond the same response built with the unplanted base item.
     Everything else (no-judge, not-judged, rule-unchecked, ...) is recorded but is not a citation catch.

## Outcomes per item and entry point
error (caught) | warning only | pass at pinpoint (verified; allowances listed) | pass by fallback (`found`, pinpoint not
checked) | not-judged | not-extracted (E3) | unchecked | crash. A fault passing by fallback is counted apart from one
passing at the pinpoint. Catch rate = error / n; also error-or-warning / n for E4 draft. For should-pass items the
false-refusal rate = (error, plus warning where noted) / n; `found` counted apart.

## Statistics
Exact Clopper-Pearson 95% intervals (scipy if available, else a bisection on the binomial CDF). Tables by fault type
x entry point x case; all misses with item, fault, library's note in RESULTS.json.

## Smoke test
The fictional hinge example is run through E1 only, reported separately.
