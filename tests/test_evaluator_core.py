import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

def evaluate(sheets):
    wb = read_workbook(data=build_xlsx(sheets))
    return Engine(wb).evaluate()

class TestEvalCore(unittest.TestCase):
    def test_ops(self):
        res = evaluate({"S": [
            {"ref": "A1", "value": 6},
            {"ref": "A2", "value": 3},
            {"ref": "B1", "formula": "A1/A2+2", "cached": 4},
            {"ref": "B2", "formula": "IF(A1>A2,\"y\",\"n\")", "cached_text": "y"},
            {"ref": "B3", "formula": "SUM(A1:A2)", "cached": 9},
            {"ref": "B4", "formula": "1/0", "cached_error": "#DIV/0!"},
        ]})
        self.assertEqual(res.results[("S", 1, 2)].value.data, 4.0)
        self.assertEqual(res.results[("S", 2, 2)].value.data, "y")
        self.assertEqual(res.results[("S", 3, 2)].value.data, 9.0)
        self.assertEqual(res.results[("S", 4, 2)].value.data, "#DIV/0!")

    def test_unknown_function_unsupported(self):
        res = evaluate({"S": [{"ref": "A1", "formula": "FOOBAR(1)", "cached": 1}]})
        r = res.results[("S", 1, 1)]
        self.assertEqual(r.status, "unsupported")
        self.assertEqual(r.value.data, "#UNSUPPORTED!")

    def test_volatile(self):
        res = evaluate({"S": [{"ref": "A1", "formula": "NOW()", "cached": 45000}]})
        r = res.results[("S", 1, 1)]
        self.assertEqual(r.status, "volatile")

if __name__ == "__main__":
    unittest.main()
