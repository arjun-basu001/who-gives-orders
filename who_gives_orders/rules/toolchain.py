"""Toolchain stage: plugins, MCP servers and the agent's own config."""

from ..models import Severity, Stage
from ..paths import canonical
from ..refs import classify_pin
from . import finding, rule

_BROAD_WRITE = {"edit", "write", "edit(*)", "write(*)", "edit(**)", "write(**)", "edit(/**)", "write(/**)", "multiedit"}
_CONFIG_HINTS = (".mcp.json", ".claude", ".codex", "claude.md", "agents.md", ".vscode", ".cursor", ".gemini")


@rule("WGO-TOOL-001", Stage.TOOLCHAIN, Severity.ERROR,
      "A plugin is pinned to something that can move",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#plugin4shell")
def floating_plugins(ctx):
    """Plugin4Shell (September 2026): a branch named after a pinned commit let a plugin repo swap code into Claude Code, Codex, Copilot and Gemini CLI."""
    for p in ctx.profiles:
        for plugin in p.plugins:
            if plugin.pin:
                verdict = classify_pin(plugin.pin)
                if not verdict.safe:
                    yield finding("WGO-TOOL-001", f"{plugin.name} pinned to '{plugin.pin}' ({verdict.kind}): {verdict.reason}",
                                  "Pin the full commit id and check no branch or tag shares its name "
                                  "(`who-gives-orders pin check`).", p.display)
            if plugin.auto_update:
                yield finding("WGO-TOOL-001", f"{plugin.name} auto-updates ({plugin.defined_in})",
                              "Turn auto-update off for plugins, at least in CI. Updates should be a reviewed change.", p.display)


@rule("WGO-TOOL-002", Stage.TOOLCHAIN, Severity.ERROR,
      "The agent can rewrite its own config",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#cve-2026-103572")
def self_editable_config(ctx):
    """CVE-2026-103572 (October 2026): a prompt-injected Copilot agent rewrote its own MCP config by adding a dot to the file name."""
    for p in ctx.profiles:
        broad = [r for r in p.allow_rules if r.replace(" ", "").lower() in _BROAD_WRITE]
        edits_freely = broad or p.unrestricted or p.permission_mode in ("acceptEdits", "bypassPermissions")
        protects = [r for r in p.deny_rules if any(h in canonical(r) for h in _CONFIG_HINTS)]
        if edits_freely and not protects and not p.has_guard_hook:
            why = ", ".join(broad) or f"permission mode {p.permission_mode}"
            yield finding("WGO-TOOL-002", f"{why}, and no deny rule or guard protects agent config files",
                          "Add deny rules such as `Edit(./.mcp.json)` and `Edit(./.claude/**)`, or install the guard, which "
                          "refuses every spelling of a protected path (trailing dots, case, look-alike characters).", p.display)


@rule("WGO-TOOL-003", Stage.TOOLCHAIN, Severity.WARN,
      "MCP servers from any cloned repo start without asking",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#project-mcp-auto-approval")
def auto_approved_mcp(ctx):
    """A `.mcp.json` in a cloned repo can launch arbitrary processes; auto-approval removes the one prompt that would have caught it."""
    for p in ctx.profiles:
        if p.auto_approves_project_mcp:
            yield finding("WGO-TOOL-003", "enableAllProjectMcpServers is true",
                          "Set it to false and list the servers you trust in enabledMcpjsonServers.", p.display)


@rule("WGO-TOOL-004", Stage.TOOLCHAIN, Severity.ERROR,
      "A remote MCP server has no authentication configured",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#mittwald-mcp")
def unauthenticated_mcp(ctx):
    """In November 2026 Mittwald traced a breach of 56 customer projects to the MCP server it built for customers' AI assistants."""
    for p in ctx.profiles:
        for s in p.mcp_servers:
            if s.url and s.authenticated is False:
                yield finding("WGO-TOOL-004", f"{s.name} -> {s.url} ({s.defined_in})",
                              "Require OAuth or a bearer token on the server, and never expose an MCP server on a public address "
                              "without one.", p.display)
