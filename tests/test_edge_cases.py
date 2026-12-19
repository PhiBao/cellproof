import os, subprocess, sys, tempfile, unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

class TestEdge(unittest.TestCase):
    def test_empty_workbook(self):
        wb = read_workbook(data=build_xlsx({"S": []}))
        res = Engine(wb).evaluate()
        self.assertEqual(wb.formula_count, 0)

    def test_unicode_sheet(self):
        wb = read_workbook(data=build_xlsx({"Résumé": [{"ref": "A1", "value": 5}, {"ref": "B1", "formula": "A1+1", "cached": 6}]}))
        res = Engine(wb).evaluate()
        self.assertEqual(res.results[("Résumé", 1, 2)].value.data, 6.0)

    def test_1904_dates(self):
        wb = read_workbook(data=build_xlsx({"S": [{"ref": "A1", "value": 0, "date": True}, {"ref": "B1", "formula": "YEAR(A1)", "cached": 1904}]}, date1904=True))
        self.assertEqual(wb.date_system, 1904)
        res = Engine(wb).evaluate()
        self.assertEqual(res.results[("S", 1, 2)].value.data, 1904.0)

    def test_refuse_overwrite_input(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.xlsx")
            open(p, "wb").write(build_xlsx({"S": [{"ref": "A1", "value": 1}]}))
            r = subprocess.run([sys.executable, "-m", "cellproof", "check", p, "--html", p], capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

    def test_unknown_sheet_trace_exit3(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.xlsx")
            open(p, "wb").write(build_xlsx({"S": [{"ref": "A1", "value": 1}]}))
            r = subprocess.run([sys.executable, "-m", "cellproof", "trace", p, "Nope!A1"], capture_output=True, text=True, timeout=30)
            self.assertEqual(r.returncode, 3, r.stdout + r.stderr)

if __name__ == "__main__":
    unittest.main()
