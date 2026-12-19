import subprocess, sys, unittest

def run(*args):
    return subprocess.run([sys.executable, "-m", "cellproof", *args], capture_output=True, text=True, timeout=30)

class TestCliPolish(unittest.TestCase):
    def test_usage_error_exit3(self):
        r = run("check")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("error", r.stderr.lower())
    def test_unknown_command_exit3(self):
        r = run("frobnicate")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
    def test_help_lists_commands(self):
        r = run("--help")
        self.assertEqual(r.returncode, 0)
        for c in ("check", "break", "trace", "compile"):
            self.assertIn(c, r.stdout)
    def test_missing_file_exit3_no_traceback(self):
        r = run("check", "/nonexistent/x.xlsx")
        self.assertEqual(r.returncode, 3)
        self.assertNotIn("Traceback", r.stderr)

if __name__ == "__main__":
    unittest.main()
