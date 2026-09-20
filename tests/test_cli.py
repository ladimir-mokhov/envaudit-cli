import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from envaudit.cli import main


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.schema = self.root / ".env.example"
        self.schema.write_text("API_KEY=\nDB_URL=\n", encoding="utf-8")

    def env_file(self, text):
        path = self.root / ".env"
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_passing_audit_exits_zero(self):
        env = self.env_file("API_KEY=abc\nDB_URL=postgres://local\n")
        code, out, _ = self.run_cli(str(env), str(self.schema))
        self.assertEqual(code, 0)
        self.assertIn("pass", out)

    def test_missing_key_exits_one(self):
        env = self.env_file("API_KEY=abc\n")
        code, out, _ = self.run_cli(str(env), str(self.schema))
        self.assertEqual(code, 1)
        self.assertIn("missing", out)
        self.assertIn("DB_URL", out)

    def test_json_output_is_parseable(self):
        env = self.env_file("API_KEY=\nDB_URL=x\n")
        code, out, _ = self.run_cli(str(env), str(self.schema), "--json")
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["counts"]["empty"], 1)

    def test_unreadable_file_exits_two(self):
        code, _, err = self.run_cli(str(self.root / "absent.env"), str(self.schema))
        self.assertEqual(code, 2)
        self.assertIn("envaudit:", err)

    def test_quiet_suppresses_passing_output(self):
        env = self.env_file("API_KEY=a\nDB_URL=b\n")
        code, out, _ = self.run_cli(str(env), str(self.schema), "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")

    def test_text_output_reports_totals(self):
        env = self.env_file("API_KEY=a\nDB_URL=b\n")
        _, out, _ = self.run_cli(str(env), str(self.schema))
        self.assertIn("totals:", out)
        self.assertIn("ok=2", out)


if __name__ == "__main__":
    unittest.main()
