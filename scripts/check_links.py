#!/usr/bin/env python3
"""Check every relative link, image and #anchor in the repository's Markdown.

    python scripts/check_links.py          # exits 1 if anything is broken

Standard library only. It does not touch the network: http(s) links are counted
but not fetched. Anchors follow GitHub's slug rules (lowercase, punctuation
dropped, each space becomes a hyphen, repeats get -1, -2, ...).
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv"}

FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
MD_LINK = re.compile(r"!?\[(?:[^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HTML_ATTR = re.compile(r"""\b(?:src|href|srcset)=["']([^"']+)["']""")
REF_DEF = re.compile(r"^\s*\[[^\]]+\]:\s+(\S+)")
HTML_ID = re.compile(r"""\b(?:id|name)=["']([^"']+)["']""")


def slugify(text: str) -> str:
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)  # [label](url) -> label
    text = re.sub(r"<[^>]+>", "", text)  # inline html
    text = text.replace("`", "").replace("*", "")
    text = re.sub(r"(?<!\w)_|_(?!\w)", "", text)  # emphasis underscores, not snake_case
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def strip_code(lines: list[str]) -> list[tuple[int, str]]:
    """Return (line number, text) with fenced blocks removed. Inline code is kept."""
    out: list[tuple[int, str]] = []
    in_fence = False
    for n, line in enumerate(lines, start=1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        out.append((n, line))
    return out


def anchors_in(path: Path, cache: dict[Path, set[str]]) -> set[str]:
    if path in cache:
        return cache[path]
    seen: Counter[str] = Counter()
    found: set[str] = set()
    for _, line in strip_code(path.read_text(encoding="utf-8").splitlines()):
        m = HEADING.match(line)
        if m:
            base = slugify(m.group(2))
            n = seen[base]
            found.add(base if n == 0 else f"{base}-{n}")
            seen[base] += 1
        found.update(HTML_ID.findall(line))
    cache[path] = found
    return found


def targets(line: str) -> list[str]:
    found = MD_LINK.findall(line) + HTML_ATTR.findall(line)
    ref = REF_DEF.match(line)
    if ref:
        found.append(ref.group(1))
    out: list[str] = []
    for t in found:
        if "srcset" in line and " " in t:  # srcset may hold "url 2x"
            t = t.split()[0]
        out.append(t)
    return out


def main() -> int:
    files = sorted(
        p for p in ROOT.rglob("*.md") if not any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts)
    )
    cache: dict[Path, set[str]] = {}
    problems: list[str] = []
    checked = external = 0

    for md in files:
        rel = md.relative_to(ROOT)
        for n, line in strip_code(md.read_text(encoding="utf-8").splitlines()):
            for raw in targets(re.sub(r"`[^`]*`", "``", line)):  # links inside inline code are examples
                if re.match(r"^(https?:|mailto:|tel:|data:)", raw):
                    external += 1
                    continue
                path_part, _, frag = raw.partition("#")
                path_part = unquote(path_part)
                dest = md if not path_part else (md.parent / path_part).resolve()
                checked += 1
                try:
                    dest.relative_to(ROOT)
                except ValueError:
                    problems.append(f"{rel}:{n}: link leaves the repository: {raw}")
                    continue
                if not dest.exists():
                    problems.append(f"{rel}:{n}: missing file: {raw}")
                    continue
                if frag and dest.suffix.lower() == ".md":
                    if unquote(frag).lower() not in anchors_in(dest, cache):
                        problems.append(f"{rel}:{n}: no heading for anchor: {raw}")

    print(f"checked {checked} relative links in {len(files)} Markdown files ({external} external links not fetched)")
    if problems:
        print(f"\n{len(problems)} problem(s):")
        for p in problems:
            print("  ✗", p)
        return 1
    print("all links, images and anchors resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
