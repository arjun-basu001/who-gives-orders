"""Terminal colour, done the boring way. Honours NO_COLOR and non-TTY output."""

from __future__ import annotations

import os
import sys

from .models import Severity

_CODES = {"red": "31", "yellow": "33", "green": "32", "blue": "34", "dim": "2", "bold": "1", "cyan": "36"}


def enabled(stream=None) -> bool:
    stream = stream or sys.stdout
    if os.environ.get("NO_COLOR") or os.environ.get("WGO_NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return hasattr(stream, "isatty") and stream.isatty()


def paint(text: str, *styles: str) -> str:
    if not styles or not enabled():
        return text
    codes = ";".join(_CODES[s] for s in styles)
    return f"\033[{codes}m{text}\033[0m"


def severity(sev: Severity) -> str:
    return {Severity.ERROR: paint("ERROR", "red", "bold"),
            Severity.WARN: paint("WARN ", "yellow", "bold"),
            Severity.INFO: paint("INFO ", "blue")}[sev]


def rule(char: str = "─", width: int = 72) -> str:
    return paint(char * width, "dim")
