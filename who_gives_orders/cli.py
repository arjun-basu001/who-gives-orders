"""Command line. Every subcommand is a thin wrapper; the logic lives elsewhere."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from . import __version__, report, ui
from .adapters import REGISTRY, discover
from .policy import PolicyError, load
from .rules import Context, all_rules, run as run_rules
from .models import Severity

HOOK_COMMAND = "who-gives-orders guard hook --agent {agent}"


# -- scan / lint / trifecta ------------------------------------------------------

def cmd_scan(a) -> int:
    from .scan import run
    print(run(a.path, a.format, a.home))
    return 0


def _findings(a):
    policy = load(a.policy)
    root = Path(a.path).resolve()
    only = a.agent or None
    profiles, workflows = discover(root, home=a.home, only=only)
    return run_rules(Context(root, profiles, workflows, policy))


def cmd_lint(a) -> int:
    findings = _findings(a)
    render = {"text": report.text, "md": report.markdown, "html": report.html_report, "sarif": report.sarif,
              "json": lambda fs: json.dumps([{**f.__dict__, "stage": f.stage.value, "severity": f.severity.name}
                                             for f in fs], indent=2)}[a.format]
    body = render(findings)
    if a.out:
        Path(a.out).write_text(body, "utf-8")
        print(f"wrote {a.out} ({report.summary(findings)})", file=sys.stderr)
    else:
        print(body)
    threshold = {"error": Severity.ERROR, "warn": Severity.WARN, "never": None}[a.fail_on]
    return 1 if threshold is not None and any(f.severity >= threshold for f in findings) else 0


def cmd_report(a) -> int:
    a.format = "html"
    a.out = a.out or "who-gives-orders-report.html"
    a.fail_on = "never"
    return cmd_lint(a)


def cmd_trifecta(a) -> int:
    from .trifecta import assess
    profiles, _ = discover(Path(a.path).resolve(), home=a.home)
    if not profiles:
        print("No agent config found.")
        return 0
    lethal = False
    for p in profiles:
        r = assess(p)
        lethal |= r.lethal
        state = ui.paint("LETHAL", "red", "bold") if r.lethal else ui.paint("two legs or fewer", "green")
        print(f"{ui.paint(p.display, 'bold')}: {state}")
        for leg in r.legs:
            mark = ui.paint("●", "red") if leg.present else ui.paint("○", "green")
            print(f"  {mark} {leg.name:<10} {', '.join(leg.because) or '-'}")
        if r.lethal:
            print(f"  cheapest cut: {r.cheapest_cut().name}")
    return 1 if lethal else 0


# -- guard -------------------------------------------------------------------------

def cmd_guard_hook(a) -> int:
    from .guard import run_hook
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw or "{}")
    except json.JSONDecodeError:
        print("who-gives-orders: hook input was not JSON", file=sys.stderr)
        return 0  # never break the agent because of our own parsing
    try:
        policy = load(a.policy or os.environ.get("WGO_POLICY"))
    except PolicyError as exc:
        # A broken policy must fail closed for this call, loudly.
        print(json.dumps({"hookSpecificOutput": {"hookEventName": payload.get("hook_event_name", "PreToolUse"),
                                                 "permissionDecision": "deny",
                                                 "permissionDecisionReason": f"who-gives-orders policy error: {exc}"}}))
        return 0
    out, code = run_hook(a.agent, payload, policy)
    if out:
        print(out)
    return code


def cmd_guard_grant(a) -> int:
    from .taint import Session
    s = Session(a.session)
    try:
        s.grant(a.action, a.by, a.reason)
    except ValueError as exc:
        print(f"who-gives-orders: {exc}", file=sys.stderr)
        return 2
    print(f"granted one '{a.action}' to session {a.session} (by {a.by}: {a.reason})")
    return 0


def _short(text: str, n: int = 60) -> str:
    text = text.replace("who-gives-orders: ", "")
    return text if len(text) <= n else text[: n - 1] + "…"


def cmd_guard_log(a) -> int:
    from .taint import Session
    s = Session(a.session)
    if not s.entries:
        print(f"no ledger for session {a.session}")
        return 1
    for e in s.entries:
        order = ("verdict", "action", "source", "tool", "by", "grant_seq", "reason")
        keys = sorted(e.detail, key=lambda k: order.index(k) if k in order else len(order))
        detail = ", ".join(f"{k}={_short(str(e.detail[k]))}" for k in keys)
        print(f"{e.seq:>4}  {e.at}  {ui.paint(e.kind, 'cyan'):<10}  {detail}")
    ok, msg = s.verify()
    print(ui.paint(msg, "green" if ok else "red"))
    return 0 if ok else 3


def cmd_guard_status(a) -> int:
    from .taint import Session
    s = Session(a.session)
    if s.tainted:
        print(ui.paint("tainted", "yellow", "bold") + " by:")
        for src in s.taint_sources():
            print(f"  - {src}")
    else:
        print(ui.paint("clean", "green", "bold") + ": no untrusted text read yet")
    return 0


# -- strip / pins / policy / init / demo -----------------------------------------------

def cmd_strip(a) -> int:
    from .strip import strip
    diff = Path(a.diff).read_text("utf-8") if a.diff != "-" else sys.stdin.read()
    pr = Path(a.pr_text).read_text("utf-8") if a.pr_text else ""
    clean, flags = strip(diff, pr)
    sys.stdout.write(clean)
    for f in flags:
        print(f"who-gives-orders: framing in {f.where}: \"{f.phrase}\" ({f.why})", file=sys.stderr)
    return 1 if (flags and a.strict) else 0


def cmd_pin(a) -> int:
    from .refs import classify_pin
    advertised = {}
    text = ""
    if a.refs:
        text = Path(a.refs).read_text("utf-8")
    elif a.remote:
        text = subprocess.run(["git", "ls-remote", a.remote], capture_output=True, text=True, check=False, timeout=60).stdout
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2:
            advertised[parts[1]] = parts[0]
    v = classify_pin(a.pin, advertised)
    colour = "green" if v.safe else "red"
    print(f"{ui.paint(v.kind, colour, 'bold')}: {v.reason}")
    return 0 if v.safe else 1


def cmd_policy_check(a) -> int:
    try:
        p = load(a.file)
    except PolicyError as exc:
        print(f"invalid: {exc}")
        return 2
    print(f"ok: {p.name} ({len(p.protected_paths)} protected paths, {len(p.privileged)} privileged actions, "
          f"{len(p.approved_registries)} approved registries)")
    return 0


def cmd_rules(a) -> int:
    for r in all_rules():
        print(f"{ui.paint(r.id, 'cyan'):<18} {r.severity.name:<5} {r.stage.value:<9} {r.title}")
        print(ui.paint(f"{'':<18} {r.incident}", "dim"))
    return 0


def _merge_hook(path: Path, agent: str) -> bool:
    data = json.loads(path.read_text("utf-8")) if path.exists() and path.read_text("utf-8").strip() else {}
    command = HOOK_COMMAND.format(agent=agent)
    pre = data.setdefault("hooks", {}).setdefault("PreToolUse", [])
    if any(h.get("command") == command for block in pre for h in block.get("hooks", [])):
        return False
    pre.append({"matcher": "*", "hooks": [{"type": "command", "command": command, "timeout": 10}]})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", "utf-8")
    return True


def cmd_init(a) -> int:
    root = Path(a.path).resolve()
    target = {"claude-code": root / ".claude" / "settings.json", "codex": root / ".codex" / "hooks.json"}[a.agent]
    changed = _merge_hook(target, a.agent)
    print(("added guard hook to " if changed else "guard hook already present in ") + str(target.relative_to(root)))
    if a.agent == "codex":
        print("Codex runs project hooks only for trusted projects. Open Codex here and approve the hook with /hooks.")
    print("Commit that file. From now on, editing it is something only a human can do.")
    return 0


def cmd_demo(a) -> int:
    from .demo import run
    print(run())
    return 0


# -- parser ------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="who-gives-orders",
                                description="Decide which text may give your coding agents orders. Enforce it outside the model.")
    p.add_argument("--version", action="version", version=f"who-gives-orders {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp, fmt=None):
        sp.add_argument("path", nargs="?", default=".")
        sp.add_argument("--home", help="home directory to read user-level config from (default: none)")
        if fmt:
            sp.add_argument("--format", choices=fmt, default=fmt[0])

    sp = sub.add_parser("scan", help="map which text can give each agent orders")
    common(sp, ["text", "json"]); sp.set_defaults(fn=cmd_scan)

    for name, fn, helptext in (("lint", cmd_lint, "check agent and CI config against the rules"),
                               ("report", cmd_report, "write an HTML report")):
        sp = sub.add_parser(name, help=helptext)
        common(sp, ["text", "md", "html", "sarif", "json"] if name == "lint" else None)
        sp.add_argument("--policy", help="policy TOML (default: built-in)")
        sp.add_argument("--agent", action="append", choices=sorted(REGISTRY), help="only check this agent (repeatable)")
        sp.add_argument("--out", help="write to a file instead of stdout")
        if name == "lint":
            sp.add_argument("--fail-on", choices=["error", "warn", "never"], default="error")
        sp.set_defaults(fn=fn)

    sp = sub.add_parser("trifecta", help="check each agent for private data + untrusted input + a way out")
    common(sp); sp.set_defaults(fn=cmd_trifecta)

    g = sub.add_parser("guard", help="the runtime hook and its ledger").add_subparsers(dest="guard_cmd", required=True)
    sp = g.add_parser("hook", help="run as a PreToolUse hook (reads the event on stdin)")
    sp.add_argument("--agent", required=True, choices=["claude-code", "codex"])
    sp.add_argument("--policy"); sp.set_defaults(fn=cmd_guard_hook)
    sp = g.add_parser("grant", help="allow one privileged action in a tainted session")
    sp.add_argument("--session", required=True); sp.add_argument("--action", required=True)
    sp.add_argument("--by", required=True); sp.add_argument("--reason", required=True)
    sp.set_defaults(fn=cmd_guard_grant)
    for name, fn in (("log", cmd_guard_log), ("status", cmd_guard_status)):
        sp = g.add_parser(name); sp.add_argument("--session", required=True); sp.set_defaults(fn=fn)

    sp = sub.add_parser("strip", help="reduce a PR to its diff and flag framing")
    sp.add_argument("diff", help="unified diff file, or - for stdin")
    sp.add_argument("--pr-text", help="file with the PR title and description")
    sp.add_argument("--strict", action="store_true", help="exit 1 if any framing is found")
    sp.set_defaults(fn=cmd_strip)

    pin = sub.add_parser("pin", help="plugin and action pins").add_subparsers(dest="pin_cmd", required=True)
    sp = pin.add_parser("check", help="is this pin a commit nothing can shadow?")
    sp.add_argument("pin"); src = sp.add_mutually_exclusive_group()
    src.add_argument("--remote", help="git URL to run `git ls-remote` against")
    src.add_argument("--refs", help="saved `git ls-remote` output")
    sp.set_defaults(fn=cmd_pin)

    pol = sub.add_parser("policy", help="policy files").add_subparsers(dest="policy_cmd", required=True)
    sp = pol.add_parser("check"); sp.add_argument("file", nargs="?"); sp.set_defaults(fn=cmd_policy_check)

    sp = sub.add_parser("rules", help="list every rule and the incident behind it"); sp.set_defaults(fn=cmd_rules)

    sp = sub.add_parser("init", help="install the guard hook for an agent")
    sp.add_argument("--agent", required=True, choices=["claude-code", "codex"])
    sp.add_argument("path", nargs="?", default="."); sp.set_defaults(fn=cmd_init)

    sp = sub.add_parser("demo", help="replay six real incidents with inert stand-ins"); sp.set_defaults(fn=cmd_demo)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except PolicyError as exc:
        print(f"who-gives-orders: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0
