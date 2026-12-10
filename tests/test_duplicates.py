import unittest

from envaudit.core import audit, parse_env


class DuplicateKeyTest(unittest.TestCase):
    def test_last_assignment_wins(self):
        report = audit(parse_env("A=\nA=filled\n"), ["A"])
        self.assertTrue(report.ok)

    def test_duplicate_empty_after_value(self):
        report = audit(parse_env("A=filled\nA=\n"), ["A"])
        self.assertEqual(report.errors[0].status, "empty")

    def test_duplicate_keys_counted_once(self):
        report = audit(parse_env("A=1\nA=2\n"), ["A"], allow_unexpected=False)
        self.assertEqual(report.counts()["ok"], 1)


if __name__ == "__main__":
    unittest.main()
