import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from who_gives_orders.cli import main

from .helpers import PROFILES


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        os.environ["WGO_STATE_DIR"] = self._tmp.name
        os.environ["NO_COLOR"] = "1"

    def tearDown(self):
        self._tmp.cleanup()

    def test_demo_runs(self):
        code, out, _ = run("demo")
        self.assertEqual(code, 0)
        self.assertIn("6/6", out)
        self.assertIn("chain intact", out)

    def test_lint_exit_codes(self):
        self.assertEqual(run("lint", str(PROFILES / "claude-code-safe"))[0], 0)
        self.assertEqual(run("lint", str(PROFILES / "claude-code-unsafe"))[0], 1)
        self.assertEqual(run("lint", str(PROFILES / "claude-code-unsafe"), "--fail-on", "never")[0], 0)

    def test_lint_formats(self):
        _, out, _ = run("lint", str(PROFILES / "codex-unsafe"), "--format", "sarif", "--fail-on", "never")
        self.assertEqual(json.loads(out)["version"], "2.1.0")
        _, out, _ = run("lint", str(PROFILES / "codex-unsafe"), "--format", "md", "--fail-on", "never")
        self.assertIn("| Stage |", out)

    def test_init_is_idempotent(self):
        with tempfile.TemporaryDirectory() as repo:
            run("init", "--agent", "claude-code", repo)
            run("init", "--agent", "claude-code", repo)
            data = json.loads((Path(repo) / ".claude" / "settings.json").read_text())
            self.assertEqual(len(data["hooks"]["PreToolUse"]), 1)
            _, out, _ = run("init", "--agent", "codex", repo)
            self.assertIn("/hooks", out)

    def test_grant_then_log(self):
        self.assertEqual(run("guard", "grant", "--session", "s1", "--action", "push", "--by", "maria", "--reason", "ok")[0], 0)
        code, out, _ = run("guard", "log", "--session", "s1")
        self.assertEqual(code, 0)
        self.assertIn("chain intact", out)

    def test_trifecta_exit_code(self):
        self.assertEqual(run("trifecta", str(PROFILES / "codex-unsafe"))[0], 1)
        self.assertEqual(run("trifecta", str(PROFILES / "codex-safe"))[0], 0)

    def test_pin_check(self):
        sha = "9f2c1a0e5b7d4c3a2b1f0e9d8c7b6a5f4e3d2c1b"
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
            fh.write(f"{'1' * 40}\trefs/heads/{sha}\n")
        try:
            self.assertEqual(run("pin", "check", sha, "--refs", fh.name)[0], 1)
            self.assertEqual(run("pin", "check", "main")[0], 1)
        finally:
            os.unlink(fh.name)


if __name__ == "__main__":
    unittest.main()
