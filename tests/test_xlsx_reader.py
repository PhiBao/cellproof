import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.model import Value

class TestReader(unittest.TestCase):
    def test_basic(self):
        data = build_xlsx({"Sheet1": [
            {"ref": "A1", "value": 5},
            {"ref": "A2", "text": "hi"},
            {"ref": "B1", "bool": True},
            {"ref": "C1", "formula": "A1*2", "cached": 10},
            {"ref": "C2", "formula": "1/0", "cached_error": "#DIV/0!"},
        ], "Second": [{"ref": "A1", "value": 1}]},
            defined_names=[{"name": "MyVal", "refers": "Sheet1!$A$1"}],
            shared_formulas=[{"sheet": "Sheet1", "origin_ref": "C1", "ref_range": "C1:C1", "si": 0}])
        # Note C1 is shared origin here; reader expands origin as-is.
        wb = read_workbook(data=data)
        self.assertEqual([s.name for s in wb.sheets], ["Sheet1", "Second"])
        sh = wb.sheet_by_name["Sheet1"]
        self.assertEqual(sh.cells[(1, 1)].literal, "5")
        self.assertEqual(sh.cells[(2, 1)].literal, "hi")
        self.assertEqual(sh.cells[(1, 3)].formula, "A1*2")
        self.assertEqual(sh.cells[(1, 3)].cached.data, 10.0)
        self.assertEqual(sh.cells[(2, 3)].cached.data, "#DIV/0!")
        self.assertEqual(wb.defined_names[0].name, "MyVal")
        self.assertGreaterEqual(wb.formula_count, 2)

    def test_shared_follower(self):
        data = build_xlsx({"S": [
            {"ref": "A1", "value": 1},
            {"ref": "A2", "value": 2},
            {"ref": "B1", "formula": "A1*10", "cached": 10},
            {"ref": "B2", "shared_si": 0, "cached": 20},
        ]}, shared_formulas=[{"sheet": "S", "origin_ref": "B1", "ref_range": "B1:B2", "si": 0}])
        wb = read_workbook(data=data)
        sh = wb.sheet_by_name["S"]
        self.assertEqual(sh.cells[(2, 2)].formula, "A2*10")

    def test_date_flag(self):
        data = build_xlsx({"S": [{"ref": "A1", "value": 45000, "date": True}]})
        wb = read_workbook(data=data)
        self.assertTrue(wb.sheet_by_name["S"].cells[(1, 1)].is_date_format)

if __name__ == "__main__":
    unittest.main()
