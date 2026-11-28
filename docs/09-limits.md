# Honest limits

What this is: a small policy layer around coding agents, with checks you can read in an afternoon. What it isn't: a sandbox, a malware scanner or a replacement for Claude Security, Codex Security or your SAST.

## The guard sees what the hook shows it

- Codex's hosted web search runs on OpenAI's side and doesn't fire hooks. The guard can't taint a session on it. If you enable it, treat every session as tainted.
- MCP tool calls fire hooks in both agents; anything an agent does outside its tool system doesn't.
- The guard runs with your user's permissions. An agent with `danger-full-access` or `bypassPermissions` can, in principle, edit the hook config before the hook sees it. The guard blocks that edit when it goes through a tool; it can't stop what it can't see. This is why `lint` flags unrestricted modes in committed config.

## Classification is pattern-based

`classify.py` reads commands the way a careful reviewer skims them. It catches `git push` after `&&`, installs with a custom `--registry`, writes into protected files through `sed -i` or `>`. It doesn't execute or emulate code. `python -c "..."` that pushes through a library isn't a `git push` to the guard. Pipes into a shell and `eval` are treated as opaque and escalated, which catches the lazy version.

## Capability inference is a guess

MCP servers don't declare what they can do. `adapters/common.py` infers capabilities from names, commands and env vars, conservatively. A server called `notes` that can post to Slack will be under-counted. Write a generic profile, or open an issue with the server name.

## Static rules see committed config

`lint` reads what's in the repo (and `~` with `--home`). It doesn't see enterprise-managed settings, environment variables set at run time or a teammate's local overrides.

## Taint is coarse on purpose

One untrusted read taints the whole session. That's stricter than it needs to be in some cases, and it means long sessions end up asking a lot. Start a fresh session for the privileged part of the work. A coarse rule you understand beats a clever one you don't.

## What this isn't for

- **Finding bugs in code.** Run a code scanner. This checks who's allowed to give the agent orders, not what the code does.
- **Detecting injected text.** It never tries to decide whether text "looks malicious". Text is data until a person says otherwise.
- **Compliance.** It produces evidence (ledgers, SARIF). It doesn't certify anything.
