"""Load and validate a policy file. Standard library only (tomllib, Python 3.11+)."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from .models import Severity

_SECTIONS = {"meta", "instructions", "protected", "registries", "start", "guard", "rules"}


@dataclass
class Policy:
    name: str = "default"
    instruction_files: list[str] = field(default_factory=list)
    protected_paths: list[str] = field(default_factory=list)
    approved_registries: list[str] = field(default_factory=list)
    forbidden_start_dirs: list[str] = field(default_factory=list)
    privileged: list[str] = field(default_factory=list)
    always_deny: list[str] = field(default_factory=list)
    untrusted_commands: list[str] = field(default_factory=list)
    untrusted_tool_fragments: list[str] = field(default_factory=list)
    disabled_rules: list[str] = field(default_factory=list)
    severity_overrides: dict[str, Severity] = field(default_factory=dict)
    source: str = "built-in default"


class PolicyError(ValueError):
    pass


def _list(table: dict, key: str, where: str) -> list[str]:
    value = table.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise PolicyError(f"[{where}] {key} must be a list of strings")
    return value


def load(path: str | Path | None = None) -> Policy:
    if path is None:
        text = resources.files("who_gives_orders").joinpath("policies/default.toml").read_text("utf-8")
        source = "built-in default"
    else:
        text = Path(path).read_text("utf-8")
        source = str(path)
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise PolicyError(f"{source}: not valid TOML: {exc}") from exc

    unknown = set(data) - _SECTIONS
    if unknown:
        raise PolicyError(f"{source}: unknown section(s): {', '.join(sorted(unknown))}")

    rules = data.get("rules", {})
    overrides: dict[str, Severity] = {}
    for rule_id, level in rules.get("severity", {}).items():
        try:
            overrides[rule_id] = Severity[str(level).upper()]
        except KeyError as exc:
            raise PolicyError(f"[rules.severity] {rule_id}: '{level}' is not info, warn or error") from exc

    guard = data.get("guard", {})
    return Policy(
        name=data.get("meta", {}).get("name", "custom"),
        instruction_files=_list(data.get("instructions", {}), "files", "instructions"),
        protected_paths=_list(data.get("protected", {}), "paths", "protected"),
        approved_registries=_list(data.get("registries", {}), "approved", "registries"),
        forbidden_start_dirs=_list(data.get("start", {}), "forbidden_dirs", "start"),
        privileged=_list(guard, "privileged", "guard"),
        always_deny=_list(guard, "always_deny", "guard"),
        untrusted_commands=_list(guard, "untrusted_commands", "guard"),
        untrusted_tool_fragments=_list(guard, "untrusted_tool_fragments", "guard"),
        disabled_rules=_list(rules, "disabled", "rules"),
        severity_overrides=overrides,
        source=source,
    )
