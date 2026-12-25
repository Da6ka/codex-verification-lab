# Choosing a system for cross-device continuity

**Status:** Both early recommendations required revision. No general memory transfer was authorized.

## Goal and error

The user wanted to continue work without repeating context. The first recommendation expanded a reporting repository even though its exporter explicitly excluded memory and history. The checkpoint skill preserves the state of a specific report. Existing synchronization code did not establish that the repository should own general memory.

The replacement proposed three memory layers and two storage services before verifying whether a new chat could identify and load the correct material. A suggested future test did not justify choosing the architecture in advance.

## Seven checks for the first answer

1. Define success as the user experiences it.
2. Verify each system’s intended scope and apply its limitations to the choice.
3. Separate reuse of a mechanism from changing what a system owns.
4. Compare native options and the simplest working alternative on fit, setup, upkeep, dependencies and risk.
5. Verify the decisive technical assumption before proposing an architecture. Isolate the unknown if a test is necessary.
6. Justify every added component in both the first proposal and any replacement.
7. Do this before user objections. Fix all comparable issues together.

## Practical boundary

Start with the same Cloud conversation when that meets the goal. A dated report that needs cross-chat recovery is a valid reason to consider a report checkpoint. A separate [access and identity review](06-cloud-access.md) and [origin review](10-cloud-origin.md) explain what was actually tested.
