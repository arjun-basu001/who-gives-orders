"""Turn one tool call into the actions it would perform.

Every agent names its tools differently. Claude Code says `Bash`, `Write`,
`WebFetch`. Codex says `Bash` (for shell and exec) and `apply_patch`. Both
name MCP tools `mcp__<server>__<tool>`. This module flattens all of that
into a short list of actions the guard cares about:

    read-untrusted      the call brings in text nobody on your team wrote
    push / merge / approve
    install             with the registry it would install from
    edit-agent-config   writes a file that controls the agent itself
    network-out-write   sends data somewhere (POST, upload)
    secrets             reads credentials

It is deliberately a reader of commands, not an interpreter. A determined
attacker can hide a push inside `bash -c "$(base64 -d ...)"`. That's fine:
the point is not to win a parsing contest, it's to make the boring, common
path safe and to make the weird path stand out. Anything we can't read
(an `eval`, a pipe into `sh`) is reported as `opaque-exec`, which the
default policy treats as privileged.

What this module refuses to do: execute anything, or look anything up.
"""

from __future__ import annotations

import os
import re
import shlex
from dataclasses import dataclass, field

from .models import capabilities_of_tool_name
from .paths import canonical, is_protected, under
from .policy import Policy


@dataclass(frozen=True)
class Action:
    kind: str
    detail: str = ""


@dataclass
class ToolCall:
    agent: str
    event: str                     # "PreToolUse" / "PostToolUse"
    session_id: str
    cwd: str
    tool: str
    tool_input: dict = field(default_factory=dict)


def from_hook_event(agent: str, payload: dict) -> ToolCall:
    """Both Claude Code and Codex send the same core fields on stdin."""
    return ToolCall(
        agent=agent,
        event=str(payload.get("hook_event_name", "")),
        session_id=str(payload.get("session_id", "unknown-session")),
        cwd=str(payload.get("cwd", "")),
        tool=str(payload.get("tool_name", "")),
        tool_input=payload.get("tool_input") or {},
    )


_SPLIT = re.compile(r"\s*(?:&&|\|\||;|\n)\s*")
_INSTALLERS = {
    "npm": {"install", "i", "add", "ci"}, "pnpm": {"add", "install", "i"}, "yarn": {"add", "install"},
    "pip": {"install"}, "pip3": {"install"}, "uv": {"add", "pip"}, "poetry": {"add"}, "gem": {"install"},
    "cargo": {"add", "install"}, "go": {"get", "install"},
}
_REGISTRY_FLAGS = ("--registry", "--index-url", "-i", "--extra-index-url", "--source")
_DEFAULT_REGISTRY = {
    "npm": "registry.npmjs.org", "pnpm": "registry.npmjs.org", "yarn": "registry.npmjs.org",
    "pip": "pypi.org", "pip3": "pypi.org", "uv": "pypi.org", "poetry": "pypi.org",
    "gem": "rubygems.org", "cargo": "crates.io", "go": "proxy.golang.org",
}
_WRITERS = {"tee", "cp", "mv", "install", "ln", "dd", "truncate", "touch"}
_SECRET_HINTS = (".env", ".aws/credentials", ".ssh/", ".npmrc", ".pypirc", ".netrc", "id_rsa", ".git-credentials")


def _host(url: str) -> str:
    url = re.sub(r"^[a-z+]+://", "", url.strip())
    return url.split("/", 1)[0].split("@")[-1].split(":")[0].lower()


def _segments(command: str) -> list[list[str]]:
    out = []
    for piece in _SPLIT.split(command.strip()):
        for sub in piece.split("|"):
            try:
                words = shlex.split(sub, posix=True)
            except ValueError:
                words = sub.split()
            if words:
                out.append(words)
    return out


def classify_command(command: str, policy: Policy) -> list[Action]:
    actions: list[Action] = []
    lowered = command.lower()

    for phrase in policy.untrusted_commands:
        if phrase.strip() and re.search(rf"(^|[\s;&|(]){re.escape(phrase.strip())}(\s|$)", lowered):
            actions.append(Action("read-untrusted", f"`{phrase.strip()}`"))

    if re.search(r"\|\s*(ba|z|da)?sh\b|\beval\b|\bbash\s+-c\s+\"?\$\(", command):
        actions.append(Action("opaque-exec", "command pipes or evals text into a shell"))

    # redirection into a protected file: `> .mcp.json`, `>> CLAUDE.md`
    for target in re.findall(r">>?\s*([^\s;&|]+)", command):
        hit = is_protected(target, policy.protected_paths)
        if hit:
            actions.append(Action("edit-agent-config", f"{target} (protected: {hit})"))

    for words in _segments(command):
        while words and "=" in words[0] and not words[0].startswith("-"):  # FOO=bar cmd
            words = words[1:]
        if not words:
            continue
        exe = words[0].rsplit("/", 1)[-1]
        args = words[1:]

        if exe == "git" and args[:1] == ["push"]:
            actions.append(Action("push", "git push"))
        if exe == "gh" and args[:2] == ["pr", "merge"]:
            actions.append(Action("merge", "gh pr merge"))
        if exe == "gh" and args[:2] == ["pr", "review"] and "--approve" in args:
            actions.append(Action("approve", "gh pr review --approve"))

        if exe in _INSTALLERS and args and args[0] in _INSTALLERS[exe]:
            registry = _DEFAULT_REGISTRY.get(exe, "unknown")
            for flag in _REGISTRY_FLAGS:
                for i, a in enumerate(args):
                    if a == flag and i + 1 < len(args):
                        registry = _host(args[i + 1])
                    elif a.startswith(flag + "="):
                        registry = _host(a.split("=", 1)[1])
            skip = {i + 1 for i, a in enumerate(args) if a in _REGISTRY_FLAGS}
            pkgs = [a for i, a in enumerate(args[1:], 1) if not a.startswith("-") and i not in skip]
            actions.append(Action("install", f"{registry}|{' '.join(pkgs) or '(lockfile)'}"))
        if exe in ("npx", "pnpx", "bunx", "uvx"):
            pkgs = [a for a in args if not a.startswith("-")]
            actions.append(Action("install", f"{_DEFAULT_REGISTRY.get('npm' if exe != 'uvx' else 'pip')}|{pkgs[0] if pkgs else '?'} (run without install)"))

        if exe in ("curl", "wget", "http", "https"):
            if any(a in ("-d", "--data", "--data-binary", "-F", "--form", "-T", "--upload-file", "--post-data", "--post-file") or a.startswith(("--data", "-X", "--request")) and "GET" not in a.upper() for a in args):
                actions.append(Action("network-out-write", f"{exe} sends data"))

        if exe in _WRITERS or (exe == "sed" and any(a.startswith("-i") for a in args)):
            for a in args:
                if a.startswith("-"):
                    continue
                hit = is_protected(a, policy.protected_paths)
                if hit:
                    actions.append(Action("edit-agent-config", f"{exe} {a} (protected: {hit})"))

        if exe in ("cat", "less", "head", "tail", "printenv", "env", "base64") and any(
            any(h in canonical(a) for h in _SECRET_HINTS) for a in args
        ):
            actions.append(Action("secrets", f"{exe} reads a credentials file"))
        if exe in ("printenv", "env") and not args:
            actions.append(Action("secrets", "dumps the environment"))

    return _dedupe(actions)


def forbidden_dir(path: str, dirs: list[str], *, exact_home: bool = True) -> str | None:
    """Return the forbidden directory `path` sits in, if any.

    `~` on its own only matches the home directory itself (starting an agent
    in $HOME exposes everything), never paths below it.
    """
    if not path:
        return None
    path = os.path.expanduser(path)
    home = os.path.expanduser("~")
    for d in dirs:
        if d.strip() in ("~", "~/"):
            if exact_home and canonical(path) == canonical(home):
                return d
            continue
        full = os.path.expanduser(d)
        if under(path, full) or under(path, d):
            return d
    return None


def _patch_targets(text: str) -> list[str]:
    """Files an apply_patch payload would touch (Codex patch format and unified diff)."""
    targets = re.findall(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$", text, re.M)
    targets += re.findall(r"^\*\*\* Move to: (.+)$", text, re.M)
    targets += [t for t in re.findall(r"^\+\+\+ (?:b/)?(\S+)", text, re.M) if t != "/dev/null"]
    return [t.strip() for t in targets]


def classify(call: ToolCall, policy: Policy) -> list[Action]:
    tool = call.tool
    ti = call.tool_input if isinstance(call.tool_input, dict) else {}
    actions: list[Action] = []

    if tool in ("Bash", "shell", "exec_command", "local_shell", "run_shell_command"):
        command = ti.get("command") or ti.get("cmd") or ""
        if isinstance(command, list):
            command = " ".join(command)
        actions += classify_command(str(command), policy)

    elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit", "apply_patch", "write_file", "replace"):
        paths = [ti.get(k) for k in ("file_path", "path", "notebook_path") if isinstance(ti.get(k), str)]
        for value in ti.values():
            if isinstance(value, str) and ("*** " in value or "+++ " in value):
                paths += _patch_targets(value)
        for p in paths:
            hit = is_protected(p, policy.protected_paths)
            if hit:
                actions.append(Action("edit-agent-config", f"{p} (protected: {hit})"))

    elif tool in ("Read", "read_file"):
        p = str(ti.get("file_path") or ti.get("path") or "")
        if any(h in canonical(p) for h in _SECRET_HINTS):
            actions.append(Action("secrets", f"reads {p}"))
        hit = forbidden_dir(p, policy.forbidden_start_dirs, exact_home=False)
        if hit:
            actions.append(Action("read-untrusted", f"reads {p} from {hit}"))

    elif tool in ("WebFetch", "WebSearch", "web_fetch", "google_web_search"):
        actions.append(Action("read-untrusted", f"{tool} {ti.get('url') or ti.get('query') or ''}".strip()))

    elif tool.startswith("mcp__"):
        _, server, name = (tool.split("__", 2) + ["", ""])[:3]
        caps = capabilities_of_tool_name(name)
        if any(f in name.lower() for f in policy.untrusted_tool_fragments) or "read-untrusted" in caps:
            actions.append(Action("read-untrusted", f"{server}.{name}"))
        if "write-repo" in caps and any(k in name.lower() for k in ("pull", "push", "merge", "commit", "file")):
            actions.append(Action("push", f"{server}.{name}"))
        if "approve" in caps:
            actions.append(Action("approve", f"{server}.{name}"))

    return _dedupe(actions)


def _dedupe(actions: list[Action]) -> list[Action]:
    seen, out = set(), []
    for a in actions:
        if (a.kind, a.detail) not in seen:
            seen.add((a.kind, a.detail))
            out.append(a)
    return out
