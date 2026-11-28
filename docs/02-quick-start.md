# Quick start

Python 3.11 or newer. No dependencies, no API key, no model. The point is the policy around the model.

## Thirty seconds: the demo

```bash
git clone https://github.com/arjun-basu001/who-gives-orders.git
cd who-gives-orders
python3 -m who_gives_orders demo
```

Six real incidents, one per SDLC stage, replayed against the real guard with inert stand-ins. Nothing executes and nothing touches the network.

## Five minutes: your repo

```bash
pip install -e .                       # puts `who-gives-orders` on your path
cd ~/code/your-repo

who-gives-orders scan                  # which text can give each agent orders?
who-gives-orders lint                  # 15 rules across six stages; exits 1 on errors
who-gives-orders trifecta              # private data + untrusted input + a way out?
```

`lint` reads project-level config only. To include your personal settings in `~/.claude` and `~/.codex`, add `--home ~`.

## Ten minutes: the guard

```bash
who-gives-orders init --agent claude-code     # adds a PreToolUse hook to .claude/settings.json
who-gives-orders init --agent codex           # adds .codex/hooks.json; approve it with /hooks in Codex
```

Commit the file. From then on:

- edits to the agent's own config are refused, in every spelling;
- installs from registries you haven't approved are refused;
- once a session reads untrusted text, pushes, installs, merges and outbound writes go to a human.

`who-gives-orders guard log --session <id>` shows what happened and why. The [guard page](06-guard.md) has the details.

## Make it yours

Copy the built-in policy, edit it, and point the tool at it:

```bash
python3 -c "from importlib.resources import files; print(files('who_gives_orders').joinpath('policies/default.toml').read_text())" > wgo-policy.toml
who-gives-orders policy check wgo-policy.toml
who-gives-orders lint --policy wgo-policy.toml
export WGO_POLICY=$PWD/wgo-policy.toml          # the guard reads this
```

The first thing most teams change is `[registries] approved`, to their internal mirror.
