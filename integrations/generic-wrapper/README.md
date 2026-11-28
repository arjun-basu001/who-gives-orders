# Any other agent

Three levels of support, depending on what your agent can do.

**It has config files but no hooks** (Gemini CLI, Copilot and Cursor today, as far as this tool knows):
`who-gives-orders scan` and `lint` already read their instruction files and MCP config. You get the
static checks: trifecta, unowned instruction files, unauthenticated MCP, CI flags.

**It's in-house or not supported yet:** describe it in `agent-profile.toml` at the repo root
(see [`examples/profiles/generic`](../../examples/profiles/generic/agent-profile.toml)). Every rule
runs on it, because rules only ever see the normalised profile, never the vendor's files.

**It can call a script before each tool runs:** point that callback at
[`to_hook_event.py`](to_hook_event.py). It builds the event the guard expects and exits 2 to block.
You get the full runtime guard, with Codex semantics (deny plus a grant command), because there's no
human-in-the-loop prompt to hand an `ask` to.

Adding a first-class adapter is about 60 lines. See [CONTRIBUTING](../../CONTRIBUTING.md#adding-an-agent).
