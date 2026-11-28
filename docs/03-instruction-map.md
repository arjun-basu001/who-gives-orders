# The instruction map

The question from the article, answered for one repo: **which text can give your agents orders?**

![who-gives-orders scan](assets/terminal-scan.svg)

Everything an agent reads lands in one of three buckets.

| Bucket | Meaning | What to do |
|---|---|---|
| **owned** | Meant to give orders, and a CODEOWNERS entry means changes get reviewed | Nothing. This is the goal. |
| **unowned** | Gives orders, and nobody has to review a change to it | Add a CODEOWNERS line and require code-owner review |
| **data** | Read by the agent, must never give orders | Keep it away from tools that can push, install or send |

Two kinds of "unowned" deserve different reactions. A `CLAUDE.md` your team wrote but never put in CODEOWNERS is a process gap. An `AGENTS.md` that arrived inside `vendor/` is somebody else's instructions running in your agent's head, and the fix is to delete it or exclude the directory.

## What it reads

| Agent | Instruction files | Config |
|---|---|---|
| Claude Code | `CLAUDE.md` (any directory), `.claude/rules/*.md` | `.claude/settings*.json`, `.mcp.json` |
| Codex CLI | `AGENTS.md`, `AGENTS.override.md` | `.codex/config.toml`, `.codex/hooks.json` |
| Gemini CLI | `GEMINI.md` (or `context.fileName`) | `.gemini/settings.json` |
| GitHub Copilot | `.github/copilot-instructions.md`, `.github/instructions/**/*.instructions.md` | `.vscode/mcp.json`, `.mcp.json` |
| Cursor | `.cursor/rules/*.mdc` | `.cursor/mcp.json` |
| Anything else | whatever you list in `agent-profile.toml` | same file |

Agents also read each other's files: Copilot and Cursor both read `AGENTS.md` and `CLAUDE.md`. When an agent's config is in the repo, the map lists every file that agent will read, including files written for other agents.

Directories that hold fixtures rather than live config can opt out with an empty `.who-gives-orders-ignore` file. This repo uses one for `examples/` and `tests/`.

## JSON, for your own tooling

```bash
who-gives-orders scan --format json | jq '.[] | select(.trust != "instruction")'
```
