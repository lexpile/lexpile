# OpenAI judge benchmark

Replay the 760 judge_expand items and 400 judge_expand2 items against GPT-6.2 Sol, medium reasoning, through the ChatGPT-signed-in Codex CLI. Use one fresh tool-disabled session per item and the frozen Sonnet system and question text. Codex receives both in its input in that order. Compare complete configurations since the system-message handling and agent wrapper differ. Never send item labels, Sonnet answers, or benchmarks to the model.

Check the item file hashes, every rendered question hash against the frozen item and original Sonnet request, and the original system hash. Use the existing verdict parser. Send each item once, with no retries or lookups. Two concurrent calls maximum, 300-second limit per call, 1,160 calls maximum. Interleave kinds and labels by a deterministic hash order. At each checkpoint starting at 24 completed items, stop if more than 5 percent of attempts fail. Stop on explicit quota or rate-limit errors. Keep stdout, stderr, return status, and parsed decisions in the lane. Unanswered items are reported and kept in the sample accounting.

Report false passes and false refusals by kind, with exact one-sided 95 percent upper bounds among judged items. Report unresolved counts and worst-case error bounds counting unresolved as wrong. Show paired discrepancies with Sonnet and the error intersection, by kind and truth class. Use existing Sonnet answers only for scoring. The study covers planted benchmark items on the sampled public matters. No shipped rates change from this run.

Freeze this plan and the runner by SHA-256 before any model call. Record the CLI version and authentication method. Do not access USPTO or examiner holdouts.
