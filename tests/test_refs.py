import unittest
from cellproof.xlsx.refs import parse_ref, parse_cell_ref, format_cell, col_to_num, num_to_col, parse_cell_address

class TestRefs(unittest.TestCase):
    def test_roundtrip(self):
        self.assertEqual(format_cell(2, 2), "B2")
        self.assertEqual(col_to_num("B"), 2)
        self.assertEqual(num_to_col(27), "AA")
        r, c, ar, ac = parse_cell_ref("$A$1")
        self.assertEqual((r, c), (1, 1))
    def test_quoted_sheet(self):
        ref = parse_ref("'Q1 2026'!B2:C9")
        self.assertEqual(ref.sheet, "Q1 2026")
        self.assertTrue(ref.is_range)
        self.assertEqual(ref.canonical(), "'Q1 2026'!B2:C9")
        ref2 = parse_ref("Sheet1!$A$1")
        self.assertEqual(ref2.sheet, "Sheet1")
    def test_whole(self):
        ref = parse_ref("A:A")
        self.assertTrue(ref.whole_col)
        ref = parse_ref("1:1")
        self.assertTrue(ref.whole_row)
    def test_bad(self):
        with self.assertRaises(ValueError):
            parse_cell_ref("1A")
        with self.assertRaises(ValueError):
            parse_cell_address("A1:B2")

if __name__ == "__main__":
    unittest.main()
