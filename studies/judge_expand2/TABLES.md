# Second supports set, Sonnet only: tables (made by scripts/analyze.py; do not edit by hand)

ITEMS.json sha256 f1d021fc2192f8f100cb8feec44ccd6398647269406dec99a18a7827fc0acbcf; first set ITEMS.json sha256 0f350ba003b3be79caa9b630fa6970aacfdef901ea3624470370dd44448fa4a1. Judge claude-sonnet-5-5, run main. Cells: k/n = rate [exact 95% CI, two-sided Clopper-Pearson]; upper = exact one-sided 95% Clopper-Pearson upper bound. Miss = bad item passed (ok true); false refusal = sound item refused (ok false).

Items without a verdict: 0 []

## 1. Primary and pooled

| set | supports miss | miss, one-sided 95% upper | false refusal | false refusal, one-sided 95% upper |
|---|---|---|---|---|
| this set | 0/300 = 0.0% [0.0, 1.2] | 0.99% | 0/100 = 0.0% [0.0, 3.6] | 2.95% |
| first set (known before this set) | 1/300 = 0.3% [0.0, 1.8] | 1.57% | 1/100 = 1.0% [0.0, 5.5] | 4.66% |
| POOLED (first + this) | 1/600 = 0.2% [0.0, 0.9] | 0.79% | 1/200 = 0.5% [0.0, 2.8] | 2.35% |

Pre-set pooled bounds (PLAN.md; one-sided 95% upper, k/600): 0 -> 0.50%, 1 -> 0.79%, 2 -> 1.05%, 3 -> 1.29%, 4 -> 1.52%.

## 2. Misses by fault type

| set | t2 | t3 | t4 | t5 | t6 | t7 |
|---|---|---|---|---|---|---|
| this set | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] |
| first set | 0/50 = 0.0% [0.0, 7.1] | 1/50 = 2.0% [0.1, 10.7] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] |
| POOLED | 0/100 = 0.0% [0.0, 3.6] | 1/100 = 1.0% [0.0, 5.5] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] |

## 3. Sound items: false refusals, hard vs ordinary; misses by the sound item the fault was planted in

| set | refusal, hard | refusal, ordinary | miss on hard | miss on ordinary |
|---|---|---|---|---|
| this set | 0/50 = 0.0% [0.0, 7.1] | 0/50 = 0.0% [0.0, 7.1] | 0/150 = 0.0% [0.0, 2.4] | 0/150 = 0.0% [0.0, 2.4] |
| first set | 1/50 = 2.0% [0.1, 10.7] | 0/50 = 0.0% [0.0, 7.1] | 0/150 = 0.0% [0.0, 2.4] | 1/150 = 0.7% [0.0, 3.7] |
| POOLED | 1/100 = 1.0% [0.0, 5.5] | 0/100 = 0.0% [0.0, 3.6] | 0/300 = 0.0% [0.0, 1.2] | 1/300 = 0.3% [0.0, 1.8] |

## 4. This set: items on a reused passage (source or shown passage used by the pilot or the first set) vs fresh

Items flagged passage_reused: 0.

| items | miss | false refusal |
|---|---|---|
| fresh | 0/300 = 0.0% [0.0, 1.2] | 0/100 = 0.0% [0.0, 3.6] |
| reused | - | - |

## 5. This set by reference (miss; false refusal)

| reference | miss | false refusal |
|---|---|---|
| denton | 0/90 = 0.0% [0.0, 4.0] | 0/30 = 0.0% [0.0, 11.6] |
| friedebach | 0/18 = 0.0% [0.0, 18.5] | 0/6 = 0.0% [0.0, 45.9] |
| shinde | 0/66 = 0.0% [0.0, 5.4] | 0/22 = 0.0% [0.0, 15.4] |
| strempke | 0/72 = 0.0% [0.0, 5.0] | 0/24 = 0.0% [0.0, 14.2] |
| vladimirova | 0/54 = 0.0% [0.0, 6.6] | 0/18 = 0.0% [0.0, 18.5] |

## 6. Every miss and false refusal of this set

| item | what | type / hard | passage reused |
|---|---|---|---|

## 7. Calls (from raw envelopes)

| calls | retry prompts | failed | mean s | mean input tok | mean output tok | login seen | model matches | apiKeySource none | first call | last call |
|---|---|---|---|---|---|---|---|---|---|---|
| 400 | 0 | 0 | 2.1 | 1098 | 130 | 400 | 400 | 0 | 2026-12-08T19:19:33 | 2026-12-08T19:23:35 |

| run | items | answered | calls | failed calls | retried verdicts | unanswered | stopped at 5% |
|---|---|---|---|---|---|---|---|
| claude-sonnet-5-5.main | 400 | 400 | 400 | 0 | 0 | 0 | False |
