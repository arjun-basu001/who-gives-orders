# Codex CLI

Codex runs `PreToolUse` hooks for shell commands, `apply_patch` edits, MCP tools and local functions.
It reads the same JSON reply as Claude Code, with one difference that matters here: Codex does not
support `ask`. It treats `ask` as a failed hook and lets the call through.

So for Codex the guard says `deny` and puts the escape hatch in the reason:

```text
this session has read untrusted text (`gh issue view`). 'push' now needs a human.
To allow it once: who-gives-orders guard grant --session <id> --action push --by <you> --reason <why>
```

A grant is good for one action, once, and goes in the session ledger with your name on it.

## Install

```bash
pipx install git+https://github.com/arjun-basu001/who-gives-orders
who-gives-orders init --agent codex       # writes .codex/hooks.json
```

Then open Codex in the project and approve the hook with `/hooks`. Codex only loads project hooks
for projects you've marked as trusted, which is the right default and also the most common reason
"the guard isn't doing anything".

## Known gaps

- Hosted web search runs on OpenAI's side and does not fire hooks. The guard can't see it, so it can't
  taint the session on it. If you enable web search, assume every session is tainted and set
  `approval_policy = "on-request"`.
- `danger-full-access` with `approval_policy = "never"` still runs hooks, but a hook is one layer.
  `who-gives-orders lint` flags that combination in committed config.
