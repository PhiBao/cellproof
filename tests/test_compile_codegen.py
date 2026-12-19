import os, subprocess, sys, tempfile, unittest
from tests.helpers.xlsx_builder import build_xlsx

class TestCodegen(unittest.TestCase):
    def _compile(self, cells, cell_ref, extra_kw=None):
        td = tempfile.mkdtemp()
        p = os.path.join(td, "m.xlsx")
        open(p, "wb").write(build_xlsx({"S": cells}, **(extra_kw or {})))
        out = os.path.join(td, "model.py")
        r = subprocess.run([sys.executable, "-m", "cellproof", "compile", p, "--cell", cell_ref, "--out", out],
                           capture_output=True, text=True, timeout=60)
        return td, r, out

    def test_arithmetic_cone(self):
        td, r, out = self._compile([
            {"ref": "A1", "value": 3}, {"ref": "A2", "value": 4},
            {"ref": "B1", "formula": "A1*A2+1", "cached": 13},
        ], "S!B1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = open(out).read()
        self.assertNotIn("import cellproof", text)
        self.assertNotIn("eval(", text)
        tr = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", td, "-v"], capture_output=True, text=True, timeout=60)
        self.assertEqual(tr.returncode, 0, tr.stdout + tr.stderr)

    def test_refusal_unsupported_writes_nothing(self):
        td, r, out = self._compile([
            {"ref": "A1", "formula": "DEC2HEX(10)", "cached": 1},
        ], "S!A1")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(out))

    def test_override(self):
        td, r, out = self._compile([
            {"ref": "A1", "value": 3},
            {"ref": "B1", "formula": "A1*2", "cached": 6},
        ], "S!B1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        code = "import importlib.util,pathlib; s=importlib.util.spec_from_file_location('m', pathlib.Path(%r)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print(m.compute({'S!A1': 10}))" % out
        rr = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30)
        self.assertIn("20", rr.stdout, rr.stderr)

if __name__ == "__main__":
    unittest.main()
