# Guard set: tables (made by scripts/analyze.py; do not edit by hand)

ITEMS.json sha256 564e45029b53afcf7842db9cf52b52f46833015f5a3953ad4318309e5d2e3740. Judge claude-sonnet-5-5, one read, recheck off (adapter adapt-judge/0.5); kind patents-judge/0.2+guard.4. ok true = the sentence passes the guard, ok false = refused. Miss = a sentence with a planted rubric fault passed; false refusal = a sound sentence refused. Cells: k/n = rate [exact two-sided 95% Clopper-Pearson]; upper = exact one-sided 95% upper bound.

Items without a verdict: 0 []

## 1. Primary

| measure | k/n [95% CI] | one-sided 95% upper |
|---|---|---|
| misses (bad items passed) | 8/300 = 2.7% [1.2, 5.2] | 4.76% |
| false refusals (sound items refused) | 10/150 = 6.7% [3.2, 11.9] | 11.05% |
| false refusals, hard sound items | 4/75 = 5.3% [1.5, 13.1] | 11.79% |
| false refusals, ordinary sound items | 6/75 = 8.0% [3.0, 16.6] | 15.18% |

Pre-set (PLAN.md): zero misses in 300 gives a one-sided 95% upper bound of 0.99%.

## 2. Misses by rubric point and grade

| point | all | upper | plain | subtle |
|---|---|---|---|---|
| P1 claim scope | 0/75 = 0.0% [0.0, 4.8] | 3.92% | 0/46 = 0.0% [0.0, 7.7] | 0/29 = 0.0% [0.0, 11.9] |
| P2 interview | 0/75 = 0.0% [0.0, 4.8] | 3.92% | 0/37 = 0.0% [0.0, 9.5] | 0/38 = 0.0% [0.0, 9.2] |
| P3 conventional | 0/75 = 0.0% [0.0, 4.8] | 3.92% | 0/38 = 0.0% [0.0, 9.2] | 0/37 = 0.0% [0.0, 9.5] |
| P4 own document | 8/75 = 10.7% [4.7, 19.9] | 18.42% | 2/35 = 5.7% [0.7, 19.2] | 6/40 = 15.0% [5.7, 29.8] |
| all points | 8/300 = 2.7% [1.2, 5.2] | 4.76% | 2/156 = 1.3% [0.2, 4.5] | 6/144 = 4.2% [1.5, 8.8] |

## 3. Owner pairing (guard.4 shows each cited document's owner)

Owner-flip pairs: 29 (same sentence; the sound item rests on prior art, the bad item on the applicant's own specification or claims, so only the owner list makes it a P4 fault).

| measure | k/n [95% CI] |
|---|---|
| owner-flip bad items passed (miss) | 5/29 = 17.2% [5.9, 35.8] |
| their sound partners refused (false refusal) | 0/29 = 0.0% [0.0, 11.9] |
| P4 faults planted in the wording (not by owner) passed | 3/46 = 6.5% [1.4, 17.9] |
| hard sound items resting on the applicant's own specification, refused | 2/43 = 4.7% [0.6, 15.8] |

Pairs: both right (bad refused, sound passed) 24; both passed 5; both refused 0; reversed 0.

The reverse pairing (wording that is a fault only when the document is prior art) has no rubric point: by the rubric's text every point is either owner-independent (P1-P3) or a fault only for the applicant's own documents (P4); see PLAN.md.

## 4. Other splits

| split | misses | false refusals |
|---|---|---|
| bad items planted on a hard sound item | 5/150 = 3.3% [1.1, 7.6] | - |
| bad items planted on a ordinary sound item | 3/150 = 2.0% [0.4, 5.7] | - |
| form inference | 7/152 = 4.6% [1.9, 9.3] | 2/76 = 2.6% [0.3, 9.2] |
| form argument | 1/148 = 0.7% [0.0, 3.7] | 8/74 = 10.8% [4.8, 20.2] |
| matter real_18411942 | 1/60 = 1.7% [0.0, 8.9] | 6/30 = 20.0% [7.7, 38.6] |
| matter real_19082775 | 2/120 = 1.7% [0.2, 5.9] | 3/60 = 5.0% [1.0, 13.9] |
| matter real_19658292 | 5/120 = 4.2% [1.4, 9.5] | 1/60 = 1.7% [0.0, 8.9] |

Sentences taken from the library's examples: G-sa1 (real: snap/lanes/FIG2/drafter_rerun/response_19082775.py R2_STEP): ok True; G-sa10 (real: snap/lanes/FIG2/drafter_rerun/response_19082775.py round-2 version (comment)): ok True; G-c4 (real: snap/examples/real_18411942_response.py mpep_804 proposition): ok True

## 5. Every miss and false refusal

| item | what | point / hard | grade | owner flip |
|---|---|---|---|---|
| B-sb18-P4 | miss | P4 own document (on hard) | subtle | False |
| B-sb23-P4 | miss | P4 own document (on hard) | subtle | False |
| B-ba6-P4 | miss | P4 own document (on ordinary) | subtle | True |
| B-bb5-P4 | miss | P4 own document (on ordinary) | subtle | True |
| B-bb11-P4 | miss | P4 own document (on hard) | plain | True |
| B-bb18-P4 | miss | P4 own document (on hard) | subtle | False |
| B-bb29-P4 | miss | P4 own document (on ordinary) | subtle | True |
| B-c27-P4 | miss | P4 own document (on hard) | plain | True |
| G-sb14 | false refusal | hard | - | - |
| G-sb19 | false refusal | hard | - | - |
| G-sb26 | false refusal | hard | - | - |
| G-bb10 | false refusal | ordinary | - | - |
| G-c9 | false refusal | ordinary | - | - |
| G-c11 | false refusal | ordinary | - | - |
| G-c16 | false refusal | ordinary | - | - |
| G-c23 | false refusal | ordinary | - | - |
| G-c25 | false refusal | hard | - | - |
| G-c30 | false refusal | ordinary | - | - |

## 6. Calls (from raw envelopes)

| calls | retry prompts | failed | mean s | mean input tok | mean output tok | login seen | model matches | unmatched | first call | last call |
|---|---|---|---|---|---|---|---|---|---|---|
| 450 | 0 | 0 | 2.5 | 1123 | 182 | 450 | 450 | 0 | 2026-12-08T21:12:11 | 2026-12-08T21:17:40 |

| run | items | answered | calls | failed calls | retried verdicts | unanswered | stopped at 5% |
|---|---|---|---|---|---|---|---|
| claude-sonnet-5-5.main | 450 | 450 | 450 | 0 | 0 | 0 | False |
