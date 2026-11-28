# Security policy

## Supported versions

Alpha software. Fixes go into the latest minor version only.

| Version | Supported |
|---|---|
| 0.1.x | Yes |

## Reporting a vulnerability

Please don't open a public issue. Use GitHub's private reporting: the **Security** tab, then **Report a vulnerability**. Include what you found, how to reproduce it and what you think the impact is. This is a small volunteer project, so response times are best effort.

## What counts

- **Guard bypass.** A tool call the docs say the guard stops, which it doesn't: another spelling of a protected path, a shell construct `classify` misreads, a tainted session that gets a push through without a grant.
- **Taint laundering.** Any way to make a tainted session look clean.
- **Ledger forgery.** Editing a session ledger so `guard log` still reports the chain intact.
- **Unsafe handling of input.** The guard reads hook events and the linter reads repo config. In CI both can be attacker-controlled. Crashes that fail open, path traversal or code execution from crafted input are in scope.

## Known limits, not vulnerabilities

- The guard sees only what the agent's hook system shows it. Codex's hosted web search doesn't fire hooks. See [the limits page](docs/09-limits.md).
- Command classification is pattern-based. `python -c "..."` that pushes via a library isn't a `git push`. The guard treats pipes into a shell and `eval` as opaque and escalates them, but it doesn't execute or emulate code.
- The ledger is tamper-evident, not tamper-proof. Whoever can rewrite the whole file can rewrite the whole chain.

## Using it in CI

- Lint with the policy from the **base** branch, never one supplied by the PR.
- Never interpolate PR titles, bodies or comments into a shell step or an agent prompt. Pass the diff.
- Pin this action to a full commit id. `who-gives-orders pin check` will tell you why.
