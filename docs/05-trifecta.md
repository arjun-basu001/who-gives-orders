# The lethal trifecta

Simon Willison's rule, June 2025: an agent that has

1. access to **private data**,
2. exposure to **untrusted content**, and
3. a **way out** (it can send data somewhere)

can be talked into leaking. Remove any one leg and that attack stops working.

Invariant Labs' GitHub MCP case was all three in one session: a token that could read private repos, a public issue, and the ability to open a public pull request.

```console
$ who-gives-orders trifecta examples/profiles/codex-unsafe
Codex CLI: LETHAL
  ● private data credential: GITHUB_PERSONAL_ACCESS_TOKEN via mcp:github, mcp:github reads private data, unrestricted mode (sandbox_mode=danger-full-access, approval_policy=never) can read anything the user can
  ● untrusted content unowned instruction file: AGENTS.md, mcp:github reads untrusted content, mcp:browser reads untrusted content
  ● a way out  mcp:github can send or publish, mcp:browser can send or publish, unrestricted mode (sandbox_mode=danger-full-access, approval_policy=never) allows any network call
  cheapest cut: private data
```

## How it decides

`trifecta.assess()` reads a normalised `AgentProfile`, so it works the same for every agent:

- **Private data:** credentials (anything token-shaped in config or MCP env), MCP servers that read private sources.
- **Untrusted content:** pre-approved web access, MCP servers that read issues, comments, email or the web, and unowned instruction files.
- **A way out:** write credentials, MCP servers that can publish, pre-approved network or push commands, unrestricted modes.

Each leg lists *why* it's present. The **cheapest cut** is the leg with the fewest reasons, because the leg you'll actually remove is the one that costs least to remove.

## What it refuses to do

Call a session safe because one leg is "probably fine". A leg is present or it isn't. If you disagree with a reason, change the config so the reason goes away; that's the point.

## Static versus runtime

`trifecta` looks at what an agent *could* do from its config. The [guard](06-guard.md) looks at what a session *has* done: once it reads untrusted text, the way-out leg needs a human. Use both. The static check tells you where to cut; the guard catches the sessions you didn't cut in time.
