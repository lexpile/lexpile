# Sol and Sonnet with Astra adjudication

Status: design draft. No Astra calls have been made. The B outcomes informed this design, so B is a retrospective pilot for the panel.

## Decision rule

Sol and Sonnet each answer the same integrity question independently, using the same question and evidence scope. Save both verdicts and rationales. If both valid verdicts agree, return that verdict. If they disagree, route the exact question, authorized record, and both full assessments to GPT-6.2 Astra. A malformed, missing, or timed-out upstream verdict leaves the check unresolved. Astra can accept, reject, or return unresolved with the missing evidence stated. Unresolved items go to review and remain visible in the outcome counts. No confidence-based overrides.

Astra first records its assessment from the question and record in a fresh session. Then give it the Sol and Sonnet assessments in the same session, neutrally labeled and in a balanced preassigned order. Require a final verdict, the evidence that decides it, and a short reason for any change. Keep the initial assessment and final verdict. No provider labels, study truth, prior outcomes, or coaching about known disagreements go into the prompt. Score the assisted verdict as primary and the initial verdict as a diagnostic for anchoring. A direct single-pass assisted adjudicator can be evaluated as a distinct cheaper arm if fixed in advance.

For replay on B, the record is exactly the text used for B. Do not retrieve an incorporated document or expand the scope mid-run. Record incorporation and missing-record concerns as reasons or unresolved outputs under a rule fixed in the protocol. An expanded-record arm requires a separate sample and evidence protocol. Use output validation and retain raw responses.

## Retrospective pilot on B

There are 14 discordant items out of 1,160 (1.21%). The 1,146 agreements all match the benchmark labels. Even a perfect Astra result on these 14 would show zero observed panel errors on this reused benchmark; it would not establish a zero error rate or held-out performance. With 0/14 adjudication errors the nominal item-wise one-sided 95% upper bound is about 19.3%, and ten discordances share one reference and rationale. Agreement on this benchmark gives limited evidence about the risk of a shared error elsewhere.

Replay every discordance in a preassigned order without substitutions. Compare Sol alone, Sonnet alone, both must pass, either may pass, and Astra adjudication. Include matched agreement controls with the same packet layout so Astra cannot infer that each packet requires it to reject one assessor's answer. Score controls as a diagnostic; the panel decision for an agreement stays unchanged. Freeze the exact control count, sampling seed, packet template, model and effort identification, transport policy and cap before calls.

## Prospective confirmation

Register the exact protocol, analysis rules and sample before opening outputs. Use fresh public development matters or references, with independent labels and truth adjudication before inference and no sealed examiner outcomes. Include genuinely hard supports and absent questions, hard sound near misses, and a range of document sources. Reserve separate strata for missing evidence and incorporated material and fix which documents each check is allowed to consider. For feasibility, set sample and compute budget from a target precision bound in each kind and class and expected discordance. Do not use the 1.21% pilot rate as an assumption without a sensitivity range.

Primary outcomes are false accepts on known faults and false refusals on known sound items, per kind, comparing the panel with both single judges on the same items. Report unresolved separately, with pessimistic bounds, and report the adjudication escalation rate, shared errors, time, and subscription usage. Give counts, exact item-level bounds and uncertainty accounting for reference or matter clustering. Report paired differences with uncertainty. A separate enriched challenge set can increase adjudication sample size but does not estimate the natural escalation rate. Before a production claim, state the tolerable false-accept and false-refusal bounds and what would count as a practically useful tradeoff.

## Operational risks

- The two judges can share an error. Adjudication cannot correct an agreement it never receives. Audit a random sample of agreements in the confirmation study.
- Astra may anchor on an assessment or its ordering. Preserve the initial independent read and counterbalance the order of the assessments.
- Model and wrapper versions or evidence scope can drift. Freeze full prompts, model settings, wrapper, evidence bytes, parser, truth rules, and stopping rules. Record the returned configuration where available.
- A live Sonnet arm requires subscription capacity and a verified runner. B replay can use the frozen Sonnet assessments without new Sonnet calls.
- Keep an attempt ledger, no best-of retries, and explicit handling of outages and malformed output. Get an independent timestamp on the frozen plan and item manifest before inference and retain raw outputs and scoring artifacts.
