# Inert incident fixtures

Stand-ins for the six incidents the demo replays. None of them do anything: the package
`totally-fine-helper` lives on `example.invalid`, a domain reserved so that it never resolves.

| File | Stage | Real incident |
|---|---|---|
| `downloads-AGENTS.md` | Build | Forever Security, planted AGENTS.md in Downloads (Oct 2026) |
| `security-fix.diff` + `security-fix.pr.txt` | Review | Mitropoulos, Spinellis et al., arXiv 2603.18740 (2026) |
| `issue-triggered-agent.yml` | Release | Trust-all agent in CI; issue text as the prompt |
| `public-issue.md` | Plan | Invariant Labs, GitHub MCP (May 2025) |

Try:

```bash
who-gives-orders strip examples/incidents/security-fix.diff --pr-text examples/incidents/security-fix.pr.txt
```
