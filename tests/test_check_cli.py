import json, os, subprocess, sys, tempfile, unittest
from tests.helpers.xlsx_builder import build_xlsx

def run_cli(*args):
    return subprocess.run([sys.executable, "-m", "cellproof", *args], capture_output=True, text=True, timeout=60)

class TestCheckCli(unittest.TestCase):
    def test_pass_exit0(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.xlsx")
            open(p, "wb").write(build_xlsx({"S": [{"ref": "A1", "value": 2}, {"ref": "B1", "formula": "A1*3", "cached": 6}]}))
            r = run_cli("check", p)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("PASS", r.stdout)
    def test_mismatch_exit1(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.xlsx")
            open(p, "wb").write(build_xlsx({"S": [{"ref": "A1", "value": 2}, {"ref": "B1", "formula": "A1*3", "cached": 99}]}))
            r = run_cli("check", p)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("FAIL", r.stdout)
    def test_missing_file_exit3(self):
        r = run_cli("check", "/nonexistent/nope.xlsx")
        self.assertEqual(r.returncode, 3)
    def test_json_deterministic(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.xlsx")
            open(p, "wb").write(build_xlsx({"S": [{"ref": "A1", "value": 2}, {"ref": "B1", "formula": "A1*3", "cached": 6}]}))
            j1, j2 = os.path.join(td, "a.json"), os.path.join(td, "b.json")
            run_cli("check", p, "--json", j1)
            run_cli("check", p, "--json", j2)
            self.assertEqual(open(j1).read(), open(j2).read())
            d = json.load(open(j1))
            self.assertEqual(d["schema"], "cellproof.check/v1")
            self.assertEqual(d["counts"]["match"], 1)

if __name__ == "__main__":
    unittest.main()
