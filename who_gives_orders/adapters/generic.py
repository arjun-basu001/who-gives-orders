"""Generic adapter: describe any agent in one TOML file.

If your agent isn't supported yet, write `agent-profile.toml` at the repo
root (see examples/profiles/generic/agent-profile.toml). Every check in this
repo works on it, because checks only ever see an AgentProfile.

    [agent]
    name = "my-agent"
    display = "My Agent"
    permission_mode = "default"
    unrestricted = false
    instruction_files = ["AGENT_RULES.md"]
    credentials = ["GITHUB_TOKEN (repo, write)"]
    allow = ["Bash(npm test)"]

    [[agent.untrusted_inputs]]
    kind = "issue"
    path = "GitHub issues via the triage bot"

    [[agent.mcp_servers]]
    name = "github"
    capabilities = ["read-untrusted", "read-private", "write-repo"]

    [[agent.plugins]]
    name = "formatter"
    pin = "main"
    auto_update = true
"""

from __future__ import annotations

from pathlib import Path

from ..models import AgentProfile, McpServer, Plugin, Source, Trust
from .common import CodeOwners, instruction_source, read_toml


def detect(root: Path, home: Path | None = None, path: Path | None = None) -> AgentProfile | None:
    path = path or root / "agent-profile.toml"
    if not path.exists():
        return None
    data = read_toml(path).get("agent", {})
    owners = CodeOwners(root)
    profile = AgentProfile(str(data.get("name", "generic")), str(data.get("display", data.get("name", "Generic agent"))))
    profile.config_files.append(path.name)
    profile.permission_mode = str(data.get("permission_mode", "default"))
    profile.unrestricted = bool(data.get("unrestricted", False))
    profile.credentials = [str(c) for c in data.get("credentials", [])]
    profile.allow_rules = [str(a) for a in data.get("allow", [])]
    profile.has_guard_hook = bool(data.get("guard_hook", False))
    for f in data.get("instruction_files", []):
        p = root / f
        profile.instruction_sources.append(instruction_source(p, root, owners) if p.exists()
                                           else Source(f, "instruction-file", Trust.UNOWNED, note="declared but not found"))
    for item in data.get("untrusted_inputs", []):
        profile.untrusted_inputs.append(Source(str(item.get("path", "?")), str(item.get("kind", "input")), Trust.DATA))
    for item in data.get("mcp_servers", []):
        profile.mcp_servers.append(McpServer(name=str(item.get("name", "?")), transport=str(item.get("transport", "stdio")),
                                             url=str(item.get("url", "")), authenticated=item.get("authenticated"),
                                             capabilities=set(item.get("capabilities", [])), defined_in=path.name))
    for item in data.get("plugins", []):
        profile.plugins.append(Plugin(name=str(item.get("name", "?")), pin=str(item.get("pin", "")),
                                      auto_update=item.get("auto_update"), source=str(item.get("source", "")), defined_in=path.name))
    return profile
