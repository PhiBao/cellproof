import math, unittest
from tests.helpers.eval_helper import eval_formula, assert_cases

class TestAllMath(unittest.TestCase):
    def test_math_functions(self):
        assert_cases(self, [
            ("ACOS(0.5)", math.acos(0.5)), ("ASIN(0.5)", math.asin(0.5)),
            ("ATAN(1)", math.atan(1)), ("ATAN2(1,1)", math.atan2(1, 1)),
            ("COS(0)", 1.0), ("SIN(PI()/2)", 1.0), ("TAN(0)", 0.0),
            ("DEGREES(PI())", 180.0), ("RADIANS(180)", math.pi),
            ("EXP(1)", math.e), ("LN(EXP(1))", 1.0), ("LOG(100)", 2.0),
            ("LOG(8,2)", 3.0), ("LOG10(1000)", 3.0), ("SQRT(16)", 4.0),
            ("INT(-1.2)", -2.0), ("TRUNC(-1.9)", -1.0), ("TRUNC(1.987,2)", 1.98),
            ("SIGN(-5)", -1.0), ("SIGN(0)", 0.0),
            ("EVEN(3)", 4.0), ("EVEN(-3)", -4.0), ("ODD(2)", 3.0), ("ODD(-2)", -3.0),
            ("PI()", math.pi), ("POWER(2,8)", 256.0), ("PRODUCT(A1:A3)", 6000.0),
            ("ROUND(2.675,2)", 2.68), ("ROUNDDOWN(2.999,2)", 2.99), ("ROUNDUP(2.001,2)", 2.01),
            ("CEILING(2.1,2)", 4.0), ("FLOOR(2.9,2)", 2.0), ("MROUND(10,3)", 9.0),
            ("MROUND(-10,-3)", -9.0), ("MOD(-3,2)", 1.0), ("ABS(-4)", 4.0),
            ("SUM(A1:A3)", 60.0), ("SUMIF(B1:B3,\"apple\",A1:A3)", 10.0),
            ("SUMIF(A1:A3,\">15\")", 50.0), ("SUMIFS(A1:A3,B1:B3,\"apple\")", 10.0),
            ("SUMPRODUCT(A1:A3,C1:C3)", 140.0),
        ])
    def test_math_errors(self):
        assert_cases(self, [
            ("SQRT(-1)", "#NUM!"), ("LN(0)", "#NUM!"), ("LOG(0)", "#NUM!"),
            ("MOD(1,0)", "#DIV/0!"), ("SUM(1,\"x\")", "#VALUE!"),
            ("MROUND(10,-3)", "#NUM!"), ("ABS()", "#VALUE!"),
        ])

if __name__ == "__main__":
    unittest.main()
