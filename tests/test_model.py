import unittest
from cellproof.errors import check_exit_code, break_exit_code, InputError, EXIT_INPUT, EXIT_PARTIAL, EXIT_FINDINGS, EXIT_PASS
from cellproof.model import Value, Kind, BLANK

class TestModel(unittest.TestCase):
    def test_values(self):
        self.assertTrue(Value.blank().is_blank)
        self.assertTrue(Value.number(3).is_number)
        self.assertEqual(Value.error("#DIV/0!").data, "#DIV/0!")
        self.assertTrue(Value(True if False else Value.bool(True).data))
    def test_exit_codes(self):
        self.assertEqual(check_exit_code(False, False), 0)
        self.assertEqual(check_exit_code(True, False), 1)
        self.assertEqual(check_exit_code(True, True), 2)
        self.assertEqual(break_exit_code(True, True), 1)
        self.assertEqual(break_exit_code(False, True), 2)
        self.assertEqual(InputError("x").exit_code, 3)

if __name__ == "__main__":
    unittest.main()
