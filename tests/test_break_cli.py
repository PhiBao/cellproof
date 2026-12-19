import subprocess, sys, tempfile, os, unittest, json

class TestBreakCli(unittest.TestCase):
    def test_corpus_break_finds_b4(self):
        r = subprocess.run([sys.executable, "-m", "cellproof", "break", "examples/real_model.xlsx"], capture_output=True, text=True, timeout=120)
        self.assertIn("B4", r.stdout)
        self.assertIn("FAIL", r.stdout)

    def test_no_break_pass(self):
        from tests.helpers.xlsx_builder import build_xlsx
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.xlsx")
            # Formula that never errors on mutations: ABS(A1)+1 with text mutation errors... use IFERROR guard
            open(p, "wb").write(build_xlsx({"S": [
                {"ref": "A1", "value": 5},
                {"ref": "B1", "formula": "IFERROR(A1+1,1)", "cached": 6},
            ]}))
            r = subprocess.run([sys.executable, "-m", "cellproof", "break", p], capture_output=True, text=True, timeout=60)
            self.assertIn("PASS", r.stdout, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
