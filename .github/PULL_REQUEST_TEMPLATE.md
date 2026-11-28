## What and why

<!-- One paragraph. Lead with the problem, then the change. -->

## Checklist

- [ ] `make test` passes
- [ ] New behaviour has tests; a bug fix has a test that fails without it
- [ ] A new rule names the incident that motivated it, with a source in `docs/incidents.md`
- [ ] The guard still never replies `allow`, and still fails closed on a broken policy
- [ ] Fixtures stay inert (no working payloads, `example.invalid` for anything that looks like a host)
- [ ] `make links` passes if I touched Markdown
- [ ] No new runtime dependencies
- [ ] A line in `CHANGELOG.md` under *Unreleased*
