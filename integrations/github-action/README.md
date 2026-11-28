# GitHub Action

```yaml
# .github/workflows/agents.yml
name: agent config
on: [pull_request]
permissions:
  contents: read
  security-events: write   # only needed for the SARIF upload
jobs:
  who-gives-orders:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: arjun-basu001/who-gives-orders/integrations/github-action@v0.1.0
        with:
          fail-on: error
```

The job writes a Markdown summary to the run page, uploads SARIF so findings show up in the Security tab,
and fails if any rule at `error` severity fires. Pin the action to a tag or, better, a full commit id.
The tool will tell you why.

## Give your AI reviewer the diff, not the pitch

```yaml
      - run: |
          git diff origin/${{ github.base_ref }}...HEAD > pr.diff
          who-gives-orders strip pr.diff > clean.diff
          # hand clean.diff to your reviewer. Do not pass github.event.pull_request.body.
```
