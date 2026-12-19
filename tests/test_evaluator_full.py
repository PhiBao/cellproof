import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

def evaluate(sheets):
    wb = read_workbook(data=build_xlsx(sheets))
    return Engine(wb).evaluate()

class TestFullEval(unittest.TestCase):
    def test_defined_name(self):
        wb = read_workbook(data=build_xlsx(
            {"S": [{"ref": "A1", "value": 7}, {"ref": "B1", "formula": "MyVal*2"}]},
            defined_names=[{"name": "MyVal", "refers": "S!$A$1"}]))
        res = Engine(wb).evaluate()
        self.assertEqual(res.results[("S", 1, 2)].value.data, 14.0)

    def test_if_lazy(self):
        res = evaluate({"S": [{"ref": "A1", "formula": "IF(FALSE,1/0,5)"}]})
        self.assertEqual(res.results[("S", 1, 1)].value.data, 5.0)

    def test_shared_formula_eval(self):
        data = build_xlsx({"S": [
            {"ref": "A1", "value": 1}, {"ref": "A2", "value": 2},
            {"ref": "B1", "formula": "A1*10", "cached": 10},
            {"ref": "B2", "shared_si": 0, "cached": 20},
        ]}, shared_formulas=[{"sheet": "S", "origin_ref": "B1", "ref_range": "B1:B2", "si": 0}])
        res = Engine(read_workbook(data=data)).evaluate()
        self.assertEqual(res.results[("S", 2, 2)].value.data, 20.0)

if __name__ == "__main__":
    unittest.main()
