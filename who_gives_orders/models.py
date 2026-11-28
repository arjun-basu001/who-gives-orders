"""The shared vocabulary. Adapters produce these; checks consume them.

An `AgentProfile` is one agent's setup, normalised so that rules never have
to know whether it came from a `.claude/settings.json`, a Codex
`config.toml` or a hand-written `agent-profile.toml`.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field


class Stage(enum.Enum):
    PLAN = "plan"
    BUILD = "build"
    TOOLCHAIN = "toolchain"
    REVIEW = "review"
    RELEASE = "release"
    OPERATE = "operate"

    @property
    def number(self) -> int:
        return list(Stage).index(self) + 1


class Severity(enum.IntEnum):
    INFO = 0
    WARN = 1
    ERROR = 2


class Trust(enum.Enum):
    """Who may give orders through a source."""

    INSTRUCTION = "instruction"   # meant to give orders, and owned by someone
    UNOWNED = "unowned"           # gives orders, but nobody reviews it
    DATA = "data"                 # read by the agent, must never give orders


@dataclass
class Source:
    """A piece of text the agent will read."""

    path: str
    kind: str                     # "instruction-file", "rules", "issue", "pr-text", "web", "working-dir", ...
    trust: Trust
    owner: str | None = None      # CODEOWNERS entry, if any
    note: str = ""


@dataclass
class McpServer:
    name: str
    transport: str = "stdio"      # "stdio", "http", "sse"
    command: str = ""
    url: str = ""
    authenticated: bool | None = None
    enabled: bool = True
    capabilities: set[str] = field(default_factory=set)
    defined_in: str = ""


@dataclass
class Plugin:
    name: str
    source: str = ""
    pin: str = ""
    auto_update: bool | None = None
    defined_in: str = ""


@dataclass
class Workflow:
    """A CI workflow that runs an agent."""

    path: str
    agent_invocations: list[str] = field(default_factory=list)
    dangerous_flags: list[str] = field(default_factory=list)
    untrusted_triggers: list[str] = field(default_factory=list)
    secrets: list[str] = field(default_factory=list)
    reviewer_reads_pr_text: bool = False
    plugin_autoupdate: bool | None = None


@dataclass
class AgentProfile:
    agent: str                                   # "claude-code", "codex", ...
    display: str
    instruction_sources: list[Source] = field(default_factory=list)
    untrusted_inputs: list[Source] = field(default_factory=list)
    mcp_servers: list[McpServer] = field(default_factory=list)
    plugins: list[Plugin] = field(default_factory=list)
    allow_rules: list[str] = field(default_factory=list)
    deny_rules: list[str] = field(default_factory=list)
    permission_mode: str = "default"             # vendor value, kept verbatim
    unrestricted: bool = False                   # bypass / full access / yolo
    auto_approves_project_mcp: bool = False
    credentials: list[str] = field(default_factory=list)   # e.g. "GITHUB_TOKEN (repo, write)"
    has_guard_hook: bool = False
    config_files: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def capabilities(self) -> set[str]:
        caps: set[str] = set()
        for server in self.mcp_servers:
            if server.enabled:
                caps |= server.capabilities
        for rule in self.allow_rules:
            caps |= capabilities_of_permission(rule)
        if self.unrestricted:
            caps |= {"exec", "network-out", "write-repo", "push", "install"}
        return caps


@dataclass
class Finding:
    rule_id: str
    stage: Stage
    severity: Severity
    title: str
    evidence: str
    fix: str
    why: str = ""
    ref: str = ""
    agent: str = ""


def capabilities_of_permission(rule: str) -> set[str]:
    """Rough capabilities granted by an allow rule like `Bash(git push:*)`."""
    r = rule.replace(" ", "").lower()
    caps: set[str] = set()
    if r in ("bash", "bash(*)", "bash(:*)"):
        return {"exec", "network-out", "push", "install", "write-repo"}
    if r.startswith("bash("):
        if "push" in r:
            caps.add("push")
        if any(k in r for k in ("install", "pipadd", "npmi", "yarnadd", "pnpmadd")):
            caps.add("install")
        if any(k in r for k in ("curl", "wget", "http")):
            caps |= {"network-out", "read-untrusted"}
        caps.add("exec")
    if r.startswith(("edit", "write")):
        caps.add("write-repo")
    if r.startswith(("webfetch", "websearch")):
        caps |= {"read-untrusted", "network-out"}
    if r.startswith("mcp__"):
        caps |= capabilities_of_tool_name(r)
    return caps


def capabilities_of_tool_name(name: str) -> set[str]:
    """Guess what an MCP tool can do from its name. Conservative by design."""
    n = name.lower()
    caps: set[str] = set()
    if any(k in n for k in ("issue", "comment", "discussion", "fetch", "browse", "web", "search", "email", "message", "ticket")):
        caps.add("read-untrusted")
    if any(k in n for k in ("create_pull", "push", "merge", "commit", "create_or_update_file", "update_file", "write")):
        caps |= {"write-repo", "network-out"}
    if any(k in n for k in ("private", "secret", "database", "query", "read_file", "get_file", "repo")):
        caps.add("read-private")
    if any(k in n for k in ("send", "post", "create_issue", "add_comment", "publish", "upload")):
        caps.add("network-out")
    if any(k in n for k in ("approve", "review")):
        caps.add("approve")
    return caps
