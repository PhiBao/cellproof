import unittest
from cellproof.formula.parser import parse_formula, FormulaParseError
from cellproof.formula.ast import Binary, FuncCall, RefNode, RangeNode

class TestParser(unittest.TestCase):
    def test_precedence(self):
        n = parse_formula("1+2*3")
        self.assertIsInstance(n, Binary)
        self.assertEqual(n.op, "+")
        self.assertIn("1", n.render())
    def test_refs(self):
        n = parse_formula("Sheet1!$A$1+SUM(B2:C9)")
        self.assertIsInstance(n, Binary)
    def test_quoted_sheet(self):
        n = parse_formula("'Q1 2026'!B2")
        self.assertIsInstance(n, RefNode)
        self.assertEqual(n.sheet, "Q1 2026")
    def test_string_escape(self):
        n = parse_formula('"a""b"')
        self.assertEqual(n.value, 'a"b')
    def test_malformed(self):
        with self.assertRaises(FormulaParseError):
            parse_formula("1+*2")
        with self.assertRaises(FormulaParseError):
            parse_formula("SUM(")
    def test_percent_unary(self):
        n = parse_formula("-2^2")
        self.assertEqual(n.op, "^")
    def test_whole_col(self):
        n = parse_formula("SUM(A:A)")
        self.assertIsInstance(n, FuncCall)
        self.assertIsInstance(n.args[0], RangeNode)
        self.assertTrue(n.args[0].whole_col)
    def test_xlfn(self):
        n = parse_formula("_xlfn.XLOOKUP(A1,B:B,C:C)")
        self.assertEqual(n.name, "XLOOKUP")

if __name__ == "__main__":
    unittest.main()
