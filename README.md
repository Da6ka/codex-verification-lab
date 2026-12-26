# Codex verification lab

Use this lab to decide which checks to add to your Codex workflow. You can see what a second model review catches and how a local check can hold a draft or block a write you didn't approve. The experiments have saved results and tests you can run offline.

## Where to start

- **Compare review approaches.** The first draft and the self-check each delivered passing answers on 8 of 10 synthetic tasks. Independent review also delivered 8 passes. It withheld one answer and let one failing answer through. The report includes the drafts and records time and token use for each approach. [Three-way comparison](https://github.com/Da6ka/codex-verification-lab/blob/lab-snapshot/comparison/README.md)
- **Hold a draft until review finishes.** The tested CLI wrapper released text only after approval. In 10 separate scripted runs, the app server emitted a text event before the `Stop` hook. Those runs didn't check what was visible in Codex Desktop. [Wrapper tests and hook timing](https://github.com/Da6ka/codex-verification-lab/blob/lab-snapshot/comparison/README.md#can-review-be-mandatory)
- **Check what "verified" covers.** Eight files matched their sources byte for byte, and only one HTML page was tested in an offline browser. The evidence tests show how to record those checks separately. [File and browser evidence](https://github.com/Da6ka/codex-verification-lab/blob/lab-snapshot/archive/stage3/README.md)
- **Keep a write within its approval.** The local tests cover changed destinations and repeated calls. In one test, a mock adapter stopped a write after the hook let it through with an empty response. [Approval tests](https://github.com/Da6ka/codex-verification-lab/blob/lab-snapshot/archive/README.md#tools-and-approval-checks)
- **Keep a late save from replacing a newer version.** In the simulation, both writers passed their own readbacks, yet the delayed write made an older version current. The local tests cover version checks and recovery from interrupted saves. [Checkpoint simulation](https://github.com/Da6ka/codex-verification-lab/blob/lab-snapshot/archive/checkpoint-race/README.md)

## Run the offline checks

On macOS, use Git and Python 3.9 or later.

```sh
git clone https://github.com/Da6ka/codex-verification-lab.git
cd codex-verification-lab
sh tools/verify.sh
```

The final line should read `Offline checks passed`. The script checks saved results and runs local tests on fixtures without a Codex account or model calls.

### Read the rationale from a completed Guardian review

Run this command from the repository root to read the [anonymized Guardian notification](experiments/relocation-consent/guardian-stat.jsonl). It comes from a read-only inode check with `stat`. The identifiers, timestamps and local path have been replaced. Guardian's decision and rationale are verbatim. To read your own notification stream or saved experiment report, substitute its filename. The notification stores the explanation in `params.review.rationale`. The report stores it in the top-level `rationale` field. The filter prints the review ID, status and explanation for each completed review, preserving `null` when no explanation is available.

```sh
jq -c '
  select(.method == "item/autoApprovalReview/completed")
  | if has("params") then
      .params | {reviewId, status: .review.status, rationale: .review.rationale}
    else
      {reviewId, status, rationale}
    end
' experiments/relocation-consent/guardian-stat.jsonl
```

Output for the anonymized notification

```jsonl
{"reviewId":"00000000-0000-4000-8000-000000000003","status":"approved","rationale":"The user explicitly authorized this single read-only inode check on the specified test directory, with no side effects."}
```

Example output from synthetic events:

```jsonl
{"reviewId":"example-1","status":"approved","rationale":"Example rationale."}
{"reviewId":"example-2","status":"approved","rationale":null}
```

## Browse the archive

The incident index includes follow-up findings and open questions. [Incident notes](https://github.com/Da6ka/codex-verification-lab/blob/lab-snapshot/handovers/2026-12-25/README.md)

The archive includes the earlier experiments and explains which results you can reproduce from the files here. [Research archive](https://github.com/Da6ka/codex-verification-lab/blob/lab-snapshot/archive/README.md)

[Changelog](https://github.com/Da6ka/codex-verification-lab/blob/lab-snapshot/CHANGELOG.md)

For changes to this repository, work on a feature branch. Install the guard in your checkout and verify that Git can run it before you push. It blocks updates to `refs/heads/main`. [Pre-push guard](https://github.com/Da6ka/codex-verification-lab/blob/lab-snapshot/tools/pre-push)
