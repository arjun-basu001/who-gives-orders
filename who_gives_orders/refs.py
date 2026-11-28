"""Why a 40-character hex string is not always a commit.

Plugin4Shell (disclosed by AIR in September 2026) hit Claude Code, Codex,
Copilot and Gemini CLI with the same assumption. A plugin was "pinned" to a
commit like `9f2c...e41a`, and the installer ran `git checkout <that string>`.

Git resolves a name by looking for a branch or tag with that name before it
treats the string as a commit id. So whoever controlled the plugin's repo
could create a *branch* called `9f2c...e41a`, point it anywhere, and the pin
now meant something else. Auto-update re-ran the checkout. No click needed.

The lesson is the same as the rest of this repo: a string that should have
been data (a commit id) was interpreted as something with authority (a ref).

`classify_pin()` takes a pin and the list of refs a remote advertises (the
output of `git ls-remote`, recorded as JSON in the fixtures) and tells you
whether the pin is unambiguous. The safe form is to resolve the object id
yourself and refuse if any branch or tag shares its name.

What this module refuses to do: run git or touch the network. Feed it
recorded refs; it will not fetch them for you.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_FULL_SHA = re.compile(r"^[0-9a-f]{40}$|^[0-9a-f]{64}$")
_SHORT_SHA = re.compile(r"^[0-9a-f]{7,39}$")


@dataclass(frozen=True)
class PinVerdict:
    pin: str
    safe: bool
    kind: str          # "commit", "short-commit", "branch", "tag", "ambiguous", "floating"
    reason: str


def classify_pin(pin: str, advertised: dict[str, str] | None = None) -> PinVerdict:
    """Classify a plugin or dependency pin.

    `advertised` maps ref names (e.g. "refs/heads/main") to object ids, as a
    remote would report them. Without it we can still flag the obvious cases.

    >>> classify_pin("main").kind
    'floating'
    >>> sha = "9f2c1a0e5b7d4c3a2b1f0e9d8c7b6a5f4e3d2c1b"
    >>> classify_pin(sha, {"refs/heads/main": "0" * 40}).safe
    True
    >>> classify_pin(sha, {f"refs/heads/{sha}": "1" * 40}).kind
    'ambiguous'
    """
    advertised = advertised or {}
    short_names = {name.split("/", 2)[-1]: name for name in advertised}
    pin_l = pin.lower()

    if _FULL_SHA.match(pin_l):
        shadow = short_names.get(pin_l) or short_names.get(pin)
        if shadow:
            return PinVerdict(pin, False, "ambiguous",
                              f"a ref named {shadow} shares this commit id's name; git would check out the ref, not the commit")
        return PinVerdict(pin, True, "commit", "full commit id and no ref shares its name")

    if _SHORT_SHA.match(pin_l):
        return PinVerdict(pin, False, "short-commit",
                          "short commit ids can collide and can be shadowed by a ref; pin the full id")

    if pin.startswith("refs/tags/") or f"refs/tags/{pin}" in advertised:
        return PinVerdict(pin, False, "tag", "tags can be moved by whoever controls the repo; pin the commit the tag points to")

    return PinVerdict(pin, False, "floating", "branch names move; this pin is a subscription, not a pin")
