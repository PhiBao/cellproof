import unittest
from tests.helpers.eval_helper import assert_cases

class TestAllStats(unittest.TestCase):
    def test_stats_functions(self):
        assert_cases(self, [
            ("AVERAGE(A1:A3)", 20.0), ("AVERAGEIF(A1:A3,\">15\")", 25.0),
            ("AVERAGEIF(A1:A3,\">15\",C1:C3)", 2.5),
            ("AVERAGEIFS(A1:A3,B1:B3,\"apple\")", 10.0),
            ("COUNT(A1:A5)", 5.0), ("COUNT(1,\"2\",\"x\")", 2.0),
            ("COUNTA(A1:A3,B1:B3)", 6.0), ("COUNTBLANK(A1:A6)", 1.0),
            ("COUNTIF(A1:A3,\">=20\")", 2.0), ("COUNTIF(B1:B3,\"*an*\")", 1.0),
            ("COUNTIFS(A1:A3,\">=10\",B1:B3,\"apple\")", 1.0),
            ("MAX(A1:A3)", 30.0), ("MIN(A1:A3)", 10.0), ("MEDIAN(A1:A3)", 20.0),
            ("LARGE(A1:A3,2)", 20.0), ("SMALL(A1:A3,2)", 20.0),
            ("RANK(20,A1:A3)", 2.0), ("RANK(20,A1:A3,0)", 2.0),
            ("STDEV.S(A1:A3)", 10.0), ("STDEV.P(A1:A3)", 8.16496580927726),
            ("VAR.S(A1:A3)", 100.0), ("VAR.P(A1:A3)", 66.66666666666667),
            ("CORREL(A1:A3,C1:C3)", 1.0), ("SLOPE(C1:C3,A1:A3)", 0.1),
            ("INTERCEPT(C1:C3,A1:A3)", 0.0),
        ])
    def test_stats_errors(self):
        assert_cases(self, [
            ("AVERAGEIF(A1:A3,\">100\")", "#DIV/0!"), ("LARGE(A1:A3,0)", "#NUM!"),
            ("SMALL(A1:A3,9)", "#NUM!"), ("AVERAGE(A1:A3,1/0)", "#DIV/0!"),
        ])

if __name__ == "__main__":
    unittest.main()
