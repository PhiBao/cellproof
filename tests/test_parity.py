import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine
from cellproof.engine.parity import classify

def parity(cells):
    wb = read_workbook(data=build_xlsx({"S": cells}))
    eng = Engine(wb)
    res = eng.evaluate()
    return classify(wb, res)

class TestParity(unittest.TestCase):
    def test_match_and_mismatch(self):
        rep = parity([
            {"ref": "A1", "value": 2},
            {"ref": "B1", "formula": "A1*3", "cached": 6},
            {"ref": "B2", "formula": "A1*3", "cached": 7},
        ])
        self.assertEqual(rep.counts["match"], 1)
        self.assertEqual(rep.counts["mismatch"], 1)
        self.assertEqual(rep.exit_code, 1)
    def test_stale_cache(self):
        rep = parity([{"ref": "A1", "value": 5}, {"ref": "B1", "formula": "A1+1", "cached": 99}])
        self.assertEqual(rep.counts["mismatch"], 1)
    def test_missing_cached_partial(self):
        rep = parity([{"ref": "B1", "formula": "1+1"}])
        self.assertEqual(rep.counts["missing_cached"], 1)
        self.assertEqual(rep.exit_code, 2)
    def test_unsupported_partial(self):
        rep = parity([{"ref": "B1", "formula": "DEC2HEX(10)", "cached": 1}])
        self.assertEqual(rep.counts["unsupported"], 1)
        self.assertEqual(rep.exit_code, 2)
    def test_tolerance(self):
        rep = parity([{"ref": "B1", "formula": "0.1+0.2", "cached": 0.30000000000000004}])
        self.assertEqual(rep.counts["match"], 1)

if __name__ == "__main__":
    unittest.main()
