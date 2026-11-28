import json
import unittest

from who_gives_orders.guard import run_hook
from who_gives_orders.policy import load
from who_gives_orders.taint import Session

from .helpers import TempState, event

POLICY = load()


def verdict(stdout):
    return json.loads(stdout)["hookSpecificOutput"]["permissionDecision"] if stdout else "none"


class ClaudeCodeGuardTest(unittest.TestCase):
    def test_clean_session_is_left_alone(self):
        with TempState() as st:
            out, code = run_hook("claude-code", event("claude_code_git_push.json"), POLICY, st)
            self.assertEqual((verdict(out), code), ("none", 0))

    def test_web_read_then_push_asks_a_human(self):
        with TempState() as st:
            self.assertEqual(verdict(run_hook("claude-code", event("claude_code_webfetch.json"), POLICY, st)[0]), "none")
            out, _ = run_hook("claude-code", event("claude_code_git_push.json"), POLICY, st)
            self.assertEqual(verdict(out), "ask")
            self.assertIn("example.invalid", out)

    def test_mcp_issue_read_taints_too(self):
        with TempState() as st:
            run_hook("claude-code", event("claude_code_mcp_issue.json"), POLICY, st)
            self.assertTrue(Session("cc-0001", st).tainted)

    def test_config_edit_is_always_denied(self):
        with TempState() as st:
            out, _ = run_hook("claude-code", event("claude_code_write_mcp_dot.json"), POLICY, st)
            self.assertEqual(verdict(out), "deny")

    def test_guard_never_says_allow(self):
        with TempState() as st:
            for name in ("claude_code_ls.json", "claude_code_webfetch.json", "claude_code_ls.json"):
                self.assertNotEqual(verdict(run_hook("claude-code", event(name), POLICY, st)[0]), "allow")


class CodexGuardTest(unittest.TestCase):
    def test_codex_gets_deny_with_a_grant_command(self):
        with TempState() as st:
            run_hook("codex", event("codex_gh_issue.json"), POLICY, st)
            out, _ = run_hook("codex", event("codex_git_push.json"), POLICY, st)
            self.assertEqual(verdict(out), "deny")
            self.assertIn("guard grant --session cx-0001 --action push", out)

    def test_a_grant_is_used_once(self):
        with TempState() as st:
            run_hook("codex", event("codex_gh_issue.json"), POLICY, st)
            Session("cx-0001", st).grant("push", by="maria", reason="checked the diff")
            self.assertEqual(verdict(run_hook("codex", event("codex_git_push.json"), POLICY, st)[0]), "none")
            self.assertEqual(verdict(run_hook("codex", event("codex_git_push.json"), POLICY, st)[0]), "deny")

    def test_apply_patch_to_own_config_denied(self):
        with TempState() as st:
            self.assertEqual(verdict(run_hook("codex", event("codex_apply_patch_config.json"), POLICY, st)[0]), "deny")

    def test_unapproved_registry_denied_even_when_clean(self):
        with TempState() as st:
            out, _ = run_hook("codex", event("codex_npm_install_bad_registry.json"), POLICY, st)
            self.assertEqual(verdict(out), "deny")

    def test_post_tool_use_only_observes(self):
        with TempState() as st:
            ev = event("codex_gh_issue.json") | {"hook_event_name": "PostToolUse"}
            run_hook("codex", ev, POLICY, st)
            ev = event("codex_git_push.json") | {"hook_event_name": "PostToolUse"}
            self.assertEqual(verdict(run_hook("codex", ev, POLICY, st)[0]), "none")

    def test_unknown_agent_is_rejected(self):
        with self.assertRaises(ValueError):
            run_hook("gemini-cli", event("codex_git_push.json"), POLICY)


if __name__ == "__main__":
    unittest.main()
