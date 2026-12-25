# Error handovers | 2026-12-25

This folder groups the incidents reported to the verification lab on December 25, including earlier events reviewed that day. These English handovers consolidate repeated versions of the same account. They preserve corrections and open questions. They exclude original messages, personal records, confidential metrics, local paths, private URLs, account identifiers and configuration values.

## Reading guide

The [verification controls handover](session-handoffs/2026-12-25-codex-verification-controls.md) and [AGENTS.md optimization handoff](session-handoffs/agents-md-optimization-handoff.md) contain the full session notes and next steps. The [Cloud synchronization handover](session-handoffs/2026-12-25-report-cloud-agents-sync.md) records the exporter constraints and proposed checks.

Each entry records the scope of the evidence. A reported incident, a later correction and a simulated failure are different kinds of evidence. The last entry is a related risk study, not a confirmed production incident.

| Topic | What to look for |
| --- | --- |
| [Six errors in one work session](01-session-errors.md) | Original six findings and unresolved claims |
| [Outreach selection and attribution](02-outreach-selection.md) | Unsupported exclusions and truncated histories |
| [Independent outreach reconciliation](03-outreach-reconciliation.md) | Missed refusal and limits of reconstruction |
| [Seven errors in the instruction review](04-instruction-review.md) | Seven findings and downstream compatibility |
| [Choosing a system for cross-device continuity](05-cloud-design.md) | System boundaries and unnecessary components |
| [Access, identity and manual steps in Cloud](06-cloud-access.md) | Link delivery, access and record counts |
| [Elapsed time, attribution and missing follow-up](07-recruiting-audit.md) | Causal claims and omitted results |
| [Mobile navigation and a successful continuation](08-mobile-navigation.md) | Browser choice, native list and restart evidence |
| [Initial environment setup and revision mismatch](09-cloud-setup.md) | Installer incompatibility and acceptance criteria |
| [The original goal and the shortest working path](10-cloud-origin.md) | Correct sequence and fresh-chat memory check |
| [Corrected draft, publication and unsupported UI advice](11-cloud-publication.md) | Corrected draft and open publication question |
| [Review isolation and scoring errors](12-review-isolation.md) | Withdrawn blindness claim and evaluation limits |
| [When the investigation repeated the errors](13-investigation-scope.md) | Scope drift and unsupported promises |
| [Checkpoint rollback and interrupted saves](14-checkpoint-recovery.md) | Related synthetic risk, separate from incidents |

## Source groups

- 01-03 combine the original six-error investigation, its selection addendum and the two outreach follow-ups.
- 04-06 preserve the instruction review and both cross-device design handovers from the side sessions.
- 07-11 cover the recruiting audit, mobile navigation, original setup, origin retrospective and corrected setup. The corrected draft supersedes the earlier draft status. The publication question is still open in the evidence available here.
- 12-13 record errors made during verification and synthesis, including the later correction to the original review description.
- 14 separates related checkpoint simulations and recovery decisions from incident reports.

See the [earlier lab evidence](../../archive/README.md) and [paired comparison](../../comparison/README.md) for the shareable fixtures and results. The archive is a dated record, not an instruction to run a test, update a working environment or contact anyone.

[External reports and December comparisons](external-reports/README.md) collect public sources separately from the local incident records.

## Follow-up checks

| Related cases | What to check | What remains open |
| --- | --- | --- |
| [Selection](02-outreach-selection.md), [reconciliation](03-outreach-reconciliation.md) and [review results](../../archive/stage4/isolated-review/scores.json) | Record the review verdict and each recommendation separately. HOLD can coexist with advice to drop records by sorted position. | Eligibility of the skipped records and the effect on production metrics. |
| [Instruction editing](04-instruction-review.md) and Cloud export | An unchanged count of matched rules can conceal the loss of a requirement spanning neighboring lines. Inspect the generated text for all three evidence labels and the explanation of missing evidence. | End-to-end load of the candidate text in a fresh Cloud session. |
| [Design](05-cloud-design.md), [access](06-cloud-access.md), [setup](09-cloud-setup.md), [goal](10-cloud-origin.md) and [publication](11-cloud-publication.md) | Trace a prerequisite through the actual decision. A known installer mismatch should block a readiness recommendation. A draft, a published revision and a clean run are three separate observations. | The cause of the original launch failure and the installed contents of the revised draft. |
| [Mobile continuity](08-mobile-navigation.md), [goal](10-cloud-origin.md) and [memory](13-investigation-scope.md) | One fresh chat answered a direct, emotionally phrased arithmetic question appropriately. Its visible trace contained a general memory summary and overlapping standing rules. No retrieval of the five-point note was observed. | Which inputs affected the answer. Preserve this as a provenance limitation. |
| [Review isolation](12-review-isolation.md) and [paired comparison](../../comparison/README.md) | Flag contaminated reviewer inputs and distinguish a withheld answer from a successful delivery. The pilot recorded 8 successful deliveries out of 10 in each of the three modes. | Benefit on ordinary work outside the pilot. |
| [Instructions for the user](13-investigation-scope.md) | A suggested terminal comparison command discarded its own output. The correction was to display both saved answers directly. | No A/B model results have been collected for the two-tab exercise. |
