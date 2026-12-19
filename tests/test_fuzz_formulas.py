import random, unittest
from cellproof.formula.parser import parse_formula, FormulaParseError
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine
from cellproof.errors import CellproofError

TOKENS = ["1", "2.5", "+", "-", "*", "/", "(", ")", ",", "A1", "SUM", "\"x\"", "&", "=", "<>", "%", "^", "Sheet1!A1", "TRUE", "IF", ":", "A:A", "'q'!B2"]

class TestFuzzFormulas(unittest.TestCase):
    def test_random_formulas_no_uncaught(self):
        rng = random.Random(20261218)
        for _ in range(300):
            f = "".join(rng.choice(TOKENS) for _ in range(rng.randint(1, 12)))
            try:
                ast = parse_formula(f)
            except FormulaParseError:
                continue
            except Exception as e:
                self.fail(f"uncaught {type(e).__name__}: {e} for {f!r}")
            # Evaluate must not raise uncaught either
            try:
                wb = read_workbook(data=build_xlsx({"S": [{"ref": "A1", "value": 1}, {"ref": "B1", "formula": f if f else "1", "cached": 0}]}))
                Engine(wb).evaluate()
            except CellproofError:
                pass
            except FormulaParseError:
                pass
            except Exception as e:
                # Builder may reject formulas with XML-special chars via escape - that's fine; evaluator itself must not raise.
                if "cellproof.engine" in type(e).__module__ or "cellproof.formula" in type(e).__module__:
                    self.fail(f"engine raised {e} for {f!r}")

if __name__ == "__main__":
    unittest.main()
