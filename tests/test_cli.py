import codecs
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CLITests(unittest.TestCase):
    def command(self, path, *args):
        env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
        return subprocess.run([sys.executable, "-m", "meowlint", *args], cwd=path,
                              env=env, capture_output=True, text=True)

    def test_default_check_fix_check(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "README.md"
            original = "Hello.\n你好。".encode()
            p.write_bytes(original)
            result = self.command(temp)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("MEOW001", result.stdout)
            self.assertEqual(p.read_bytes(), original)
            self.assertEqual(self.command(temp, "--fix").returncode, 0)
            self.assertEqual(p.read_text(), "Hello 喵～.\n你好喵～。")
            before = p.stat().st_mtime_ns
            self.assertEqual(self.command(temp, "--fix").returncode, 0)
            self.assertEqual(p.stat().st_mtime_ns, before)
            self.assertEqual(self.command(temp).returncode, 0)

    def test_bom_crlf(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "README.md"
            p.write_bytes(codecs.BOM_UTF8 + b"Hello.\r\nWorld.\r\n")
            self.assertEqual(self.command(temp, "--fix").returncode, 0)
            self.assertEqual(p.read_bytes(), codecs.BOM_UTF8 + "Hello 喵～.\r\nWorld 喵～.\r\n".encode())

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(self.command(temp, "missing.md").returncode, 2)

    def test_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "README.md"
            p.write_bytes(b"\xff\xfe")
            self.assertEqual(self.command(temp, "--fix").returncode, 2)
            self.assertEqual(p.read_bytes(), b"\xff\xfe")

    def test_multiple_files(self):
        with tempfile.TemporaryDirectory() as temp:
            a, b = Path(temp)/"a.md", Path(temp)/"b.md"
            a.write_text("One.", encoding="utf-8")
            b.write_text("Two.", encoding="utf-8")
            self.assertEqual(self.command(temp, "--fix", "a.md", "b.md").returncode, 0)
            self.assertEqual(a.read_text(encoding="utf-8"), "One 喵～.")
            self.assertEqual(b.read_text(encoding="utf-8"), "Two 喵～.")


if __name__ == "__main__":
    unittest.main()
