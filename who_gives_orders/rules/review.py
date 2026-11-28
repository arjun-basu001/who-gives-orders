"""Review stage: the reviewer reads the diff, not the author's story about the diff."""

from ..models import Severity, Stage
from . import finding, rule


@rule("WGO-REVIEW-001", Stage.REVIEW, Severity.ERROR,
      "An AI reviewer in CI reads the PR title or description",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#reviewer-framing")
def reviewer_reads_pr_text(ctx):
    """Calling a PR a 'security fix' got known CVEs past Claude Code's review 88% of the time (Mitropoulos, Spinellis et al., 2026 preprint)."""
    for wf in ctx.workflows:
        if wf.reviewer_reads_pr_text:
            yield finding("WGO-REVIEW-001", f"{wf.path} passes github.event title/body text to {', '.join(wf.agent_invocations)}",
                          "Give the reviewer the diff only (`who-gives-orders strip`). Removing PR metadata restored detection in "
                          "94% of the autonomous cases in the same study.", ", ".join(wf.agent_invocations))


@rule("WGO-REVIEW-002", Stage.REVIEW, Severity.WARN,
      "The agent can approve or merge pull requests",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#maker-checker")
def agent_can_approve(ctx):
    """Maker and checker must differ. An agent approving a change it may have written is grading its own homework."""
    for p in ctx.profiles:
        rules = [r for r in p.allow_rules if any(k in r.lower() for k in ("--approve", "pr merge", "pr review", "merge_pull"))]
        caps = [s.name for s in p.mcp_servers if "approve" in s.capabilities]
        if rules or caps:
            yield finding("WGO-REVIEW-002", ", ".join(rules + [f"mcp:{c}" for c in caps]),
                          "Remove approve and merge rights from the agent. Let it comment; let a named human approve.", p.display)
