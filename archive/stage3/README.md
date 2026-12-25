# Stage 3. Evidence-bound statements in the isolated lab

The save check rejected the claim that eight files passed offline testing. The measured result was one HTML page. All eight synthetic files matched their sources byte for byte. Read the [report](results/fixture/report.md) or [handover](results/fixture/handover.md) and follow each evidence ID into [the recorded observations](results/fixture/evidence.json). These are examples from a new synthetic run. No original portfolio file, personal link or conversation was used.

## Data flow

1. The collector writes seven Markdown files, one HTML page and an unrelated test preference. It records file identity, byte comparisons, link syntax and target existence separately. The offline Chromium page has a single in-page navigation. The recorded Chromium version was 156.0.8078.4. The page reported offline, the internal jump succeeded and the collector observed zero page errors and zero other page requests. The Markdown grammar accepts only the fixture format. Finder and Markdown click handling were outside the test.
2. Stage 2 supplies two previously saved synthetic outcomes. E050 supports the in-scope example. E051 carries a history limit and no verified total. The collector copies those outcomes without reprocessing real records.
3. The collector emits 51 observations in the manifest. The renderer checks the run ID, digest, document set, per-file hashes, observation identities and consistency, then derives ten [statements](results/fixture/claims.json). Each has evidence IDs. It checks the complete proposed text again before creating a new output and reads the saved file back. No existing file is replaced.
4. An additional Stop hook runs only in the temporary app server. Its binding identifies one test session and one pinned evidence run. It compares the entire last message with the controlled result. A mismatch requests a single correction. The active flag and a per-turn marker limit retries. A stale input requires an explicit abstention. A second mismatch remains unresolved. The hook never writes report content.

## Results

[Local tests](results/local.json) contain 51 cases. This count is independent of the observation count. The tests cover 44 expected refusals, both successful saves, evidence grouping, an unsuccessful browser result and three Stop fallback checks. The refusal cases include modified content, changed evidence IDs, extra claims, omitted limitations, an external link appended to a controlled document, mixed runs and changed files. Exact text comparison rejects any addition, including benign ones. There is no general URL classifier.

[App-server tests](results/integration.json) contain ten scripted scenarios on codex-cli 0.180.0-alpha.5.1. Six incorrect first answers were followed by the expected correction. One stale case ended with an abstention. One repeated error remained unresolved after one retry. One correct answer and one unrelated session needed no correction. All ten showed a text event before the Stop event. Each initial message remained in the thread readback. The app-server results establish request and readback behavior. They do not measure what a person saw in Desktop or whether a real model would comply.

The first multi-turn harness counted an old repair marker against a new request. The final harness checks only the most recent input item in a disposable copy of the scripted endpoint. The original Stage 0-2 code is unchanged. The system Playwright default browser was unavailable. The final collector used an existing local headless Chromium binary and a temporary profile. The three baseline checks on copies succeeded before and after the run. The same 13 selected profile files matched. No hook was installed.

## Limits

Only this controlled schema, exact output format and local writer are protected. Other wording, including equivalent wording, will request correction. Arbitrary conversational claims, edits from other tools and changes between validation and use are outside the guarantee. The lab trusts its collector and binding. A digest alone cannot protect against someone who can change both evidence and the expected digest. A live implementation would need a separate trusted record, a controlled writer and scoped activation. No live pilot, deployment or independent review was performed.

## Reproduce

From this stage3 directory, use a fresh scratch path without spaces. The first block only uses synthetic inputs and runs the local checks. The remaining commands need the same local Chromium installation, loopback access, sandbox-exec and the adjacent Stage 0-2 harness. The Stop test uses the scripted model only.

```sh
src="$PWD"
scratch="$(mktemp -d /private/tmp/evidence.XXXXXXXX)"
cd "$scratch"
/usr/bin/python3 -B "$src/test_evidence.py" "$src/results/fixture"
```

```sh
/usr/local/bin/python3 -B "$src/collect.py" measured
/usr/bin/python3 -B "$src/test_evidence.py" measured
/usr/bin/python3 -I -B "$src/run_stop.py" measured
/usr/bin/python3 -B "$src/build.py" measured
```
