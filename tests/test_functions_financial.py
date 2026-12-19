import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

def ev(formula, cells=None):
    data = cells or [{"ref": "D1", "formula": formula}]
    wb = read_workbook(data=build_xlsx({"S": data}))
    res = Engine(wb).evaluate()
    return res.results[("S", 1, 4)].value

class TestFinancial(unittest.TestCase):
    def test_pmt(self):
        self.assertAlmostEqual(ev("PMT(0.05/12,360,-100000)").data, 536.82, places=2)
    def test_fv_pv_roundtrip(self):
        self.assertAlmostEqual(ev("FV(0.1,1,0,-1000)").data, 1100.0, places=6)
        self.assertAlmostEqual(ev("PV(0.1,1,0,-1100)").data, 1000.0, places=6)
        self.assertAlmostEqual(ev("FV(0,10,-100,-500)").data, 1500.0, places=6)
    def test_npv_irr(self):
        self.assertAlmostEqual(ev("NPV(0.1,100,100)").data, 100/1.1 + 100/1.21, places=6)
        v = ev("IRR(A1:A2)", [{"ref": "A1", "value": -100}, {"ref": "A2", "value": 110}, {"ref": "D1", "formula": "IRR(A1:A2)", "cached": 0.1}])
        self.assertAlmostEqual(v.data, 0.1, places=6)
    def test_nper_rate(self):
        self.assertAlmostEqual(ev("NPER(0.1,-200,1000)").data, 7.272540897341713, places=6)
        self.assertAlmostEqual(ev("RATE(12,-100,1000)").data, 0.029228540769134212, places=6)
        self.assertEqual(ev("NPER(0.1,-100,1000)").data, "#NUM!")
    def test_ipmt_ppmt(self):
        self.assertAlmostEqual(ev("IPMT(0.1,1,3,1000)").data, -100.0, places=6)
        self.assertAlmostEqual(ev("PPMT(0.1,1,3,1000)").data, -302.1148036253773, places=6)
        self.assertAlmostEqual(ev("IPMT(0.1,2,3,1000)").data, -69.78851963746227, places=5)
    def test_depreciation_simple(self):
        self.assertAlmostEqual(ev("SLN(30000,7500,10)").data, 2250.0, places=6)
        self.assertAlmostEqual(ev("SYD(30000,7500,10,1)").data, 4090.909090909091, places=6)
        self.assertAlmostEqual(ev("DB(1000000,100000,6,1)").data, 319000.0, places=4)
        self.assertAlmostEqual(ev("DDB(2400,300,10,1)").data, 480.0, places=6)
        self.assertAlmostEqual(ev("DDB(2400,300,10,2)").data, 384.0, places=6)
    def test_depreciation_vdb_cached_cases(self):
        # Values verified against Excel cached values in examples/real_model.xlsx
        cases = [
            ("VDB(575000,5000,10,0,1,1.5)", 86250.0),
            ("VDB(575000,5000,10,3,5,1.5,FALSE)", 102160.546875),
            ("VDB(1,0,14,0.5,1.5,1.25,FALSE)", 0.08529974489795919),
            ("VDB(1,0,14,3.5,4.5,1.25,FALSE)", 0.06872629045468406),
            ("VDB(1,0,14,11,12,1.25,FALSE)", 0.06866789938377948),
            ("VDB(1,0,14,13.5,14,1.25,FALSE)", 0.03436314522734203),
        ]
        for formula, expected in cases:
            self.assertAlmostEqual(ev(formula).data, expected, places=9, msg=formula)

if __name__ == "__main__":
    unittest.main()
