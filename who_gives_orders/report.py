"""Reports: text for terminals, Markdown for PR comments, HTML for humans,
SARIF for GitHub code scanning, and an SVG of the SDLC loop with each stage
coloured by its worst finding.
"""

from __future__ import annotations

import html
import json
import math

from . import __version__, ui
from .models import Finding, Severity, Stage

NAVY, BLUE, ORANGE, RED, GREEN, INK = "#0a0f22", "#5aa0ee", "#eb6834", "#e5484d", "#3fb950", "#e6edf3"


def worst(findings: list[Finding], stage: Stage) -> Severity | None:
    sevs = [f.severity for f in findings if f.stage is stage]
    return max(sevs) if sevs else None


def summary(findings: list[Finding]) -> str:
    e = sum(f.severity is Severity.ERROR for f in findings)
    w = sum(f.severity is Severity.WARN for f in findings)
    return f"{e} error(s), {w} warning(s)"


def text(findings: list[Finding]) -> str:
    if not findings:
        return ui.paint("No findings. Every agent here takes orders only from text someone owns.", "green")
    out = []
    for stage in Stage:
        group = [f for f in findings if f.stage is stage]
        if not group:
            continue
        out.append(ui.paint(f"{stage.number}. {stage.value.upper()}", "bold"))
        for f in group:
            who = f" [{f.agent}]" if f.agent else ""
            out.append(f"  {ui.severity(f.severity)} {ui.paint(f.rule_id, 'cyan')}{who} {f.title}")
            out.append(f"        {ui.paint('saw:', 'dim')} {f.evidence}")
            out.append(f"        {ui.paint('fix:', 'dim')} {f.fix}")
            out.append(f"        {ui.paint('why:', 'dim')} {f.why}")
        out.append("")
    out.append(summary(findings))
    return "\n".join(out)


def markdown(findings: list[Finding], title: str = "who-gives-orders") -> str:
    lines = [f"## {title}", "", f"**{summary(findings)}**", ""]
    if not findings:
        lines.append("No findings. Every agent here takes orders only from text someone owns.")
        return "\n".join(lines) + "\n"
    lines += ["| Stage | Rule | Severity | Finding | Fix |", "|---|---|---|---|---|"]
    for f in findings:
        cell = lambda s: s.replace("|", "\\|").replace("\n", " ")  # noqa: E731
        lines.append(f"| {f.stage.value} | [{f.rule_id}]({f.ref}) | {f.severity.name} | "
                     f"{cell(f.title)}: `{cell(f.evidence)}` | {cell(f.fix)} |")
    return "\n".join(lines) + "\n"


def sarif(findings: list[Finding]) -> str:
    from .rules import all_rules
    rules = [{"id": r.id, "name": r.id, "shortDescription": {"text": r.title},
              "fullDescription": {"text": r.incident}, "helpUri": r.ref,
              "properties": {"stage": r.stage.value}} for r in all_rules()]
    level = {Severity.ERROR: "error", Severity.WARN: "warning", Severity.INFO: "note"}
    results = []
    for f in findings:
        loc = f.evidence.split(" ", 1)[0].split(":", 1)[0]
        result = {"ruleId": f.rule_id, "level": level[f.severity],
                  "message": {"text": f"{f.title}. Saw: {f.evidence}. Fix: {f.fix}"}}
        if "/" in loc or "." in loc:
            result["locations"] = [{"physicalLocation": {"artifactLocation": {"uri": loc}}}]
        results.append(result)
    return json.dumps({"version": "2.1.0",
                       "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
                       "runs": [{"tool": {"driver": {"name": "who-gives-orders", "version": __version__,
                                                     "informationUri": "https://github.com/arjun-basu001/who-gives-orders",
                                                     "rules": rules}},
                                 "results": results}]}, indent=2)


def loop_svg(findings: list[Finding] | None = None, size: int = 520) -> str:
    """The six-stage loop. With findings, each stage is coloured by its worst one."""
    findings = findings or []
    cx = cy = size / 2
    r = size * 0.34
    node = size * 0.105
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" role="img" '
             f'aria-label="The six stages of the AI-native SDLC">',
             f'<rect width="{size}" height="{size}" rx="24" fill="{NAVY}"/>',
             f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{BLUE}" stroke-opacity=".35" '
             f'stroke-width="3" stroke-dasharray="6 8"/>',
             f'<text x="{cx}" y="{cy - 6}" text-anchor="middle" fill="{INK}" font-family="ui-sans-serif,system-ui" '
             f'font-size="{size * 0.04:.0f}" font-weight="700">Who gives orders?</text>',
             f'<text x="{cx}" y="{cy + size * 0.045:.0f}" text-anchor="middle" fill="{BLUE}" '
             f'font-family="ui-monospace,monospace" font-size="{size * 0.026:.0f}">{html.escape(summary(findings)) if findings else "plan → operate → plan"}</text>']
    for i, stage in enumerate(Stage):
        a = -math.pi / 2 + i * 2 * math.pi / len(Stage)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        sev = worst(findings, stage)
        fill = {Severity.ERROR: RED, Severity.WARN: ORANGE, Severity.INFO: BLUE}.get(sev, GREEN if findings else BLUE)
        count = sum(f.stage is stage for f in findings)
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{node:.1f}" fill="{NAVY}"/>')
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{node:.1f}" fill="{fill}" fill-opacity=".18" '
                     f'stroke="{fill}" stroke-width="2.5"/>')
        parts.append(f'<text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" fill="{INK}" '
                     f'font-family="ui-sans-serif,system-ui" font-size="{size * 0.028:.0f}" font-weight="600">'
                     f'{stage.value.capitalize()}</text>')
        if findings:
            parts.append(f'<text x="{x:.1f}" y="{y + node * 0.62:.1f}" text-anchor="middle" fill="{fill}" '
                         f'font-family="ui-monospace,monospace" font-size="{size * 0.022:.0f}">{count or "ok"}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def html_report(findings: list[Finding], title: str = "who-gives-orders report") -> str:
    rows = "\n".join(
        f"<tr class='{f.severity.name.lower()}'><td>{f.stage.value}</td>"
        f"<td><a href='{html.escape(f.ref)}'>{f.rule_id}</a></td><td>{f.severity.name}</td>"
        f"<td><b>{html.escape(f.title)}</b><br><code>{html.escape(f.evidence)}</code>"
        f"<p class='why'>{html.escape(f.why)}</p></td><td>{html.escape(f.fix)}</td></tr>"
        for f in findings) or "<tr><td colspan=5>No findings.</td></tr>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>
body{{margin:0;background:{NAVY};color:{INK};font:15px/1.55 ui-sans-serif,system-ui,sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:40px 24px}}
h1{{margin:0 0 4px;font-size:28px}} .sub{{color:{BLUE};font-family:ui-monospace,monospace;margin-bottom:28px}}
.top{{display:grid;grid-template-columns:320px 1fr;gap:32px;align-items:center}}
table{{width:100%;border-collapse:collapse;margin-top:28px}}
th,td{{text-align:left;vertical-align:top;padding:12px 10px;border-bottom:1px solid #1d2747}}
th{{color:{BLUE};font-weight:600;font-size:13px;text-transform:uppercase;letter-spacing:.04em}}
tr.error td:nth-child(3){{color:{RED};font-weight:700}} tr.warn td:nth-child(3){{color:{ORANGE};font-weight:700}}
code{{color:#c9d1d9;background:#121a36;padding:2px 6px;border-radius:4px;font-size:13px;word-break:break-word}}
a{{color:{BLUE}}} .why{{color:#8b98b8;font-size:13px;margin:6px 0 0}}
@media (max-width:760px){{.top{{grid-template-columns:1fr}}}}
</style></head><body><main>
<h1>{html.escape(title)}</h1><div class="sub">{html.escape(summary(findings))} · who-gives-orders {__version__}</div>
<div class="top"><div>{loop_svg(findings, 320)}</div>
<p>Each stage of the loop is coloured by its worst finding. Every finding names the incident that motivated the rule,
so you can decide for yourself whether it applies to you.</p></div>
<table><thead><tr><th>Stage</th><th>Rule</th><th>Severity</th><th>Finding</th><th>Fix</th></tr></thead>
<tbody>{rows}</tbody></table></main></body></html>
"""
