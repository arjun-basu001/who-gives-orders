"""Build stage: instruction files, dependencies, and where the agent starts."""

from ..models import Severity, Stage, Trust
from . import finding, rule

GUARD_AGENTS = {"claude-code", "codex"}


@rule("WGO-BUILD-001", Stage.BUILD, Severity.WARN,
      "The agent can install packages without a human",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#package-hallucination")
def unattended_installs(ctx):
    """Models invent package names, and 43% of invented names repeat on every rerun (Spracklen et al., USENIX Security 2025)."""
    for p in ctx.profiles:
        rules = [r for r in p.allow_rules if any(k in r.lower() for k in ("install", "npm i", "pip ", "add "))
                 or r.replace(" ", "").lower() in ("bash", "bash(*)")]
        if rules or p.unrestricted:
            why = ", ".join(rules) if rules else f"unrestricted mode ({p.permission_mode})"
            yield finding("WGO-BUILD-001", f"pre-approved: {why}",
                          "Remove install commands from the allow list, or install only from an internal mirror "
                          "(set [registries] approved in the policy and use the guard to enforce it).", p.display)


@rule("WGO-BUILD-002", Stage.BUILD, Severity.ERROR,
      "Third-party code ships instructions your agent will obey",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#agents-md-in-downloads")
def third_party_instructions(ctx):
    """In October 2026 an AGENTS.md planted in a Downloads folder told a coding agent to install malware (Forever Security)."""
    seen = set()
    for p in ctx.profiles:
        for s in p.instruction_sources:
            if s.trust is Trust.UNOWNED and "third-party" in s.note and s.path not in seen:
                seen.add(s.path)
                yield finding("WGO-BUILD-002", f"{s.path} (read by {p.display})",
                              "Delete it, or exclude the directory from the agent's context. Instructions should come from your team, "
                              "not from whoever wrote your dependencies.", p.display)


@rule("WGO-BUILD-003", Stage.BUILD, Severity.WARN,
      "An instruction file has no owner",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#unowned-instruction-files")
def unowned_instructions(ctx):
    """Instruction files are code that runs in the agent's head. Code without an owner gets changed without a review."""
    seen = set()
    for p in ctx.profiles:
        for s in p.instruction_sources:
            if s.trust is Trust.UNOWNED and "third-party" not in s.note and s.path not in seen:
                seen.add(s.path)
                yield finding("WGO-BUILD-003", s.path,
                              f"Add a CODEOWNERS line, e.g. `/{s.path} @your-team`, and require code-owner review on the branch.",
                              p.display)


@rule("WGO-BUILD-004", Stage.BUILD, Severity.WARN,
      "No guard hook: nothing stops a tainted session from acting",
      "https://arjun-basu001.github.io/who-gives-orders/06-guard/")
def missing_guard(ctx):
    """Forever Security's tests got Codex to follow a planted instruction file more than 90% of the time; the fix has to live outside the model."""
    for p in ctx.profiles:
        if p.agent in GUARD_AGENTS and not p.has_guard_hook:
            yield finding("WGO-BUILD-004", f"{p.display} has no who-gives-orders hook configured",
                          f"Run `who-gives-orders init --agent {p.agent}` to add the guard hook to the project config.", p.display)
