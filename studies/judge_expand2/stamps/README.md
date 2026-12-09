# Outside timestamps for the frozen judge_expand2 files

Taken 2026-12-09 00:19:07 to 00:19:10 GMT (2026-12-08 19:19 local), before any judge call of this run (no verdicts\,
raw\ or calls\ folder existed).

| File | sha256 |
|---|---|
| ..\PLAN.md | cc6e0f13f34e12986e2d500c045863978d360d0a26893108244f6fee05b7fcbc |
| ..\ITEMS.json | f1d021fc2192f8f100cb8feec44ccd6398647269406dec99a18a7827fc0acbcf |
| ..\FREEZE.txt | a97a7f8548c4462a6d81ab027a8f75d783ef7ea1d880c2e8443910989e477f83 |

FREEZE.txt lists the sha256 of every script, the library commit and the two hashes above.

Each file has an RFC 3161 timestamp from two authorities: `<file>.digicert.tsr` (http://timestamp.digicert.com) and
`<file>.sectigo.tsr` (http://timestamp.sectigo.com). `<file>.tsq` is the request (SHA-256 of the file, no nonce).
Only the hashes were sent.

To verify (any machine with OpenSSL and a standard CA bundle):

    openssl ts -verify -data ../PLAN.md -in PLAN.md.digicert.tsr -CAfile <ca-bundle.crt>
    openssl ts -reply -in PLAN.md.digicert.tsr -text

All six verified "Verification: OK" here on 2026-12-08 against the Git-for-Windows CA bundle
(/ucrt64/etc/ssl/certs/ca-bundle.crt). Stamp times: PLAN.md DigiCert 00:19:07, Sectigo 00:19:07; ITEMS.json DigiCert
00:19:07, Sectigo 00:19:08; FREEZE.txt DigiCert 00:19:08, Sectigo 00:19:10 (GMT, 9 Dec 2026).

These stamps prove the three files existed, unchanged, at the stamped time. They do not by themselves prove no judge
call was made earlier; the raw call logs carry their own times.
