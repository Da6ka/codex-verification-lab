# Context

I was revising the full and short Markdown drafts of a GitHub issue for openai/codex. The issue described how Codex skipped 12 recruiting conversations and how a later review approved those exclusions. Dasha was reviewing the wording and examples before publication.

I made these edits in a Codex Desktop side conversation using GPT-6.2 Sol with medium reasoning effort. Both drafts were local Markdown files. The issue was still unpublished.

# Mistake

The short GitHub issue draft omitted all nine examples from the appendix. I treated that omission as approved, even though Dasha had approved only specific cuts and moving the synthetic tests to a repository link. When Dasha asked when she had approved removing the examples, I answered the question and left the short draft as it was. She had to ask again before I restored the examples.

# Lessons learned

- Apply approval only to the material it covers. When shortening a draft, compare it with the latest agreed version and check each substantive deletion against the requested edits.
- Preserve agreed examples when splitting a draft into versions. If length is the concern, put the examples in a collapsible appendix.
- When a user flags an out-of-scope deletion, check the last agreed version and restore the missing content in the same turn if the request authorizes it. Ask a focused question if the content to restore is unclear.
