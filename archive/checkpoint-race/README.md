# Protecting a report checkpoint from an older chat

This isolated experiment tests how to prevent stale publication. Two independent versioned stores represent Drive and Notion. A third local SQLite file records which version is current. The only commit point is a conditional update of that authority. No real report data, connector, project state or working profile was used for the writes.

## Outcome

The original race is reproducible. Both writers read the same old value. The newer writer published and read back its change. The delayed writer then updated the same field and also passed its own readback. The final field pointed backwards. A check before sending and a read after sending left the race open.

| Trial | Observed result |
|---|---|
| Different chat after handoff | No stale version reached either mock |
| Writer A, then B, then A again | The original A draft remained invalid. A freshly based A draft succeeded |
| Eight separate processes at the same revision | One reserved the base, seven were refused. One version was added |
| Six dispatchers for the same operation | One Drive document and one Notion history record |
| Interrupted between stores | The previous version stayed current. Restart completed the pending operation |
| Lost acknowledgments | Recovery used the existing operation and checked both stores before proceeding |
| Unknown delivery with no matching record | The system stayed pending and did not resend. Delayed original delivery enabled recovery |
| Old Notion event arriving last | The newer version stayed current. Duplicate evidence blocked the next checkout |
| Two other report scopes and a different workspace | All three proceeded while the first scope was pending |
| Unrestricted direct access to the authority | A bypass rolled the current version back |
| Reworded old information with a valid new base | Accepted. Version checks cannot establish whether a factual assertion is current |

[29 local scenarios](results/scenarios.json) include intentionally unsafe controls. [Ten runs](results/repeats.json) produced matching outcomes. The concurrency barrier is after all contenders read the original version. Counts are regression results for imposed schedules, not reliability estimates.

## Two-chat test

The existing Stage 0-4 harness started a temporary Codex app server, a scripted model on loopback and an isolated stdio MCP adapter. It created two distinct ephemeral threads. The test driver simulated user appointments and issued drafts. PreToolUse provided a session ID. The adapter compared it with the original draft binding and the authority. The model supplied only the operation name. The temporary transport is for trusted inputs. It does not establish a production identity or credential boundary.

[Seven calls in order](results/chats.json) include two successful saves and five refusals. The old draft remained blocked even when its first chat regained the writer role. The two-chat calls were interleaved by the driver. Actual simultaneous execution was tested separately with processes and threads. The checks inspected stored versions and outcomes independently of the scripted model reply.

## Protocol tested

1. Identify a report by workspace, ID and period. The current record holds the appointed chat, an assignment generation, the base version, an ordered history and at most one pending save.
2. On checkout verify both stores. Bind this base and writer generation to the draft. Never refresh the base automatically on a failed write. Keep the conflicting local work for a deliberate comparison.
3. Before any remote effect, reserve one operation with its content fingerprint by comparing and updating the revision in the same statement. Reject the old generation even if the same chat becomes the writer again. The test also rejects exact copies of earlier content under a new ID. An intentional rollback would require its own explicit policy.
4. Save a new Drive version, read it back, append a version-specific Notion record and verify both. Advance the authoritative pointer only by checking the revision again. Pending records are excluded from the current view. An old arrival cannot become current by arriving last. Existing versions are not edited.
5. On uncertain delivery, keep the pending marker and refuse further writes or handoffs for that scope. Check the original operation and exact content. Do not retry merely because a lookup returned nothing. An unresolved save can stall this one report indefinitely. A real operator recovery path must verify cancellation or completion first.
6. Handoff requires a confirmed release, a separate user appointment and a new checkout. Other workspaces, IDs and periods remain independent.

## Boundaries for a real deployment

This design changes how the current version is selected. An ordinary mutable Notion field still has the original risk. Use one stable link to the authoritative version selector and append history by operation ID. Readers must follow the committed version and verify its content. This would require a separately approved change to the report protocol and any Cloud reader. The SQLite database is a stand-in. Separate local copies on multiple computers would not coordinate.

The [Notion Update page parameters](https://developers.notion.com/reference/patch-page) do not document a required prior revision for a page property write. The documented page lock concerns the app UI. A possible prototype for a shared authority is a dedicated Google document updated with [requiredRevisionId](https://developers.google.com/workspace/docs/api/reference/rest/v1/documents/batchUpdate#writecontrol). That option rejects stale writes to that document. It cannot atomically update a separate Notion record. The [revision ID](https://developers.google.com/workspace/docs/api/reference/rest/v1/documents#Document) is opaque, specific to a user and guaranteed valid for only 24 hours. Keep a separate application version and check it on renewal. Use a single trusted writer identity. Whether the production connectors preserve this behavior was not tested.

For a real guarantee all writers, including desktop, terminal, cloud and delayed jobs, must use the same protected authority. Only the trusted writer may change the head. No other client may directly overwrite a published version. The local harness deliberately permits bypass to show that risk. It assumes an honest draft origin, a durable authority, intact history, no malicious file edits and no undocumented connector retries. It does not provide a distributed transaction, offline conflict resolution or a guarantee against reintroducing outdated content in a legitimate fresh edit. The proof of concept stores only small synthetic records and scans full history. A production design must bound history scans and protect credentials, identifiers and draft contents.

## Reproduction

Use an empty scratch path and keep assertions enabled. The first run uses only local Python and SQLite. The optional second command requires macOS, the same local CLI and adjacent harness, the app server sandbox and loopback. It creates a temporary profile and removes it after the run. Neither command starts the real report project.

```sh
src="$PWD"
scratch="$(mktemp -d /private/tmp/versions.XXXXXXXX)"
cd "$scratch"
/usr/bin/python3 -B "$src/experiment.py" scenarios.json
/usr/bin/python3 -I -B "$src/run_chats.py"
```

[Coordinator](coordinator.py) · [Test cases](experiment.py) · [Two-chat driver](chats.py) · [Mock adapter](adapter.py) · [Disposable launcher](run_chats.py)
