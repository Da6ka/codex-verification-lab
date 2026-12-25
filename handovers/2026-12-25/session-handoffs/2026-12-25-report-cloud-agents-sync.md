# Global AGENTS.md and report-cloud synchronization | 2026-12-25

## Goal

Keep shared instructions consistent across Mac and report-cloud when wording changes. Preserve Cloud reporting safeguards and keep private or machine-specific material local.

## Done

Compared the live global instructions, the Mac exporter, the pending local revision and the report-cloud branch. The exporter selects 17 exact line openings. Each must match one line. Rewording an opening can stop preparation. A multiline continuation or a new adjacent rule can be omitted silently.

The published AGENTS.md line 74 asks for gaps and what would verify them. The pending copy updates lines 70 and 74 and drops that reminder without importing global line 59. The same candidate also changes hookify-runner.js. Review the full diff before any approval.

Both shortening drafts keep Confirmed, Contradicted and Unconfirmed. The earlier draft changes "check each requested" to "check every requested", breaking the old selector. The later draft preserves "each". Both shorten "Mark each claim or separately checked part" to "Mark each claim or part". The earlier recommendation to add the longer prefix is withdrawn.

## Current state

Dasha proposed sharing the global file except Mac-only rules. The recommendation is to separate shared, Mac-only and Cloud-only content. This remains a proposal. No settings, report data, scripts or repositories were changed in this review. A repository check does not establish what a running Cloud task loaded.

Prioritize evidence and reporting rules from global lines 58-68. Preserve claim-level uncertainty and missing evidence, distinguish premises from verified facts, attribute decisions, and compare revisions with the latest agreed draft. Review delegation consent, approvals and live Notion edit safeguards. Keep the existing Cloud-specific approval and checkpoint protections.

The Friday skill already covers much of the weekly pipeline. The separate recruiting analytics guidance also covers cross-channel outreach. Verify coverage, include eligible nonresponders, deduplicate, record exclusions, distinguish the first outbound channel from the profile source, and verify responses separately from interest in the original role. Withhold an overall rate when its denominator or numerator is unresolved.

## Open questions

How should unclassified additions be flagged before publication? Which referenced guides, tools and agent roles are available in the target environment? Bulk Huntflow requests must remain sequential. Private working context and anonymized checkpoints have different scopes. Retain the single-writer rule and never copy personal records into Git.

## Next steps

If implementation is requested, recheck both live versions, generate a preview, and compare the meaning of every shared rule. Test rewording, multiline edits, new rules, missing dependencies and accidental private content. Preserve project-only instructions. Require approval for the exact revision before publication and verify the loaded Cloud instructions separately.

## Files/links

- Global source: `~/.codex/AGENTS.md`, especially lines 20, 26-31, 40, 46 and 58-68.
- Analytics source: `~/.codex/references/recruiting.md`, lines 52-58.
- Exporter: `~/.local/share/report-cloud/report-mac.py`, lines 68-89, 157-187, 204-216 and 265-305.
- [Project instructions](https://github.com/Da6ka/report-cloud/blob/report-cloud/AGENTS.md)
- [Cloud reader constraints](https://github.com/Da6ka/report-cloud/blob/report-cloud/.agents/skills/hr-weekly-report/references/reader.md)
- [Friday reporting](https://github.com/Da6ka/report-cloud/blob/report-cloud/.agents/skills/hr-weekly-report/SKILL.md)
- [Checkpoint protocol](https://github.com/Da6ka/report-cloud/blob/report-cloud/report_sync/PROTOCOL.md)
