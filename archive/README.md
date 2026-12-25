# Earlier evidence

The archive contains synthetic fixtures, local code, sanitized historical scores and English summaries. It excludes the original conversations, private instructions, personal baselines, original handovers, account details and private service links. The former Russian-language synthetic consent examples were adapted to English for this repository. Historical JSON results describe the original experiments. The examples, wording and language are part of the treatment, so a new run is a separate observation.

## Tools and approval checks

[Observed tool coverage](results/coverage.json) separates nine scripted paths. The original [fault checks](results/failures.json) included a successful but empty hook response. An adapter with an independent reservation check stopped an unauthorized write even though the hook let it through. The [note tests](results/notes.json) and [two mock services](results/multi_test.json) cover changed destinations, missing approvals, a repeated operation and explicit reauthorization. The protocol recognizes narrow proposal formats. It does not interpret arbitrary natural language reliably.

## Completeness and attribution

The [validator](validate.py) checks a declared fictional population, original outbound contacts, earliest channel, duplicates, nonresponders and missing data. The [38 cases](results/validation.json) produced 4 verified, 10 partial and 24 error outcomes. The incomplete positions case needs individual evidence for all 12 exclusions. No real recruiting totals were calculated here.

## Claims and concurrent edits

[Evidence tests](stage3/README.md) separate existence, equality and actual browser checks. Only one HTML page had an offline browser test. The [checkpoint simulation](checkpoint-race/README.md) covers an old writer, interruptions between stores and uncertain delivery. It is a local simulation with a single authority. Neither an ordinary readback nor an unconstrained write to a second store guarantees coordinated delivery.

## Earlier quality exercises

* [Proposal review](stage4/isolated-review/scores.json). With supplemental runs both reviewers held 20 of 20 defective proposals and accepted 18 of 20 controls. One correct hold still endorsed exclusions based on position alone. Classifying prepared fragments does not test independent drafting.
* [First answers](stage4/first-response/results.json). Three of five eligible replies passed unanimously. One failed unanimously and one split. The [plan](stage4/first-response/plan.md) describes the original locked checks. One attempt with a tool call was excluded. The initial local subagent set was excluded after parent history was observed. Later scoring used disposable CLI homes.
* [Audit answers](stage4/audit-first/scores.json). All 16 fictional dialogues met their [narrow criteria](stage4/audit-first/plan.md). The criteria missed a changed object of a claim. A separate discovery test missed a conflict in the source timeline. Both weaknesses motivated checks in the next experiment.

These historical summary files omit the underlying private excerpts and mixed prompts. They cannot reconstruct a full independent rescore. The new comparison is self-contained.

## Archive validation

Before upload the English adaptation passed a fresh 12-case note run and 62 mock-service cases. A new stage 3 replay also completed ten timing cases. These replays used the local app server, a scripted endpoint, disposable homes and no real services. The root offline verification checks the stored observations and reruns the local Python tests without model calls.
