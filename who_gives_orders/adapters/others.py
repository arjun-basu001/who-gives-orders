"""Gemini CLI, GitHub Copilot and Cursor adapters (scan and lint; no guard yet).

Gemini CLI (geminicli.com/docs, checked November 2026)
    instructions: GEMINI.md (any directory), or the names in context.fileName
    config:       .gemini/settings.json, ~/.gemini/settings.json  (mcpServers)

GitHub Copilot (docs.github.com/copilot, checked November 2026)
    instructions: .github/copilot-instructions.md, .github/instructions/**/*.instructions.md,
                  AGENTS.md, CLAUDE.md and GEMINI.md (agent instructions)
    config:       .vscode/mcp.json ("servers"), .mcp.json ("mcpServers")

Cursor (cursor.com/docs, checked November 2026)
    instructions: .cursor/rules/**/*.mdc, AGENTS.md, CLAUDE.md
    config:       .cursor/mcp.json, ~/.cursor/mcp.json  (mcpServers)
"""

from __future__ import annotations

from pathlib import Path

from ..models import AgentProfile
from .common import CodeOwners, find_named, instruction_source, mcp_credentials, mcp_from_mapping, read_json, rel, walk


def _servers(profile: AgentProfile, raw: dict, where: str) -> None:
    profile.mcp_servers += mcp_from_mapping(raw, where)
    profile.credentials += mcp_credentials(profile.mcp_servers, raw)


def detect_gemini(root: Path, home: Path | None = None) -> AgentProfile | None:
    owners = CodeOwners(root)
    profile = AgentProfile("gemini-cli", "Gemini CLI")
    names = {"GEMINI.md"}
    for sf in [root / ".gemini" / "settings.json"] + ([home / ".gemini" / "settings.json"] if home else []):
        if sf.exists():
            data = read_json(sf)
            profile.config_files.append(rel(sf, root))
            ctx = (data.get("context") or {}).get("fileName") or data.get("contextFileName")
            if isinstance(ctx, str):
                names.add(ctx)
            elif isinstance(ctx, list):
                names |= {str(n) for n in ctx}
            _servers(profile, data.get("mcpServers") or {}, rel(sf, root))
            tools = data.get("tools") or {}
            if data.get("autoAccept") or tools.get("autoAccept") or data.get("yolo"):
                profile.unrestricted, profile.permission_mode = True, "autoAccept"
    for p in find_named(root, names):
        profile.instruction_sources.append(instruction_source(p, root, owners))
    return profile if (profile.instruction_sources or profile.config_files) else None


def detect_copilot(root: Path, home: Path | None = None) -> AgentProfile | None:
    owners = CodeOwners(root)
    profile = AgentProfile("copilot", "GitHub Copilot")
    main = root / ".github" / "copilot-instructions.md"
    if main.exists():
        profile.instruction_sources.append(instruction_source(main, root, owners))
    inst_dir = root / ".github" / "instructions"
    if inst_dir.is_dir():
        for p in walk(inst_dir):
            if p.name.endswith(".instructions.md"):
                profile.instruction_sources.append(instruction_source(p, root, owners, "rules"))
    for p in find_named(root, {"AGENTS.md"}):
        profile.instruction_sources.append(instruction_source(p, root, owners))
    vs = root / ".vscode" / "mcp.json"
    if vs.exists():
        profile.config_files.append(".vscode/mcp.json")
        _servers(profile, read_json(vs).get("servers") or {}, ".vscode/mcp.json")
    if (root / ".mcp.json").exists() and (main.exists() or vs.exists()):
        profile.config_files.append(".mcp.json")
        _servers(profile, read_json(root / ".mcp.json").get("mcpServers") or {}, ".mcp.json")
    has_copilot = main.exists() or inst_dir.is_dir() or vs.exists()
    return profile if has_copilot else None


def detect_cursor(root: Path, home: Path | None = None) -> AgentProfile | None:
    owners = CodeOwners(root)
    profile = AgentProfile("cursor", "Cursor")
    rules = root / ".cursor" / "rules"
    if rules.is_dir():
        for p in walk(rules):
            if p.suffix in (".mdc", ".md"):
                profile.instruction_sources.append(instruction_source(p, root, owners, "rules"))
    legacy = root / ".cursorrules"
    if legacy.exists():
        profile.instruction_sources.append(instruction_source(legacy, root, owners, "rules"))
    for mf in [root / ".cursor" / "mcp.json"] + ([home / ".cursor" / "mcp.json"] if home else []):
        if mf.exists():
            profile.config_files.append(rel(mf, root))
            _servers(profile, read_json(mf).get("mcpServers") or {}, rel(mf, root))
    if not (rules.is_dir() or legacy.exists() or profile.config_files):
        return None
    for p in find_named(root, {"AGENTS.md", "CLAUDE.md"}):
        profile.instruction_sources.append(instruction_source(p, root, owners))
    return profile
