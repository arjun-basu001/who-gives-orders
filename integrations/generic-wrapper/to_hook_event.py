#!/usr/bin/env python3
"""Turn any agent's "about to run a tool" callback into the event the guard reads.

Use this when your agent can call a script before it runs a tool but doesn't speak the
Claude Code / Codex hook format. Exit code 2 means "block"; the reason is on stderr.

    to_hook_event.py --session "$ID" --cwd "$PWD" --tool Bash --input '{"command": "git push"}'
"""

import argparse
import json
import subprocess
import sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True)
    ap.add_argument("--cwd", required=True)
    ap.add_argument("--tool", required=True, help="Bash, Write, Edit, WebFetch, mcp__server__tool, ...")
    ap.add_argument("--input", default="{}", help="tool input as JSON")
    a = ap.parse_args()
    event = {"session_id": a.session, "cwd": a.cwd, "hook_event_name": "PreToolUse",
             "tool_name": a.tool, "tool_input": json.loads(a.input)}
    # Codex mode: no "ask", so anything the guard objects to is a block plus a grant command.
    res = subprocess.run(["who-gives-orders", "guard", "hook", "--agent", "codex"],
                         input=json.dumps(event), capture_output=True, text=True, check=False)
    if not res.stdout.strip():
        return 0
    reply = json.loads(res.stdout)["hookSpecificOutput"]
    print(reply["permissionDecisionReason"], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
