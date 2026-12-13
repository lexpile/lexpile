# B · OpenAI judge benchmark results

GPT-6.2 Sol at medium effort completed one read on each of the 1,160 frozen items through the ChatGPT-signed-in Codex CLI. All calls produced parseable verdicts. The question bytes and system instructions were verified against the Sonnet records. Codex received the system instructions and question together, so this compares the two judge configurations. The plan and runner were hashed locally before launch. No external timestamp was obtained.

| Check | GPT-6.2 Sol errors | Sol one-sided 95% upper bound | Sonnet 5.5 errors |
|---|---:|---:|---:|
| Supports, faulty statements accepted | 2/600 | 1.05% | 1/600 |
| Supports, sound statements refused | 0/200 | 1.49% | 1/200 |
| Absent, faulty statements accepted | 0/300 | 0.99% | 0/300 |
| Absent, sound statements refused | 10/60 | 26.63% | 0/60 |

All ten Sol absence refusals cited the same missing application incorporated by reference in Shinde paragraph [0001]. The benchmark labels treat absence as a question about the supplied text and count these refusals as errors. The shared source and repeated rationale sharply limit generalization of the item-level bound. The replay does not establish whether the incorporated application contains the features.

Across both kinds, 12 errors were unique to Sol, two unique to Sonnet, and none shared. For supports, the two models passed different faults. For absent, neither passed a planted fault and requiring both to pass would have inherited all ten Sol sound-item refusals. That is a counterfactual scoring rule applied to recorded verdicts. A two-model panel was not run.

The 1,160 items come from three public applications and contain planted faults. Performance on hard real-world omissions, different prompts, or other model configurations remains unmeasured. No shipped rates were changed.

Machine-readable data and the complete per-call event files are in judge-openai-run. The runner verifies source hashes and matched Sonnet prompts before replay.
