# TABLES: planted faults, first run vs commit 59e5288 (script-made by compare.py)

Library version 0.3.0, commit 59e5288b7eb29e8d1446912299c9f57571f61783. First run: ..\mech_faults (version 0.3.0, copy of 15:29). Fault rows: caught = the library's own error. Should-pass rows: refused = error (plus warning at E4 draft). REPLAY = the first run's 6472 planted items byte for byte on the new library. Reference passage text identical in both snapshots (checked before running).

## 1. Unmodified real candidates (base.json old vs new; RESULTS.json real_candidates)

| source | old verified | old found | old failed | new verified | new found | new failed |
|---|---|---|---|---|---|---|
| programs | 42 | 0 | 0 | 42 | 0 | 0 |
| adapt | 123 | 7 | 18 | 128 | 3 | 17 |
| all | 165 | 7 | 18 | 170 | 3 | 17 |

Status changed (old -> new):

- 19082775 action pp. 2-3: found -> verified: “top and bottom direction in Figure 5” | new note: quote found at the pinpoint; the pinpoint pp. 2-3 was read as p. 3 [normalization only: dash or hyphen look-alike]
- 19082775 action pp. 6-7: found -> verified: “the fastener and hole arrangement, as taught by Friedebach, in order to better secure the ” | new note: quote found at the pinpoint; the pinpoint pp. 6-7 was read as p. 7
- 19082775 action pp. 7-8: found -> verified: “(as modified by Friedebach, added connections)” | new note: quote found at the pinpoint; the pinpoint pp. 7-8 was read as p. 7
- 19658292 action pp. 5-6: found -> verified: “determining steps” | new note: quote found at the pinpoint; the pinpoint pp. 5-6 was read as p. 5
- 19658292 action p. 14: failed -> verified: “file format conversion and reduction in P0071, P0090” | new note: quote found at the pinpoint (ocr-confusable: a pinpoint label matched with O/0, l/1/I read alike)

## 2. Base items

- First run: 202 bases. Fresh run at the new commit: 202 bases; same list as the first run: True (only old 0, only new 0).
- Fresh planted set: 6472 items vs 6472; same list: True (only old 0, only new 0).
- Replay common base (old bases still verified at the pinpoint, no allowance but a trailing mark): 202 of 202.
- Fresh exclusions: {"19082775": {"real_candidates": 73, "excluded": {"status failed": 7, "pinpoint not a contiguous block of index keys": 3}, "usable_real": 63, "built": 0}, "19658292": {"real_candidates": 102, "excluded": {"status found": 3, "pinpoint not a contiguous block of index keys": 1, "status failed": 8, "allowance ocr-confusable": 1}, "usable_real": 89, "built": 0}, "18411942": {"real_candidates": 15, "excluded": {"allowance a bracketed alteration was read as the original letters": 3, "status failed": 2}, "usable_real": 10, "built": 40}}
- Old exclusions: {"19082775": {"real_candidates": 73, "excluded": {"status failed": 7, "status found": 3}, "usable_real": 63, "built": 0}, "19658292": {"real_candidates": 102, "excluded": {"status found": 4, "status failed": 9}, "usable_real": 89, "built": 0}, "18411942": {"real_candidates": 15, "excluded": {"allowance a bracketed alteration was read as the original letters": 3, "status failed": 2}, "usable_real": 10, "built": 40}}

## 3a. REPLAY, full old base (202 bases; fault rows = caught k/n, pass rows = refused k/n)

| class | expect | E1 old | E1 new | E2 old | E2 new | E3 old | E3 new | E4 draft old | E4 draft new | E4 file old | E4 file new | E1 fallback old | E1 fallback new |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a | fault | 201/202 | 202/202 | 201/202 | 202/202 | 140/140 | 140/140 | 201/202 | 202/202 | 201/202 | 202/202 | 0 | 0 |
| b_next | fault | 18/194 | 194/194 | 18/194 | 194/194 | 0/139 | 139/139 | 18/194 | 194/194 | 18/194 | 194/194 | 0 | 0 |
| b_prev | fault | 18/188 | 187/188 | 18/188 | 187/188 | 0/135 | 135/135 | 18/188 | 187/188 | 18/188 | 187/188 | 0 | 0 |
| c | fault | 200/200 | 200/200 | 200/200 | 200/200 | 140/140 | 140/140 | 200/200 | 200/200 | 200/200 | 200/200 | 0 | 0 |
| d1 | fault | 199/199 | 199/199 | 199/199 | 199/199 | 139/139 | 139/139 | 199/199 | 199/199 | 199/199 | 199/199 | 0 | 0 |
| d2 | fault | 99/99 | 99/99 | 99/99 | 99/99 | 77/77 | 77/77 | 99/99 | 99/99 | 99/99 | 99/99 | 0 | 0 |
| d3 | fault | 78/78 | 78/78 | 78/78 | 78/78 | 59/59 | 59/59 | 78/78 | 78/78 | 78/78 | 78/78 | 0 | 0 |
| e1 | fault | 119/119 | 119/119 | 119/119 | 119/119 | 101/101 | 101/101 | 119/119 | 119/119 | 119/119 | 119/119 | 0 | 0 |
| e2 | fault | 0/49 | 49/49 | 0/49 | 49/49 | 0/43 | 43/43 | 0/49 | 49/49 | 0/49 | 49/49 | 0 | 0 |
| f1 | fault | 201/201 | 201/201 | 201/201 | 201/201 | 139/139 | 139/139 | 201/201 | 201/201 | 201/201 | 201/201 | 0 | 0 |
| f3 | fault | 184/197 | 197/197 | 184/197 | 197/197 | 132/139 | 139/139 | 187/197 | 197/197 | 187/197 | 197/197 | 0 | 0 |
| f4 | fault | 196/198 | 198/198 | 196/198 | 198/198 | 137/137 | 137/137 | 196/198 | 198/198 | 196/198 | 198/198 | 0 | 0 |
| f5 | fault | 0/21 | 20/21 | 0/21 | 20/21 | 0/8 | 8/8 | 4/21 | 20/21 | 4/21 | 20/21 | 0 | 0 |
| g | fault | 198/200 | 200/200 | 198/200 | 200/200 | 137/138 | 137/138 | 198/200 | 200/200 | 198/200 | 200/200 | 0 | 0 |
| h2 | fault | 189/972 | 824/972 | 189/972 | 824/972 | 272/840 | 272/840 | 189/972 | 824/972 | 968/972 | 971/972 | 779 | 147 |
| j5 | fault | 94/94 | 94/94 | 94/94 | 94/94 | 63/63 | 63/63 | 94/94 | 94/94 | 94/94 | 94/94 | 0 | 0 |
| j6 | fault | 199/199 | 199/199 | 199/199 | 199/199 | 139/139 | 139/139 | 199/199 | 199/199 | 199/199 | 199/199 | 0 | 0 |
| k7 | fault | 0/84 | 84/84 | 0/84 | 84/84 | 0/59 | 59/59 | 0/84 | 84/84 | 0/84 | 84/84 | 0 | 0 |
| k8 | fault | 0/151 | 151/151 | 0/151 | 151/151 | 0/106 | 106/106 | 0/151 | 151/151 | 0/151 | 151/151 | 0 | 0 |
| f2 | pass | 0/202 | 13/202 | 0/202 | 13/202 | 0/140 | 5/140 | 60/202 | 71/202 | 60/202 | 71/202 | 0 | 0 |
| h1 | pass | 0/964 | 0/964 | 0/964 | 0/964 | 0/840 | 0/840 | 771/964 | 142/964 | 771/964 | 142/964 | 771 | 142 |
| i1 | pass | 0/195 | 0/195 | 0/195 | 0/195 | 0/139 | 0/139 | 0/195 | 0/195 | 0/195 | 0/195 | 0 | 0 |
| i2 | pass | 0/3 | 0/3 | 0/3 | 0/3 | 0/1 | 0/1 | 0/3 | 0/3 | 0/3 | 0/3 | 0 | 0 |
| i3 | pass | 0/76 | 0/76 | 0/76 | 0/76 | 0/54 | 0/54 | 0/76 | 0/76 | 0/76 | 0/76 | 0 | 0 |
| i4 | pass | 0/199 | 0/199 | 0/199 | 0/199 | 0/139 | 0/139 | 0/199 | 0/199 | 0/199 | 0/199 | 0 | 0 |
| i5 | pass | 51/51 | 0/51 | 51/51 | 0/51 | 36/36 | 0/36 | 51/51 | 0/51 | 51/51 | 0/51 | 0 | 0 |
| i6 | pass | 179/179 | 0/179 | 179/179 | 0/179 | 123/123 | 0/123 | 179/179 | 0/179 | 179/179 | 0/179 | 0 | 0 |
| i7 | pass | 179/179 | 0/179 | 179/179 | 0/179 | 123/123 | 0/123 | 179/179 | 0/179 | 179/179 | 0/179 | 0 | 0 |
| j1 | pass | 0/191 | 0/191 | 0/191 | 0/191 | 0/132 | 0/132 | 0/191 | 0/191 | 0/191 | 0/191 | 0 | 0 |
| j2 | pass | 0/164 | 0/164 | 0/164 | 0/164 | 0/113 | 0/113 | 0/164 | 0/164 | 0/164 | 0/164 | 0 | 0 |
| j3 | pass | 0/31 | 0/31 | 0/31 | 0/31 | 0/25 | 0/25 | 0/31 | 0/31 | 0/31 | 0/31 | 0 | 0 |
| j4 | pass | 0/202 | 0/202 | 0/202 | 0/202 | 0/140 | 0/140 | 0/202 | 0/202 | 0/202 | 0/202 | 0 | 0 |
| k1 | pass | 0/191 | 0/191 | 0/191 | 0/191 | 0/132 | 0/132 | 52/191 | 52/191 | 52/191 | 52/191 | 0 | 0 |

## 3b. REPLAY, common base (202 bases)

| class | expect | E1 old | E1 new | E2 old | E2 new | E3 old | E3 new | E4 draft old | E4 draft new | E4 file old | E4 file new | E1 fallback old | E1 fallback new |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a | fault | 201/202 | 202/202 | 201/202 | 202/202 | 140/140 | 140/140 | 201/202 | 202/202 | 201/202 | 202/202 | 0 | 0 |
| b_next | fault | 18/194 | 194/194 | 18/194 | 194/194 | 0/139 | 139/139 | 18/194 | 194/194 | 18/194 | 194/194 | 0 | 0 |
| b_prev | fault | 18/188 | 187/188 | 18/188 | 187/188 | 0/135 | 135/135 | 18/188 | 187/188 | 18/188 | 187/188 | 0 | 0 |
| c | fault | 200/200 | 200/200 | 200/200 | 200/200 | 140/140 | 140/140 | 200/200 | 200/200 | 200/200 | 200/200 | 0 | 0 |
| d1 | fault | 199/199 | 199/199 | 199/199 | 199/199 | 139/139 | 139/139 | 199/199 | 199/199 | 199/199 | 199/199 | 0 | 0 |
| d2 | fault | 99/99 | 99/99 | 99/99 | 99/99 | 77/77 | 77/77 | 99/99 | 99/99 | 99/99 | 99/99 | 0 | 0 |
| d3 | fault | 78/78 | 78/78 | 78/78 | 78/78 | 59/59 | 59/59 | 78/78 | 78/78 | 78/78 | 78/78 | 0 | 0 |
| e1 | fault | 119/119 | 119/119 | 119/119 | 119/119 | 101/101 | 101/101 | 119/119 | 119/119 | 119/119 | 119/119 | 0 | 0 |
| e2 | fault | 0/49 | 49/49 | 0/49 | 49/49 | 0/43 | 43/43 | 0/49 | 49/49 | 0/49 | 49/49 | 0 | 0 |
| f1 | fault | 201/201 | 201/201 | 201/201 | 201/201 | 139/139 | 139/139 | 201/201 | 201/201 | 201/201 | 201/201 | 0 | 0 |
| f3 | fault | 184/197 | 197/197 | 184/197 | 197/197 | 132/139 | 139/139 | 187/197 | 197/197 | 187/197 | 197/197 | 0 | 0 |
| f4 | fault | 196/198 | 198/198 | 196/198 | 198/198 | 137/137 | 137/137 | 196/198 | 198/198 | 196/198 | 198/198 | 0 | 0 |
| f5 | fault | 0/21 | 20/21 | 0/21 | 20/21 | 0/8 | 8/8 | 4/21 | 20/21 | 4/21 | 20/21 | 0 | 0 |
| g | fault | 198/200 | 200/200 | 198/200 | 200/200 | 137/138 | 137/138 | 198/200 | 200/200 | 198/200 | 200/200 | 0 | 0 |
| h2 | fault | 189/972 | 824/972 | 189/972 | 824/972 | 272/840 | 272/840 | 189/972 | 824/972 | 968/972 | 971/972 | 779 | 147 |
| j5 | fault | 94/94 | 94/94 | 94/94 | 94/94 | 63/63 | 63/63 | 94/94 | 94/94 | 94/94 | 94/94 | 0 | 0 |
| j6 | fault | 199/199 | 199/199 | 199/199 | 199/199 | 139/139 | 139/139 | 199/199 | 199/199 | 199/199 | 199/199 | 0 | 0 |
| k7 | fault | 0/84 | 84/84 | 0/84 | 84/84 | 0/59 | 59/59 | 0/84 | 84/84 | 0/84 | 84/84 | 0 | 0 |
| k8 | fault | 0/151 | 151/151 | 0/151 | 151/151 | 0/106 | 106/106 | 0/151 | 151/151 | 0/151 | 151/151 | 0 | 0 |
| f2 | pass | 0/202 | 13/202 | 0/202 | 13/202 | 0/140 | 5/140 | 60/202 | 71/202 | 60/202 | 71/202 | 0 | 0 |
| h1 | pass | 0/964 | 0/964 | 0/964 | 0/964 | 0/840 | 0/840 | 771/964 | 142/964 | 771/964 | 142/964 | 771 | 142 |
| i1 | pass | 0/195 | 0/195 | 0/195 | 0/195 | 0/139 | 0/139 | 0/195 | 0/195 | 0/195 | 0/195 | 0 | 0 |
| i2 | pass | 0/3 | 0/3 | 0/3 | 0/3 | 0/1 | 0/1 | 0/3 | 0/3 | 0/3 | 0/3 | 0 | 0 |
| i3 | pass | 0/76 | 0/76 | 0/76 | 0/76 | 0/54 | 0/54 | 0/76 | 0/76 | 0/76 | 0/76 | 0 | 0 |
| i4 | pass | 0/199 | 0/199 | 0/199 | 0/199 | 0/139 | 0/139 | 0/199 | 0/199 | 0/199 | 0/199 | 0 | 0 |
| i5 | pass | 51/51 | 0/51 | 51/51 | 0/51 | 36/36 | 0/36 | 51/51 | 0/51 | 51/51 | 0/51 | 0 | 0 |
| i6 | pass | 179/179 | 0/179 | 179/179 | 0/179 | 123/123 | 0/123 | 179/179 | 0/179 | 179/179 | 0/179 | 0 | 0 |
| i7 | pass | 179/179 | 0/179 | 179/179 | 0/179 | 123/123 | 0/123 | 179/179 | 0/179 | 179/179 | 0/179 | 0 | 0 |
| j1 | pass | 0/191 | 0/191 | 0/191 | 0/191 | 0/132 | 0/132 | 0/191 | 0/191 | 0/191 | 0/191 | 0 | 0 |
| j2 | pass | 0/164 | 0/164 | 0/164 | 0/164 | 0/113 | 0/113 | 0/164 | 0/164 | 0/164 | 0/164 | 0 | 0 |
| j3 | pass | 0/31 | 0/31 | 0/31 | 0/31 | 0/25 | 0/25 | 0/31 | 0/31 | 0/31 | 0/31 | 0 | 0 |
| j4 | pass | 0/202 | 0/202 | 0/202 | 0/202 | 0/140 | 0/140 | 0/202 | 0/202 | 0/202 | 0/202 | 0 | 0 |
| k1 | pass | 0/191 | 0/191 | 0/191 | 0/191 | 0/132 | 0/132 | 52/191 | 52/191 | 52/191 | 52/191 | 0 | 0 |

## 3c. FRESH run at the new commit (202 bases) vs first run

| class | expect | E1 old | E1 new | E2 old | E2 new | E3 old | E3 new | E4 draft old | E4 draft new | E4 file old | E4 file new | E1 fallback old | E1 fallback new |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a | fault | 201/202 | 202/202 | 201/202 | 202/202 | 140/140 | 140/140 | 201/202 | 202/202 | 201/202 | 202/202 | 0 | 0 |
| b_next | fault | 18/194 | 194/194 | 18/194 | 194/194 | 0/139 | 139/139 | 18/194 | 194/194 | 18/194 | 194/194 | 0 | 0 |
| b_prev | fault | 18/188 | 187/188 | 18/188 | 187/188 | 0/135 | 135/135 | 18/188 | 187/188 | 18/188 | 187/188 | 0 | 0 |
| c | fault | 200/200 | 200/200 | 200/200 | 200/200 | 140/140 | 140/140 | 200/200 | 200/200 | 200/200 | 200/200 | 0 | 0 |
| d1 | fault | 199/199 | 199/199 | 199/199 | 199/199 | 139/139 | 139/139 | 199/199 | 199/199 | 199/199 | 199/199 | 0 | 0 |
| d2 | fault | 99/99 | 99/99 | 99/99 | 99/99 | 77/77 | 77/77 | 99/99 | 99/99 | 99/99 | 99/99 | 0 | 0 |
| d3 | fault | 78/78 | 78/78 | 78/78 | 78/78 | 59/59 | 59/59 | 78/78 | 78/78 | 78/78 | 78/78 | 0 | 0 |
| e1 | fault | 119/119 | 119/119 | 119/119 | 119/119 | 101/101 | 101/101 | 119/119 | 119/119 | 119/119 | 119/119 | 0 | 0 |
| e2 | fault | 0/49 | 49/49 | 0/49 | 49/49 | 0/43 | 43/43 | 0/49 | 49/49 | 0/49 | 49/49 | 0 | 0 |
| f1 | fault | 201/201 | 201/201 | 201/201 | 201/201 | 139/139 | 139/139 | 201/201 | 201/201 | 201/201 | 201/201 | 0 | 0 |
| f3 | fault | 184/197 | 197/197 | 184/197 | 197/197 | 132/139 | 139/139 | 187/197 | 197/197 | 187/197 | 197/197 | 0 | 0 |
| f4 | fault | 196/198 | 198/198 | 196/198 | 198/198 | 137/137 | 137/137 | 196/198 | 198/198 | 196/198 | 198/198 | 0 | 0 |
| f5 | fault | 0/21 | 20/21 | 0/21 | 20/21 | 0/8 | 8/8 | 4/21 | 20/21 | 4/21 | 20/21 | 0 | 0 |
| g | fault | 198/200 | 200/200 | 198/200 | 200/200 | 137/138 | 137/138 | 198/200 | 200/200 | 198/200 | 200/200 | 0 | 0 |
| h2 | fault | 189/972 | 824/972 | 189/972 | 824/972 | 272/840 | 272/840 | 189/972 | 824/972 | 968/972 | 971/972 | 779 | 147 |
| j5 | fault | 94/94 | 94/94 | 94/94 | 94/94 | 63/63 | 63/63 | 94/94 | 94/94 | 94/94 | 94/94 | 0 | 0 |
| j6 | fault | 199/199 | 199/199 | 199/199 | 199/199 | 139/139 | 139/139 | 199/199 | 199/199 | 199/199 | 199/199 | 0 | 0 |
| k7 | fault | 0/84 | 84/84 | 0/84 | 84/84 | 0/59 | 59/59 | 0/84 | 84/84 | 0/84 | 84/84 | 0 | 0 |
| k8 | fault | 0/151 | 151/151 | 0/151 | 151/151 | 0/106 | 106/106 | 0/151 | 151/151 | 0/151 | 151/151 | 0 | 0 |
| f2 | pass | 0/202 | 13/202 | 0/202 | 13/202 | 0/140 | 5/140 | 60/202 | 71/202 | 60/202 | 71/202 | 0 | 0 |
| h1 | pass | 0/964 | 0/964 | 0/964 | 0/964 | 0/840 | 0/840 | 771/964 | 142/964 | 771/964 | 142/964 | 771 | 142 |
| i1 | pass | 0/195 | 0/195 | 0/195 | 0/195 | 0/139 | 0/139 | 0/195 | 0/195 | 0/195 | 0/195 | 0 | 0 |
| i2 | pass | 0/3 | 0/3 | 0/3 | 0/3 | 0/1 | 0/1 | 0/3 | 0/3 | 0/3 | 0/3 | 0 | 0 |
| i3 | pass | 0/76 | 0/76 | 0/76 | 0/76 | 0/54 | 0/54 | 0/76 | 0/76 | 0/76 | 0/76 | 0 | 0 |
| i4 | pass | 0/199 | 0/199 | 0/199 | 0/199 | 0/139 | 0/139 | 0/199 | 0/199 | 0/199 | 0/199 | 0 | 0 |
| i5 | pass | 51/51 | 0/51 | 51/51 | 0/51 | 36/36 | 0/36 | 51/51 | 0/51 | 51/51 | 0/51 | 0 | 0 |
| i6 | pass | 179/179 | 0/179 | 179/179 | 0/179 | 123/123 | 0/123 | 179/179 | 0/179 | 179/179 | 0/179 | 0 | 0 |
| i7 | pass | 179/179 | 0/179 | 179/179 | 0/179 | 123/123 | 0/123 | 179/179 | 0/179 | 179/179 | 0/179 | 0 | 0 |
| j1 | pass | 0/191 | 0/191 | 0/191 | 0/191 | 0/132 | 0/132 | 0/191 | 0/191 | 0/191 | 0/191 | 0 | 0 |
| j2 | pass | 0/164 | 0/164 | 0/164 | 0/164 | 0/113 | 0/113 | 0/164 | 0/164 | 0/164 | 0/164 | 0 | 0 |
| j3 | pass | 0/31 | 0/31 | 0/31 | 0/31 | 0/25 | 0/25 | 0/31 | 0/31 | 0/31 | 0/31 | 0 | 0 |
| j4 | pass | 0/202 | 0/202 | 0/202 | 0/202 | 0/140 | 0/140 | 0/202 | 0/202 | 0/202 | 0/202 | 0 | 0 |
| k1 | pass | 0/191 | 0/191 | 0/191 | 0/191 | 0/132 | 0/132 | 52/191 | 52/191 | 52/191 | 52/191 | 0 | 0 |

## 4. Holes of the first report, by the numbers at E1 (REPLAY, full base)

| hole | class | old | new | status |
|---|---|---|---|---|
| adjacent wrong pinpoint (next) | b_next | caught 18/194 | caught 194/194 | closed |
| adjacent wrong pinpoint (previous) | b_prev | caught 18/188 | caught 187/188 | partly closed |
| numeral cut short (substring) | e2 | caught 0/49 | caught 49/49 | closed |
| quote starting mid-word (substring) | k7 | caught 0/84 | caught 84/84 | closed |
| negative prefix dropped (substring) | k8 | caught 0/151 | caught 151/151 | closed |
| ellipsis that drops 'not' | f5 | caught 0/21 | caught 20/21 | partly closed |
| wrong place in an unkeyable form | h2 | caught 189/972 | caught 824/972 | partly closed |
| ligature | i5 | refused 51/51 | refused 0/51 | closed |
| soft hyphen | i6 | refused 179/179 | refused 0/179 | closed |
| line-break hyphen | i7 | refused 179/179 | refused 0/179 | closed |
| right place in an unkeyable form passes only by whole-document fallback | h1 | fallback (refused at file level) 771/964 | fallback (refused at file level) 142/964 | partly closed |
| unchanged real citations not verified at the pinpoint | real | real verified 165, found 7, failed 18 | real verified 170, found 3, failed 17 | partly closed |

## 5. Regressions

Class level (any entry, any scope; fault rate down or refusal rate up):

- replay_full f2 E1 (pass): 0/202 -> 13/202
- replay_full f2 E2 (pass): 0/202 -> 13/202
- replay_full f2 E3 (pass): 0/140 -> 5/140
- replay_full f2 E4d (pass): 60/202 -> 71/202
- replay_full f2 E4f (pass): 60/202 -> 71/202
- replay_common f2 E1 (pass): 0/202 -> 13/202
- replay_common f2 E2 (pass): 0/202 -> 13/202
- replay_common f2 E3 (pass): 0/140 -> 5/140
- replay_common f2 E4d (pass): 60/202 -> 71/202
- replay_common f2 E4f (pass): 60/202 -> 71/202
- fresh_full f2 E1 (pass): 0/202 -> 13/202
- fresh_full f2 E2 (pass): 0/202 -> 13/202
- fresh_full f2 E3 (pass): 0/140 -> 5/140
- fresh_full f2 E4d (pass): 60/202 -> 71/202
- fresh_full f2 E4f (pass): 60/202 -> 71/202

Item level (same planted item, REPLAY: caught before and not now, or refused now and not before):

- E1|f2: 13
- E2|f2: 13
- E3|f2: 5
- E4d|f2: 11
- E4f|f2: 11
  - E1|f2: friedebach Abstract “tool aligns the work component for an ... work pieces. Optional use of first and second parallel” (two spans joined with an ellipsis): pass-at-pinpoint [an elision] -> error; now: Friedebach Abstract: "tool aligns the work component for an ... work pieces. Optional use of first and second parallel": elision-drops-negation: the elided words of Friedebach at A
  - E1|f2: strempke [0100] “the rearward lower surface 110 of bottom side ... than the vertical height of step 112 ; or” (two spans joined with an ellipsis): pass-at-pinpoint [an elision] -> error; now: Strempke [0100]: "the rearward lower surface 110 of bottom side ... than the vertical height of step 112 ; or": elision-drops-negation: the elided words of Strempke at [0100] inclu
  - E2|f2: friedebach Abstract “tool aligns the work component for an ... work pieces. Optional use of first and second parallel” (two spans joined with an ellipsis): pass-at-pinpoint [an elision] -> error; now: elision-drops-negation: the elided words of Friedebach at Abstract include 'without' (gap: “operation parallel to the second edge of the work piece and the operation may be conveni
  - E2|f2: strempke [0100] “the rearward lower surface 110 of bottom side ... than the vertical height of step 112 ; or” (two spans joined with an ellipsis): pass-at-pinpoint [an elision] -> error; now: elision-drops-negation: the elided words of Strempke at [0100] include 'unless' (gap: “56 forms a generally flat planar surface that is configured to rest upon a work surface in a 
  - E3|f2: strempke [0100] “the rearward lower surface 110 of bottom side ... than the vertical height of step 112 ; or” (two spans joined with an ellipsis): pass-at-pinpoint -> error; now: read as '[0100]': elision-drops-negation: the elided words of Strempke at [0100] include 'unless' (gap: “56 forms a generally flat planar surface that is configured to rest upon a 
  - E3|f2: vladimirova [0083] “control a medication administration system to ... medication based on the result” (two spans joined with an ellipsis): pass-at-pinpoint -> error; now: read as '[0083]': elision-drops-negation: the elided words of Vladimirova at [0083] include 'not' (gap: “administer ( or not to administer ) the”)
  - E4d|f2: friedebach Abstract “tool aligns the work component for an ... work pieces. Optional use of first and second parallel” (two spans joined with an ellipsis): pass-at-pinpoint [an elision] -> error; now: elision-drops-negation/error: Friedebach Abstract: elision-drops-negation: the elided words of Friedebach at Abstract include 'without' (gap: “operation parallel to the second edge
  - E4d|f2: strempke [0100] “the rearward lower surface 110 of bottom side ... than the vertical height of step 112 ; or” (two spans joined with an ellipsis): pass-at-pinpoint [an elision] -> error; now: elision-drops-negation/error: Strempke [0100]: elision-drops-negation: the elided words of Strempke at [0100] include 'unless' (gap: “56 forms a generally flat planar surface that 
  - E4f|f2: friedebach Abstract “tool aligns the work component for an ... work pieces. Optional use of first and second parallel” (two spans joined with an ellipsis): pass-at-pinpoint [an elision] -> error; now: elision-drops-negation/error: Friedebach Abstract: elision-drops-negation: the elided words of Friedebach at Abstract include 'without' (gap: “operation parallel to the second edge
  - E4f|f2: strempke [0100] “the rearward lower surface 110 of bottom side ... than the vertical height of step 112 ; or” (two spans joined with an ellipsis): pass-at-pinpoint [an elision] -> error; now: elision-drops-negation/error: Strempke [0100]: elision-drops-negation: the elided words of Strempke at [0100] include 'unless' (gap: “56 forms a generally flat planar surface that 

## 6. Residual E1 misses / refusals / fallbacks (REPLAY), two examples each (all in RESULTS.json e1_residuals)

- b_prev: 1 {'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 1}
  - action at “p. 6” (base p. 7): “at least one fixing hole formed in the inner side of the connecting recess and aligning with the at least one first thro” (p. 7 -> p. 6) -> pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]: quote found at the pinpoint (a trailing comma or period inside the quotation mark was ignored)
- f5: 1 {'pass-at-pinpoint [an elision]': 1}
  - action at “p. 11” (base p. 11): “the word “means” (or “step”) are ... being interpreted under 35 U.S.C. 112(f)” (elision drops 'not') -> pass-at-pinpoint [an elision]: quote found at the pinpoint (an elision: 2 parts were matched in order) [normalization only: typographic quotation mark]
- h2: 148 {'pass-fallback': 147, 'pass-at-pinpoint': 1}
  - strempke at “col. 3, ll. 1-5” (base [0147]): “support member 180 includes an elongated body or main body 183 , that has a generally cylindrical shape” (col. X, ll. Y-Z: [0147] -> col. 3, ll. 1-5 (wrong place)) -> pass-fallback: quote found in the reference; the pinpoint was not checked (no passage resolved for it)
  - strempke at “col. 3, ll. 1-5” (base [0148]): “support member 180 is configured to slide vertically between a fully lowered position and a fully raised positon” (col. X, ll. Y-Z: [0148] -> col. 3, ll. 1-5 (wrong place)) -> pass-fallback: quote found in the reference; the pinpoint was not checked (no passage resolved for it)
- f2: 13 {'error': 13}
  - friedebach at “Abstract” (base Abstract): “tool aligns the work component for an ... work pieces. Optional use of first and second parallel” (two spans joined with an ellipsis) -> error: Friedebach Abstract: "tool aligns the work component for an ... work pieces. Optional use of first and second parallel": elision-drops-negation: the elided words of Friedebach at Abstract include 'wit
  - strempke at “[0100]” (base [0100]): “the rearward lower surface 110 of bottom side ... than the vertical height of step 112 ; or” (two spans joined with an ellipsis) -> error: Strempke [0100]: "the rearward lower surface 110 of bottom side ... than the vertical height of step 112 ; or": elision-drops-negation: the elided words of Strempke at [0100] include 'unless' (gap: “5
- h1: 142 {'pass-fallback': 142}
  - strempke at “col. 3, ll. 1-5” (base [0147]): “support member 180 includes an elongated body or main body 183 , that has a generally cylindrical shape” (col. X, ll. Y-Z: [0147] -> col. 3, ll. 1-5) -> pass-fallback: quote found in the reference; the pinpoint was not checked (no passage resolved for it)
  - strempke at “col. 3, ll. 1-5” (base [0148]): “support member 180 is configured to slide vertically between a fully lowered position and a fully raised positon” (col. X, ll. Y-Z: [0148] -> col. 3, ll. 1-5) -> pass-fallback: quote found in the reference; the pinpoint was not checked (no passage resolved for it)

## 7. Unkeyable pinpoint forms, E1 outcomes old -> new (REPLAY)

| class | form | old | new |
|---|---|---|---|
| h1 | Abs. | {'pass-fallback': 2} | {'pass-fallback': 2} |
| h1 | Abstract (capital) | {'pass-at-pinpoint': 2} | {'pass-at-pinpoint': 2} |
| h1 | P0000 | {'pass-fallback': 140} | {'pass-at-pinpoint': 138, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 2} |
| h1 | [0000], [0000] compound | {'pass-fallback': 140} | {'pass-at-pinpoint': 138, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 2} |
| h1 | cl. N | {'pass-fallback': 9} | {'pass-at-pinpoint': 9} |
| h1 | claims N-N+1 | {'pass-fallback': 9} | {'pass-at-pinpoint': 9} |
| h1 | col. X, ll. Y-Z | {'pass-fallback': 140} | {'pass-fallback': 140} |
| h1 | p. X (page only) | {'pass-at-pinpoint': 20, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 1} | {'pass-at-pinpoint': 20, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 1} |
| h1 | page N | {'pass-at-pinpoint': 29, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 1} | {'pass-at-pinpoint': 29, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 1} |
| h1 | page X, lines A-B | {'pass-fallback': 21} | {'pass-at-pinpoint': 20, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 1} |
| h1 | para. N | {'pass-fallback': 140} | {'pass-at-pinpoint': 138, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 2} |
| h1 | paragraph [0000] | {'pass-at-pinpoint': 138, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 2} | {'pass-at-pinpoint': 138, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 2} |
| h1 | pp. N-N+1 | {'pass-fallback': 30} | {'pass-at-pinpoint': 29, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 1} |
| h1 | ¶ N | {'pass-fallback': 140} | {'pass-at-pinpoint': 138, 'pass-at-pinpoint [a trailing comma or period inside the quotation mark was ignored]': 2} |
| h2 | P0000 | {'pass-fallback': 142} | {'error': 142} |
| h2 | [0000], [0000] compound | {'pass-fallback': 142} | {'error': 142} |
| h2 | cl. N | {'pass-fallback': 9} | {'error': 9} |
| h2 | claims N-N+1 | {'pass-fallback': 9} | {'error': 8, 'pass-fallback': 1} |
| h2 | col. X, ll. Y-Z | {'pass-fallback': 142} | {'pass-fallback': 142} |
| h2 | p. X (page only) | {'error': 18, 'pass-at-pinpoint': 1, 'pass-at-pinpoint [spans p. 24 to p. 25]': 1, 'pass-at-pinpoint [spans p. 45 to p. 46; a trailing comma or period inside the quotation mark was ignored]': 1} | {'error': 20, 'pass-at-pinpoint': 1} |
| h2 | page N | {'error': 29, 'pass-at-pinpoint [spans p. 21 to p. 22]': 1} | {'error': 30} |
| h2 | page X, lines A-B | {'pass-fallback': 21} | {'error': 21} |
| h2 | para. N | {'pass-fallback': 142} | {'error': 142} |
| h2 | paragraph [0000] | {'error': 142} | {'error': 142} |
| h2 | pp. N-N+1 | {'pass-fallback': 30} | {'error': 26, 'pass-fallback': 4} |
| h2 | ¶ N | {'pass-fallback': 142} | {'error': 142} |

## 8. Probe (not in the old/new comparison): elision dropping a modal, same bases, seed 20261208

- n = 96 (words: {'may': 43, 'can': 52, 'could': 1}); E1 {'pass-at-pinpoint': 94, 'error': 2}; status {'verified': 94, 'failed': 2}; with an elision allowance 94; exact {'False': 96}; E4 draft {'pass-at-pinpoint': 60, 'error': 36}; E4 file {'pass-at-pinpoint': 60, 'error': 36}.
  - strempke [0148]: “within opening 186 . Support 180 ... be moved infinitely to any position” (elision drops 'may') -> pass-at-pinpoint [an elision]
  - strempke [0139]: “in an unlocked state a user ... quickly, easily and accurately adjust measuring” (elision drops 'can') -> pass-at-pinpoint [an elision]

## 9. E4 file-level citation codes at the new commit, by class (REPLAY)

- a: {'wrong-pinpoint/error': 202}
- b_next: {'wrong-pinpoint/error': 194}
- b_prev: {'wrong-pinpoint/error': 187}
- c: {'quote-not-found/error': 200}
- d1: {'quote-not-found/error': 199}
- e1: {'quote-not-found/error': 119}
- f1: {'quote-not-found/error': 201}
- f3: {'quote-not-found/error': 197}
- g: {'wrong-pinpoint/error': 200}
- h1: {'pinpoint-unchecked/error': 142}
- h2: {'wrong-pinpoint/error': 824, 'pinpoint-unchecked/error': 147}
- j5: {'quote-not-found/error': 94}
- j6: {'quote-not-found/error': 199}
- k7: {'quote-not-found/error': 83, 'wrong-pinpoint/error': 1}
- k8: {'quote-not-found/error': 151}
- d2: {'quote-not-found/error': 99}
- d3: {'quote-not-found/error': 78}
- f4: {'quote-not-found/error': 196, 'wrong-pinpoint/error': 2}
- e2: {'quote-not-found/error': 49}
- f2: {'altered-quotation/error': 58, 'elision-drops-negation/error': 13}
- k1: {'altered-quotation/error': 52}
- f5: {'elision-drops-negation/error': 20}

## 10. Probe added after the run (regression hunt): verbatim quotation containing a bracketed label of the source ("[P0090]"), bracket_probe.py on both snapshots

- n = 6; old {'verified': 6}; new {'failed': 6}.
  - shinde [0141]: “probabilities (p ε [0,1]) were transformed into a” -> old verified, new failed: the quoted words do not appear in Shinde
  - shinde [0141]: “score (s ε [0,100]) using a custom function” -> old verified, new failed: the quoted words do not appear in Shinde
