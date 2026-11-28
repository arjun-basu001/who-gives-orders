"""Codex CLI adapter.

Reads, per the Codex docs (developers.openai.com/codex, checked November 2026):

- instruction files: AGENTS.md (any directory)
- config: ~/.codex/config.toml and .codex/config.toml (project config loads
  only when the project is trusted)
  - sandbox_mode: read-only | workspace-write | danger-full-access
  - approval_policy: on-request | never | { granular = ... }
  - [mcp_servers.<name>]
- hooks: .codex/hooks.json, ~/.codex/hooks.json, or [hooks] in config.toml
"""

from __future__ import annotations

from pathlib import Path

from ..models import AgentProfile
from .common import CodeOwners, find_named, instruction_source, mcp_credentials, mcp_from_mapping, read_json, read_toml, rel

NAME, DISPLAY = "codex", "Codex CLI"


def detect(root: Path, home: Path | None = None) -> AgentProfile | None:
    owners = CodeOwners(root)
    profile = AgentProfile(NAME, DISPLAY)

    for p in find_named(root, {"AGENTS.md", "AGENTS.override.md"}):
        profile.instruction_sources.append(instruction_source(p, root, owners))

    configs = [root / ".codex" / "config.toml"]
    if home:
        configs.append(home / ".codex" / "config.toml")
    raw_mcp: dict = {}
    for cf in configs:
        if not cf.exists():
            continue
        data = read_toml(cf)
        profile.config_files.append(rel(cf, root))
        sandbox = str(data.get("sandbox_mode", ""))
        approval = data.get("approval_policy", "")
        if sandbox:
            profile.permission_mode = f"sandbox_mode={sandbox}, approval_policy={approval or 'default'}"
        if sandbox == "danger-full-access":
            profile.unrestricted = True
        if approval == "never":
            profile.notes.append("approval_policy = never: Codex will not stop to ask before acting")
        raw_mcp.update(data.get("mcp_servers") or {})
        if "who-gives-orders" in str(data.get("hooks", "")) or "who_gives_orders" in str(data.get("hooks", "")):
            profile.has_guard_hook = True

    for hf in [root / ".codex" / "hooks.json"] + ([home / ".codex" / "hooks.json"] if home else []):
        if hf.exists():
            profile.config_files.append(rel(hf, root))
            if "who-gives-orders" in hf.read_text("utf-8", errors="replace") or "who_gives_orders" in hf.read_text("utf-8", errors="replace"):
                profile.has_guard_hook = True

    profile.mcp_servers = mcp_from_mapping(raw_mcp, ".codex/config.toml")
    profile.credentials += mcp_credentials(profile.mcp_servers, raw_mcp)

    if not (profile.instruction_sources or profile.config_files):
        return None
    return profile
