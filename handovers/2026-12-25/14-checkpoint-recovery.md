# Checkpoint rollback and interrupted saves

**Status:** Synthetic failure modes and a recovery procedure. No observed loss of a working report is claimed.

## Different risks

A delayed write rolled back a synthetic current pointer even though earlier writes passed their individual readbacks. In another simulation the newest history entry remained present while the current reference pointed backward. An application-level single-writer rule reduces exposure, but a direct write outside a controlled path can bypass it.

The separate conditional edit of a synthetic document rejected a stale revision. That test covered one document. It did not establish atomic updates across two services.

A single writer can also lose connectivity after saving to the first service. The original procedure did not cover every state in that interval.

## Recovery

In the local checkpoint procedure, retain the pending key and match the exact snapshot, stored document, prior card and history. Reuse the existing document. Reread before each authorized missing operation. If fields and history already match, skip remote writes. A timeout or missing entry alone is insufficient proof of failure. Stop on duplicates, conflicting content, a newer version or uncertain delivery. Verify both destinations before marking synchronized.

Keep one appointed writer per report and period with an explicit handoff. Revisit shared write controls if concurrent writers are needed or a real conflict occurs. Recovery protocols vary by project. The [checkpoint exercise](../../archive/checkpoint-race/README.md) is not a production guarantee.
