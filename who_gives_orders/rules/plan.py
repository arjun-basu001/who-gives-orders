"""Plan stage: the ticket is the exploit."""

from ..models import Severity, Stage
from ..trifecta import assess
from . import finding, rule


@rule("WGO-PLAN-001", Stage.PLAN, Severity.ERROR,
      "An agent holds the lethal trifecta: private data, untrusted input and a way out",
      "https://arjun-basu001.github.io/who-gives-orders/incidents/#github-mcp-issue")
def lethal_trifecta(ctx):
    """In May 2025 a public GitHub issue got an agent to copy private repo data into a public PR (Invariant Labs)."""
    for profile in ctx.profiles:
        result = assess(profile)
        if result.lethal:
            cut = result.cheapest_cut()
            evidence = "; ".join(f"{leg.name}: {', '.join(leg.because[:2])}" for leg in result.legs)
            yield finding("WGO-PLAN-001", evidence,
                          f"Remove one leg. Cheapest here: {cut.name} ({len(cut.because)} source(s): {', '.join(cut.because[:3])}). "
                          "Or install the guard so untrusted reads take away push and network rights for the rest of the session.",
                          profile.display)
