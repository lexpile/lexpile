# Judge expansion, Haiku and Sonnet arms: DRAFT plan (not frozen, no calls made)

Date 2026-12-08. Seat ET1. Bus to-do #94.

Order: relayed by the patents lead (session vigillabs7-37), not heard in this session. Operator, verbatim, in the lead's session: "Excellent. Okay, expand the investigation on the Haiku and sonnet arms." Size to be confirmed by the operator in the ET1 session before any model call.

## Questions

1. Is the miss rate (bad item passed) under 1% for `supports` and for `absent`, per arm, on the prompts as frozen?
2. Do the two Haiku misses in the pilot (S-st6-t2, one t7 item) repeat, and does a second Haiku read or a Haiku+Sonnet pair catch what one Haiku read misses? Joint miss table, no independence assumed.
3. Miss and false-refusal rates for the integrity kinds never measured: guard (claim scope, own-specification characterization, conventional/well-known), defines, matches, described, absence-hit.
4. False refusals on hard sound items: fair restatements far from the wording (the advocate's standard).

Out: figures (being rebuilt by the lead). Opus arm (operator named Haiku and Sonnet). Dropped qualifiers are not faults (operator ruling, to-do #93) and are not planted.

## Items

| Set | Bad (planted) | Sound | Note |
|---|---|---|---|
| supports | 300 | 150, of which 100 hard | fault types t2 to t7 of the pilot, balanced; new source passages, more cases than the pilot's six |
| absent | 300 | 100 | types a1 to a3 |
| guard, defines, matches, described, absence-hit | 100 each | 40 each | 700 items |
| Total | 1,100 | 450 | 1,550 items |

Truth is by construction: each bad item is a sound item with one planted change, recorded with its type. Items are written by Opus sub-sessions from public cases and checked by a second sub-session before freeze; the pilot's rule-made t1 items are dropped. ITEMS.json is hashed before any judge call.

## Calls

| Arm | Reads | Calls |
|---|---|---|
| Sonnet 5.5 | 1 | 1,550 |
| Haiku 5.5 | 2 (independent calls, for the joint table) | 3,100 |

Subscription only (`claude -p`), up to 12 children. At API prices the pilot ran about $0.012 per Sonnet call and $0.0006 per Haiku call: Sonnet about $19, Haiku about $2. Item writing and checking by Opus sub-sessions: about $20 to $30 at API prices. Total about $45 to $50 equivalent.

## Analysis (fixed before the run)

- Per arm and kind: misses k/n and false refusals k/n with exact 95% intervals. Zero misses in 300 gives a one-sided 95% bound of 1.0%.
- Joint miss table Haiku×Haiku and Haiku×Sonnet per kind.
- By fault type and by case.
- Tables made by script; the report is written from the tables.

## Preconditions

- A frozen copy of the patents tree at a commit the lead names; the judge prompt version is recorded in the plan. Results bind to that prompt only.
- Operator confirms the size in this session.

## Frozen tree (taken 2026-12-08, by `git archive`, source untouched)

Commit 08c29f4ef3ebfa2662d3fdea94f0d04a539ecefc of C:\dev\patents, named by the patents lead; copy in `snap\`.
Prompt versions read from the copy: base patents-judge/0.2; supports patents-judge/0.2+supports.2; guard patents-judge/0.2+guard.4; defines patents-judge/0.2+defines.1; adapter adapt-judge/0.5.
Call sites per kind as given by the lead: guard response.py:1187 (empty statement, sentence under test is the TEXT, author sentences only, never quotations); defines facts.py:654; described response.py:2378; absence-hit response.py:2536; matches in prose.py and exegize.py. Runner templates: tests\test_fixes.py, tests\test_patents.py, tests\test_adapters.py.
