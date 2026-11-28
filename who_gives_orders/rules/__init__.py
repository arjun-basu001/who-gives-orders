"""The rule engine. One module per SDLC stage, one function per rule.

Each rule starts its docstring with the incident that motivated it. If you
can't name the incident, you probably don't need the rule.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator

from ..models import AgentProfile, Finding, Severity, Stage, Workflow
from ..policy import Policy


@dataclass
class Context:
    root: Path
    profiles: list[AgentProfile]
    workflows: list[Workflow]
    policy: Policy


@dataclass
class Rule:
    id: str
    stage: Stage
    severity: Severity
    title: str
    ref: str
    fn: Callable[[Context], Iterator[Finding]] = field(repr=False)

    @property
    def incident(self) -> str:
        return (self.fn.__doc__ or "").strip().splitlines()[0]


RULES: list[Rule] = []


def rule(id: str, stage: Stage, severity: Severity, title: str, ref: str):
    def wrap(fn):
        RULES.append(Rule(id, stage, severity, title, ref, fn))
        return fn
    return wrap


def finding(r_id: str, evidence: str, fix: str, agent: str = "", why: str = "") -> Finding:
    r = next(x for x in RULES if x.id == r_id)
    return Finding(r.id, r.stage, r.severity, r.title, evidence, fix, why or r.incident, r.ref, agent)


def run(ctx: Context) -> list[Finding]:
    from . import build, operate, plan, release, review, toolchain  # noqa: F401  (registers rules)

    out: list[Finding] = []
    for r in RULES:
        if r.id in ctx.policy.disabled_rules:
            continue
        for f in r.fn(ctx):
            f.severity = ctx.policy.severity_overrides.get(f.rule_id, f.severity)
            out.append(f)
    order = {s: i for i, s in enumerate(Stage)}
    return sorted(out, key=lambda f: (order[f.stage], -int(f.severity), f.rule_id))


def all_rules() -> list[Rule]:
    from . import build, operate, plan, release, review, toolchain  # noqa: F401
    return sorted(RULES, key=lambda r: r.id)
