---
hide:
  - navigation
---

# who-gives-orders

![who-gives-orders: decide which text may give your coding agents orders](assets/banner.svg)

SQL injection went extinct when parameterised queries split commands from data. Coding agents merged them again: your spec, a stranger's issue, a vendored `AGENTS.md` and the PR description all reach the model as one stream of tokens, and the model has a shell.

`who-gives-orders` is a small, dependency-free toolkit that puts the line back:

| | What it does |
|---|---|
| **scan** | Maps which files can give each agent orders, who owns them, and what's only data |
| **lint** | 15 rules across Plan, Build, Toolchain, Review, Release and Operate, each tied to a real incident |
| **trifecta** | Checks each agent for private data + untrusted input + a way out, and names the cheapest leg to cut |
| **guard** | A pre-tool-use hook for Claude Code and Codex: taints sessions on untrusted reads, sends privileged actions to a human, refuses edits to the agent's own config in every spelling |
| **strip** | Gives your AI reviewer the diff, not the PR's sales pitch |

```bash
git clone https://github.com/arjun-basu001/who-gives-orders.git && cd who-gives-orders
python3 -m who_gives_orders demo
```

[Quick start](02-quick-start.md){ .md-button .md-button--primary } [The idea](01-the-idea.md){ .md-button } [Rules](04-rules.md){ .md-button }

Built as the companion to the article *Little Bobby Tables Got a Job in Your Pipeline*. Claude Code first, any agent welcome.
