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

    def test_invalid_cell_refs_exit3(self):
        for args in (("trace", "examples/real_model.xlsx", "NOTACELL"),
                     ("break", "examples/real_model.xlsx", "--inputs", "ZZZ"),
                     ("compile", "examples/real_model.xlsx", "--cell", "BAD", "--out", "/tmp/opencode/x.py")):
            r = run(*args)
            self.assertEqual(r.returncode, 3, (args, r.stdout, r.stderr))
            self.assertNotIn("Internal error", r.stderr)

    def test_unwritable_output_path_exit3(self):
        r = run("check", "examples/real_model.xlsx", "--json", "/nonexistent/dir/out.json")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertNotIn("Internal error", r.stderr)

    def test_trace_set_scenario(self):
        r = run("trace", "examples/real_model.xlsx", "Sheet1!E2", "--set", "Sheet1!B4=0")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("#DIV/0!", r.stdout)
        self.assertIn("Root causes", r.stdout)

    def test_break_custom_values(self):
        r = run("break", "examples/real_model.xlsx", "--inputs", "Sheet1!B4", "--values", "0,100")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("Mutations tried: 2", r.stdout)

if __name__ == "__main__":
    unittest.main()
