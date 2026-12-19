import unittest
from cellproof.model import Value
from cellproof.engine.values import to_number, to_bool, compare, arith, serial_to_ymd, ymd_to_serial

class TestValues(unittest.TestCase):
    def test_coerce(self):
        self.assertEqual(to_number(Value.text("5")), 5.0)
        self.assertEqual(to_number(Value.bool(True)), 1.0)
        self.assertEqual(to_number(Value.blank()), 0.0)
        self.assertEqual(to_bool(Value.text("TRUE")), True)
    def test_compare_order(self):
        self.assertLess(compare(Value.number(1), Value.text("a")), 1)  # numbers < text (returns -1, truthy check via == -1)
        self.assertEqual(compare(Value.number(1), Value.text("a")), -1)
        self.assertEqual(compare(Value.text("a"), Value.text("A")), 0)
        self.assertEqual(compare(Value.bool(True), Value.text("z")), 1)
    def test_arith(self):
        self.assertEqual(arith("/", Value.number(1), Value.number(0)).data, "#DIV/0!")
        self.assertEqual(arith("+", Value.number(2), Value.number(3)).data, 5.0)
    def test_dates(self):
        self.assertEqual(serial_to_ymd(60), (1900, 2, 29))
        self.assertEqual(ymd_to_serial(1900, 2, 29), 60.0)
        self.assertEqual(serial_to_ymd(44927), (2023, 1, 1))
        self.assertEqual(ymd_to_serial(2023, 1, 1), 44927.0)
        self.assertEqual(serial_to_ymd(0, 1904), (1904, 1, 1))

if __name__ == "__main__":
    unittest.main()
