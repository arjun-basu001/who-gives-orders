# Contributing

The most useful contribution is a **miss**: a config, a tool call or a spelling the tool should have caught and didn't. Code comes second, and the best code contributions are new adapters.

## Setting up

No runtime dependencies. Python 3.11 or newer.

```bash
git clone https://github.com/arjun-basu001/who-gives-orders
cd who-gives-orders
make test        # unit tests plus doctests
make demo        # six incidents, replayed
```

`pip install -e .` puts `who-gives-orders` on your path. The docs site needs `pip install -r docs/requirements.txt`, then `make serve`.

## House rules

1. **Every rule starts with an incident.** The first line of a rule's docstring names what happened and when, and `docs/incidents.md` cites the source. If you can't name the incident, you probably don't need the rule.
2. **The guard never says `allow`.** It can make a session stricter, never looser. A test enforces it.
3. **Broken policy fails closed, broken input fails open.** A bad policy file denies every call. Unparseable hook input exits 0 with a message, because a bug in our parser shouldn't brick someone's agent.
4. **Fixtures stay inert.** No working payloads, no real malware package names. Use `example.invalid` and `totally-fine-helper`.
5. **No new dependencies.** Zero runtime dependencies is a feature.
6. **A line in [CHANGELOG.md](CHANGELOG.md)** under *Unreleased*.

## Adding an agent

An adapter is one function that reads an agent's files and returns an `AgentProfile`. Rules never see vendor formats, so a new adapter gets every rule for free.

1. Add `who_gives_orders/adapters/<agent>.py` with `detect(root, home) -> AgentProfile | None`. Look at `codex.py`; it's about 60 lines.
2. Register it in `adapters/__init__.py`.
3. Add `examples/profiles/<agent>-safe/` and `<agent>-unsafe/` and a test in `tests/test_rules.py` that the safe one is clean.
4. If the agent has pre-tool hooks, add recorded events under `tests/fixtures/hook_events/` and a case in `guard.py` for whether it supports `ask`.

## Adding a rule

Pick the stage module in `who_gives_orders/rules/`, then:

```python
@rule("WGO-TOOL-005", Stage.TOOLCHAIN, Severity.WARN,
      "One-line title a tired engineer understands",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#your-anchor")
def your_rule(ctx):
    """What happened, when, and to whom. One sentence."""
    for profile in ctx.profiles:
        if ...:
            yield finding("WGO-TOOL-005", "what you saw", "what to change", profile.display)
```

## Conduct

Follow the [Code of Conduct](CODE_OF_CONDUCT.md). Security issues go through [SECURITY.md](SECURITY.md).
