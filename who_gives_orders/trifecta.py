"""The lethal trifecta, as a three-node check.

Simon Willison's rule (June 2025): an agent that has

    1. access to private data,
    2. exposure to untrusted content, and
    3. a way to send data out

can be talked into leaking. Take away any one leg and that attack stops
working. Invariant Labs' GitHub MCP case was all three in one session: a
public issue (untrusted), a token that could read private repos (private
data), and the ability to open a public pull request (the way out).

`assess()` finds the three legs in an AgentProfile, says which tools and
credentials hold each one up, and suggests the cheapest leg to cut. Cheap
means "fewest things to change", because the leg you'll actually remove is
the one that costs least to remove.

What this module refuses to do: call a session safe because one leg is
"probably fine". A leg is either present or it isn't.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import AgentProfile, Trust


@dataclass
class Leg:
    name: str
    present: bool
    because: list[str] = field(default_factory=list)


@dataclass
class TrifectaResult:
    agent: str
    private: Leg
    untrusted: Leg
    exfil: Leg

    @property
    def lethal(self) -> bool:
        return self.private.present and self.untrusted.present and self.exfil.present

    @property
    def legs(self) -> list[Leg]:
        return [self.private, self.untrusted, self.exfil]

    def cheapest_cut(self) -> Leg | None:
        if not self.lethal:
            return None
        return min(self.legs, key=lambda leg: len(leg.because))


def assess(profile: AgentProfile) -> TrifectaResult:
    private, untrusted, exfil = [], [], []

    for cred in profile.credentials:
        low = cred.lower()
        if any(k in low for k in ("repo", "private", "write", "admin", "secret", "token")):
            private.append(f"credential: {cred}")
        if any(k in low for k in ("write", "repo", "admin")):
            exfil.append(f"credential can write: {cred}")

    for s in profile.untrusted_inputs:
        untrusted.append(f"{s.kind}: {s.path}")
    for s in profile.instruction_sources:
        if s.trust is Trust.UNOWNED:
            untrusted.append(f"unowned instruction file: {s.path}")

    for server in profile.mcp_servers:
        if not server.enabled:
            continue
        caps = server.capabilities
        label = f"mcp:{server.name}"
        if "read-private" in caps:
            private.append(f"{label} reads private data")
        if "read-untrusted" in caps:
            untrusted.append(f"{label} reads untrusted content")
        if {"network-out", "write-repo", "push"} & caps:
            exfil.append(f"{label} can send or publish")

    caps = profile.capabilities()
    if "read-untrusted" in caps and not any("allow rule" in u for u in untrusted):
        for rule in profile.allow_rules:
            if rule.lower().startswith(("webfetch", "websearch")) or "curl" in rule.lower():
                untrusted.append(f"allow rule: {rule}")
    if profile.unrestricted:
        exfil.append(f"unrestricted mode ({profile.permission_mode}) allows any network call")
        private.append(f"unrestricted mode ({profile.permission_mode}) can read anything the user can")
    else:
        for rule in profile.allow_rules:
            low = rule.lower().replace(" ", "")
            if "push" in low or low in ("bash", "bash(*)"):
                exfil.append(f"allow rule: {rule}")

    return TrifectaResult(
        agent=profile.display,
        private=Leg("private data", bool(private), _uniq(private)),
        untrusted=Leg("untrusted content", bool(untrusted), _uniq(untrusted)),
        exfil=Leg("a way out", bool(exfil), _uniq(exfil)),
    )


def _uniq(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))
