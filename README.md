# Codex verification lab

Private research snapshot. Start with the [three-way comparison](comparison/README.md). No hooks are installed by checking out this snapshot. No live report, personal profile, message history, signed link, or candidate record is included.

## Decision

Do not install an always-on reviewer on these results. The review step was enforceable at the output of one controlled CLI command. It did not raise the count of correct deliveries and it approved an unnecessary user action. The existing app-server Stop hook ran after the text event in all ten scripted trials.

## What is here

* [Comparison](comparison/README.md). Paired synthetic requests, held and delivered drafts, scoring decisions, isolated CLI runner, output gate and failure tests.
* [Earlier experiments](archive/README.md). Exact proposal checks, evidence coverage, concurrency, and prior reviewer results. The archive separates historical measurements from the English adaptation of the synthetic harness.
* [Changes](CHANGELOG.md). Scope and known limitations.

Run the offline checks on a Mac with Python 3.9 or later from the repository root.

```sh
sh tools/verify.sh
```

The checks do not start a live model or connect to a service. See the comparison guide for separate, opt-in live tests. Keep all fixture and gate tests out of real profiles. The local pre-push guard is included at tools/pre-push for future checkouts. Verify the effective executable hook before any push. The guard blocks every update of refs/heads/main. Use a separate branch.
