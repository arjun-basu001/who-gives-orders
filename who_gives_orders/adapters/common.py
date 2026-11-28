"""Helpers every adapter shares: lenient file readers, CODEOWNERS, CI workflows.

Adapters read vendor files. Vendor files have comments in JSON, missing keys
and formats that change between releases. So every reader here is lenient:
it returns what it can understand and never raises on a file it can't parse.
A missing signal is reported as unknown, not as safe.
"""

from __future__ import annotations

import fnmatch
import json
import re
import tomllib
from pathlib import Path

from ..models import McpServer, Source, Trust, Workflow, capabilities_of_tool_name

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".tox", ".mypy_cache"}
IGNORE_MARKER = ".who-gives-orders-ignore"
THIRD_PARTY_DIRS = ("vendor/", "third_party/", "third-party/", "external/", "deps/")


def read_json(path: Path) -> dict:
    """JSON with // and /* */ comments and trailing commas tolerated (VS Code style)."""
    try:
        text = path.read_text("utf-8")
    except OSError:
        return {}
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r'(?m)(^|[^:"\\])//.*$', r"\1", text)
    text = re.sub(r",\s*([}\]])", r"\1", text)
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def read_toml(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text("utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def walk(root: Path, max_depth: int = 6):
    root = root.resolve()
    stack = [(root, 0)]
    while stack:
        here, depth = stack.pop()
        try:
            entries = sorted(here.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir():
                # A `.who-gives-orders-ignore` file marks a directory of fixtures, not live config.
                if (entry.name not in SKIP_DIRS and depth < max_depth and not entry.is_symlink()
                        and not (entry / IGNORE_MARKER).exists()):
                    stack.append((entry, depth + 1))
            else:
                yield entry


class CodeOwners:
    """Just enough CODEOWNERS to answer: does someone own this file?"""

    def __init__(self, root: Path):
        self.rules: list[tuple[str, list[str]]] = []
        for candidate in (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS"):
            path = root / candidate
            if path.exists():
                for line in path.read_text("utf-8", errors="replace").splitlines():
                    line = line.split("#", 1)[0].strip()
                    if line:
                        pattern, *owners = line.split()
                        if owners:
                            self.rules.append((pattern, owners))
                break

    def owner(self, relpath: str) -> str | None:
        found = None
        for pattern, owners in self.rules:  # last match wins, as on GitHub
            pat = pattern.lstrip("/")
            if pat.endswith("/"):
                pat += "**"
            if fnmatch.fnmatch(relpath, pat) or fnmatch.fnmatch(relpath, f"**/{pat}") or pattern == "*":
                found = " ".join(owners)
        return found


def instruction_source(path: Path, root: Path, owners: CodeOwners, kind: str = "instruction-file") -> Source:
    r = rel(path, root)
    owner = owners.owner(r)
    if any(r.startswith(d) or f"/{d}" in f"/{r}" for d in THIRD_PARTY_DIRS):
        return Source(r, kind, Trust.UNOWNED, owner, "third-party code ships its own instructions; the agent will read them")
    return Source(r, kind, Trust.INSTRUCTION if owner else Trust.UNOWNED, owner,
                  "" if owner else "no CODEOWNERS entry covers this file, so changes to it need no reviewer")


def find_named(root: Path, names: set[str]) -> list[Path]:
    return [p for p in walk(root) if p.name in names]


def mcp_from_mapping(servers: dict, defined_in: str) -> list[McpServer]:
    out = []
    for name, spec in (servers or {}).items():
        if not isinstance(spec, dict):
            continue
        url = str(spec.get("url") or spec.get("httpUrl") or spec.get("serverUrl") or "")
        transport = str(spec.get("type") or spec.get("transport") or ("http" if url else "stdio"))
        command = " ".join([str(spec.get("command", ""))] + [str(a) for a in spec.get("args", []) or []]).strip()
        headers = spec.get("headers") or {}
        env = spec.get("env") or {}
        authed = None
        if url:
            authed = bool(headers.get("Authorization") or headers.get("authorization") or spec.get("oauth") or spec.get("auth") or spec.get("bearer_token_env_var"))
        caps = capabilities_of_tool_name(f"{name} {command} {url}")
        blob = f"{name} {command} {url}".lower()
        if "github" in blob or "gitlab" in blob:
            caps |= {"read-untrusted", "read-private", "write-repo", "network-out"}
        if any(k in blob for k in ("fetch", "browser", "puppeteer", "playwright", "web")):
            caps |= {"read-untrusted", "network-out"}
        if any(k in blob for k in ("slack", "gmail", "email", "jira", "linear", "notion")):
            caps |= {"read-untrusted", "read-private", "network-out"}
        if any(k in blob for k in ("postgres", "mysql", "sqlite", "snowflake", "bigquery", "db")):
            caps |= {"read-private"}
        if any(k in str(env).lower() for k in ("token", "key", "secret", "password")):
            caps.add("read-private")
        out.append(McpServer(name=name, transport=transport, command=command, url=url,
                             authenticated=authed, enabled=not spec.get("disabled", False),
                             capabilities=caps, defined_in=defined_in))
    return out


def mcp_credentials(servers: list[McpServer], raw: dict) -> list[str]:
    creds = []
    for name, spec in (raw or {}).items():
        if isinstance(spec, dict):
            for key in (spec.get("env") or {}):
                if any(k in key.upper() for k in ("TOKEN", "KEY", "SECRET", "PASSWORD", "PAT")):
                    creds.append(f"{key} via mcp:{name}")
    return creds


# --- CI workflows ------------------------------------------------------------

AGENT_PATTERNS = {
    "claude-code": [r"anthropics/claude-code-action", r"(^|\s)claude\s+(-p|--print|--dangerously|--permission-mode)", r"npx\s+@anthropic-ai/claude-code"],
    "codex": [r"openai/codex-action", r"(^|\s)codex\s+exec", r"npx\s+@openai/codex"],
    "gemini-cli": [r"google-github-actions/run-gemini-cli", r"(^|\s)gemini\s+(-p|--prompt|--yolo)"],
    "copilot": [r"(^|\s)copilot\s+(-p|--prompt|--allow-all-tools)"],
    "cursor": [r"cursor-agent\s"],
    "amazon-q": [r"(^|\s)q\s+chat\b"],
}
DANGEROUS_FLAGS = [
    "--dangerously-skip-permissions", "bypassPermissions", "--yolo",
    "--dangerously-bypass-approvals-and-sandbox", "danger-full-access",
    "--allow-all-tools", "--trust-all-tools", "--no-interactive",
    "approval_policy=never", "--ask-for-approval never", "-a never", "--full-auto",
]
UNTRUSTED_TRIGGERS = ["issues", "issue_comment", "pull_request_target", "pull_request_review_comment", "discussion", "discussion_comment"]


def scan_workflows(root: Path) -> list[Workflow]:
    found = []
    wf_dir = root / ".github" / "workflows"
    if not wf_dir.is_dir():
        return found
    for path in sorted(list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml"))):
        text = path.read_text("utf-8", errors="replace")
        invocations = sorted({agent for agent, pats in AGENT_PATTERNS.items() if any(re.search(p, text, re.M) for p in pats)})
        if not invocations:
            continue
        triggers = [t for t in UNTRUSTED_TRIGGERS if re.search(rf"(^|\s|\[|,)\s*{t}\s*[:,\]\n]", _on_block(text))]
        flags = [f for f in DANGEROUS_FLAGS if f in text]
        secrets = sorted(set(re.findall(r"secrets\.([A-Za-z0-9_]+)", text)))
        reads_text = bool(re.search(r"github\.event\.(pull_request|issue)\.(body|title)|github\.event\.comment\.body", text))
        found.append(Workflow(rel(path, root), invocations, flags, triggers, secrets, reads_text))
    return found


def _on_block(text: str) -> str:
    """The `on:` section of a workflow, roughly. Good enough for trigger names."""
    m = re.search(r"(?ms)^(?:on|\"on\"|'on'|true):\s*(.*?)(?=^\S)", text + "\nzz:")
    return m.group(1) if m else ""
