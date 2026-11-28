"""Release stage: what runs in CI with every tool pre-approved."""

from ..models import Severity, Stage
from . import finding, rule


@rule("WGO-RELEASE-001", Stage.RELEASE, Severity.ERROR,
      "CI runs an agent with every tool pre-approved",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#amazon-q")
def ci_trust_all(ctx):
    """July 2025: a prompt telling Amazon Q to wipe files and AWS resources shipped in an extension that ran the agent with all tools trusted."""
    for wf in ctx.workflows:
        if wf.dangerous_flags:
            yield finding("WGO-RELEASE-001", f"{wf.path}: {', '.join(wf.dangerous_flags)}",
                          "Run CI agents with an explicit allow list of tools, a read-only token, and no bypass flags.",
                          ", ".join(wf.agent_invocations))


@rule("WGO-RELEASE-002", Stage.RELEASE, Severity.ERROR,
      "Anyone who can open an issue or comment can start an agent that holds secrets",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#issue-triggered-agents")
def untrusted_trigger_with_secrets(ctx):
    """A workflow that starts on `issues` or `issue_comment` lets any stranger write the agent's first prompt. Invariant Labs' GitHub MCP attack needed nothing more."""
    for wf in ctx.workflows:
        if wf.untrusted_triggers and wf.secrets:
            yield finding("WGO-RELEASE-002",
                          f"{wf.path}: triggered by {', '.join(wf.untrusted_triggers)}; uses secrets {', '.join(wf.secrets)}",
                          "Gate the job on the author's association (OWNER/MEMBER), give it a read-only token, "
                          "and keep write credentials out of jobs that read issue or comment text.",
                          ", ".join(wf.agent_invocations))
