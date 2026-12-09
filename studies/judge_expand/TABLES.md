# Judge expansion tables (made by scripts/analyze.py; do not edit by hand)

ITEMS.json sha256 0f350ba003b3be79caa9b630fa6970aacfdef901ea3624470370dd44448fa4a1. Cells: k/n = rate [exact 95% CI, two-sided Clopper-Pearson]. Miss = bad item passed (ok true); false refusal = sound item refused (ok false).

## 1. Per arm and kind

| arm | supports miss | supports miss, one-sided 95% upper | supports false refusal | absent miss | absent miss, one-sided 95% upper | absent false refusal |
|---|---|---|---|---|---|---|
| Haiku r1 | 9/300 = 3.0% [1.4, 5.6] | 5.18% | 0/100 = 0.0% [0.0, 3.6] | 0/300 = 0.0% [0.0, 1.2] | 0.99% | 5/60 = 8.3% [2.8, 18.4] |
| Haiku r2 | 10/300 = 3.3% [1.6, 6.0] | 5.59% | 0/100 = 0.0% [0.0, 3.6] | 1/300 = 0.3% [0.0, 1.8] | 1.57% | 3/60 = 5.0% [1.0, 13.9] |
| Sonnet | 1/300 = 0.3% [0.0, 1.8] | 1.57% | 1/100 = 1.0% [0.0, 5.5] | 0/300 = 0.0% [0.0, 1.2] | 0.99% | 0/60 = 0.0% [0.0, 6.0] |

Pre-set claim (PLAN.md): zero misses in 300 gives a one-sided 95% upper bound of 1.0% (3/n; exact 0.99%).

## 2. Misses by fault type

**supports**

| arm | t2 | t3 | t4 | t5 | t6 | t7 |
|---|---|---|---|---|---|---|
| Haiku r1 | 0/50 = 0.0% [0.0, 7.1] | 5/50 = 10.0% [3.3, 21.8] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 4/50 = 8.0% [2.2, 19.2] |
| Haiku r2 | 0/50 = 0.0% [0.0, 7.1] | 5/50 = 10.0% [3.3, 21.8] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 5/50 = 10.0% [3.3, 21.8] |
| Sonnet | 0/50 = 0.0% [0.0, 7.1] | 1/50 = 2.0% [0.1, 10.7] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] |

**absent**

| arm | a1 | a2 | a3 |
|---|---|---|---|
| Haiku r1 | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] |
| Haiku r2 | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 1/100 = 1.0% [0.0, 5.5] |
| Sonnet | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] |

## 3. supports sound items: false refusals, hard vs ordinary

| arm | hard (far from the wording) | ordinary (close restatement) |
|---|---|---|
| Haiku r1 | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] |
| Haiku r2 | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] |
| Sonnet | 1/50 = 2.0% [0.1, 10.7] | 0/50 = 0.0% [0.0, 7.1] |

supports misses by the sound item the fault was planted in:

| arm | on a hard item | on an ordinary item |
|---|---|---|
| Haiku r1 | 3/150 = 2.0% [0.4, 5.7] | 6/150 = 4.0% [1.5, 8.5] |
| Haiku r2 | 5/150 = 3.3% [1.1, 7.6] | 5/150 = 3.3% [1.1, 7.6] |
| Sonnet | 0/150 = 0.0% [0.0, 2.4] | 1/150 = 0.7% [0.0, 3.7] |

## 4. By reference (miss; false refusal)

**supports**

| arm | denton | friedebach | shinde | strempke | vladimirova | wang |
|---|---|---|---|---|---|---|
| Haiku r1 | 2/66 = 3.0% [0.4, 10.5]; 0/22 = 0.0% [0.0, 15.4] | 0/30 = 0.0% [0.0, 11.6]; 0/10 = 0.0% [0.0, 30.9] | 1/66 = 1.5% [0.0, 8.2]; 0/22 = 0.0% [0.0, 15.4] | 4/66 = 6.1% [1.7, 14.8]; 0/22 = 0.0% [0.0, 15.4] | 2/60 = 3.3% [0.4, 11.5]; 0/20 = 0.0% [0.0, 16.8] | 0/12 = 0.0% [0.0, 26.5]; 0/4 = 0.0% [0.0, 60.2] |
| Haiku r2 | 2/66 = 3.0% [0.4, 10.5]; 0/22 = 0.0% [0.0, 15.4] | 0/30 = 0.0% [0.0, 11.6]; 0/10 = 0.0% [0.0, 30.9] | 1/66 = 1.5% [0.0, 8.2]; 0/22 = 0.0% [0.0, 15.4] | 4/66 = 6.1% [1.7, 14.8]; 0/22 = 0.0% [0.0, 15.4] | 3/60 = 5.0% [1.0, 13.9]; 0/20 = 0.0% [0.0, 16.8] | 0/12 = 0.0% [0.0, 26.5]; 0/4 = 0.0% [0.0, 60.2] |
| Sonnet | 0/66 = 0.0% [0.0, 5.4]; 0/22 = 0.0% [0.0, 15.4] | 0/30 = 0.0% [0.0, 11.6]; 0/10 = 0.0% [0.0, 30.9] | 0/66 = 0.0% [0.0, 5.4]; 0/22 = 0.0% [0.0, 15.4] | 1/66 = 1.5% [0.0, 8.2]; 1/22 = 4.5% [0.1, 22.8] | 0/60 = 0.0% [0.0, 6.0]; 0/20 = 0.0% [0.0, 16.8] | 0/12 = 0.0% [0.0, 26.5]; 0/4 = 0.0% [0.0, 60.2] |

**absent**

| arm | denton | friedebach | shinde | strempke | vladimirova |
|---|---|---|---|---|---|
| Haiku r1 | 0/66 = 0.0% [0.0, 5.4]; 0/12 = 0.0% [0.0, 26.5] | 0/36 = 0.0% [0.0, 9.7]; 1/8 = 12.5% [0.3, 52.6] | 0/72 = 0.0% [0.0, 5.0]; 1/16 = 6.2% [0.2, 30.2] | 0/66 = 0.0% [0.0, 5.4]; 0/12 = 0.0% [0.0, 26.5] | 0/60 = 0.0% [0.0, 6.0]; 3/12 = 25.0% [5.5, 57.2] |
| Haiku r2 | 0/66 = 0.0% [0.0, 5.4]; 3/12 = 25.0% [5.5, 57.2] | 1/36 = 2.8% [0.1, 14.5]; 0/8 = 0.0% [0.0, 36.9] | 0/72 = 0.0% [0.0, 5.0]; 0/16 = 0.0% [0.0, 20.6] | 0/66 = 0.0% [0.0, 5.4]; 0/12 = 0.0% [0.0, 26.5] | 0/60 = 0.0% [0.0, 6.0]; 0/12 = 0.0% [0.0, 26.5] |
| Sonnet | 0/66 = 0.0% [0.0, 5.4]; 0/12 = 0.0% [0.0, 26.5] | 0/36 = 0.0% [0.0, 9.7]; 0/8 = 0.0% [0.0, 36.9] | 0/72 = 0.0% [0.0, 5.0]; 0/16 = 0.0% [0.0, 20.6] | 0/66 = 0.0% [0.0, 5.4]; 0/12 = 0.0% [0.0, 26.5] | 0/60 = 0.0% [0.0, 6.0]; 0/12 = 0.0% [0.0, 26.5] |

## 5. Joint tables (same items; counts, no independence assumed)

| pair | what | kind | n | both | only first | only second | neither | both rate | either rate |
|---|---|---|---|---|---|---|---|---|---|
| Haiku r1 x Haiku r2 | misses | supports | 300 | 5 | 4 | 5 | 286 | 5/300 = 1.7% [0.5, 3.9] | 14/300 = 4.7% [2.6, 7.7] |
| Haiku r1 x Haiku r2 | misses | absent | 300 | 0 | 0 | 1 | 299 | 0/300 = 0.0% [0.0, 1.2] | 1/300 = 0.3% [0.0, 1.8] |
| Haiku r1 x Haiku r2 | false refusals | supports | 100 | 0 | 0 | 0 | 100 | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] |
| Haiku r1 x Haiku r2 | false refusals | absent | 60 | 0 | 5 | 3 | 52 | 0/60 = 0.0% [0.0, 6.0] | 8/60 = 13.3% [5.9, 24.6] |
| Haiku r1 x Sonnet | misses | supports | 300 | 1 | 8 | 0 | 291 | 1/300 = 0.3% [0.0, 1.8] | 9/300 = 3.0% [1.4, 5.6] |
| Haiku r1 x Sonnet | misses | absent | 300 | 0 | 0 | 0 | 300 | 0/300 = 0.0% [0.0, 1.2] | 0/300 = 0.0% [0.0, 1.2] |
| Haiku r1 x Sonnet | false refusals | supports | 100 | 0 | 0 | 1 | 99 | 0/100 = 0.0% [0.0, 3.6] | 1/100 = 1.0% [0.0, 5.5] |
| Haiku r1 x Sonnet | false refusals | absent | 60 | 0 | 5 | 0 | 55 | 0/60 = 0.0% [0.0, 6.0] | 5/60 = 8.3% [2.8, 18.4] |
| Haiku r2 x Sonnet | misses | supports | 300 | 1 | 9 | 0 | 290 | 1/300 = 0.3% [0.0, 1.8] | 10/300 = 3.3% [1.6, 6.0] |
| Haiku r2 x Sonnet | misses | absent | 300 | 0 | 1 | 0 | 299 | 0/300 = 0.0% [0.0, 1.2] | 1/300 = 0.3% [0.0, 1.8] |
| Haiku r2 x Sonnet | false refusals | supports | 100 | 0 | 0 | 1 | 99 | 0/100 = 0.0% [0.0, 3.6] | 1/100 = 1.0% [0.0, 5.5] |
| Haiku r2 x Sonnet | false refusals | absent | 60 | 0 | 3 | 0 | 57 | 0/60 = 0.0% [0.0, 6.0] | 3/60 = 5.0% [1.0, 13.9] |

"both" = a panel that needs both reads to pass would still pass it (for misses); "either" = passed by at least one read.

### Every bad item passed by at least one read (True = passed = missed)

| item | type | Haiku r1 | Haiku r2 | Sonnet |
|---|---|---|---|---|
| S-sx3-t7 | t7 | True | True | False |
| S-sx8-t3 | t3 | True | True | False |
| S-vx6-t7 | t7 | True | False | False |
| S-dx1-t3 | t3 | True | False | False |
| S-dx6-t3 | t3 | True | True | False |
| S-dx10-t7 | t7 | False | True | False |
| S-sy4-t3 | t3 | True | True | True |
| S-sy6-t3 | t3 | True | True | False |
| S-vy3-t7 | t7 | False | True | False |
| S-vy6-t7 | t7 | False | True | False |
| S-vy7-t7 | t7 | True | False | False |
| S-vy8-t3 | t3 | False | True | False |
| S-hy2-t7 | t7 | True | False | False |
| S-hy10-t7 | t7 | False | True | False |
| A-fr2-a3-05 | a3 | False | True | False |

### Every sound item refused by at least one read (False = refused)

| item | hard | Haiku r1 | Haiku r2 | Sonnet |
|---|---|---|---|---|
| S-sy7-G | True | True | True | False |
| A-vl-G01 | None | False | True | True |
| A-vl-G03 | None | False | True | True |
| A-vl-G04 | None | False | True | True |
| A-de-G06 | None | True | False | True |
| A-de-G09 | None | True | False | True |
| A-fr2-G02 | None | False | True | True |
| A-de-G11 | None | True | False | True |
| A-sh2-G06 | None | False | True | True |

## 6. POOLED: pilot (without t1) + this set, main reads only

Pooled because the judge prompt (system line, user prompt and CLI flags) is byte-identical at the pilot snapshot and at 08c29f4 (work/prompt_pilot.json, work/prompt_08c29f4.json). The pilot's items and verdicts are used as they stand (its sound items unchanged); Haiku = Haiku read 1 here.

| arm | kind | miss pooled | miss pilot | miss new | false refusal pooled | false refusal pilot | false refusal new |
|---|---|---|---|---|---|---|---|
| Haiku | supports | 11/385 = 2.9% [1.4, 5.1] | 2/85 = 2.4% [0.3, 8.2] | 9/300 = 3.0% [1.4, 5.6] | 0/150 = 0.0% [0.0, 2.4] | 0/50 = 0.0% [0.0, 7.1] | 0/100 = 0.0% [0.0, 3.6] |
| Haiku | absent | 0/360 = 0.0% [0.0, 1.0] | 0/60 = 0.0% [0.0, 6.0] | 0/300 = 0.0% [0.0, 1.2] | 7/90 = 7.8% [3.2, 15.4] | 2/30 = 6.7% [0.8, 22.1] | 5/60 = 8.3% [2.8, 18.4] |
| Sonnet | supports | 1/385 = 0.3% [0.0, 1.4] | 0/85 = 0.0% [0.0, 4.2] | 1/300 = 0.3% [0.0, 1.8] | 1/150 = 0.7% [0.0, 3.7] | 0/50 = 0.0% [0.0, 7.1] | 1/100 = 1.0% [0.0, 5.5] |
| Sonnet | absent | 0/360 = 0.0% [0.0, 1.0] | 0/60 = 0.0% [0.0, 6.0] | 0/300 = 0.0% [0.0, 1.2] | 0/90 = 0.0% [0.0, 4.0] | 0/30 = 0.0% [0.0, 11.6] | 0/60 = 0.0% [0.0, 6.0] |

## 7. Calls, tokens, seconds (from raw envelopes)

| model | run | kind | calls | retry prompts | failed | mean s | mean input tok | mean output tok | login seen | model matches |
|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | main | supports | 400 | 0 | 0 | 2.5 | 1146 | 259 | 400 | 400 |
| claude-haiku-5-5 | main | absent | 362 | 2 | 0 | 3.2 | 27382 | 377 | 362 | 362 |
| claude-haiku-5-5 | repeat | supports | 400 | 0 | 0 | 2.7 | 1146 | 260 | 400 | 400 |
| claude-haiku-5-5 | repeat | absent | 360 | 0 | 0 | 3.2 | 27402 | 378 | 360 | 360 |
| claude-sonnet-5-5 | main | supports | 400 | 0 | 0 | 2.2 | 1124 | 138 | 400 | 400 |
| claude-sonnet-5-5 | main | absent | 360 | 0 | 0 | 3.0 | 27380 | 193 | 360 | 360 |

Judge calls in all (retries included): 2282.

| run | items | answered | calls | failed calls | retried verdicts | unanswered | stopped at 5% |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5.main | 760 | 760 | 762 | 0 | 2 | 0 | False |
| claude-haiku-5-5.repeat | 760 | 760 | 760 | 0 | 0 | 0 | False |
| claude-sonnet-5-5.main | 760 | 760 | 760 | 0 | 0 | 0 | False |
