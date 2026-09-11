import json
import tempfile
import unittest
from pathlib import Path

from envaudit.core import Entry, audit, audit_file, load_schema, parse_env


class ParseEnvTest(unittest.TestCase):
    def test_skips_comments_and_blank_lines(self):
        entries = parse_env("# comment\n\nA=1\nB=2\n")
        self.assertEqual([entry.key for entry in entries], ["A", "B"])
        self.assertEqual(entries[0].line_no, 3)

    def test_strips_export_prefix_and_quotes(self):
        entries = parse_env("export A=\"one\"\nB='two'\n")
        self.assertEqual([entry.value for entry in entries], ["one", "two"])

    def test_keeps_inner_equals_signs(self):
        entries = parse_env("TOKEN=abc=def\n")
        self.assertEqual(entries[0].value, "abc=def")

    def test_rejects_line_without_equals(self):
        with self.assertRaises(ValueError):
            parse_env("JUST_A_WORD\n")

    def test_rejects_invalid_key(self):
        with self.assertRaises(ValueError):
            parse_env("BAD-KEY=1\n")


class LoadSchemaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_json_list(self):
        path = self.write("schema.json", json.dumps(["A", "B"]))
        self.assertEqual(load_schema(path), ["A", "B"])

    def test_json_object_with_required(self):
        path = self.write("schema.json", json.dumps({"required": ["A", "A", "B"]}))
        self.assertEqual(load_schema(path), ["A", "B"])

    def test_dotenv_example(self):
        path = self.write(".env.example", "# example\nDB_URL=\nAPI_KEY=\n")
        self.assertEqual(load_schema(path), ["DB_URL", "API_KEY"])

    def test_rejects_non_list_required(self):
        path = self.write("schema.json", json.dumps({"required": "A"}))
        with self.assertRaises(ValueError):
            load_schema(path)


class AuditTest(unittest.TestCase):
    def test_flags_missing_and_empty_keys(self):
        entries = parse_env("API_KEY=\nDB_URL=postgres://local\n")
        report = audit(entries, ["API_KEY", "DB_URL", "SECRET"])
        statuses = {finding.key: finding.status for finding in report.findings}
        self.assertEqual(statuses, {"API_KEY": "empty", "DB_URL": "ok", "SECRET": "missing"})
        self.assertFalse(report.ok)
        self.assertEqual(len(report.errors), 2)

    def test_unexpected_keys_can_be_ignored(self):
        entries = parse_env("A=1\nEXTRA=2\n")
        self.assertEqual(audit(entries, ["A"]).counts()["unexpected"], 1)
        self.assertEqual(audit(entries, ["A"], allow_unexpected=False).counts()["unexpected"], 0)

    def test_last_duplicate_wins(self):
        report = audit(parse_env("A=\nA=filled\n"), ["A"])
        self.assertEqual(report.findings[0].status, "ok")

    def test_report_as_dict(self):
        report = audit([Entry("A", "1", 1)], ["A"], path=".env")
        payload = report.as_dict()
        self.assertEqual(payload["path"], ".env")
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["findings"][0]["status"], "ok")


class AuditFileTest(unittest.TestCase):
    def test_audits_files_on_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("A=1\n", encoding="utf-8")
            (root / ".env.example").write_text("A=\nB=\n", encoding="utf-8")
            report = audit_file(root / ".env", root / ".env.example")
            self.assertEqual(report.path, str(root / ".env"))
            self.assertEqual([finding.key for finding in report.errors], ["B"])


if __name__ == "__main__":
    unittest.main()
