"""Shared evaluation helper for table-driven function tests."""
from tests.helpers.xlsx_builder import build_xlsx
from cellproof.xlsx.reader import read_workbook
from cellproof.engine.evaluator import Engine

DEFAULT_CELLS = [
    {"ref": "A1", "value": 10}, {"ref": "A2", "value": 20}, {"ref": "A3", "value": 30},
    {"ref": "A4", "value": 40}, {"ref": "A5", "value": 50},
    {"ref": "B1", "text": "apple"}, {"ref": "B2", "text": "Banana"}, {"ref": "B3", "text": "cherry"},
    {"ref": "B4", "text": "date"}, {"ref": "B5", "text": "elder"},
    {"ref": "C1", "value": 1}, {"ref": "C2", "value": 2}, {"ref": "C3", "value": 3},
    {"ref": "C4", "value": 4}, {"ref": "C5", "value": 5},
    {"ref": "E1", "formula": "1/0", "cached_error": "#DIV/0!"},
    {"ref": "E3", "bool": True},
    {"ref": "E4", "text": "5"},
]

def eval_formula(formula, extra=None, base=None):
    cells = list(DEFAULT_CELLS if base is None else base)
    if extra:
        cells += extra
    cells.append({"ref": "D1", "formula": formula, "cached": 0})
    wb = read_workbook(data=build_xlsx({"S": cells}))
    res = Engine(wb).evaluate()
    return res.results[("S", 1, 4)].value

def assert_cases(case, cases, places=6):
    for formula, expected in cases:
        v = eval_formula(formula)
        if isinstance(expected, str):
            case.assertEqual(v.data, expected, formula)
        elif isinstance(expected, bool):
            case.assertEqual(v.data, expected, formula)
        else:
            if isinstance(v.data, str):
                case.fail(f"{formula}: got error {v.data}, expected {expected}")
            case.assertAlmostEqual(v.data, expected, places=places, msg=formula)
