# How to check the Astra retrospective pilot

The 14 items on which Sol and Sonnet disagreed in study B, and 14 agreement controls matched on kind and truth
class, were sent to GPT-6.2 Astra at medium effort through the Codex CLI signed in with ChatGPT. Each item was
read twice in separate fresh sessions: blind (question and record only) and assisted (also the two archived
assessments under the anonymous labels A and B, order balanced). 56 calls.

Two kinds of number come out of this study and must be kept apart:

- Observed: the 14 assisted (and 14 blind) Astra adjudications of the B disagreements, and the 14 control reads.
  These are live calls.
- Replay: what a panel would have scored on all 1,160 B items if the 1,146 archived Sol/Sonnet agreements are
  kept unchanged and the 14 disagreements take the assisted Astra verdict. No new call stands behind the 1,146.

## Commands

POSIX shell (Git Bash on Windows works), Python 3.10 or later, OpenSSL 1.1 or later and a standard CA bundle. The
recount needs the B folder unzipped too.

    cd studies/judge_openai && unzip -q answers.zip && cd ../panel_astra_pilot
    sha256sum -c MANIFEST.sha256
    unzip -q answers.zip
    openssl ts -verify -data panel-astra-pilot-run/freeze.json -in panel-astra-pilot-run/freeze.tsr -CAfile <ca-bundle.crt>
    openssl ts -reply -in panel-astra-pilot-run/freeze.tsr -text
    python -B verify/recount.py

- The `openssl ts -verify` line checks that the Sectigo token is validly signed and that its message imprint is
  the SHA-256 of the released `freeze.json`. The released `freeze.json` is the original byte-exact file, so this
  verifies publicly.
- `verify/recount.py` checks every hash in `freeze.json` against the released files, checks the request imprints
  of both attempts, rebuilds the 28 packets from the public B records with the released runner and compares them
  with the frozen `packets.json`, parses every event log against `results.jsonl`, checks that the first Astra
  session started after the token time, and recounts the observed and replay numbers.

## Results when run on 2026-12-13

Run on a copy of the working tree after unzipping both zips, Windows 11, Python 3.14.3, OpenSSL 3.5.9 with the
Git for Windows CA bundle. No model call, no network.

    $ sha256sum -c MANIFEST.sha256 | grep -vc ': OK$'
    0
    $ openssl ts -verify -data panel-astra-pilot-run/freeze.json -in panel-astra-pilot-run/freeze.tsr -CAfile /ucrt64/etc/ssl/certs/ca-bundle.crt
    Verification: OK
    $ openssl ts -reply -in panel-astra-pilot-run/freeze.tsr -text | grep -E 'Status:|Time stamp:|TSA:'
    Status: Granted.
    Time stamp: Dec 10 20:14:00 2026 GMT
    TSA: DirName:/C=GB/ST=Greater London/O=Sectigo Limited/CN=Sectigo Public Time Stamping Signer R37
    $ python -B verify/recount.py | tail -1
    39 checks, 0 mismatches

(OpenSSL also prints a line naming its configuration file, which holds a local path; it is left out above.)

Lines printed by `verify/recount.py` (source column cut):

    first attempt hashes not matching released files (versions not retained): runner_sha256, execution_plan_sha256
    Astra thread start times (UUIDv7): 2026-12-10T20:14:00.838000+00:00 to 2026-12-10T20:15:19.901000+00:00
    match     packets rebuilt from public B records equal the frozen packets.json
    match     observed assisted: correct on disputes: recount 13; recorded 13
    match     observed assisted: faulty items rejected / faulty: recount [3, 3]; recorded [3, 3]
    match     observed assisted: sound items accepted / sound: recount [10, 11]; recorded [10, 11]
    match     observed blind: faulty items accepted: recount 2; recorded 2
    match     observed assisted: correct on agreement controls: recount [14, 14]; recorded [14, 14]
    match     replay: archived agreements kept unchanged: recount 1146; recorded 1146
    match     replay: false accepts / faulty items: recount [0, 900]; recorded [0, 900]
    match     replay: false refusals / sound items: recount [1, 260]; recorded [1, 260]

## Freeze and timestamp

| Record | Status |
|---|---|
| `panel-astra-pilot-run/freeze.json` (time 2026-12-10 20:14:00.54 UTC) | Hashes of `packets.json`, `run_astra_pilot.py`, `PLAN-PANEL-ADJUDICATION.md`, `PANEL-PILOT-PROTOCOL.md` and `../judge_openai/run_openai_judge.py` all match the released files. The command equals the released runner's. |
| `panel-astra-pilot-run/freeze.tsq` | Request with the SHA-256 of `freeze.json` (`62486549…6e2a`), certificate requested, no nonce. |
| `panel-astra-pilot-run/freeze.tsr` | RFC 3161 token from Sectigo, granted, time 20:14:00 GMT, imprint equal to the SHA-256 of the released `freeze.json`. Verifies with OpenSSL as above. The first Astra session started at 20:14:00.838 UTC, after the token time. |
| `panel-astra-pilot/freeze.json` and `freeze.tsq` (first attempt, 20:13:35 UTC) | No token. The lane research record says the DigiCert request timed out and no model call followed; the folder holds no call records. This attempt froze the same packets and plan, but a runner (`e558f7d3…`) and protocol (`1690f7c6…`) that were then edited; those two versions were not kept, so those two hashes cannot be checked. |

This is the one study of the three with an independent timestamp. It timestamps a retrospective protocol: the
14 disagreements and their B outcomes were known when the protocol was written. It is not a prospective
registration of the benchmark.

## What cannot be checked from this folder

- The first attempt's runner and protocol versions (above).
- Provider-reported model identity: the Codex event logs carry no model field; the model is known as requested.
- The auth line ("Logged in using ChatGPT") is as recorded by the runner.
- Repeating the calls with the same result.

## Caveats

- Retrospective: the routing rule, the evidence-scope rule (absence judged on the supplied text only, an
  incorporation by reference does not widen it) and the pilot itself were designed after the B results were seen.
- The replay keeps every archived agreement. It cannot catch an error on which Sol and Sonnet agree.
- Ten of the 14 disagreements share one reference and one rationale (Shinde, incorporated application). Item-wise
  bounds, such as 0.33% for 0 of 900, assume independence that the items do not have.
- Benchmark items are planted faults on three public applications.
- The protocol text `PANEL-PILOT-PROTOCOL.md` contains a stray literal "`n" before its last sentence (a shell
  newline escape that was written as text). It is left as is because the timestamped freeze hashes these bytes.
- Blind and assisted reads ran in separate sessions (56 distinct thread identifiers), so the assisted read is not
  anchored on its own blind read. The paired results do not isolate effects on production cases.
