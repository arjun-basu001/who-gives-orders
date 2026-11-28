"""Adapters turn one agent's files into an AgentProfile.

To add an agent: write `detect(root, home) -> AgentProfile | None` in a new
module, register it below, add a fixture under examples/profiles/<agent>/,
and add a test. See docs/05-agent-adapters.md.
"""

from __future__ import annotations

from pathlib import Path

from ..models import AgentProfile, Workflow
from . import claude_code, codex, generic, others
from .common import scan_workflows

REGISTRY = {
    "claude-code": claude_code.detect,
    "codex": codex.detect,
    "gemini-cli": others.detect_gemini,
    "copilot": others.detect_copilot,
    "cursor": others.detect_cursor,
    "generic": generic.detect,
}


def discover(root: str | Path, *, home: str | Path | None = None, only: list[str] | None = None) -> tuple[list[AgentProfile], list[Workflow]]:
    """Run every adapter over a project. Returns the profiles found and any CI workflows that run agents."""
    root_p = Path(root).resolve()
    home_p = Path(home).expanduser().resolve() if home else None
    profiles = []
    for name, fn in REGISTRY.items():
        if only and name not in only:
            continue
        profile = fn(root_p, home_p)
        if profile:
            profiles.append(profile)
    return profiles, scan_workflows(root_p)
