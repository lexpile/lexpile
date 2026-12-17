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
| [judge_expand](../studies/judge_expand/REPORT.md) | Sonnet 5.5 passed 0/300 false absence claims and 1/300 unsupported statements. Haiku passed 9/300 and 10/300 unsupported statements in two reads. |
| [judge_expand2](../studies/judge_expand2/REPORT.md) | Sonnet passed 0/300 support faults on the second set. Pooled, it passed 1/600 faults and refused 1/200 sound statements. |
| [judge_recheck](../studies/judge_recheck/REPORT.md) | Changing the answer format caused 0 harmful flips in 1,160 pairs. The same fault passed. No answer triggered escalation. |
| [judge_guard](../studies/judge_guard/REPORT.md) | The guard against characterizing the applicant’s own documents failed its zero-miss target. It passed 8/300 faults and refused 10/150 sound sentences (4/144 after a post hoc ruling). |

Three development studies support *Warranted Reliance*. The repository includes
the [verification notes](../studies/WARRANTED-RELIANCE-VERIFICATION.md).
These studies supplied no shipped rates.

| Study | What it found |
| --- | --- |
| [ordered_reader](../studies/ordered_reader/REPORT.md) | Across five replies, unread units fell from 143 to 117. The scorer penalized missing pinpoints even when none was required. The raw recall gain was +11.2 percentage points, +15.7 after a post hoc audit. |
| [judge_openai](../studies/judge_openai/REPORT.md) | Sol passed 2/600 support faults and refused 10/60 sound absence claims. All ten refusals concerned the same missing document. |
| [panel_astra_pilot](../studies/panel_astra_pilot/REPORT.md) | On 14 known disagreements, assisted Astra was right on 13 and blind Astra on 12. The retrospective panel result of 0/900 false accepts does not establish a rate on new cases. |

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
`sha256sum -c studies/MANIFEST.sha256`. Expect 289 matches across the
[studies and papers](../studies/MANIFEST.sha256). This checks file contents.
The [study guide](../studies/README.md) covers timestamp verification and
recounting stored answers separately.
