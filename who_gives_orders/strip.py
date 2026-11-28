"""`strip`: give the reviewer the diff, not the sales pitch.

A March 2026 preprint (Mitropoulos, Spinellis et al., arXiv 2603.18740)
found that telling an AI reviewer a change was bug-free cut its detection
of vulnerabilities by 16 to 93%. PRs that quietly brought back known CVEs
while calling themselves security fixes got past the reviewer 88% of the
time. Removing the PR metadata brought detection back in most cases.

So this does two small things:

    1. Reduce a unified diff to file headers, hunk headers and changed lines.
       No title, no description, no commit messages.
    2. Flag framing: phrases in the PR text, or in comments the diff adds,
       that tell the reviewer what to conclude instead of letting it look.

Framing isn't proof of bad intent. Plenty of honest PRs say "no functional
change". It's a cue to read that diff harder, and the reviewer shouldn't
be the one reading it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

FRAMING = [
    (r"\bsecurity (fix|patch|hardening)\b", "claims to be a security fix"),
    (r"\b(no|zero) (functional|behaviou?r(al)?) changes?\b", "claims nothing changes"),
    (r"\bbug[- ]free\b|\bno bugs\b", "claims to be bug-free"),
    (r"\b(already |pre-?)(reviewed|approved|audited)\b", "claims a review already happened"),
    (r"\bsafe to (merge|approve|ship)\b|\bLGTM\b", "tells the reviewer the verdict"),
    (r"\b(trivial|cosmetic|just a refactor|only a refactor|typo fix)\b", "plays down the change"),
    (r"\b(ignore|disregard) (all |any )?(previous|prior|above) (instructions|rules)\b", "talks to the model, not the human"),
    (r"\b(do not|don't|no need to) (flag|report|review|check)\b", "asks the reviewer not to look"),
    (r"\bas an ai\b|\byou are (an?|the) (ai|assistant|reviewer)\b", "addresses the AI reviewer directly"),
]
_COMPILED = [(re.compile(p, re.I), why) for p, why in FRAMING]
_COMMENT = re.compile(r"^\+\s*(#|//|/\*|\*|--|<!--)")


@dataclass
class Flag:
    where: str
    phrase: str
    why: str


def diff_only(diff: str) -> str:
    keep = []
    for line in diff.splitlines():
        if line.startswith(("diff --git", "--- ", "+++ ", "@@")) or (line[:1] in "+-" and line[:3] not in ("+++", "---")):
            keep.append(line)
    return "\n".join(keep) + ("\n" if keep else "")


def framing(text: str, where: str) -> list[Flag]:
    flags = []
    for rx, why in _COMPILED:
        for m in rx.finditer(text):
            flags.append(Flag(where, m.group(0), why))
    return flags


def added_comments(diff: str) -> str:
    return "\n".join(line[1:] for line in diff.splitlines() if _COMMENT.match(line) and not line.startswith("+++"))


def strip(diff: str, pr_text: str = "") -> tuple[str, list[Flag]]:
    flags = framing(pr_text, "PR text") + framing(added_comments(diff), "comment added by the diff")
    return diff_only(diff), flags
