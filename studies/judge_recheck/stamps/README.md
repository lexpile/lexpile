# Outside timestamps for the frozen judge_recheck files

Taken 2026-12-09 01:08:55 to 01:08:59 GMT (2026-12-08 20:08 local), before any judge call of this re-read (no
verdicts\, raw\ or calls\ folder existed).

| File | sha256 |
|---|---|
| ..\PLAN.md | 1078e516d69da1b667350a0eabb18e6325041854d204a8ac510225dab7e3339f |
| ..\FREEZE.txt | 29b96259326cb6494dc20a42650918a33360d074d97a3da3011cfbe108d755aa |

FREEZE.txt lists the sha256 of PLAN.md, of both frozen item files (judge_expand\ITEMS.json 0f350ba0...,
judge_expand2\ITEMS.json f1d021fc...; those files were stamped in their own folders before their first runs), of every
script, the library commit (59e5288) and the local time.

Each file has an RFC 3161 timestamp from two authorities: `<file>.digicert.tsr` (http://timestamp.digicert.com) and
`<file>.sectigo.tsr` (http://timestamp.sectigo.com). `<file>.tsq` is the request (SHA-256 of the file, no nonce).
Only the hashes were sent.

To verify (any machine with OpenSSL and a standard CA bundle):

    openssl ts -verify -data ../PLAN.md -in PLAN.md.digicert.tsr -CAfile <ca-bundle.crt>
    openssl ts -reply -in PLAN.md.digicert.tsr -text

All four verified "Verification: OK" here on 2026-12-08 against the Git-for-Windows CA bundle
(/ucrt64/etc/ssl/certs/ca-bundle.crt). Stamp times (GMT, 9 Dec 2026): PLAN.md DigiCert 01:08:55, Sectigo 01:08:55;
FREEZE.txt DigiCert 01:08:56, Sectigo 01:08:59.

These stamps prove the files existed, unchanged, at the stamped time. They do not by themselves prove no judge call was
made earlier; the raw call logs carry their own times.
