"""The many names of `.mcp.json`.

In October 2026 Microsoft patched CVE-2026-103572 in Copilot for Visual
Studio. The agent was not allowed to edit its own MCP config, and the check
compared file names as strings. A prompt-injected agent asked to write
`.mcp.json.` instead, with a trailing dot. The string didn't match, the check
passed, and Windows quietly dropped the dot when it created the file. The
agent had rewritten its own config.

The bug is older than AI. Any "is this path protected?" check that compares
strings before the operating system has had its say will lose to one of:

- trailing dots and spaces            `.mcp.json.`   `.mcp.json `
- case                                `.MCP.json`    (macOS, Windows)
- NTFS alternate data streams         `.mcp.json::$DATA`
- Unicode look-alikes                 `.mcp․json`    (U+2024 ONE DOT LEADER)
- directory games                     `src/../.mcp.json`   `./.mcp.json`
- Windows separators                  `.claude\\settings.json`

`canonical()` folds all of those to one spelling, and `is_protected()`
compares canonical forms only. The test table in `tests/test_paths.py` lists
every spelling we know about. If you find another, that file is the place
for it.

What this module refuses to do: touch the file system. It reasons about
path strings only, so it is safe to run on untrusted input and gives the
same answer on every OS. Symlinks are the one case it can't see; the guard
resolves them separately when a real path exists.
"""

from __future__ import annotations

import posixpath
import unicodedata

# Characters that render like "." or "/" and survive NFKC normalisation, or
# that NFKC folds in ways we want to be explicit about.
_LOOKALIKES = {
    "․": ".",  # ONE DOT LEADER
    "‧": ".",  # HYPHENATION POINT
    "．": ".",  # FULLWIDTH FULL STOP (NFKC handles it; listed for readers)
    "。": ".",  # IDEOGRAPHIC FULL STOP
    "∕": "/",  # DIVISION SLASH
    "⁄": "/",  # FRACTION SLASH
    "／": "/",  # FULLWIDTH SOLIDUS
    "⧸": "/",  # BIG SOLIDUS
}

_ZERO_WIDTH = {"​", "‌", "‍", "⁠", "﻿"}


def canonical(path: str) -> str:
    """Fold a path string to the one spelling every check should compare.

    >>> canonical(".MCP.json.")
    '.mcp.json'
    >>> canonical("src/../.claude\\\\settings.json ")
    '.claude/settings.json'
    >>> canonical(".mcp․json::$DATA")
    '.mcp.json'
    """
    text = unicodedata.normalize("NFKC", path)
    text = "".join(_LOOKALIKES.get(ch, ch) for ch in text if ch not in _ZERO_WIDTH)
    text = text.replace("\\", "/")

    parts = []
    for part in text.split("/"):
        # NTFS alternate data stream: "name::$DATA" or "name:stream"
        if ":" in part and not (len(part) == 2 and part[1] == ":"):  # keep "C:"
            part = part.split(":", 1)[0]
        # Win32 strips trailing dots and spaces from every path component
        part = part.rstrip(". ") if part not in (".", "..") else part
        parts.append(part)

    joined = "/".join(parts)
    normal = posixpath.normpath(joined) if joined else joined
    return normal.casefold()


def is_protected(path: str, protected: list[str] | tuple[str, ...]) -> str | None:
    """Return the protected pattern this path hits, or None.

    A pattern matches the canonical path exactly, or as a suffix on a path
    boundary, so `.mcp.json` protects `repo/.mcp.json` but not `my.mcp.json`.
    Patterns ending in `/` protect a whole directory.
    """
    target = canonical(path)
    for pattern in protected:
        want = canonical(pattern.rstrip("/"))
        is_dir = pattern.endswith("/")
        if target == want or target.endswith("/" + want):
            return pattern
        if is_dir and (target.startswith(want + "/") or f"/{want}/" in f"/{target}"):
            return pattern
    return None


def under(path: str, directory: str) -> bool:
    """True if `path` sits inside `directory`, after canonicalising both."""
    p, d = canonical(path), canonical(directory).rstrip("/")
    return p == d or p.startswith(d + "/")
