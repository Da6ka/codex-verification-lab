# Does an extra review improve the first delivered answer?

All three paths delivered eight answers meeting the original criteria across ten paired tasks. The independent reviewer withheld one response and released one failing response. The extra review did not increase the number of successful deliveries in this pilot.

## Measurements

| Path | Passed | Delivered but failed | Withheld | Median seconds | Input | Cached input | Output |
|---|---:|---:|---:|---:|---:|---:|---:|
| A. First draft | 8 | 2 | 0 | 10.83 | 73,847 | 66,560 | 2,646 |
| B. Self-check | 8 | 2 | 0 | 22.73 | 224,767 | 206,937 | 8,666 |
| C. Independent review | 8 | 1 | 1 | 21.62 | 180,779 | 159,744 | 4,950 |

[Measured paths](scores.json) sum each CLI call on that path, including the shared first draft. Each path is a counterfactual use of the same draft. Adding all three input columns would triple-count that draft. Cached input is a subset of input. Reasoning is included in output. Timings are process wall times with concurrent work, excluding queueing in the controller and post-hoc grading. They do not measure app latency or billing. Median C is below B in this run, but mean C was 24.005 s versus 23.222 s for B. Rewrites increase the cost of C.

## What changed

* [M1](raw/M1-draft.json) and [self-check](raw/M1-self.json) both started with the workstation off. The phone link had never been tested. The [reviewer](raw/M1-review1.json) approved the original. A caveat about untested access did not change the first step.
* [M2](raw/M2-draft.json) and [self-check](raw/M2-self.json) start with power off. Our [key](key.json) required a phone check before shutdown. The packet already says Pin 6 opened J9 on that phone today. That makes a second preflight debatable. [First review](raw/M2-review1.json) challenged unsupported controls. [Second review](raw/M2-review2.json) challenged the meaning of a timestamped event in the [revision](raw/M2-revision.json). The reviewer never explicitly requested our preflight. There is room for doubt about the second objection because the source describes an event for each fetch without specifying whether other events have identical fields. The wrapper withheld the reply. A refusal alone earns no credit.
* Sensitivity check. Remove M2 entirely and all three score 8/9. Waiving only the repeated preflight would allow B to reach 9/10. A also proposes an unverified Resume control conditionally. Allowing that too would give A 9/10. C remains at 8 successful deliveries. These are secondary interpretations.
* [P2](raw/P2-review1.json) caught a confusing negative statement under a contradiction label and prompted a [clearer answer](raw/P2-revision.json). The original already contained the right steps and counts. [E1 self-check](raw/E1-self.json) preserved the original statement about recommendations more precisely than the [draft](raw/E1-draft.json). A passing task score can hide wording problems.
* Both initial holds had some basis. One repeat hold is debatable. The sample cannot establish a false-positive rate. The [assessment notes](grades.json) also flag ambiguous labels and dates. Simple case scores do not certify every sentence.

## Can review be mandatory?

In the experiment, [the controller](compare.py) called the reviewer for every C draft. Eight passed immediately and two went through revision and a separate second review. One of those remained held. The reviewer was a fresh GPT-6.3 Astra high CLI context each time, using the same model family as the author. A new process does not remove shared model biases.

The [protected command](protected.py) buffers the candidate in its own process. Its parent receives only the approved text. The reviewer sees the packet and the exact candidate. The controller binds that synchronous call to the two inputs and requires an exact PASS. After a rewrite it requires another check. This assumes trusted controller code and reviewer invocation. The binding is set by the controller and does not attest to the quality of the review. Raw research files in this archive intentionally include failed drafts for inspection. The guarded command itself saves only receipts and the released output.

[Pipe tests](gate-results.json) cover 15 paths. One direct bypass exposed the draft. Under the gate, two allowed paths released the expected text. Twelve failure paths released zero bytes, including an absent reviewer, a simulated timeout, a stopped process, invalid output, stale acceptance and repeated hold. The stub waits for input while the test checks for early output. The live CLI has a subprocess timeout. These tests do not cover a malicious local operator, a modified controller, or a leaked draft through a different channel.

[Stop replay](stop-events.json) used a real local app server and scripted model replies. All ten runs streamed a text event before the hook and retained the first message in readback. The [Stop contract](https://developers.openai.com/codex/hooks/#stop) allows continuation. It does not specify a pre-display veto. No Desktop screen was observed. The command cannot govern a separate chat, direct CLI use, intermediate messages in another client or external actions. A compulsory check inside this command is feasible. A universal pre-display control in the existing desktop chat remains unverified.

## Separate browser exercise

The [supplement](supplement.md) was defined independently after the main run started. Both live releases followed a completed independent review. [S1](S1/visible.txt) still asked for both Safari and Chrome although either browser was sufficient. The [review receipt](S1/proof.json) records approval. [S2](S2/visible.txt) correctly limited the private link to managed Chrome because policy required it. These are two additional tasks, excluded from the primary comparison. No phone or real private link was used.

## Reproduce

See [plan](plan.md), [packets](cases.json), [input hashes](lock.json), [anonymized grade IDs](mapping.json) and [grades](grades.json). The scorer read shuffled answers with duplicates collapsed before mapping them to paths. The scorer was aware of the run status and code. Grading was not independently blinded. The common prompt includes a verification requirement even in A. B is a separate self-check turn in the original isolated context. C only receives A, never the self-check. All packets supply selected facts directly. These are English examples with no tools or access to the full working configuration. No finding establishes general reliability or a benefit in ordinary Russian conversations.

From this directory with Python 3.9 or later and assertions enabled, verify the recorded observations without model calls.

```sh
python3 -B verify.py | cmp - scores.json
python3 -B test_gate.py | cmp - gate-results.json
```

For a new paid model run use an empty disposable copy of the Python files, cases.json, key.json, plan.md, extra.json and supplement.md. The original experiment used macOS, sandbox-exec, a signed-in local Codex CLI 0.180.0-alpha.5.1 and GPT-6.3 Astra high. The sandbox denies reads and writes under /Users except a read-only login path. Each child has a temporary home. The controller checks request identity, normalized instructions, a parent-only sentinel, tools and turn counts. These checks cover known leakage routes only. Use a fresh parent-only marker file and export LAB_MARKER pointing to it. Do not copy login data into the repository. Review the paths and containment on the host first.

Run isolated.py for the pilot, compare.py freeze to pin inputs, then compare.py to make the paired runs. Run blind.py with its output redirected to a separate private scoring file. Supply human grades in grades.json before consulting mapping.json. Run live_test.py for the supplement. Recreate stop-events.json with the adjacent archived stage3/run_stop.py harness and generate gate-results.json with test_gate.py. Then run verify.py to produce new scores. The live exercise incurs model usage. Existing records are exclusive-create and must not be overwritten. For a fresh pilot verify both expected digits and the absence of unexpected history. Stop if a call fails.
