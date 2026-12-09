# Outside timestamps for the frozen judge_guard files

These stamps were taken 2026-12-09 02:11:20 to 02:11:27 GMT (2026-12-08 21:11 local), before any judge call of this set. No verdicts\, raw\ or calls\ folder existed.

| File | sha256 |
|---|---|
| ..\PLAN.md | 7524f63ad02e13885e1c76c4fc149917c8194663293b266a2e821f0034f0f9e4 |
| ..\ITEMS.json | 564e45029b53afcf7842db9cf52b52f46833015f5a3953ad4318309e5d2e3740 |
| ..\FREEZE.txt | e3c6ae557e3337ee745016917e3f62af7d5260cdcae3b9ab3bc1528e7d60a635 |

FREEZE.txt lists the sha256 of the following, and the local time:

- PLAN.md, ITEMS.json and DISPUTED.md;
- every script (including the five writer modules);
- the writer, fix and checker briefs, every checker verdict file and every review file the checkers read;
- the pre-check and round-1 copies;
- the library commit (59e5288), the kind line, rubric and system prompt hashes.

Each file has an RFC 3161 timestamp from two authorities:

- `<file>.digicert.tsr` (http://timestamp.digicert.com)
- `<file>.sectigo.tsr` (http://timestamp.sectigo.com)

`<file>.tsq` is the request (the file's SHA-256, no nonce). Only the hashes were sent.

To verify (on any machine with OpenSSL and a standard CA bundle):

    openssl ts -verify -data ../PLAN.md -in PLAN.md.digicert.tsr -CAfile <ca-bundle.crt>
    openssl ts -reply -in PLAN.md.digicert.tsr -text

All six stamps verified "Verification: OK" here on 2026-12-08, against the Git-for-Windows CA bundle (/ucrt64/etc/ssl/certs/ca-bundle.crt).

| file | DigiCert (GMT, 9 Dec 2026) | Sectigo (GMT, 9 Dec 2026) |
|---|---|---|
| PLAN.md | 02:11:20 | 02:11:20 |
| ITEMS.json | 02:11:21 | 02:11:21 |
| FREEZE.txt | 02:11:22 | 02:11:27 |

These stamps prove the files existed, unchanged, at the stamped time. They do not by themselves prove that no judge call was made earlier. The raw call logs carry their own times.
