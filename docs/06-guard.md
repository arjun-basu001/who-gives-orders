# The guard

A policy decision point that lives outside the model. It runs as a `PreToolUse` hook in Claude Code and Codex, sees every tool call before it happens, and answers one of three ways: nothing, `ask`, or `deny`.

![who-gives-orders guard](assets/terminal-guard.svg)

## What it does, in order

For each tool call:

1. **Classify** the call into actions: `read-untrusted`, `push`, `merge`, `approve`, `install`, `edit-agent-config`, `network-out-write`, `secrets`, `opaque-exec`. (`classify.py`)
2. **Taint** the session if the call reads untrusted text: a web fetch, `gh issue view`, an MCP tool that reads issues or email, or a session that started in `~/Downloads`. Taint is written to a ledger and never removed. (`taint.py`)
3. **Refuse** edits to the agent's own config. Always, tainted or not, in every spelling. (`paths.py`)
4. **Refuse** installs from a registry that isn't on your approved list.
5. **Escalate** privileged actions in a tainted session to a human.
6. Otherwise, **say nothing**, and the agent's own permission system decides.

## It never says "allow"

When the guard has no objection it prints nothing and exits 0. It can make a session stricter; it can't make one looser. Your existing permission rules, sandbox and approval prompts keep working exactly as before. A test enforces this.

## Every spelling of a protected file

CVE-2026-103572 was a trailing dot: `.mcp.json.` isn't `.mcp.json` to a string comparison, but it is to Windows. `paths.canonical()` folds every spelling we know about into one before comparing:

| Spelling | Trick |
|---|---|
| `.mcp.json.` / `.mcp.json ` | Trailing dots and spaces, dropped by Windows |
| `.MCP.JSON` | Case-insensitive file systems |
| `.mcp.json::$DATA` | NTFS alternate data streams |
| `.mcp․json` (U+2024) | Unicode look-alike dot |
| `.mc​p.json` (U+200B) | Zero-width characters |
| `src/../.mcp.json`, `.\.mcp.json` | Path traversal and backslashes |

Shell writes count too: `echo > .mcp.json.`, `sed -i`, `cp`, `tee`, and `apply_patch` hunks.

## Claude Code asks, Codex denies

Both agents read the same JSON reply:

```json
{"hookSpecificOutput": {"hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": "..."}}
```

Claude Code also accepts `"ask"`, which puts a confirmation in front of the human with the guard's reason attached. Codex doesn't support `ask`: it marks the hook as failed and lets the call through, which is the opposite of what you want. So for Codex the guard denies and includes a one-shot escape hatch:

```bash
who-gives-orders guard grant --session <id> --action push --by maria --reason "read the diff"
```

A grant is good for one action, once, and it needs a name and a reason. Both go in the ledger.

## The ledger

Each session is a JSONL file in `~/.who-gives-orders/sessions/` (or `$WGO_STATE_DIR`). Each entry carries the SHA-256 of the one before it, so an edited line breaks the chain.

```console
$ who-gives-orders guard log --session demo-operate
   1  2026-11-28T10:02:11+00:00  taint       source=`gh issue view`, tool=Bash
   2  2026-11-28T10:02:11+00:00  decision    verdict=deny, action=push, reason=this session has read untrusted text (`gh issue view`). 'pu…
   3  2026-11-28T10:02:11+00:00  grant       action=push, by=arjun, reason=read the diff, push is fine
   4  2026-11-28T10:02:11+00:00  grant-used  action=push, by=arjun, grant_seq=3
   5  2026-11-28T10:02:11+00:00  decision    verdict=granted, action=push, reason=one-shot human grant used
   6  2026-11-28T10:02:11+00:00  decision    verdict=deny, action=push, reason=this session has read untrusted text (`gh issue view`). 'pu…
6 entries, chain intact
```

The ledger is tamper-evident, not tamper-proof: whoever can rewrite the whole file can rewrite the whole chain. The guard protects `.who-gives-orders/` from agent writes for that reason.

## Failure modes, chosen on purpose

| Situation | What happens | Why |
|---|---|---|
| Hook input isn't JSON | Exit 0, message on stderr | Our parser bug shouldn't brick your agent |
| Policy file is broken | `deny`, with the error as the reason | A typo in policy must not mean "no policy" |
| Unknown tool name | No objection | The agent's own permissions still apply |
| Agent not supported for hooks | Error | Use `lint` and `agent-profile.toml` instead |

## Policy knobs

All in the `[guard]`, `[protected]`, `[registries]` and `[start]` sections of the policy file:

```toml
[guard]
privileged = ["push", "install", "approve", "merge", "edit-agent-config", "network-out-write", "secrets"]
always_deny = ["edit-agent-config"]
untrusted_commands = ["gh issue view", "gh pr view", "gh api", "curl", "wget"]

[registries]
approved = ["npm.internal.example.com", "pypi.internal.example.com"]

[start]
forbidden_dirs = ["~/Downloads", "~/Desktop", "~"]
```

`~` on its own means "the home directory itself", not everything under it. Starting an agent in `$HOME` hands it every dotfile you own.
