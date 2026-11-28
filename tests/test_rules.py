import unittest

from who_gives_orders.adapters import discover
from who_gives_orders.policy import load
from who_gives_orders.rules import Context, all_rules, run

from .helpers import PROFILES


def ids(name, **kw):
    root = PROFILES / name
    profiles, workflows = discover(root, home=root / "no-home")
    return {f.rule_id for f in run(Context(root, profiles, workflows, kw.get("policy") or load()))}


class RulesTest(unittest.TestCase):
    def test_safe_examples_are_clean(self):
        self.assertEqual(ids("claude-code-safe"), set())
        self.assertEqual(ids("codex-safe"), set())

    def test_claude_code_unsafe(self):
        found = ids("claude-code-unsafe")
        for rule in ("WGO-PLAN-001", "WGO-BUILD-001", "WGO-BUILD-002", "WGO-TOOL-002", "WGO-TOOL-003",
                     "WGO-TOOL-004", "WGO-REVIEW-001", "WGO-RELEASE-001", "WGO-RELEASE-002", "WGO-OPERATE-002"):
            self.assertIn(rule, found)

    def test_codex_unsafe(self):
        self.assertTrue({"WGO-PLAN-001", "WGO-OPERATE-001", "WGO-BUILD-004"} <= ids("codex-unsafe"))

    def test_generic_profile_reaches_the_same_rules(self):
        self.assertTrue({"WGO-PLAN-001", "WGO-TOOL-001"} <= ids("generic"))

    def test_every_rule_names_its_incident_and_a_reference(self):
        for r in all_rules():
            with self.subTest(rule=r.id):
                self.assertTrue(r.incident)
                self.assertTrue(r.ref.startswith("https://"))

    def test_policy_can_disable_a_rule(self):
        policy = load()
        policy.disabled_rules = ["WGO-PLAN-001"]
        self.assertNotIn("WGO-PLAN-001", ids("codex-unsafe", policy=policy))


if __name__ == "__main__":
    unittest.main()
