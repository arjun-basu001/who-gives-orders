import json
import unittest

from who_gives_orders.taint import Session

from .helpers import TempState


class LedgerTest(unittest.TestCase):
    def test_chain_verifies_and_detects_edits(self):
        with TempState() as st:
            s = Session("abc", st)
            s.taint("issue #42", "Bash")
            s.record("push", "deny", "tainted")
            self.assertTrue(s.verify()[0])
            lines = s.path.read_text().splitlines()
            first = json.loads(lines[0]); first["detail"]["source"] = "nothing to see"
            s.path.write_text(json.dumps(first) + "\n" + lines[1] + "\n")
            ok, msg = Session("abc", st).verify()
            self.assertFalse(ok)
            self.assertIn("edited", msg)

    def test_taint_is_recorded_once_and_never_removed(self):
        with TempState() as st:
            s = Session("abc", st)
            s.taint("issue #42"); s.taint("issue #42")
            self.assertEqual(s.taint_sources(), ["issue #42"])
            self.assertFalse(hasattr(s, "untaint"))

    def test_grant_needs_a_person_and_a_reason(self):
        with TempState() as st:
            with self.assertRaises(ValueError):
                Session("abc", st).grant("push", by="", reason="because")

    def test_session_ids_cannot_escape_the_state_dir(self):
        with TempState() as st:
            s = Session("../../etc/passwd", st)
            self.assertEqual(s.path.parent, st)


if __name__ == "__main__":
    unittest.main()
