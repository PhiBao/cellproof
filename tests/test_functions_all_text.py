import unittest
from tests.helpers.eval_helper import assert_cases

class TestAllText(unittest.TestCase):
    def test_text_functions(self):
        assert_cases(self, [
            ("CHAR(65)", "A"), ("CODE(\"A\")", 65.0),
            ("CONCAT(\"a\",\"b\",A1)", "ab10"), ("CONCATENATE(\"a\",B1)", "aapple"),
            ("EXACT(\"a\",\"A\")", False), ("EXACT(\"a\",\"a\")", True),
            ("FIND(\"l\",\"hello\")", 3.0), ("SEARCH(\"L\",\"hello\")", 3.0),
            ("SEARCH(\"l*o\",\"hello\")", 3.0),
            ("LEFT(\"hello\",2)", "he"), ("RIGHT(\"hello\",2)", "lo"),
            ("LEN(\"hello\")", 5.0), ("LOWER(\"HeLLo\")", "hello"), ("UPPER(\"HeLLo\")", "HELLO"),
            ("MID(\"hello\",2,3)", "ell"), ("PROPER(\"hello world\")", "Hello World"),
            ("REPLACE(\"abcdef\",2,3,\"X\")", "aXef"),
            ("REPT(\"ab\",3)", "ababab"),
            ("SUBSTITUTE(\"a-b-a\",\"a\",\"x\")", "x-b-x"),
            ("SUBSTITUTE(\"a-b-a\",\"a\",\"x\",2)", "a-b-x"),
            ("TEXT(1234.5,\"#,##0.00\")", "1,234.50"),
            ("TEXT(0.25,\"0%\")", "25%"),
            ("TEXT(44927,\"yyyy-mm-dd\")", "2023-01-01"),
            ("TEXT(44927,\"mmm d, yyyy\")", "Jan 1, 2023"),
            ("TEXTJOIN(\"-\",TRUE,\"a\",\"\",\"b\")", "a-b"),
            ("TEXTJOIN(\"-\",FALSE,\"a\",\"\",\"b\")", "a--b"),
            ("TRIM(\"  a   b  \")", "a b"),
            ("VALUE(\"12.5\")", 12.5), ("VALUE(\"2023-01-01\")", 44927.0),
            ("CLEAN(\"a\"&CHAR(10)&\"b\")", "ab"),
        ])
    def test_text_errors(self):
        assert_cases(self, [
            ("FIND(\"z\",\"hello\")", "#VALUE!"), ("CHAR(0)", "#VALUE!"),
            ("LEFT(\"a\",-1)", "#VALUE!"), ("VALUE(\"not-a-number\")", "#VALUE!"),
        ])

if __name__ == "__main__":
    unittest.main()
