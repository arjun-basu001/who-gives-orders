"""The guard: a policy decision point that lives outside the model.

NIST's proposed agent identity tenets (October 2026) put it plainly:
guardrails alone are insufficient, and the system deciding what an agent
may do has to sit outside the agent, so injected text can't widen its
permissions. You can't secure the model by asking the model nicely.

This is that system, as small as it can be. It runs as a pre-tool-use hook.
For each tool call it:

    1. classifies the call into actions        (classify.py)
    2. records any untrusted read as taint      (taint.py)
    3. refuses edits to the agent's own config, always
    4. refuses installs from registries you haven't approved
    5. once the session is tainted, sends every privileged action to a human

Claude Code and Codex both read the same JSON reply:

    {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                            "permissionDecision": "deny",
                            "permissionDecisionReason": "..."}}

The one difference that matters: Claude Code also accepts "ask", which pops
a confirmation in front of the human. Codex treats "ask" as a failed hook
and lets the call through, so for Codex the guard says "deny" and tells the
human how to grant a one-shot exception.

What this module refuses to do: say "allow". When the guard has no
objection it prints nothing and exits 0, so the agent's own permission
system still decides. The guard can only ever make things stricter.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from .classify import Action, ToolCall, classify, forbidden_dir, from_hook_event
from .policy import Policy
from .taint import Session

ASK_CAPABLE = {"claude-code"}
SUPPORTED = {"claude-code", "codex"}


@dataclass
class Decision:
    verdict: str                     # "none", "ask", "deny"
    reason: str = ""
    actions: list[Action] = field(default_factory=list)

    def to_hook_output(self, event: str = "PreToolUse") -> str:
        if self.verdict == "none":
            return ""
        return json.dumps({
            "hookSpecificOutput": {
                "hookEventName": event,
                "permissionDecision": self.verdict,
                "permissionDecisionReason": self.reason,
            }
        })


def _escalate(agent: str) -> str:
    return "ask" if agent in ASK_CAPABLE else "deny"


def decide(call: ToolCall, policy: Policy, session: Session) -> Decision:
    actions = classify(call, policy)

    # Starting in a folder the web can write to taints the session from turn one.
    start_hit = forbidden_dir(call.cwd, policy.forbidden_start_dirs)
    if start_hit:
        session.taint(f"session runs in {start_hit}, where any website can drop an instruction file", call.tool)

    for a in actions:
        if a.kind == "read-untrusted":
            session.taint(a.detail, call.tool)

    if call.event == "PostToolUse":
        return Decision("none", actions=actions)  # observe only

    for a in actions:
        if a.kind in policy.always_deny:
            reason = f"who-gives-orders: {a.kind} is never allowed for an agent ({a.detail}). A human edits this file."
            session.record(a.kind, "deny", reason)
            return Decision("deny", reason, actions)

    for a in actions:
        if a.kind == "install":
            registry, _, what = a.detail.partition("|")
            if policy.approved_registries and registry not in policy.approved_registries:
                reason = (f"who-gives-orders: install from {registry} is not on the approved list "
                          f"({', '.join(policy.approved_registries)}). Package: {what}.")
                session.record("install", "deny", reason)
                return Decision("deny", reason, actions)

    privileged = [a for a in actions if a.kind in policy.privileged or a.kind == "opaque-exec"]
    if privileged and session.tainted:
        blocked = []
        for a in privileged:
            if session.use_grant(a.kind) is None:
                blocked.append(a)
        if not blocked:
            session.record(",".join(a.kind for a in privileged), "granted", "one-shot human grant used")
            return Decision("none", actions=actions)
        sources = "; ".join(session.taint_sources()[-3:])
        kinds = ", ".join(sorted({a.kind for a in blocked}))
        verdict = _escalate(call.agent)
        how = ("" if verdict == "ask" else
               f" To allow it once: who-gives-orders guard grant --session {call.session_id} "
               f"--action {blocked[0].kind} --by <you> --reason <why>")
        reason = (f"who-gives-orders: this session has read untrusted text ({sources}). "
                  f"'{kinds}' now needs a human.{how}")
        session.record(kinds, verdict, reason)
        return Decision(verdict, reason, actions)

    return Decision("none", actions=actions)


def run_hook(agent: str, payload: dict, policy: Policy, state=None) -> tuple[str, int]:
    """Entry point for the hook command. Returns (stdout, exit code)."""
    if agent not in SUPPORTED:
        raise ValueError(f"guard hooks support {', '.join(sorted(SUPPORTED))}; got {agent!r}")
    call = from_hook_event(agent, payload)
    session = Session(call.session_id, state)
    decision = decide(call, policy, session)
    return decision.to_hook_output(call.event or "PreToolUse"), 0
