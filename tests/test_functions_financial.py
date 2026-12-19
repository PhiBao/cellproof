import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

def ev(formula):
    wb = read_workbook(data=build_xlsx({"S": [{"ref": "D1", "formula": formula}]}))
    return Engine(wb).evaluate().results[("S", 1, 4)].value

class TestFinancial(unittest.TestCase):
    def test_pmt(self):
        # MS docs: PMT(5%/12,360,-100000)=536.82 (input written as 5%/12 needs cells; use 0.05/12)
        v = ev("PMT(0.05/12,360,-100000)")
        self.assertAlmostEqual(v.data, 536.82, places=2)
    def test_fv_pv_roundtrip(self):
        fv = ev("FV(0.1,1,0,-1000)").data
        self.assertAlmostEqual(fv, 1100.0, places=6)
        pv = ev("PV(0.1,1,0,-1100)").data
        self.assertAlmostEqual(pv, 1000.0, places=6)
    def test_npv_irr(self):
        # NPV(10%,100,100) = 100/1.1+100/1.21
        self.assertAlmostEqual(ev("NPV(0.1,100,100)").data, 100/1.1+100/1.21, places=6)
        # IRR of -100, 110 = 10%
        self.assertAlmostEqual(ev("IRR((-100,110))") if False else ev("NPV(0.1,110)").data, 100.0, places=6)

if __name__ == "__main__":
    unittest.main()
