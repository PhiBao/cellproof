"""Core data model. Values, cells, diagnostics, results."""
from dataclasses import dataclass, field
from enum import Enum

EXCEL_ERRORS = {"#NULL!", "#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#N/A"}
INTERNAL_CODES = {"#UNSUPPORTED!", "#BLOCKED!", "#CYCLE!", "#VOLATILE!"}

class Kind(Enum):
    BLANK = "blank"
    NUMBER = "number"
    TEXT = "text"
    BOOL = "bool"
    ERROR = "error"

class _Blank:
    _inst = None
    def __new__(cls):
        if cls._inst is None:
            cls._inst = super().__new__(cls)
        return cls._inst
    def __repr__(self):
        return "BLANK"
    def __bool__(self):
        return False

BLANK = _Blank()

@dataclass(frozen=True)
class Value:
    kind: Kind
    data: object = None  # float | str | bool | error-code str | None for blank

    @staticmethod
    def blank():
        return Value(Kind.BLANK, None)
    @staticmethod
    def number(x):
        return Value(Kind.NUMBER, float(x))
    @staticmethod
    def text(s):
        return Value(Kind.TEXT, str(s))
    @staticmethod
    def bool(b):
        return Value(Kind.BOOL, bool(b))
    @staticmethod
    def error(code):
        if code not in EXCEL_ERRORS and code not in INTERNAL_CODES:
            code = "#VALUE!"
        return Value(Kind.ERROR, code)

    @property
    def is_blank(self):
        return self.kind is Kind.BLANK
    @property
    def is_error(self):
        return self.kind is Kind.ERROR
    @property
    def is_number(self):
        return self.kind is Kind.NUMBER
    def __repr__(self):
        if self.kind is Kind.BLANK:
            return "BLANK"
        return f"Value({self.kind.value},{self.data!r})"

@dataclass
class Cell:
    sheet: str
    row: int  # 1-based
    col: int  # 1-based
    ref: str  # canonical e.g. "Sheet1!B2" (sheet quoted if needed)
    literal_kind: str = "blank"  # blank|n|s|inlineStr|str|b|e|formula
    literal: object = None  # raw literal value
    formula: str | None = None  # formula without leading =
    cached: object = None  # cached Value or None if absent
    is_date_format: bool = False
    shared_formula: bool = False
    shared_origin: tuple | None = None  # (sheet,row,col) if expanded shared
    ast: object = None
    parse_error: str | None = None

@dataclass
class Sheet:
    name: str
    hidden: bool = False
    cells: dict = field(default_factory=dict)  # (row,col) -> Cell
    max_row: int = 0
    max_col: int = 0

@dataclass
class DefinedName:
    name: str
    refers_to: str  # formula text like Sheet1!$A$1:$B$2
    local_sheet: str | None = None

@dataclass
class Diagnostic:
    sheet: str | None
    cell: str | None  # ref or None
    kind: str  # unsupported|blocked|volatile|cycle|parse|reader|limit|external|macro
    message: str

@dataclass
class Workbook:
    sheets: list = field(default_factory=list)  # Sheet in order
    sheet_by_name: dict = field(default_factory=dict)
    defined_names: list = field(default_factory=list)
    date_system: int = 1900  # 1900 or 1904
    diagnostics: list = field(default_factory=list)
    source_path: str = ""
    total_cells: int = 0
    formula_count: int = 0

    def add_sheet(self, s):
        self.sheets.append(s)
        self.sheet_by_name[s.name] = s

@dataclass
class CellResult:
    sheet: str
    row: int
    col: int
    ref: str
    value: Value  # computed (for formula cells) or literal value
    status: str  # ok | error | cycle | unsupported | blocked | volatile | missing_cached_handled

@dataclass
class EvaluationResult:
    workbook: object
    results: dict = field(default_factory=dict)  # (sheet,row,col) -> CellResult
    diagnostics: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def value_at(self, sheet, row, col):
        r = self.results.get((sheet, row, col))
        if r:
            return r.value
        wb = self.workbook
        sh = wb.sheet_by_name.get(sheet)
        if sh is None:
            return Value.error("#REF!")
        c = sh.cells.get((row, col))
        if c is None:
            return Value.blank()
        if c.formula is not None:
            return Value.error("#VALUE!")
        return literal_value(c)

def literal_value(cell):
    if cell.formula is not None:
        return cell.cached if cell.cached is not None else Value.blank()
    k = cell.literal_kind
    if k == "blank" or cell.literal is None:
        return Value.blank()
    if k == "n":
        try:
            return Value.number(float(cell.literal))
        except Exception:
            return Value.error("#VALUE!")
    if k in ("s", "inlineStr", "str"):
        return Value.text(str(cell.literal))
    if k == "b":
        v = cell.literal
        b = True if v in (True, 1, "1", "true", "TRUE") else False
        return Value.bool(b)
    if k == "e":
        return Value.error(str(cell.literal))
    return Value.blank()

def cached_value(cell):
    return cell.cached

@dataclass
class ParityFinding:
    sheet: str
    ref: str
    row: int
    col: int
    classification: str  # match|mismatch|missing_cached|unsupported|blocked|cycle|volatile|error
    computed: object = None
    cached: object = None
    formula: str = ""
    detail: str = ""

@dataclass
class BreakFinding:
    input_sheet: str
    input_ref: str
    input_row: int
    input_col: int
    original: object = None
    trigger: object = None  # Value
    affected: list = field(default_factory=list)  # list of refs newly erroring
    first_error_ref: str = ""
    first_error_code: str = ""
    focus_hit: bool = False

@dataclass
class TraceNode:
    ref: str
    formula: str = ""
    value: object = None
    status: str = ""
    children: list = field(default_factory=list)
    note: str = ""

@dataclass
class CompileResult:
    outputs: list = field(default_factory=list)
    cone_refs: list = field(default_factory=list)
    inputs: list = field(default_factory=list)
    module_text: str = ""
    tests_text: str = ""
    blocking: list = field(default_factory=list)
