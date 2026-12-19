import unittest
from tests.helpers.eval_helper import assert_cases

class TestAllDate(unittest.TestCase):
    def test_date_functions(self):
        assert_cases(self, [
            ("DATE(2023,1,1)", 44927.0), ("DATEVALUE(\"2023-01-01\")", 44927.0),
            ("DAY(44927)", 1.0), ("MONTH(44927)", 1.0), ("YEAR(44927)", 2023.0),
            ("DAYS(DATE(2023,1,10),DATE(2023,1,1))", 9.0),
            ("EDATE(DATE(2023,1,31),1)", 44985.0), ("EOMONTH(DATE(2023,1,15),1)", 44985.0),
            ("HOUR(TIME(13,30,15))", 13.0), ("MINUTE(TIME(13,30,15))", 30.0),
            ("SECOND(TIME(13,30,15))", 15.0),
            ("TIME(13,30,15)", (13*3600+30*60+15)/86400.0),
            ("TIMEVALUE(\"13:30:15\")", (13*3600+30*60+15)/86400.0),
            ("WEEKDAY(DATE(2023,1,1),1)", 1.0), ("WEEKDAY(DATE(2023,1,1),2)", 7.0),
            ("WEEKNUM(DATE(2023,1,1),1)", 1.0), ("WEEKNUM(DATE(2023,1,1),2)", 1.0),
            ("WEEKNUM(DATE(2023,1,2),2)", 2.0),
            ("NETWORKDAYS(DATE(2023,1,1),DATE(2023,1,7))", 5.0),
            ("WORKDAY(DATE(2023,1,6),1)", 44935.0),  # Fri Jan 6 + 1 = Mon Jan 9 (44935)
        ])
        # DATEDIF separately (exact expected from Python date arithmetic)
        from datetime import date
        expected_days = (date(2021, 3, 1) - date(2020, 1, 31)).days
        for formula, expected in [
            ("DATEDIF(DATE(2020,1,31),DATE(2021,3,1),\"Y\")", 1.0),
            ("DATEDIF(DATE(2020,1,31),DATE(2021,3,1),\"M\")", 13.0),
            ("DATEDIF(DATE(2020,1,31),DATE(2021,3,1),\"D\")", float(expected_days)),
        ]:
            from tests.helpers.eval_helper import eval_formula
            v = eval_formula(formula)
            self.assertAlmostEqual(v.data, expected, places=6, msg=formula)
    def test_excel_1900_quirks(self):
        assert_cases(self, [
            ("DATE(1900,1,1)", 1.0), ("DATE(1900,2,29)", 60.0),
            ("WEEKDAY(DATE(1900,1,1),1)", 1.0), ("WEEKDAY(DATE(1900,1,1),2)", 7.0),
            ("WEEKDAY(DATE(1900,2,29),1)", 4.0), ("WEEKDAY(DATE(1900,3,1),2)", 4.0),
            ("YEAR(60)", 1900.0), ("MONTH(60)", 2.0), ("DAY(60)", 29.0),
        ])
    def test_date_errors(self):
        assert_cases(self, [
            ("DATEVALUE(\"nope\")", "#VALUE!"), ("WEEKDAY(DATE(2023,1,1),99)", "#NUM!"),
            ("WORKDAY(DATE(2023,1,1),0)", 44927.0),
        ])

if __name__ == "__main__":
    unittest.main()
