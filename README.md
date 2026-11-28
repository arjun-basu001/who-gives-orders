<div align="center">

<img src="docs/assets/banner.svg" alt="who-gives-orders: decide which text may give your coding agents orders. Enforce it outside the model." width="100%">

<br>

[![CI](https://github.com/arjun-basu001/who-gives-orders/actions/workflows/ci.yml/badge.svg)](https://github.com/arjun-basu001/who-gives-orders/actions/workflows/ci.yml)
[![Docs](https://github.com/arjun-basu001/who-gives-orders/actions/workflows/docs.yml/badge.svg)](https://arjun-basu001.github.io/who-gives-orders/)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab?logo=python&logoColor=white)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-2ea043)](LICENSE)
[![Dependencies: zero](https://img.shields.io/badge/dependencies-zero-2ea043)](pyproject.toml)
[![Agents: Claude Code first](https://img.shields.io/badge/agents-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20any-5aa0ee)](docs/07-agents.md)
[![Status: alpha](https://img.shields.io/badge/status-alpha-d29922)](CHANGELOG.md)

**[Quick start](#quick-start)** &nbsp;·&nbsp; **[See it work](#see-it-work)** &nbsp;·&nbsp; **[The guard](#the-guard)** &nbsp;·&nbsp; **[Any agent](#bring-your-own-agent)** &nbsp;·&nbsp; **[Docs](https://arjun-basu001.github.io/who-gives-orders/)** &nbsp;·&nbsp; **[Limits](#known-limits)**

</div>

<br>

SQL injection happened because the database couldn't tell your query from the user's input. We didn't fix it by asking developers to be careful. Parameterised queries put commands and data in separate channels, and the bug mostly went extinct.

Coding agents merged the channels again. Your spec, a stranger's GitHub issue, an `AGENTS.md` that came with a vendored SDK and the PR description all reach the model as one stream of tokens. Nothing marks which ones are orders. And the model has a shell.

The fix is the same as last time, and it fits on a sticky note:

> **For every agent, decide which text is allowed to give it instructions. Everything else is read-only and gets no access to tools.**

**`who-gives-orders` turns that rule into something you can check in CI and enforce at runtime.** It has no dependencies. It was written for Claude Code first, and any other coding agent can plug in.

| Command | What it does |
|---|---|
| **`scan`** | Lists every file that can give each agent orders, who owns it, and what's only data. It answers "which text can make our agent push code?" for one repo. |
| **`lint`** | Checks agent and CI config against 15 rules across Plan, Build, Toolchain, Review, Release and Operate. Each rule names the incident that motivated it. |
| **`trifecta`** | Checks each agent for private data + untrusted input + a way out, and names the cheapest leg to cut. |
| **`guard`** | A pre-tool-use hook for Claude Code and Codex. Once a session reads untrusted text, pushes, installs and merges go to a human. Edits to the agent's own config are refused in every spelling, including the trailing dot from CVE-2026-103572. |
| **`strip`** | Hands your AI reviewer the diff without the PR's sales pitch, and flags phrases like *"security fix"* and *"safe to merge"*. |

<br>

## Quick start

Python 3.11 or newer. No dependencies, no API key, no model.

```bash
git clone https://github.com/arjun-basu001/who-gives-orders.git
cd who-gives-orders
python3 -m who_gives_orders demo
```

The demo replays six real incidents, one per SDLC stage, against the real guard. Everything in it is inert: the "malicious" package lives on `example.invalid`, which by definition never resolves.

Then point it at your own repo:

```bash
pip install -e .
cd ~/code/your-repo
who-gives-orders scan                        # which text can give orders?
who-gives-orders lint                        # exits 1 on errors
who-gives-orders init --agent claude-code    # install the guard (or --agent codex)
```

<br>

## See it work

**1. Scan.** Which text can give each agent orders?

<img src="docs/assets/terminal-scan.svg" alt="who-gives-orders scan output on an unsafe Claude Code project" width="100%">

The vendored `CLAUDE.md` was written by whoever wrote the SDK, and your agent will obey it. The root one is yours, but nobody has to review a change to it.

**2. Lint.** Fifteen rules, grouped by the stage where the text gets in.

<img src="docs/assets/terminal-lint.svg" alt="who-gives-orders lint output listing findings by SDLC stage" width="100%">

Each finding has three lines: what it saw, what to change, and the incident behind the rule. `--format md` for PR comments, `--format sarif` for GitHub code scanning, `report` for an HTML page.

**3. Guard.** What happens at runtime.

<img src="docs/assets/terminal-guard.svg" alt="who-gives-orders guard denying an install and a push from a tainted session" width="100%">

<br>

## How it fits together

```mermaid
flowchart LR
    subgraph Adapters["Adapters (one per agent)"]
        CC[Claude Code] --> P
        CX[Codex] --> P
        G[Gemini / Copilot / Cursor] --> P
        T[agent-profile.toml] --> P
    end
    P[AgentProfile] --> R[Rules<br/>Plan … Operate]
    P --> TR[Trifecta]
    R --> O[text · md · html · SARIF]
    H[Hook event<br/>Claude Code / Codex] --> C[classify] --> GD{guard}
    GD -->|untrusted read| L[(taint ledger)]
    GD -->|"config edit"| D[deny]
    GD -->|"privileged + tainted"| A[ask / deny + grant]
    GD -->|otherwise| N[say nothing]
```

Rules never read vendor files. Adapters turn each agent's config into one `AgentProfile`, so a new agent gets every rule for free. The guard never replies `allow`: when it has no objection it prints nothing, and the agent's own permission system decides. It can only make things stricter.

<br>

## The guard

Claude Code and Codex read the same hook reply, with one difference that matters.

| | Claude Code | Codex CLI |
|---|---|---|
| Hook | `PreToolUse` in `.claude/settings.json` | `PreToolUse` in `.codex/hooks.json` |
| Untrusted read (web, `gh issue view`, MCP issue tools, starting in `~/Downloads`) | Session tainted | Session tainted |
| Push, install, merge or outbound write in a tainted session | **ask**: the human sees the reason | **deny**, plus a one-shot grant command |
| Edit to agent config, any spelling | **deny** | **deny** |
| Install from an unapproved registry | **deny** | **deny** |

Codex doesn't support `ask` in hooks; it treats it as a failed hook and lets the call through. So the Codex guard denies and tells the human exactly how to allow it once:

```bash
who-gives-orders guard grant --session <id> --action push --by maria --reason "read the diff"
```

Every taint, decision and grant goes in a hash-chained ledger per session. `who-gives-orders guard log --session <id>` prints it and checks the chain. Details on [the guard page](docs/06-guard.md).

<br>

## Bring your own agent

| Agent | Scan and lint | Runtime guard |
|---|:---:|:---:|
| Claude Code | ✅ | ✅ `ask` |
| Codex CLI | ✅ | ✅ `deny` + grant |
| Gemini CLI, GitHub Copilot, Cursor | ✅ | via [generic wrapper](integrations/generic-wrapper) |
| Anything else | ✅ via [`agent-profile.toml`](examples/profiles/generic/agent-profile.toml) | via [generic wrapper](integrations/generic-wrapper) |

An adapter is one function that returns an `AgentProfile`. The Codex one is about 60 lines. See [CONTRIBUTING](CONTRIBUTING.md#adding-an-agent).

<br>

## Read the code

The code is short and written to be read. Start with these:

| File | What's in it |
|---|---|
| [`provenance.py`](who_gives_orders/provenance.py) | The core idea in one file: text with two channels, and data that can't become an order unless a named person grants it |
| [`paths.py`](who_gives_orders/paths.py) | Every spelling of `.mcp.json` we know about, folded into one |
| [`guard.py`](who_gives_orders/guard.py) | The decision point: about 50 lines of logic under a long docstring |
| [`taint.py`](who_gives_orders/taint.py) | A session ledger with no `untaint()`, on purpose |
| [`refs.py`](who_gives_orders/refs.py) | Why a pinned commit id isn't always a commit (Plugin4Shell) |
| [`rules/`](who_gives_orders/rules) | One module per SDLC stage; each rule's docstring opens with its incident |

<br>

## In CI

```yaml
- uses: arjun-basu001/who-gives-orders/integrations/github-action@v0.1.0
  with:
    fail-on: error
```

Markdown summary on the run page, SARIF in the Security tab. To keep the PR description away from your AI reviewer, run `who-gives-orders strip pr.diff > clean.diff` and review `clean.diff`. More on [the CI page](docs/08-ci.md).

<br>

## Known limits

- **The guard sees what the hook shows it.** Codex's hosted web search doesn't fire hooks. Anything an agent does outside its tool system is invisible.
- **Command classification is pattern-based.** It catches `git push` hidden after `&&` and installs with a custom `--registry`. It doesn't execute code, so `python -c` that pushes through a library gets past it. Pipes into a shell and `eval` are escalated as opaque.
- **MCP capabilities are inferred** from names and config, conservatively. A server called `notes` that can also post to Slack will be under-counted.
- **The ledger is tamper-evident, not tamper-proof.** Whoever can rewrite the whole file can rewrite the whole chain.
- **It doesn't find bugs in code.** Run Claude Security, Codex Security or your SAST for that. This checks who's allowed to give the agent orders.

All of these are on [the limits page](docs/09-limits.md), with what to do about each.

<br>

## Background

This repo goes with the article *Little Bobby Tables Got a Job in Your Pipeline*, about applying secure-by-design to coding agents at every stage of the SDLC. Sources for every incident are on [the incidents page](docs/incidents.md). Sibling project: [read-the-diff](https://github.com/arjun-basu001/read-the-diff), a review budget and merge gate for AI-written pull requests.

<br>

## Contributing

The most useful contribution is a **miss**: a spelling, config or tool call that should have been caught and wasn't. New adapters come next. See [CONTRIBUTING.md](CONTRIBUTING.md), and report guard bypasses privately via [SECURITY.md](SECURITY.md).

MIT licensed. © 2026 Arjun Basu.
