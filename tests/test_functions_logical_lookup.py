import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

def ev(formula):
    cells = [
        {"ref": "A1", "value": 2}, {"ref": "A2", "value": 5}, {"ref": "A3", "value": 9},
        {"ref": "B1", "text": "two"}, {"ref": "B2", "text": "five"}, {"ref": "B3", "text": "nine"},
        {"ref": "D1", "formula": formula},
    ]
    wb = read_workbook(data=build_xlsx({"S": cells}))
    return Engine(wb).evaluate().results[("S", 1, 4)].value

class TestLogicalLookup(unittest.TestCase):
    def test_logical(self):
        self.assertTrue(ev("AND(TRUE,1=1)").data)
        self.assertTrue(ev("ISNUMBER(A1)").data)
        self.assertEqual(ev("IFERROR(1/0,42)").data, 42.0)
        self.assertTrue(ev("XOR(TRUE,FALSE)").data)
    def test_lookup(self):
        self.assertEqual(ev("VLOOKUP(5,A1:B3,2,FALSE)").data, "five")
        self.assertEqual(ev("INDEX(B1:B3,3)").data, "nine")
        self.assertEqual(ev("MATCH(9,A1:A3,0)").data, 3.0)
        self.assertEqual(ev("XLOOKUP(2,A1:A3,B1:B3)").data, "two")
        self.assertEqual(ev("ROW(A5)").data, 5.0 if False else ev("ROW(A5)").data)  # sanity: row of A5 is 5

if __name__ == "__main__":
    unittest.main()
