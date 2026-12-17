# Evidence and limits

[What Can Be Checked in an AI-Drafted Patent Response](../papers/what-can-be-checked.pdf)
([text](../papers/what-can-be-checked.md)) reports two results. Part I follows
an earlier failed measurement of reply quality with model judges. Its
**pre-registered test of examiner prediction was null**. On 100 held-out
replies, adding a reader to procedural posture gave balanced accuracy
0.739 versus 0.707 (difference +0.032, 95% interval -0.050 to +0.108).
The earlier gain of +0.136 on 39 events did not replicate.

Part II tests checks on planted faults from three public US applications.
The [study record](../studies/README.md) includes the library versions used,
then called `patents`. A false accept lets a fault through. A false reject
refuses a sound item.

| Study | What it found |
| --- | --- |
| [free_checks](../studies/free_checks/REPORT.md) | In two cases citing prior art, only 1 of 133 examiner pinpoints resolved in the passage index. |
| [pilot_miss](../studies/pilot_miss/REPORT.md) | Haiku, Sonnet and Opus passed 16/100, 11/100 and 15/100 faulty support statements. Dropped qualifiers accounted for 40 of the 42 misses. |
| [mech_faults](../studies/mech_faults/REPORT.md) | Citation checks caught just 18/194 wrong references to the next passage and 18/188 to the previous one. |
| [mech_faults2](../studies/mech_faults2/REPORT.md) | On the same 6,472 faults, 147 of 972 wrong pinpoints escaped through whole-document matching. The code also refused 13/202 sound ellipsis quotes. |
| [judge_expand](../studies/judge_expand/REPORT.md) | Sonnet 5.5 passed 0/300 false absence claims and 1/300 unsupported statements. Haiku 5.5 passed 0/300 false absence claims and 9/300 unsupported statements on read 1, then 1/300 false absence claims and 10/300 unsupported statements on read 2. |
| [judge_expand2](../studies/judge_expand2/REPORT.md) | Sonnet passed 0/300 support faults on the second set. Pooled, it passed 1/600 faults and refused 1/200 sound statements. |
| [judge_recheck](../studies/judge_recheck/REPORT.md) | Changing the answer format caused 0 harmful flips in 1,160 pairs. Both formats passed the planted “brass nut 90” support fault (`S-sy4-t3`). No answer triggered escalation. |
| [judge_guard](../studies/judge_guard/REPORT.md) | The guard against characterizing the applicant’s own documents failed its zero-miss target. It passed 8/300 faults and refused 10/150 sound sentences (4/144 after a post hoc ruling). |

Three development studies support *Warranted Reliance*. The repository includes
the [verification notes](../studies/WARRANTED-RELIANCE-VERIFICATION.md).
These studies supplied no shipped rates.

| Study | What it found |
| --- | --- |
| [ordered_reader](../studies/ordered_reader/REPORT.md) | Across five filed replies, the ordered prototype reduced unread units from 143 to 117 out of 229. The additional reported defects were not independently adjudicated. |
| [judge_openai](../studies/judge_openai/REPORT.md) | Sol passed 2/600 support faults and refused 10/60 sound absence claims. All ten refusals concerned the same missing document. |
| [panel_astra_pilot](../studies/panel_astra_pilot/REPORT.md) | On 14 Sol/Sonnet disagreements, Astra was right on 13 when shown both anonymized assessments and on 12 with just the question and record. The retrospective panel result of 0/900 false accepts does not establish a rate on new cases. |

The shipped review reader has no established recall rate. In the
[paired comparison](../studies/ordered_reader/REPORT.md#semantic-comparison-against-the-frozen-labels),
Sol matched the existing reader to 77 of 286 frozen reference rows (26.9%)
and the ordered prototype to 109 (38.1%). The raw recall gain was 11.2
percentage points (descriptive 95% interval −1.3 to +37.0). Sol sometimes
penalized missing pinpoints where none was required. A post hoc sensitivity
analysis corrected 109 rows, giving 125 matches (43.7%) and 170 (59.4%),
a gain of 15.7 points (+0.8 to +23.0). Other scoring disagreements remain.
The intervals omit uncertainty in labels and judgments. Five convenience-sampled
replies cannot establish production performance.

## Which rates enter the estimate?

The [six shipped records](../src/lexpile/patentprosecution/officeaction/data/measured-rates.json)
cover passage support (`supports`) and absence from the supplied text (`absent`)
for Sonnet 5.5, Haiku 5.5 and Sonnet 5.5 with recheck. The judge must match
the recorded model, prompts, single read, lookup setting and effort. The
estimate uses one-sided 95% upper bounds for both error rates. The second
Haiku read is archived separately. No recheck escalated to another model,
so escalated verdicts still use assumptions.

Other configurations, panels and checks including `guard` use
[assumed false-accept and false-reject rates](../src/lexpile/patentprosecution/officeaction/judge.py)
of 0.02 and 0.05 by default (0.05 and 0.10 for figures).
The [drafter error rate](../src/lexpile/patentprosecution/officeaction/response.py)
of 0.05 and allowances for weaker citation matches are also assumptions.
The [integrity estimate](MEASUREMENTS.md) cannot establish how often a whole
reply is correct or whether it will persuade the examiner.

## Verify the files

From the repository root with `sha256sum` available, run
`sha256sum -c studies/MANIFEST.sha256`. Expect 290 matches across the
[studies and papers](../studies/MANIFEST.sha256). This checks file contents.
The [study guide](../studies/README.md) covers timestamp verification and
recounting stored answers separately.
