# Reader pilot A

GPT-6.2 Sol at medium effort read 10 sections from five public filed replies through the ChatGPT-signed-in Codex CLI. All 10 outputs parsed. No downstream judge ran. The reference set is 286 frozen statement-citation rows from independent model passes followed by model adjudication. All rows were traceable to prose exposed to the reader, with one obvious OCR word join resolved.

| Public reply | Reference rows | Full matches | Unmatched predictions | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| 18/449,618 | 17 | 5 | 1 | 83.3% | 29.4% |
| 18/646,573 | 26 | 14 | 0 | 100.0% | 53.8% |
| 18/695,072 | 146 | 69 | 2 | 97.2% | 47.3% |
| 18/746,849 | 67 | 38 | 14 | 73.1% | 56.7% |
| 18/792,139 | 30 | 22 | 3 | 88.0% | 73.3% |
| **Pooled** | **286** | **148** | **20** | **88.1%** | **51.7%** |

The descriptive 95% reply-cluster bootstrap intervals were 76.3–97.2% for precision and 46.0–62.6% for recall. Pooled recall ranged from 49.2% to 56.4% when one reply was left out. The five replies are a convenience sample. The intervals show variability across these replies and omit uncertainty in the annotations and matching.

A narrower diagnostic found 21 additional reference rows where the extraction contained the proposition but the citation was missing or attached differently. Including those raises recovery to 169/286 (59.1%). Several reader entries labeled an examiner's position as boilerplate. Some extracted what a prior-art reference says while dropping the enclosing attribution to the Office Action. Thirteen unmatched predictions captured text absent from the frozen reference labels, including claim quotations. They are disagreements with the model annotations and may be valid. Seven unmatched predictions were explicit citation or scope mismatches.

The source text was flattened to a single line per reply. Matching used local assertion text, meaning, and normalized citations, with manual model adjudication of bundled records and nearby citations. The scoring table is an auditable pilot measurement against a model-annotated reference. No verified Claude baseline or independent human labels were available, so there is no head-to-head result or validated estimate of production recall.

Row-level matches and omissions are in reader-pilot-run/scored-reader-pilot.json. The scoring decisions and descriptive intervals are reproducible with score_reader_pilot.py.
