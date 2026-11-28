"""`scan`: the instruction map.

Answers the question from the article, for one repo: which text can give
your agents orders? Everything an agent reads lands in one of three buckets.

    INSTRUCTION  meant to give orders, and someone owns it
    UNOWNED      gives orders, and nobody reviews changes to it
    DATA         read by the agent, must never give orders

The interesting rows are the UNOWNED ones, and any DATA that sits in the
same session as a tool that can push.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import ui
from .adapters import discover
from .models import AgentProfile, Trust


def instruction_map(profiles: list[AgentProfile]) -> list[dict]:
    rows = []
    for p in profiles:
        for s in p.instruction_sources:
            rows.append({"agent": p.display, "path": s.path, "kind": s.kind, "trust": s.trust.value,
                         "owner": s.owner or "", "note": s.note})
        for s in p.untrusted_inputs:
            rows.append({"agent": p.display, "path": s.path, "kind": s.kind, "trust": Trust.DATA.value,
                         "owner": "", "note": s.note})
    return rows


def render_text(root: Path, profiles: list[AgentProfile]) -> str:
    if not profiles:
        return f"No coding-agent config found under {root}. Nothing gives orders here, or nothing we know how to read yet."
    out = [ui.paint(f"Who gives orders in {root.name}/", "bold"), ""]
    marks = {"instruction": ui.paint("✓ owned  ", "green"),
             "unowned": ui.paint("! unowned", "yellow", "bold"),
             "data": ui.paint("· data   ", "dim")}
    for p in profiles:
        caps = sorted(p.capabilities())
        out.append(f"{ui.paint(p.display, 'cyan', 'bold')}  " + ui.paint(f"can: {', '.join(caps) or 'nothing pre-approved'}", "dim"))
        rows = [r for r in instruction_map([p])]
        if not rows:
            out.append("  (no instruction files, no untrusted inputs pre-approved)")
        for r in rows:
            owner = f" ({r['owner']})" if r["owner"] else ""
            out.append(f"  {marks[r['trust']]}  {r['path']}{owner}")
            if r["note"] and r["trust"] != "instruction":
                out.append("              " + ui.paint(r["note"], "dim"))
        out.append("")
    return "\n".join(out).rstrip()


def run(root: str | Path, fmt: str = "text", home: str | None = None) -> str:
    root_p = Path(root).resolve()
    profiles, _ = discover(root_p, home=home)
    if fmt == "json":
        return json.dumps(instruction_map(profiles), indent=2)
    return render_text(root_p, profiles)
