import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

def ev(formula, extra=None):
    cells = [
        {"ref": "A1", "value": 10},
        {"ref": "A2", "value": 20},
        {"ref": "A3", "value": 30},
        {"ref": "B1", "text": "apple"},
        {"ref": "B2", "text": "banana"},
        {"ref": "B3", "text": "apple"},
        {"ref": "C1", "value": 1},
        {"ref": "C2", "value": 2},
        {"ref": "C3", "value": 3},
        {"ref": "D1", "formula": formula},
    ]
    wb = read_workbook(data=build_xlsx({"S": cells}))
    res = Engine(wb).evaluate()
    return res.results[("S", 1, 4)].value

class TestMathStats(unittest.TestCase):
    def test_math(self):
        self.assertAlmostEqual(ev("ABS(-5)").data, 5.0)
        self.assertAlmostEqual(ev("SQRT(16)").data, 4.0)
        self.assertAlmostEqual(ev("POWER(2,10)").data, 1024.0)
        self.assertAlmostEqual(ev("MOD(10,3)").data, 1.0)
        self.assertAlmostEqual(ev("ROUND(2.567,2)").data, 2.57)
        self.assertAlmostEqual(ev("INT(-1.5)").data, -2.0)
        self.assertAlmostEqual(ev("CEILING(2.1,2)").data, 4.0)
        self.assertAlmostEqual(ev("FLOOR(2.9,2)").data, 2.0)
        self.assertAlmostEqual(ev("PRODUCT(A1:A3)").data, 6000.0)
        self.assertAlmostEqual(ev("SUMIF(B1:B3,\"apple\",A1:A3)").data, 40.0)
        self.assertAlmostEqual(ev("COUNTIF(A1:A3,\">15\")").data, 2.0)
        self.assertAlmostEqual(ev("SUMPRODUCT(A1:A3,C1:C3)").data, 140.0)
    def test_stats(self):
        self.assertAlmostEqual(ev("AVERAGE(A1:A3)").data, 20.0)
        self.assertAlmostEqual(ev("MEDIAN(A1:A3)").data, 20.0)
        self.assertAlmostEqual(ev("LARGE(A1:A3,2)").data, 20.0)
        self.assertAlmostEqual(ev("COUNTBLANK(A1:A5)").data, 2.0)
        self.assertAlmostEqual(ev("STDEV.P(A1:A3)").data, 8.16496580927726, places=6)
        self.assertAlmostEqual(ev("SLOPE(C1:C3,A1:A3)").data, 0.1, places=9)

if __name__ == "__main__":
    unittest.main()
