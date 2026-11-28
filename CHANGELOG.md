# Changelog

## Unreleased

## 0.1.0 (2026-11-28)

First release.

- `scan`: the instruction map. Which files can give each agent orders, who owns them, and what's only data.
- `lint`: 15 rules across the six SDLC stages, each tied to a named incident. Text, Markdown, HTML, JSON and SARIF output.
- `trifecta`: Simon Willison's lethal trifecta as a check, with the cheapest leg to cut.
- `guard`: a `PreToolUse` hook for Claude Code and Codex. Taints a session on untrusted reads, sends privileged actions to a human, refuses edits to the agent's own config in every spelling, and refuses installs from unapproved registries. Hash-chained session ledger with one-shot grants.
- `strip`: reduces a PR to its diff and flags framing like "security fix" and "safe to merge".
- `pin check`: catches plugin pins a branch can shadow.
- Adapters for Claude Code, Codex CLI, Gemini CLI, GitHub Copilot, Cursor and a generic `agent-profile.toml`.
- `demo`: six real incidents, replayed with inert stand-ins.
