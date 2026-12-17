# Examples

Run these commands from the repository root with the local package installed.
The hinge, core and public-record commands below run offline without model
calls. The CLI commands use Python's module entry point
because Windows can block the generated console script. Use a scratch copy
if you want to keep the saved outputs. Several scripts overwrite them.

## Start with the fictional hinge

Compare the [reply](hinge/draft.txt) with the [record](hinge/matter.json).

```sh
python -m lexpile.cli oa review examples/hinge/matter.json examples/hinge/draft.txt --no-model
```

Sentence S7 quotes Smith as saying the lid is “hinged for easy removal.”
The cited passage lacks those words. The command exits 0 with one defect
among four statements checked. Five sentences remain unread.

| Command | What to look for |
| --- | --- |
| `python examples/hinge_draft.py` | A [handwritten reading](hinge/draft.items.json) also exposes an argument about an unclaimed torsion spring. |
| `python examples/hinge_response.py` | The response passes draft, writes a document, prose and a certificate, then fails the stricter file check. |
| `python examples/hinge_explore.py` | Compare strategies. Amending alone leaves two of four claims unresolved. |

## Core documents

These [JSON examples](core/) exercise the general document validator.

| Command | Draft result |
| --- | --- |
| `python -m lexpile.cli validate examples/core/oa-response-102.json` | Patent response, zero errors or warnings. |
| `python -m lexpile.cli validate examples/core/chinese-room-llm.json` | Philosophy argument, zero errors and two warnings about open doubts. |

## Public application records

Each `real_` directory holds a record keyed by application number.
Existing example records and study archives retain capture paths from the
machine that fetched them. We leave these records as captured because the
study archives are hashed evidence. New contributions must exclude private paths
and non-public material.
The offline runs below use the files in this checkout. The same record can
have both a handwritten program and a separate model draft.

### Handwritten programs

[real_run.py](real_run.py) loads the matching response program without a judge.
It writes reports and other files under the case's `out/` directory. **Two
programs exit 1 on purpose.** The runner forces document and prose output
for inspection even then. Both documents pass core draft validation. Check
the exit status and the new response report. Saved reports can reflect older rules.

| Record | Command | Expected result |
| --- | --- | --- |
| [18411942](real_18411942/) | `python examples/real_run.py 18411942` | Exit 0. The proposed double-patenting response and the filed reply pass draft. File checks give 7 and 4 errors respectively. |
| [19082775](real_19082775/) | `python examples/real_run.py 19082775` | Exit 1. Two unsupported examiner positions and reversed pages 7–6. Three draft errors, 42 file errors. |
| [19658292](real_19658292/) | `python examples/real_run.py 19658292` | Exit 1. Two claim quotations do not match and pages 15–6 run backward. Three draft errors, 46 file errors. |
| [18958372](real_18958372/matter.json) | `python examples/real_18958372.py` | Standalone record experiment. Repeating the valve argument fails. Incorporating claims 3 and 14 passes draft. The action came from a third party and the elements are paraphrases. |

### Model drafts

[drafted_run.py](drafted_run.py) runs the corresponding `drafted_` response
program with saved verdicts. It leaves missing answers unjudged and writes
reports, prose and JSON under `drafted/out/`. All ten strategies pass draft.
The first five records also include drafting notes under `drafted/`.

| Record | Command | Strategy and unanswered questions |
| --- | --- | --- |
| [18449618](real_18449618/) | `python examples/drafted_run.py 18449618` | Contest the rejection of claims 18–20. One missing `claimed` verdict. |
| [18646573](real_18646573/) | `python examples/drafted_run.py 18646573` | Clarify what the memory stores. One missing `sufficient` verdict. |
| [18695072](real_18695072/) | `python examples/drafted_run.py 18695072` | Argue eligibility without amendment. No cache misses. |
| [18746849](real_18746849/) | `python examples/drafted_run.py 18746849` | Combine a terminal disclaimer with amendments. No cache misses. |
| [18792139](real_18792139/) | `python examples/drafted_run.py 18792139` | Add limitations from claims 3 and 4 to claim 1. No cache misses. |
| [19082775](real_19082775/) | `python examples/drafted_run.py 19082775` | Four strategies with and without amendments. One missing `sufficient` verdict across the run. |
| [19658292](real_19658292/) | `python examples/drafted_run.py 19658292` | Argue all grounds without amendment. Two missing verdicts each for `claimed`, `relevant` and `sufficient`. |

## Scripts with outside requirements

[hinge_live.py](hinge_live.py) calls models to judge, write and read a reply.
[real_19082775_exegize.py](real_19082775_exegize.py) reads an external draft
section by section. It needs cached answers or calls models with `--live`.
[publication_texts.py](publication_texts.py) makes no network requests. It
imports the `patent_fetch` parser from a separate checkout and reads cached
Google Patents pages. Neither the parser nor the fetch cache ships here.
