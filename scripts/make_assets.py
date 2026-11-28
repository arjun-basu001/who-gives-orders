#!/usr/bin/env python3
"""Regenerate docs/assets/*.svg from the real tool output. Standard library only.

    python3 scripts/make_assets.py

Terminal captures are rendered from actual command output, so the README
can't show something the code doesn't do.
"""

from __future__ import annotations

import contextlib
import html
import io
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["NO_COLOR"] = "1"

from who_gives_orders.cli import main  # noqa: E402
from who_gives_orders.report import loop_svg  # noqa: E402

ASSETS = ROOT / "docs" / "assets"
NAVY, BLUE, ORANGE, RED, GREEN, INK, DIM = "#0a0f22", "#5aa0ee", "#eb6834", "#e5484d", "#3fb950", "#e6edf3", "#7d8bb0"


def capture(*argv: str) -> str:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        main(list(argv))
    return out.getvalue().rstrip()


def colour_for(line: str) -> str:
    s = line.strip()
    if s.startswith("$"):
        return BLUE
    if "DENY" in s or s.startswith("ERROR") or "LETHAL" in s or " ERROR " in f" {s} ":
        return RED
    if "ASK A HUMAN" in s or s.startswith(("WARN", "! unowned", "framing")):
        return ORANGE
    if "no objection" in s or s.startswith("✓") or "chain intact" in s or "No findings" in s:
        return GREEN
    if s.startswith(("saw:", "fix:", "why:", "·")) or set(s) <= {"─"}:
        return DIM
    return INK


def terminal(lines: list[str], title: str, width: int = 980) -> str:
    lh, pad, top = 19, 22, 46
    height = top + pad + lh * len(lines)
    body = []
    for i, line in enumerate(lines):
        y = top + pad + i * lh
        body.append(f'<text x="{pad}" y="{y}" fill="{colour_for(line)}" xml:space="preserve">{html.escape(line)}</text>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">
<rect width="{width}" height="{height}" rx="12" fill="{NAVY}"/>
<rect width="{width}" height="34" rx="12" fill="#121a36"/><rect y="22" width="{width}" height="12" fill="#121a36"/>
<circle cx="20" cy="17" r="5.5" fill="#e5484d"/><circle cx="38" cy="17" r="5.5" fill="#d29922"/><circle cx="56" cy="17" r="5.5" fill="#3fb950"/>
<text x="{width / 2}" y="21" text-anchor="middle" fill="{DIM}" font-family="ui-sans-serif,system-ui,sans-serif" font-size="13">{html.escape(title)}</text>
<g font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="13.5">
{chr(10).join(body)}
</g></svg>
"""


def wrap(text: str, width: int = 118) -> list[str]:
    out = []
    for line in text.splitlines():
        while len(line) > width:
            cut = line.rfind(" ", 0, width)
            cut = cut if cut > 20 else width
            out.append(line[:cut])
            line = "          " + line[cut:].lstrip()
        out.append(line)
    return out


def banner() -> str:
    w, h = 1280, 400
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="who-gives-orders: decide which text may give your coding agents orders">
<defs>
  <linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0d1530"/><stop offset="1" stop-color="{NAVY}"/></linearGradient>
  <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="{BLUE}" stroke-opacity=".07"/></pattern>
</defs>
<rect width="{w}" height="{h}" fill="url(#g)"/><rect width="{w}" height="{h}" fill="url(#grid)"/>
<g font-family="ui-monospace,SFMono-Regular,Menlo,monospace" font-size="15">
  <text x="820" y="96" fill="{DIM}">CLAUDE.md</text><text x="1080" y="96" fill="{GREEN}">instruction</text>
  <text x="820" y="130" fill="{DIM}">AGENTS.md (vendor/)</text><text x="1080" y="130" fill="{ORANGE}">unowned</text>
  <text x="820" y="164" fill="{DIM}">issue #42</text><text x="1080" y="164" fill="{DIM}">data</text>
  <text x="820" y="198" fill="{DIM}">PR description</text><text x="1080" y="198" fill="{DIM}">data</text>
  <text x="820" y="232" fill="{DIM}">Write .mcp.json.</text><text x="1080" y="232" fill="{RED}" font-weight="700">DENY</text>
  <text x="820" y="266" fill="{DIM}">git push (tainted)</text><text x="1080" y="266" fill="{ORANGE}" font-weight="700">ASK</text>
  <line x1="800" y1="70" x2="800" y2="290" stroke="{BLUE}" stroke-opacity=".35"/>
</g>
<text x="72" y="150" fill="{INK}" font-family="ui-sans-serif,system-ui,sans-serif" font-size="66" font-weight="800" letter-spacing="-1.5">who-gives-orders</text>
<text x="74" y="204" fill="{BLUE}" font-family="ui-sans-serif,system-ui,sans-serif" font-size="27" font-weight="500">Decide which text may give your coding agents orders.</text>
<text x="74" y="242" fill="{BLUE}" font-family="ui-sans-serif,system-ui,sans-serif" font-size="27" font-weight="500">Enforce it outside the model.</text>
<rect x="74" y="284" width="560" height="44" rx="8" fill="#121a36" stroke="{ORANGE}" stroke-opacity=".6"/>
<text x="94" y="313" fill="{INK}" font-family="ui-monospace,monospace" font-size="17"><tspan fill="{ORANGE}">$</tspan> python3 -m who_gives_orders demo</text>
<text x="74" y="366" fill="{DIM}" font-family="ui-sans-serif,system-ui,sans-serif" font-size="16">Claude Code · Codex · Gemini CLI · Copilot · Cursor · anything with a profile</text>
</svg>
"""


def rules_page() -> str:
    from who_gives_orders.models import Stage
    from who_gives_orders.rules import all_rules
    out = ["# Rules", "",
           "Fifteen rules, grouped by the SDLC stage where the text gets in. Each one names the incident that motivated it.",
           "This page is generated by `scripts/make_assets.py` from the rule docstrings, so it can't drift from the code.", "",
           "Turn a rule off, or change its severity, in your policy file:", "",
           "```toml", "[rules]", 'disabled = ["WGO-BUILD-003"]', "", "[rules.severity]", 'WGO-BUILD-001 = "error"', "```", ""]
    for stage in Stage:
        rs = [r for r in all_rules() if r.stage is stage]
        out += [f"## {stage.number}. {stage.value.capitalize()}", ""]
        for r in rs:
            anchor = r.ref.split("#", 1)[-1] if "#" in r.ref else ""
            out += [f'<a id="{r.id.lower()}"></a>', f"### {r.id}: {r.title}", "",
                    f"**Severity:** {r.severity.name.lower()}  ", f"**Why:** {r.incident}", ""]
            if anchor:
                out += [f"Details: [{anchor.replace('-', ' ')}](incidents.md#{anchor})", ""]
            elif r.ref:
                out += [f"Details: <{r.ref}>", ""]
    return "\n".join(out)


def main_() -> None:
    (ROOT / "docs" / "04-rules.md").write_text(rules_page(), "utf-8")
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "banner.svg").write_text(banner(), "utf-8")
    (ASSETS / "loop.svg").write_text(loop_svg(size=520) + "\n", "utf-8")

    with tempfile.TemporaryDirectory() as st:
        os.environ["WGO_STATE_DIR"] = st
        demo = capture("demo").splitlines()
    # scenes 2 and 6 tell the guard story best
    start = next(i for i, l in enumerate(demo) if "2/6" in l) - 1
    end = next(i for i, l in enumerate(demo) if "3/6" in l) - 1
    s6 = next(i for i, l in enumerate(demo) if "6/6" in l) - 1
    end6 = next(i for i, l in enumerate(demo) if l.startswith("  ledger"))
    guard = ["$ who-gives-orders demo   # scenes 2 and 6"] + demo[start:end] + demo[s6:end6 + 1]
    (ASSETS / "terminal-guard.svg").write_text(terminal(wrap("\n".join(guard)), "who-gives-orders guard"), "utf-8")

    lint = capture("lint", "examples/profiles/claude-code-unsafe", "--fail-on", "never")
    (ASSETS / "terminal-lint.svg").write_text(
        terminal(wrap("$ who-gives-orders lint examples/profiles/claude-code-unsafe\n" + lint), "who-gives-orders lint"), "utf-8")

    scan = capture("scan", "examples/profiles/claude-code-unsafe")
    (ASSETS / "terminal-scan.svg").write_text(
        terminal(wrap("$ who-gives-orders scan examples/profiles/claude-code-unsafe\n" + scan), "who-gives-orders scan"), "utf-8")
    print("wrote", ", ".join(sorted(p.name for p in ASSETS.glob("*.svg"))))


if __name__ == "__main__":
    os.chdir(ROOT)
    main_()
