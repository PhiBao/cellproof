import unittest
from tests.helpers.eval_helper import assert_cases

class TestAllLogicalInfo(unittest.TestCase):
    def test_logical_info(self):
        assert_cases(self, [
            ("AND(TRUE,1=1)", True), ("AND(TRUE,FALSE)", False),
            ("OR(FALSE,TRUE)", True), ("NOT(TRUE)", False),
            ("XOR(TRUE,FALSE)", True), ("XOR(TRUE,TRUE)", False),
            ("IF(TRUE,1,2)", 1.0), ("IFS(1=2,\"a\",2=2,\"b\")", "b"),
            ("IFERROR(1/0,5)", 5.0), ("IFNA(NA(),7)", 7.0), ("IFNA(1/0,7)", "#DIV/0!"),
            ("TRUE()", True), ("FALSE()", False),
            ("ISBLANK(A6)", True), ("ISBLANK(A1)", False),
            ("ISERR(1/0)", True), ("ISERR(NA())", False), ("ISERROR(NA())", True),
            ("ISLOGICAL(TRUE)", True), ("ISNA(NA())", True), ("ISNA(1)", False),
            ("ISNONTEXT(1)", True), ("ISNONTEXT(\"x\")", False),
            ("ISNUMBER(1)", True), ("ISNUMBER(\"1\")", False),
            ("ISTEXT(\"x\")", True), ("ISTEXT(1)", False),
            ("N(TRUE)", 1.0), ("N(\"x\")", 0.0), ("T(\"x\")", "x"), ("T(1)", ""),
            ("TYPE(1)", 1.0), ("TYPE(\"x\")", 2.0), ("TYPE(TRUE)", 4.0), ("TYPE(1/0)", 16.0),
            ("ERROR.TYPE(1/0)", 2.0), ("ERROR.TYPE(NA())", 7.0), ("NA()", "#N/A"),
        ])
    def test_logical_info_errors(self):
        assert_cases(self, [
            ("ERROR.TYPE(1)", "#N/A"), ("IF(1/0,1,2)", "#DIV/0!"),
        ])

if __name__ == "__main__":
    unittest.main()
