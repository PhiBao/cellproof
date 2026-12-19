import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine
from cellproof.engine.trace import trace_cell

class TestTrace(unittest.TestCase):
    def _trace(self, cells, ref):
        wb = read_workbook(data=build_xlsx({"S": cells}))
        eng = Engine(wb)
        res = eng.evaluate()
        sheet = wb.sheet_by_name["S"]
        cell = [c for c in sheet.cells.values() if c.ref == ref][0]
        return trace_cell(eng, res, "S", cell.row, cell.col)

    def test_div0_root_cause(self):
        root, causes = self._trace([
            {"ref": "A1", "value": 10},
            {"ref": "B1", "formula": "A1/0", "cached_error": "#DIV/0!"},
        ], "S!B1")
        self.assertTrue(any("#DIV/0!" in c["reason"] for c in causes), causes)

    def test_cycle_trace(self):
        root, causes = self._trace([
            {"ref": "A1", "formula": "B1+1"},
            {"ref": "B1", "formula": "A1+1"},
            {"ref": "C1", "formula": "A1+1"},
        ], "S!C1")
        self.assertIn(root.status, ("error", "cycle"))

if __name__ == "__main__":
    unittest.main()
