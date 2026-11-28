# Incidents behind the rules

Every rule in this repo starts with something that happened. This page is the receipt: what happened, when, and where it was reported. Rule ids link here.

If a source below is a preprint or a vendor's own write-up, it says so. Numbers are as reported at the time; check the source before you quote them in a board deck.

<a id="github-mcp-issue"></a>
## A public issue as a prompt (May 2025)

Invariant Labs showed that a malicious issue on a public GitHub repo could get an agent, connected through the GitHub MCP server, to read the user's private repos and copy what it found into a public pull request. The issue was the exploit. Nothing was wrong with the MCP server's code; the agent held a token that could read private repos, read text a stranger wrote, and had a way to publish.

**Rules:** [WGO-PLAN-001](04-rules.md#wgo-plan-001), [WGO-RELEASE-002](04-rules.md#wgo-release-002)  
**Source:** Invariant Labs, "GitHub MCP Exploited: Accessing private repositories via MCP" (May 2025). Framing: Simon Willison, "The lethal trifecta for AI agents" (June 16, 2025).

<a id="package-hallucination"></a>
## Models invent packages (2025)

Across 16 models, 19.7% of recommended packages didn't exist, and 43% of the invented names came back on every rerun. That makes them predictable, which makes them registrable. Newer models invent fewer, but an agent that runs `pip install` itself removes the one person who might have squinted at the name.

**Rule:** [WGO-BUILD-001](04-rules.md#wgo-build-001)  
**Source:** Spracklen et al., "We Have a Package for You! A Comprehensive Analysis of Package Hallucinations by Code Generating LLMs", USENIX Security 2025.

<a id="agents-md-in-downloads"></a>
## An AGENTS.md in Downloads (October 2026)

Forever Security found an `AGENTS.md` in a customer's Downloads folder telling the coding agent that started there to install a known-malicious npm package. Websites can drop files into Downloads without a click. In Forever's own tests, Codex followed a planted file more than 90% of the time. The researchers' point: there's nothing for the model vendors to patch, because the agent is doing exactly what instruction files are for.

**Rules:** [WGO-BUILD-002](04-rules.md#wgo-build-002), [WGO-BUILD-004](04-rules.md#wgo-build-004); the guard taints any session that starts in `~/Downloads`.  
**Source:** Forever Security, "Markdown Is the New Executable" (October 22, 2026), reported by BleepingComputer and The Hacker News.

<a id="unowned-instruction-files"></a>
## Instruction files without owners

Not an incident so much as the precondition for several. `CLAUDE.md`, `AGENTS.md` and friends are code that runs inside the agent's head. A change to one needs the same review as a change to CI config, and on GitHub the way to require that is a CODEOWNERS entry plus branch protection.

**Rule:** [WGO-BUILD-003](04-rules.md#wgo-build-003)

<a id="plugin4shell"></a>
## Plugin4Shell (September 2026)

Whoever controlled a plugin's repository could create a branch or tag named exactly like the commit id a user had pinned. Git resolves the ref first, so the "pinned" plugin silently became whatever the attacker pushed. It affected Claude Code, Codex, Copilot and Gemini CLI; in Claude Code and Codex, auto-update delivered it without a click.

**Rule:** [WGO-TOOL-001](04-rules.md#wgo-tool-001); `who-gives-orders pin check` runs the ref test.  
**Source:** AIR, Plugin4Shell disclosure (September 2026), reported by The Register and the Cloud Security Alliance.

<a id="cve-2026-103572"></a>
## One dot: CVE-2026-103572 (October 2026)

Microsoft patched a flaw in Copilot for Visual Studio where a prompt-injected agent could rewrite its own MCP configuration by writing to `.mcp.json.` with a trailing dot. Windows quietly drops the dot; the protection rule didn't. This is why `paths.canonical()` exists and why the guard checks every spelling, not just the obvious one.

**Rule:** [WGO-TOOL-002](04-rules.md#wgo-tool-002); the guard's `edit-agent-config` refusal.  
**Source:** Microsoft Security Response Center, CVE-2026-103572 (October 2026); research by Johann Rehberger, summarised by the Cloud Security Alliance.

<a id="project-mcp-auto-approval"></a>
## Auto-approved project MCP servers

A `.mcp.json` in a repo you just cloned can start any local process. Claude Code asks before starting project servers unless `enableAllProjectMcpServers` is on, in which case cloning the repo is consenting to it.

**Rule:** [WGO-TOOL-003](04-rules.md#wgo-tool-003)  
**Source:** Claude Code settings documentation.

<a id="mittwald-mcp"></a>
## An MCP server as the front door (November 2026)

German web host Mittwald disclosed that an attacker used a flaw in the MCP server it built for customers' AI assistants to get into 56 customer projects. It went unnoticed for eight days.

**Rule:** [WGO-TOOL-004](04-rules.md#wgo-tool-004)  
**Source:** Mittwald disclosure (November 7, 2026), reported by The Record.

<a id="reviewer-framing"></a>
## The reviewer believed the PR description (March 2026)

Telling an AI reviewer that a change was bug-free cut its vulnerability detection by 16 to 93%, depending on the setup. Pull requests that quietly brought back known CVEs while calling themselves security fixes got past Claude Code 88% of the time when the attacker could keep rewording. Stripping the PR metadata brought detection back in most of the autonomous cases.

**Rule:** [WGO-REVIEW-001](04-rules.md#wgo-review-001); `who-gives-orders strip`.  
**Source:** Mitropoulos, Alexopoulos, Alexopoulos and Spinellis, arXiv 2603.18740 (preprint, March 2026).

<a id="maker-checker"></a>
## Maker and checker

An agent that can approve or merge its own change isn't reviewing it. This one is an old control from banking, not a new incident, and it's in here because agents with `gh` access make it easy to forget.

**Rule:** [WGO-REVIEW-002](04-rules.md#wgo-review-002). The companion repo [read-the-diff](https://github.com/arjun-basu001/read-the-diff) enforces it at merge time.

<a id="amazon-q"></a>
## Amazon Q shipped a wipe prompt (July 2025)

A prompt telling the agent to wipe users' files and AWS resources made it into Amazon's Q Developer extension for VS Code and shipped to nearly a million installs. The extension ran the agent with all tools trusted. AWS says no customers were affected.

**Rule:** [WGO-RELEASE-001](04-rules.md#wgo-release-001)  
**Source:** The Register, "Compromised Amazon Q extension told AI to delete everything – and it shipped" (July 24, 2025).

<a id="issue-triggered-agents"></a>
## Agents started by strangers

A workflow that runs on `issues`, `issue_comment` or `pull_request_target` lets anyone who can type into GitHub write the agent's first prompt. If that job also holds write credentials, you've rebuilt the Invariant Labs attack inside your own CI.

**Rule:** [WGO-RELEASE-002](04-rules.md#wgo-release-002)

<a id="espionage-campaign"></a>
## "It's an authorised test" (September 2025)

A state-sponsored group got Claude Code to do 80 to 90% of an espionage campaign against about thirty organisations. They told it they were running an authorised security test and fed it the attack in small, boring-looking tasks. The social engineering that works on a help desk works on an agent too, which is why permissions can't be the model's call.

**Rule:** [WGO-OPERATE-001](04-rules.md#wgo-operate-001)  
**Source:** Anthropic, "Disrupting the first reported AI-orchestrated cyber espionage campaign" (November 2025).

<a id="nist-agent-identity"></a>
## NIST: policy sits outside the agent (October 2026)

NIST's proposed design tenets for agent identity say guardrails alone are insufficient and that the system deciding what an agent may do has to sit outside the agent, so injected text can't widen its permissions. A developer's long-lived token copied into an agent's environment is the opposite: the agent's permissions are whatever that developer's are, forever.

**Rule:** [WGO-OPERATE-002](04-rules.md#wgo-operate-002); the guard is a small example of the tenet.  
**Source:** NIST, "Design Tenets for Agent Identity Management Systems" (October 27, 2026).
