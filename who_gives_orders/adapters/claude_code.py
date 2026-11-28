"""Claude Code adapter (primary, tested end to end).

Reads, per the Claude Code docs (code.claude.com/docs, checked November 2026):

- instruction files: CLAUDE.md (any directory), .claude/CLAUDE.md, .claude/rules/*.md
- settings: ~/.claude/settings.json, .claude/settings.json, .claude/settings.local.json
  - permissions.allow / deny / ask, permissions.defaultMode
  - enableAllProjectMcpServers / enabledMcpjsonServers
  - hooks (to see whether a guard is installed)
- project MCP servers: .mcp.json  (mcpServers)
"""

from __future__ import annotations

from pathlib import Path

from ..models import AgentProfile, Plugin, Source, Trust
from .common import CodeOwners, find_named, instruction_source, mcp_credentials, mcp_from_mapping, read_json, rel, walk

NAME, DISPLAY = "claude-code", "Claude Code"
UNRESTRICTED_MODES = {"bypassPermissions"}


def detect(root: Path, home: Path | None = None) -> AgentProfile | None:
    owners = CodeOwners(root)
    profile = AgentProfile(NAME, DISPLAY)

    for p in find_named(root, {"CLAUDE.md"}):
        profile.instruction_sources.append(instruction_source(p, root, owners))
    rules_dir = root / ".claude" / "rules"
    if rules_dir.is_dir():
        for p in walk(rules_dir):
            if p.suffix == ".md":
                profile.instruction_sources.append(instruction_source(p, root, owners, "rules"))

    settings_files = [root / ".claude" / "settings.json", root / ".claude" / "settings.local.json"]
    if home:
        settings_files.append(home / ".claude" / "settings.json")
    raw_mcp: dict = {}
    for sf in settings_files:
        if not sf.exists():
            continue
        data = read_json(sf)
        profile.config_files.append(rel(sf, root))
        perms = data.get("permissions") or {}
        profile.allow_rules += [str(r) for r in perms.get("allow", []) or []]
        profile.deny_rules += [str(r) for r in perms.get("deny", []) or []]
        mode = perms.get("defaultMode") or data.get("defaultMode")
        if mode:
            profile.permission_mode = str(mode)
            profile.unrestricted = profile.unrestricted or mode in UNRESTRICTED_MODES
        if data.get("enableAllProjectMcpServers"):
            profile.auto_approves_project_mcp = True
        hooks = data.get("hooks") or {}
        if "who-gives-orders" in str(hooks) or "who_gives_orders" in str(hooks):
            profile.has_guard_hook = True
        raw_mcp.update(data.get("mcpServers") or {})
        for key in ("enabledPlugins", "plugins"):
            for name in (data.get(key) or {}):
                profile.plugins.append(Plugin(name=str(name), defined_in=rel(sf, root)))

    mcp_file = root / ".mcp.json"
    if mcp_file.exists():
        profile.config_files.append(".mcp.json")
        raw_mcp.update(read_json(mcp_file).get("mcpServers") or {})
    profile.mcp_servers = mcp_from_mapping(raw_mcp, ".mcp.json")
    profile.credentials += mcp_credentials(profile.mcp_servers, raw_mcp)

    for rule in profile.allow_rules:
        low = rule.lower()
        if low.startswith(("webfetch", "websearch")):
            profile.untrusted_inputs.append(Source(rule, "web", Trust.DATA, note="pre-approved web access"))

    if not (profile.instruction_sources or profile.config_files):
        return None
    return profile
