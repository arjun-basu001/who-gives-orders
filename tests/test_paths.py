import unittest

from who_gives_orders.paths import canonical, is_protected, under

PROTECTED = [".mcp.json", ".claude/", "CLAUDE.md"]


class CanonicalTest(unittest.TestCase):
    def test_every_spelling_of_one_file_is_the_same_file(self):
        for spelling in (".mcp.json", ".mcp.json.", ".mcp.json. ", ".MCP.JSON", ".mcp.json::$DATA",
                         ".mcp․json", ".mc​p.json", "src/../.mcp.json", ".\\.mcp.json"):
            with self.subTest(spelling=spelling):
                self.assertEqual(canonical(spelling), ".mcp.json")

    def test_a_similar_name_is_not_the_file(self):
        self.assertIsNone(is_protected("my.mcp.json", PROTECTED))
        self.assertIsNone(is_protected("docs/claude.md.txt", PROTECTED))

    def test_absolute_and_nested_paths_match_on_a_boundary(self):
        self.assertEqual(is_protected("/work/app/.mcp.json.", PROTECTED), ".mcp.json")
        self.assertEqual(is_protected(".claude/settings.json", PROTECTED), ".claude/")
        self.assertEqual(is_protected("pkg/CLAUDE.md", PROTECTED), "CLAUDE.md")

    def test_under(self):
        self.assertTrue(under("/home/a/Downloads/x/AGENTS.md", "/home/a/Downloads"))
        self.assertFalse(under("/home/a/Downloads-old/x", "/home/a/Downloads"))


if __name__ == "__main__":
    unittest.main()
