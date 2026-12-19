import unittest
from tests.helpers.eval_helper import eval_formula, assert_cases

class TestAllLookup(unittest.TestCase):
    def test_lookup_functions(self):
        extra = [
            {"ref": "A7", "value": 1}, {"ref": "B7", "value": 2}, {"ref": "C7", "value": 3},
            {"ref": "A8", "text": "one"}, {"ref": "B8", "text": "two"}, {"ref": "C8", "text": "three"},
        ]
        cases = [
            ("CHOOSE(2,\"a\",\"b\",\"c\")", "b"),
            ("VLOOKUP(20,A1:B3,2,FALSE)", "Banana"),
            ("VLOOKUP(25,A1:B3,2,TRUE)", "Banana"),
            ("HLOOKUP(2,A7:C8,2,FALSE)", "two"),
            ("INDEX(B1:B3,2)", "Banana"),
            ("INDEX(A1:B3,2,2)", "Banana"),
            ("LOOKUP(20,A1:A3,B1:B3)", "Banana"),
            ("MATCH(20,A1:A3,0)", 2.0),
            ("MATCH(25,A1:A3,1)", 2.0),
            ("XLOOKUP(20,A1:A3,B1:B3)", "Banana"),
            ("XLOOKUP(99,A1:A3,B1:B3,\"none\")", "none"),
            ("XLOOKUP(25,A1:A3,A1:A3,,-1)", 20.0),
            ("XLOOKUP(25,A1:A3,A1:A3,,1)", 30.0),
            ("ROW(A5)", 5.0), ("ROW()", 1.0), ("COLUMN(C1)", 3.0), ("COLUMN()", 4.0),
            ("ROWS(A1:A3)", 3.0), ("COLUMNS(A1:C1)", 3.0),
        ]
        for formula, expected in cases:
            v = eval_formula(formula, extra=extra)
            if isinstance(expected, str):
                self.assertEqual(v.data, expected, formula)
            else:
                self.assertAlmostEqual(v.data, expected, places=6, msg=formula)
    def test_lookup_errors(self):
        assert_cases(self, [
            ("CHOOSE(0,\"a\")", "#VALUE!"), ("VLOOKUP(99,A1:B3,2,FALSE)", "#N/A"),
            ("MATCH(99,A1:A3,0)", "#N/A"), ("INDEX(B1:B3,9)", "#REF!"),
            ("INDEX(A1:B3,9,1)", "#REF!"),
        ])

if __name__ == "__main__":
    unittest.main()
