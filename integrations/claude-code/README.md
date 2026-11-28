# Claude Code

Claude Code runs a `PreToolUse` hook before every tool call and reads the hook's JSON reply.
The guard replies `ask` when a tainted session tries something privileged, so you get the normal
confirmation prompt with the reason attached. It replies `deny` for edits to the agent's own config.
When it has no objection it prints nothing, and Claude Code's own permission rules decide.

## Install

```bash
pipx install git+https://github.com/arjun-basu001/who-gives-orders
who-gives-orders init --agent claude-code
git add .claude/settings.json && git commit -m "Add who-gives-orders guard"
```

`init` merges the hook into `.claude/settings.json` and leaves everything else alone. Run it twice and
nothing changes. If you'd rather edit by hand, copy the `hooks` block from
[`settings.hooks.json`](settings.hooks.json). The `deny` rules there are a belt to go with the guard's braces;
the guard also catches the spellings plain rules miss (`.mcp.json.`, `.MCP.JSON`, look-alike dots).

## Check it

```bash
echo '{"session_id":"t","cwd":"'"$PWD"'","hook_event_name":"PreToolUse","tool_name":"Write","tool_input":{"file_path":".mcp.json."}}' \
  | who-gives-orders guard hook --agent claude-code
```

You should see `"permissionDecision": "deny"`.

## Where state lives

Each session gets a hash-chained ledger in `~/.who-gives-orders/sessions/<session_id>.jsonl`
(override with `WGO_STATE_DIR`). Read it with `who-gives-orders guard log --session <id>`.
