# Outside timestamps for the frozen judge_expand files

Taken 2026-12-08 23:03 GMT, before any judge call of this run (no verdicts\ or raw\ folder existed).

| File | sha256 |
|---|---|
| ..\PLAN.md | 397b8885f79f0d65cc7ca898c3b7efb7af8cb9abc690900d3e47d5289fbe6546 |
| ..\ITEMS.json | 0f350ba003b3be79caa9b630fa6970aacfdef901ea3624470370dd44448fa4a1 |
| ..\FREEZE.txt | 14e660373b320b428184f0b59813071961abbb15aed30424b92826f32daf89c8 |

FREEZE.txt lists the sha256 of every script, the library commit and the two hashes above.

Each file has an RFC 3161 timestamp from two authorities: `<file>.digicert.tsr` (http://timestamp.digicert.com) and `<file>.sectigo.tsr` (http://timestamp.sectigo.com). `<file>.tsq` is the request (SHA-256 of the file, no nonce). Only the hashes were sent.

To verify (any machine with OpenSSL and a standard CA bundle):

    openssl ts -verify -data ../PLAN.md -in PLAN.md.digicert.tsr -CAfile <ca-bundle.crt>
    openssl ts -reply -in PLAN.md.digicert.tsr -text

All six verified "OK" here on 2026-12-08 against the Git-for-Windows CA bundle.

Not obtained: FreeTSA (its server returned HTTP 500) and OpenTimestamps (the client does not load on this machine: python-bitcoinlib cannot find an OpenSSL library on Windows).

These stamps prove the three files existed, unchanged, at the stamped time. They do not by themselves prove no judge call was made earlier; the raw call logs carry their own times.
