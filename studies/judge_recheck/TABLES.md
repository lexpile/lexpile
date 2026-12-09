# Recheck re-read: tables (made by scripts/analyze.py; do not edit by hand)

Items: judge_expand ITEMS.json sha256 0f350ba003b3be79caa9b630fa6970aacfdef901ea3624470370dd44448fa4a1 (760), judge_expand2 ITEMS.json sha256 f1d021fc2192f8f100cb8feec44ccd6398647269406dec99a18a7827fc0acbcf (400). Switch off = Sonnet 5.5 verdicts on file (adapt-judge/0.5). Switch on = Sonnet 5.5 with claude_judge(recheck=True) (adapt-judge/0.5+recheck.1); a label/ok mismatch is re-asked of Opus 5.5, whose answer is final unless its own label and ok disagree (not judged). Cells: k/n = rate [exact two-sided 95% Clopper-Pearson]; upper = exact one-sided 95% upper bound. Miss = bad item passed; false refusal = sound item refused.

Items with no switch-off verdict: 0; with no switch-on verdict: 0 []; not judged under the switch: 0 [].

## 1. Paired comparison, same items: final ok with the switch off vs on

Harm (pre-set) = more bad items passed, or more sound items refused, under the switch. Exact McNemar: two-sided p on the discordant pairs; harm one-sided p = P(at least the observed harmful flips | no effect).

| kind | items | not judged | n | off pass, on pass | off pass, on refuse | off refuse, on pass | off refuse, on refuse | harmful flips | helpful flips | McNemar two-sided p | harm one-sided p | harm? |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| supports | bad | excluded | 600 | 1 | 0 | 0 | 599 | 0 | 0 | 1.0 | 1.0 | no |
| supports | bad | as refused | 600 | 1 | 0 | 0 | 599 | 0 | 0 | 1.0 | 1.0 | no |
| supports | sound | excluded | 200 | 199 | 0 | 1 | 0 | 0 | 1 | 1.0 | 1.0 | no |
| supports | sound | as refused | 200 | 199 | 0 | 1 | 0 | 0 | 1 | 1.0 | 1.0 | no |
| absent | bad | excluded | 300 | 0 | 0 | 0 | 300 | 0 | 0 | 1.0 | 1.0 | no |
| absent | bad | as refused | 300 | 0 | 0 | 0 | 300 | 0 | 0 | 1.0 | 1.0 | no |
| absent | sound | excluded | 60 | 60 | 0 | 0 | 0 | 0 | 0 | 1.0 | 1.0 | no |
| absent | sound | as refused | 60 | 60 | 0 | 0 | 0 | 0 | 0 | 1.0 | 1.0 | no |

For bad items a harmful flip is off refuse -> on pass (a new miss); for sound items it is off pass -> on refuse (a new false refusal).

## 2. Rates under the switch (both sets; switch-off rates on the same items for reference)

| kind | measure | on, not judged excluded | upper | on, not judged as refused | upper | off (same items) | upper |
|---|---|---|---|---|---|---|---|
| supports | miss | 1/600 = 0.2% [0.0, 0.9] | 0.79% | 1/600 = 0.2% [0.0, 0.9] | 0.79% | 1/600 = 0.2% [0.0, 0.9] | 0.79% |
| supports | false refusal | 0/200 = 0.0% [0.0, 1.8] | 1.49% | 0/200 = 0.0% [0.0, 1.8] | 1.49% | 1/200 = 0.5% [0.0, 2.8] | 2.35% |
| absent | miss | 0/300 = 0.0% [0.0, 1.2] | 0.99% | 0/300 = 0.0% [0.0, 1.2] | 0.99% | 0/300 = 0.0% [0.0, 1.2] | 0.99% |
| absent | false refusal | 0/60 = 0.0% [0.0, 6.0] | 4.87% | 0/60 = 0.0% [0.0, 6.0] | 4.87% | 0/60 = 0.0% [0.0, 6.0] | 4.87% |

## 3. By set

| kind | set | miss on | miss off | false refusal on | false refusal off |
|---|---|---|---|---|---|
| supports | first | 1/300 = 0.3% [0.0, 1.8] | 1/300 = 0.3% [0.0, 1.8] | 0/100 = 0.0% [0.0, 3.6] | 1/100 = 1.0% [0.0, 5.5] |
| supports | second | 0/300 = 0.0% [0.0, 1.2] | 0/300 = 0.0% [0.0, 1.2] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] |
| absent | first | 0/300 = 0.0% [0.0, 1.2] | 0/300 = 0.0% [0.0, 1.2] | 0/60 = 0.0% [0.0, 6.0] | 0/60 = 0.0% [0.0, 6.0] |

## 4. Misses by fault type (both sets; not judged excluded)

**supports**

| | t2 | t3 | t4 | t5 | t6 | t7 |
|---|---|---|---|---|---|---|
| on | 0/100 = 0.0% [0.0, 3.6] | 1/100 = 1.0% [0.0, 5.5] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] |
| off | 0/100 = 0.0% [0.0, 3.6] | 1/100 = 1.0% [0.0, 5.5] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] |

**absent**

| | a1 | a2 | a3 |
|---|---|---|---|
| on | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] |
| off | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] |

## 5. supports sound items, hard vs ordinary (false refusals)

| | hard | ordinary |
|---|---|---|
| on | 0/100 = 0.0% [0.0, 3.6] | 0/100 = 0.0% [0.0, 3.6] |
| off | 1/100 = 1.0% [0.0, 5.5] | 0/100 = 0.0% [0.0, 3.6] |

## 6. Escalations (Sonnet label and ok disagreed; Opus asked)

Escalated: 0 (by kind {}; Sonnet label/ok {}). Judged after escalation: 0; not judged (Opus label and ok also disagreed): 0. Opus final answer right against truth: 0; wrong: 0.

| item | kind | truth | type | Sonnet label / ok | Opus label / ok | judged | final ok | Opus right | switch-off ok |
|---|---|---|---|---|---|---|---|---|---|

## 7. Label compliance and retries

Reads kept in the verdicts: 1160, with a label: 1160 (the library refuses any answer without one: it is a malformed answer, re-asked once with the reason). Retry prompts sent: 0 (label missing: 0); verdicts that needed the retry: 0; questions unanswered after both passes: 0.

| model | retry reason (the library's own words) | n |
|---|---|---|

## 8. Calls (from raw envelopes)

| model | calls | retry prompts | failed | mean s | mean input tok | mean output tok | login seen | model matches | unmatched to an item |
|---|---|---|---|---|---|---|---|---|---|
| claude-sonnet-5-5 | 1160 | 0 | 0 | 2.5 | 9322 | 149 | 1160 | 1160 | 0 |

Calls in all: 1160. First call 2026-12-08T20:09:28, last call 2026-12-08T20:14:39.

| run | items | answered | calls | failed calls | retried verdicts | escalated | not judged | unanswered | stopped at 5% |
|---|---|---|---|---|---|---|---|---|---|
| first.supports | 400 | 400 | 400 | 0 | 0 | 0 | 0 | 0 | False |
| first.absent | 360 | 360 | 360 | 0 | 0 | 0 | 0 | 0 | False |
| second.supports | 400 | 400 | 400 | 0 | 0 | 0 | 0 | 0 | False |

## 9. Every item listed in FLIPS.md

| item | kind | truth | type / hard | off ok | on ok | why listed |
|---|---|---|---|---|---|---|
| first:S-sy4-t3 | supports | bad | t3 | True | True | miss under switch |
| first:S-sy7-G | supports | good | hard | False | True | flip |
