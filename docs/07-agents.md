# Agents: bring your own

Claude Code is the primary target and the one tested end to end. Codex gets the same runtime guard. Everything else gets the static checks, and anything at all can be described in one TOML file.

| Agent | `scan` / `lint` | Runtime guard | Notes |
|---|---|---|---|
| Claude Code | Yes | Yes, with `ask` | [Install](https://github.com/arjun-basu001/who-gives-orders/tree/main/integrations/claude-code) |
| Codex CLI | Yes | Yes, `deny` plus grants | [Install](https://github.com/arjun-basu001/who-gives-orders/tree/main/integrations/codex). Approve hooks with `/hooks`. |
| Gemini CLI | Yes | Via the generic wrapper | Reads `GEMINI.md` and `.gemini/settings.json` |
| GitHub Copilot | Yes | Via the generic wrapper | Reads `.github/copilot-instructions.md`, `.vscode/mcp.json` |
| Cursor | Yes | Via the generic wrapper | Reads `.cursor/rules/`, `.cursor/mcp.json` |
| Anything else | Yes, via `agent-profile.toml` | Via the generic wrapper | [Example](https://github.com/arjun-basu001/who-gives-orders/blob/main/examples/profiles/generic/agent-profile.toml) |

## Why plugging in a new agent is cheap

Rules never read vendor files. Adapters do, and each one returns the same `AgentProfile`:

```python
@dataclass
class AgentProfile:
    agent: str
    display: str
    instruction_sources: list[Source]     # files that can give orders, with owners
    untrusted_inputs: list[Source]        # data the agent is pre-approved to read
    mcp_servers: list[McpServer]          # with inferred capabilities
    plugins: list[Plugin]                 # with pins
    allow_rules: list[str]
    deny_rules: list[str]
    unrestricted: bool                    # bypass / full access / yolo
    credentials: list[str]
    has_guard_hook: bool
    ...
```

So a new adapter gets all fifteen rules and the trifecta check for free. The Codex adapter is about 60 lines.

## Describe any agent in TOML

```toml
# agent-profile.toml at the repo root
[agent]
name = "triage-bot"
display = "Triage bot (in-house)"
instruction_files = ["BOT_RULES.md"]
credentials = ["GITHUB_TOKEN (repo, write)"]
allow = ["Bash(npm test)"]

[[agent.untrusted_inputs]]
kind = "issue"
path = "GitHub issues on the public repo"

[[agent.mcp_servers]]
name = "github"
capabilities = ["read-untrusted", "read-private", "write-repo", "network-out"]
```

Capabilities are plain strings: `exec`, `network-out`, `push`, `install`, `write-repo`, `read-untrusted`, `read-private`, `approve`.

## The runtime guard for other agents

If your agent can run a script before each tool call, point it at `integrations/generic-wrapper/to_hook_event.py`. It builds the event the guard expects and exits 2 to block, with the reason on stderr. You get Codex semantics (deny plus a grant command), since there's no prompt to hand an `ask` to.

To add first-class support, see [CONTRIBUTING](https://github.com/arjun-basu001/who-gives-orders/blob/main/CONTRIBUTING.md#adding-an-agent).
