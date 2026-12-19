import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

def evaluate(cells):
    wb = read_workbook(data=build_xlsx({"S": cells}))
    return Engine(wb).evaluate()

class TestVolatileUnsupported(unittest.TestCase):
    def test_volatile_uses_cached_for_dependents(self):
        res = evaluate([
            {"ref": "A1", "formula": "NOW()", "cached": 45000},
            {"ref": "B1", "formula": "A1+1"},
        ])
        self.assertEqual(res.results[("S", 1, 1)].status, "volatile")
        self.assertEqual(res.results[("S", 1, 2)].value.data, 45001.0)

    def test_blocked(self):
        res = evaluate([{"ref": "A1", "formula": "WEBSERVICE(\"http://x\")"}])
        self.assertEqual(res.results[("S", 1, 1)].status, "blocked")

    def test_unsupported_propagates(self):
        res = evaluate([
            {"ref": "A1", "formula": "DEC2HEX(10)"},
            {"ref": "B1", "formula": "A1&\"x\""},
        ])
        self.assertEqual(res.results[("S", 1, 1)].status, "unsupported")
        self.assertEqual(res.results[("S", 1, 2)].value.data, "#UNSUPPORTED!")

if __name__ == "__main__":
    unittest.main()
