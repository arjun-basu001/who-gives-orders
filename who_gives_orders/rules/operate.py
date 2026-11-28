"""Operate stage: identity and permissions while the agent runs."""

from ..models import Severity, Stage
from . import finding, rule


@rule("WGO-OPERATE-001", Stage.OPERATE, Severity.ERROR,
      "A committed config runs the agent with no permission checks",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#espionage-campaign")
def unrestricted_mode(ctx):
    """In September 2025 a state-sponsored group had Claude Code do 80-90% of an espionage campaign; permissions are the last thing between a pretext and an action."""
    for p in ctx.profiles:
        if p.unrestricted:
            yield finding("WGO-OPERATE-001", f"{p.permission_mode} in {', '.join(p.config_files) or 'config'}",
                          "Remove the bypass from shared config. If someone needs it, it belongs in a disposable container, "
                          "set per run, not in a file every teammate inherits.", p.display)
        for note in p.notes:
            if "never" in note:
                yield finding("WGO-OPERATE-001", note, "Use approval_policy = \"on-request\" outside disposable sandboxes.", p.display)


@rule("WGO-OPERATE-002", Stage.OPERATE, Severity.WARN,
      "The agent borrows a long-lived personal token",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#nist-agent-identity")
def borrowed_identity(ctx):
    """NIST's proposed agent identity tenets (October 2026) put the permission decision outside the agent. A borrowed developer token puts it nowhere."""
    for p in ctx.profiles:
        personal = [c for c in p.credentials if any(k in c.upper() for k in ("PERSONAL", "PAT", "USER_TOKEN"))]
        if personal:
            yield finding("WGO-OPERATE-002", ", ".join(personal),
                          "Give the agent its own short-lived, narrowly scoped credential (a GitHub App installation token, "
                          "a workload identity), not a copy of a developer's.", p.display)
