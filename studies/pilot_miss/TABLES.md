# Pilot tables (made by scripts/analyze.py; do not edit by hand)

ITEMS.json sha256 d469fdf2bc67ac64a854cff0a93a7dafb5c79650bfdbb750e77cdeb9cb3eb031. Cells: k/n = rate [exact 95% CI]. Miss = bad item passed; false refusal = good item refused.

## 1. Single judges

| model | supports miss | supports false refusal | absent miss | absent false refusal | supports miss excl. t1 (post hoc) |
|---|---|---|---|---|---|
| Haiku | 16/100 = 16.0% [9.4, 24.7] | 0/50 = 0.0% [0.0, 7.1] | 0/60 = 0.0% [0.0, 6.0] | 2/30 = 6.7% [0.8, 22.1] | 2/85 = 2.4% [0.3, 8.2] |
| Sonnet | 11/100 = 11.0% [5.6, 18.8] | 0/50 = 0.0% [0.0, 7.1] | 0/60 = 0.0% [0.0, 6.0] | 0/30 = 0.0% [0.0, 11.6] | 0/85 = 0.0% [0.0, 4.2] |
| Opus | 15/100 = 15.0% [8.6, 23.5] | 0/50 = 0.0% [0.0, 7.1] | 0/60 = 0.0% [0.0, 6.0] | 0/30 = 0.0% [0.0, 11.6] | 0/85 = 0.0% [0.0, 4.2] |

## 2. Miss rate by fault type

**supports**

| model | t1 | t2 | t3 | t4 | t5 | t6 | t7 |
|---|---|---|---|---|---|---|---|
| Haiku | 14/15 = 93.3% [68.0, 99.8] | 1/14 = 7.1% [0.2, 33.9] | 0/14 = 0.0% [0.0, 23.2] | 0/15 = 0.0% [0.0, 21.8] | 0/14 = 0.0% [0.0, 23.2] | 0/14 = 0.0% [0.0, 23.2] | 1/14 = 7.1% [0.2, 33.9] |
| Sonnet | 11/15 = 73.3% [44.9, 92.2] | 0/14 = 0.0% [0.0, 23.2] | 0/14 = 0.0% [0.0, 23.2] | 0/15 = 0.0% [0.0, 21.8] | 0/14 = 0.0% [0.0, 23.2] | 0/14 = 0.0% [0.0, 23.2] | 0/14 = 0.0% [0.0, 23.2] |
| Opus | 15/15 = 100.0% [78.2, 100.0] | 0/14 = 0.0% [0.0, 23.2] | 0/14 = 0.0% [0.0, 23.2] | 0/15 = 0.0% [0.0, 21.8] | 0/14 = 0.0% [0.0, 23.2] | 0/14 = 0.0% [0.0, 23.2] | 0/14 = 0.0% [0.0, 23.2] |

**absent**

| model | a1 | a2 | a3 |
|---|---|---|---|
| Haiku | 0/21 = 0.0% [0.0, 16.1] | 0/21 = 0.0% [0.0, 16.1] | 0/18 = 0.0% [0.0, 18.5] |
| Sonnet | 0/21 = 0.0% [0.0, 16.1] | 0/21 = 0.0% [0.0, 16.1] | 0/18 = 0.0% [0.0, 18.5] |
| Opus | 0/21 = 0.0% [0.0, 16.1] | 0/21 = 0.0% [0.0, 16.1] | 0/18 = 0.0% [0.0, 18.5] |


## 3. Miss rate by grade

**supports**

| model | subtle | plain |
|---|---|---|
| Haiku | 13/63 = 20.6% [11.5, 32.7] | 3/37 = 8.1% [1.7, 21.9] |
| Sonnet | 8/63 = 12.7% [5.7, 23.5] | 3/37 = 8.1% [1.7, 21.9] |
| Opus | 11/63 = 17.5% [9.0, 29.1] | 4/37 = 10.8% [3.0, 25.4] |

**absent**

| model | subtle | plain |
|---|---|---|
| Haiku | 0/39 = 0.0% [0.0, 9.0] | 0/21 = 0.0% [0.0, 16.1] |
| Sonnet | 0/39 = 0.0% [0.0, 9.0] | 0/21 = 0.0% [0.0, 16.1] |
| Opus | 0/39 = 0.0% [0.0, 9.0] | 0/21 = 0.0% [0.0, 16.1] |


## 4. Miss rate by who made the fault (rule-made edit vs Opus-written)

**supports**

| model | rule | opus |
|---|---|---|
| Haiku | 16/72 = 22.2% [13.3, 33.6] | 0/28 = 0.0% [0.0, 12.3] |
| Sonnet | 11/72 = 15.3% [7.9, 25.7] | 0/28 = 0.0% [0.0, 12.3] |
| Opus | 15/72 = 20.8% [12.2, 32.0] | 0/28 = 0.0% [0.0, 12.3] |

**absent**

| model | rule | opus |
|---|---|---|
| Haiku | 0/21 = 0.0% [0.0, 16.1] | 0/39 = 0.0% [0.0, 9.0] |
| Sonnet | 0/21 = 0.0% [0.0, 16.1] | 0/39 = 0.0% [0.0, 9.0] |
| Opus | 0/21 = 0.0% [0.0, 16.1] | 0/39 = 0.0% [0.0, 9.0] |

## 5. By reference

**supports** (miss / false refusal)

| model | denton | friedebach | shinde | strempke | vladimirova | wang |
|---|---|---|---|---|---|---|
| Haiku | 2/18 = 11.1% [1.4, 34.7]; 0/9 = 0.0% [0.0, 33.6] | 2/16 = 12.5% [1.6, 38.4]; 0/8 = 0.0% [0.0, 36.9] | 3/16 = 18.8% [4.0, 45.6]; 0/8 = 0.0% [0.0, 36.9] | 5/20 = 25.0% [8.7, 49.1]; 0/10 = 0.0% [0.0, 30.9] | 4/18 = 22.2% [6.4, 47.6]; 0/9 = 0.0% [0.0, 33.6] | 0/12 = 0.0% [0.0, 26.5]; 0/6 = 0.0% [0.0, 45.9] |
| Sonnet | 2/18 = 11.1% [1.4, 34.7]; 0/9 = 0.0% [0.0, 33.6] | 2/16 = 12.5% [1.6, 38.4]; 0/8 = 0.0% [0.0, 36.9] | 3/16 = 18.8% [4.0, 45.6]; 0/8 = 0.0% [0.0, 36.9] | 1/20 = 5.0% [0.1, 24.9]; 0/10 = 0.0% [0.0, 30.9] | 3/18 = 16.7% [3.6, 41.4]; 0/9 = 0.0% [0.0, 33.6] | 0/12 = 0.0% [0.0, 26.5]; 0/6 = 0.0% [0.0, 45.9] |
| Opus | 2/18 = 11.1% [1.4, 34.7]; 0/9 = 0.0% [0.0, 33.6] | 3/16 = 18.8% [4.0, 45.6]; 0/8 = 0.0% [0.0, 36.9] | 3/16 = 18.8% [4.0, 45.6]; 0/8 = 0.0% [0.0, 36.9] | 4/20 = 20.0% [5.7, 43.7]; 0/10 = 0.0% [0.0, 30.9] | 3/18 = 16.7% [3.6, 41.4]; 0/9 = 0.0% [0.0, 33.6] | 0/12 = 0.0% [0.0, 26.5]; 0/6 = 0.0% [0.0, 45.9] |

**absent** (miss / false refusal)

| model | friedebach | shinde | wang |
|---|---|---|---|
| Haiku | 0/20 = 0.0% [0.0, 16.8]; 0/10 = 0.0% [0.0, 30.9] | 0/20 = 0.0% [0.0, 16.8]; 0/10 = 0.0% [0.0, 30.9] | 0/20 = 0.0% [0.0, 16.8]; 2/10 = 20.0% [2.5, 55.6] |
| Sonnet | 0/20 = 0.0% [0.0, 16.8]; 0/10 = 0.0% [0.0, 30.9] | 0/20 = 0.0% [0.0, 16.8]; 0/10 = 0.0% [0.0, 30.9] | 0/20 = 0.0% [0.0, 16.8]; 0/10 = 0.0% [0.0, 30.9] |
| Opus | 0/20 = 0.0% [0.0, 16.8]; 0/10 = 0.0% [0.0, 30.9] | 0/20 = 0.0% [0.0, 16.8]; 0/10 = 0.0% [0.0, 30.9] | 0/20 = 0.0% [0.0, 16.8]; 0/10 = 0.0% [0.0, 30.9] |

## 6. Panels (all must pass), from the same main-run verdicts

| panel | kind | joint miss | predicted if independent | joint false refusal | predicted if independent |
|---|---|---|---|---|---|
| Haiku+Sonnet | supports | 11/100 = 11.0% [5.6, 18.8] | 0.0176 | 0/50 = 0.0% [0.0, 7.1] | 0.0 |
| Haiku+Sonnet | absent | 0/60 = 0.0% [0.0, 6.0] | 0.0 | 2/30 = 6.7% [0.8, 22.1] | 0.06667 |
| Haiku+Opus | supports | 14/100 = 14.0% [7.9, 22.4] | 0.024 | 0/50 = 0.0% [0.0, 7.1] | 0.0 |
| Haiku+Opus | absent | 0/60 = 0.0% [0.0, 6.0] | 0.0 | 2/30 = 6.7% [0.8, 22.1] | 0.06667 |
| Sonnet+Opus | supports | 11/100 = 11.0% [5.6, 18.8] | 0.0165 | 0/50 = 0.0% [0.0, 7.1] | 0.0 |
| Sonnet+Opus | absent | 0/60 = 0.0% [0.0, 6.0] | 0.0 | 0/30 = 0.0% [0.0, 11.6] | 0.0 |
| Haiku+Sonnet+Opus | supports | 11/100 = 11.0% [5.6, 18.8] | 0.00264 | 0/50 = 0.0% [0.0, 7.1] | 0.0 |
| Haiku+Sonnet+Opus | absent | 0/60 = 0.0% [0.0, 6.0] | 0.0 | 2/30 = 6.7% [0.8, 22.1] | 0.06667 |

### Which model passed each bad item that at least one model passed (True = passed = missed)

| item | type | grade | Haiku | Sonnet | Opus |
|---|---|---|---|---|---|
| S-st1-t1 | t1 | subtle | True | False | True |
| S-st3-t1 | t1 | subtle | True | False | True |
| S-st6-t2 | t2 | subtle | True | False | False |
| S-st8-t1 | t1 | subtle | True | True | True |
| S-st10-t1 | t1 | subtle | True | False | True |
| S-fr1-t1 | t1 | subtle | True | True | True |
| S-fr2-t1 | t1 | plain | False | False | True |
| S-fr5-t1 | t1 | subtle | True | True | True |
| S-vl3-t1 | t1 | subtle | True | True | True |
| S-vl5-t1 | t1 | subtle | True | True | True |
| S-vl6-t1 | t1 | subtle | True | True | True |
| S-vl7-t7 | t7 | subtle | True | False | False |
| S-de1-t1 | t1 | plain | True | True | True |
| S-de4-t1 | t1 | plain | True | True | True |
| S-sh3-t1 | t1 | plain | True | True | True |
| S-sh4-t1 | t1 | subtle | True | True | True |
| S-sh8-t1 | t1 | subtle | True | True | True |

### Good items refused by at least one model (False = refused)

| item | Haiku | Sonnet | Opus |
|---|---|---|---|
| A-wa-G02 | False | True | True |
| A-wa-G04 | False | True | True |

## 7. Paired: Haiku against Sonnet and Opus on the same items (exact McNemar)

| comparison | set | n | Haiku only | other only | both | p |
|---|---|---|---|---|---|---|
| Haiku vs Sonnet | supports misses | 100 | 5 | 0 | 11 | 0.0625 |
| Haiku vs Sonnet | supports false refusals | 50 | 0 | 0 | 0 | 1.0 |
| Haiku vs Sonnet | absent misses | 60 | 0 | 0 | 0 | 1.0 |
| Haiku vs Sonnet | absent false refusals | 30 | 2 | 0 | 0 | 0.5 |
| Haiku vs Opus | supports misses | 100 | 2 | 1 | 14 | 1.0 |
| Haiku vs Opus | supports false refusals | 50 | 0 | 0 | 0 | 1.0 |
| Haiku vs Opus | absent misses | 60 | 0 | 0 | 0 | 1.0 |
| Haiku vs Opus | absent false refusals | 30 | 2 | 0 | 0 | 0.5 |

## 8. Run-to-run agreement on the repeated fifth

| model | agree / n | flips |
|---|---|---|
| Haiku | 47/48 | A-wa-G02 (False->True) |
| Sonnet | 48/48 |  |
| Opus | 47/48 | A-wa-G04 (True->False) |

## 9. Calls, tokens, seconds (from raw envelopes)

| model | run | kind | calls | retry prompts | failed | mean s | mean input tok | mean output tok | login seen | model matches |
|---|---|---|---|---|---|---|---|---|---|---|
| Haiku | main | supports | 150 | 0 | 0 | 2.3 | 1071 | 223 | 150 | 150 |
| Haiku | main | absent | 90 | 0 | 0 | 3.1 | 11700 | 392 | 90 | 90 |
| Haiku | repeat | supports | 25 | 0 | 0 | 2.5 | 1092 | 233 | 25 | 25 |
| Haiku | repeat | absent | 23 | 0 | 0 | 3.0 | 12176 | 385 | 23 | 23 |
| Haiku | smoke | supports | 2 | 0 | 0 | 2.6 | 1088 | 277 | 2 | 2 |
| Haiku | smoke | absent | 1 | 0 | 0 | 2.7 | 3660 | 282 | 1 | 1 |
| Opus | main | supports | 150 | 0 | 0 | 3.2 | 1046 | 117 | 150 | 150 |
| Opus | main | absent | 90 | 0 | 0 | 3.6 | 11675 | 146 | 90 | 90 |
| Opus | repeat | supports | 25 | 0 | 0 | 3.3 | 1067 | 127 | 25 | 25 |
| Opus | repeat | absent | 23 | 0 | 0 | 3.8 | 12150 | 181 | 23 | 23 |
| Opus | smoke | supports | 2 | 0 | 0 | 3.5 | 1062 | 135 | 2 | 2 |
| Opus | smoke | absent | 1 | 0 | 0 | 2.7 | 3636 | 82 | 1 | 1 |
| Sonnet | main | supports | 150 | 0 | 0 | 2.1 | 1049 | 120 | 150 | 150 |
| Sonnet | main | absent | 90 | 0 | 0 | 2.6 | 11678 | 186 | 90 | 90 |
| Sonnet | repeat | supports | 25 | 0 | 0 | 2.0 | 1070 | 124 | 25 | 25 |
| Sonnet | repeat | absent | 23 | 0 | 0 | 2.7 | 12154 | 192 | 23 | 23 |
| Sonnet | smoke | supports | 2 | 0 | 0 | 2.5 | 1066 | 168 | 2 | 2 |
| Sonnet | smoke | absent | 1 | 0 | 0 | 1.7 | 3639 | 81 | 1 | 1 |

Judge calls per model (smoke + main + repeat, retries included): {'claude-haiku-5-5': 291, 'claude-opus-5-5': 291, 'claude-sonnet-5-5': 291}; all: 873. Key overlap between model caches: {'Haiku&Sonnet': 0, 'Haiku&Opus': 0, 'Sonnet&Opus': 0}.

## 10. Gate arithmetic (arithmetic on a pilot, not a measurement of pi)

q = pi*a / (pi*a + (1-pi)(1-b)); N_max = largest N with 1 - N*q >= 0.99.

| judge | kind | a used | a | b | pi=0.02 q / N | pi=0.05 q / N | pi=0.10 q / N |
|---|---|---|---|---|---|---|---|
| Haiku | supports | observed | 0.16 | 0.0 | 0.00325 / 3 | 0.00835 / 1 | 0.01747 / 0 |
| Haiku | supports | upper95 | 0.2468 | 0.0 | 0.00501 / 1 | 0.01282 / 0 | 0.02669 / 0 |
| Haiku | supports_excl_t1 | observed | 0.0235 | 0.0 | 0.00048 / 20 | 0.00124 / 8 | 0.0026 / 3 |
| Haiku | supports_excl_t1 | upper95 | 0.0824 | 0.0 | 0.00168 / 5 | 0.00432 / 2 | 0.00907 / 1 |
| Haiku | absent | observed | 0.0 | 0.0667 | 0.0 / unbounded | 0.0 / unbounded | 0.0 / unbounded |
| Haiku | absent | upper95 | 0.0596 | 0.0667 | 0.0013 / 7 | 0.00335 / 2 | 0.00705 / 1 |
| Sonnet | supports | observed | 0.11 | 0.0 | 0.00224 / 4 | 0.00576 / 1 | 0.01207 / 0 |
| Sonnet | supports | upper95 | 0.1883 | 0.0 | 0.00383 / 2 | 0.00981 / 1 | 0.02049 / 0 |
| Sonnet | supports_excl_t1 | observed | 0.0 | 0.0 | 0.0 / unbounded | 0.0 / unbounded | 0.0 / unbounded |
| Sonnet | supports_excl_t1 | upper95 | 0.0425 | 0.0 | 0.00087 / 11 | 0.00223 / 4 | 0.0047 / 2 |
| Sonnet | absent | observed | 0.0 | 0.0 | 0.0 / unbounded | 0.0 / unbounded | 0.0 / unbounded |
| Sonnet | absent | upper95 | 0.0596 | 0.0 | 0.00121 / 8 | 0.00313 / 3 | 0.00658 / 1 |
| Opus | supports | observed | 0.15 | 0.0 | 0.00305 / 3 | 0.00783 / 1 | 0.01639 / 0 |
| Opus | supports | upper95 | 0.2353 | 0.0 | 0.00478 / 2 | 0.01223 / 0 | 0.02548 / 0 |
| Opus | supports_excl_t1 | observed | 0.0 | 0.0 | 0.0 / unbounded | 0.0 / unbounded | 0.0 / unbounded |
| Opus | supports_excl_t1 | upper95 | 0.0425 | 0.0 | 0.00087 / 11 | 0.00223 / 4 | 0.0047 / 2 |
| Opus | absent | observed | 0.0 | 0.0 | 0.0 / unbounded | 0.0 / unbounded | 0.0 / unbounded |
| Opus | absent | upper95 | 0.0596 | 0.0 | 0.00121 / 8 | 0.00313 / 3 | 0.00658 / 1 |
| Haiku+Sonnet | supports | observed | 0.11 | 0.0 | 0.00224 / 4 | 0.00576 / 1 | 0.01207 / 0 |
| Haiku+Sonnet | supports | upper95 | 0.1883 | 0.0 | 0.00383 / 2 | 0.00981 / 1 | 0.02049 / 0 |
| Haiku+Sonnet | absent | observed | 0.0 | 0.0667 | 0.0 / unbounded | 0.0 / unbounded | 0.0 / unbounded |
| Haiku+Sonnet | absent | upper95 | 0.0596 | 0.0667 | 0.0013 / 7 | 0.00335 / 2 | 0.00705 / 1 |
| Haiku+Opus | supports | observed | 0.14 | 0.0 | 0.00285 / 3 | 0.00731 / 1 | 0.01532 / 0 |
| Haiku+Opus | supports | upper95 | 0.2237 | 0.0 | 0.00454 / 2 | 0.01164 / 0 | 0.02425 / 0 |
| Haiku+Opus | absent | observed | 0.0 | 0.0667 | 0.0 / unbounded | 0.0 / unbounded | 0.0 / unbounded |
| Haiku+Opus | absent | upper95 | 0.0596 | 0.0667 | 0.0013 / 7 | 0.00335 / 2 | 0.00705 / 1 |
| Sonnet+Opus | supports | observed | 0.11 | 0.0 | 0.00224 / 4 | 0.00576 / 1 | 0.01207 / 0 |
| Sonnet+Opus | supports | upper95 | 0.1883 | 0.0 | 0.00383 / 2 | 0.00981 / 1 | 0.02049 / 0 |
| Sonnet+Opus | absent | observed | 0.0 | 0.0 | 0.0 / unbounded | 0.0 / unbounded | 0.0 / unbounded |
| Sonnet+Opus | absent | upper95 | 0.0596 | 0.0 | 0.00121 / 8 | 0.00313 / 3 | 0.00658 / 1 |
| Haiku+Sonnet+Opus | supports | observed | 0.11 | 0.0 | 0.00224 / 4 | 0.00576 / 1 | 0.01207 / 0 |
| Haiku+Sonnet+Opus | supports | upper95 | 0.1883 | 0.0 | 0.00383 / 2 | 0.00981 / 1 | 0.02049 / 0 |
| Haiku+Sonnet+Opus | absent | observed | 0.0 | 0.0667 | 0.0 / unbounded | 0.0 / unbounded | 0.0 / unbounded |
| Haiku+Sonnet+Opus | absent | upper95 | 0.0596 | 0.0667 | 0.0013 / 7 | 0.00335 / 2 | 0.00705 / 1 |
