import unittest
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

def ev(formula):
    cells = [{"ref": "A1", "text": "Hello World"}, {"ref": "A2", "value": 44927},  # 2023-01-01
             {"ref": "D1", "formula": formula}]
    wb = read_workbook(data=build_xlsx({"S": cells}))
    return Engine(wb).evaluate().results[("S", 1, 4)].value

class TestTextDate(unittest.TestCase):
    def test_text(self):
        self.assertEqual(ev("LEFT(A1,5)").data, "Hello")
        self.assertEqual(ev("LEN(A1)").data, 11.0)
        self.assertEqual(ev("UPPER(LEFT(A1,5))").data, "HELLO")
        self.assertEqual(ev("SUBSTITUTE(A1,\"World\",\"There\")").data, "Hello There")
        self.assertEqual(ev("TEXT(0.5,\"0%\")").data, "50%")
        self.assertEqual(ev("TEXT(1234.567,\"#,##0.00\")").data, "1,234.57")
    def test_date(self):
        self.assertEqual(ev("YEAR(A2)").data, 2023.0)
        self.assertEqual(ev("MONTH(A2)").data, 1.0)
        self.assertEqual(ev("DAY(A2)").data, 1.0)
        self.assertEqual(ev("DATE(2023,1,1)").data, 44927.0)
        self.assertEqual(ev("WEEKDAY(DATE(2023,1,1),2)").data, 7.0)  # Sunday

if __name__ == "__main__":
    unittest.main()
