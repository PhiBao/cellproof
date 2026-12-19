import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

def evaluate(sheets):
    wb = read_workbook(data=build_xlsx(sheets))
    eng = Engine(wb)
    return eng.evaluate()

class TestGraph(unittest.TestCase):
    def test_cycle(self):
        res = evaluate({"S": [
            {"ref": "A1", "formula": "B1+1"},
            {"ref": "B1", "formula": "A1+1"},
            {"ref": "C1", "formula": "A1+1"},
        ]})
        self.assertEqual(res.results[("S", 1, 1)].status, "cycle")
        self.assertEqual(res.results[("S", 1, 2)].status, "cycle")

    def test_chain(self):
        res = evaluate({"S": [
            {"ref": "A1", "value": 2},
            {"ref": "B1", "formula": "A1*3", "cached": 6},
            {"ref": "C1", "formula": "B1+1", "cached": 7},
        ]})
        self.assertEqual(res.results[("S", 1, 3)].value.data, 7.0)

if __name__ == "__main__":
    unittest.main()
