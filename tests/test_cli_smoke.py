import subprocess
import sys
import unittest

REPO = "."

class TestSmoke(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "cellproof", *args], capture_output=True, text=True, cwd=REPO, timeout=30)

    def test_help(self):
        r = self.run_cli("--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("check", r.stdout)
        self.assertIn("break", r.stdout)
        self.assertIn("compile", r.stdout)

    def test_version(self):
        r = self.run_cli("--version")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("cellproof", r.stdout)

if __name__ == "__main__":
    unittest.main()
