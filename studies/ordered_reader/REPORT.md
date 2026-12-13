# Ordered reader pilot results

The Sol replay returned a valid disposition for all 225 input sentence units across ten sections (120 mapped, 103 boilerplate, two unmapped). Under the existing source-text matching rule, baseline reader A accounted for 176 of those same 225 units. Offline tests exercised source offsets, many-to-many mapping, missing or duplicate IDs and dangling references.

Both arms were replayed through the unmodified review() conversion path across the five filed replies. The review-level splitter counts 229 units. The ordered reader reduced unread units from 143 to 117. Code-only exact matches moved from 11 to 20 and reported defects from 20 to 30. The extra defects were not independently adjudicated and cannot be treated as confirmed findings. The first offline replay stopped because the judge stub threw an exception. The stub was corrected to return no verdict and both arms were replayed from saved outputs with no additional calls.

Explicit disposition coverage is a structural metric. Unmapped or boilerplate can still be wrong, one sentence can have multiple independently checkable claims, and conversion can leave even mapped input unread. Statement/citation precision and recall for the ordered reader have not been adjudicated against A's frozen reference. The existing source-string interface also has no native representation for noncontiguous linked spans. This is a lane-local prototype with no core library changes.

## Semantic comparison against the frozen labels

The full comparison used ten additional live Sol scoring calls, one per reply and arm. Both arms were scored with the same rubric against all 286 frozen reference rows. No new reader extraction or downstream judge calls were needed for scoring. The original A score (148 matches) came from a different matching pass and is not an arm in this paired analysis.

| Paired analysis | Existing reader matches / 286 | Ordered reader matches / 286 | Existing precision | Ordered precision |
|---|---:|---:|---:|---:|
| Raw scorer output | 77 (26.9%) | 109 (38.1%) | 77/169 (45.6%) | 109/209 (52.2%) |
| Sensitivity after audit | 125 (43.7%) | 170 (59.4%) | 125/169 (74.0%) | 170/209 (81.3%) |

The scoring model sometimes penalized omission of a pinpoint when the frozen reference required none. Following an independent subsession audit of the largest reply and a parent review of the other affected reply, the sensitivity analysis changes 109 specifically verified rows with a matching source and proposition and no required pinpoint. It preserves all original responses. See audit_ordered_comparison.py and reader-pilot-run/paired-scoring/null-pinpoint-sensitivity.json for the exact scoring rows. It does not re-adjudicate all other scoring disagreements.

The raw recall difference was +11.2 percentage points (descriptive paired reply bootstrap 95% interval −1.3 to +37.0). The audited sensitivity was +15.7 points (+0.8 to +23.0). Both point estimates favor the ordered reader, but the intervals omit labeling and judge uncertainty and the sensitivity adjustment was chosen after inspecting scores. The precision intervals include zero difference. Five convenience-sampled replies and scorer disagreement preclude a production estimate. A fresh sample with independent human arbitration is needed for confirmatory claims.
