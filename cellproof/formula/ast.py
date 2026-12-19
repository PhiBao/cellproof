"""Formula AST nodes with canonical rendering."""
from dataclasses import dataclass, field

@dataclass
class Num:
    value: float
    pos: int = 0
    def render(self):
        v = self.value
        if v == int(v) and abs(v) < 1e15:
            return str(int(v))
        return repr(v)

@dataclass
class Str:
    value: str
    pos: int = 0
    def render(self):
        return '"' + self.value.replace('"', '""') + '"'

@dataclass
class BoolLit:
    value: bool
    pos: int = 0
    def render(self):
        return "TRUE" if self.value else "FALSE"

@dataclass
class ErrLit:
    code: str
    pos: int = 0
    def render(self):
        return self.code

@dataclass
class RefNode:
    sheet: str | None
    row: int
    col: int
    abs_row: bool = False
    abs_col: bool = False
    pos: int = 0
    def render(self):
        from ..xlsx.refs import num_to_col, quote_sheet
        s = f"{'$' if self.abs_col else ''}{num_to_col(self.col)}{'$' if self.abs_row else ''}{self.row}"
        return f"{quote_sheet(self.sheet)}!{s}" if self.sheet else s

@dataclass
class RangeNode:
    sheet: str | None
    r1: int | None
    c1: int | None
    r2: int | None
    c2: int | None
    abs_r1: bool = False
    abs_c1: bool = False
    abs_r2: bool = False
    abs_c2: bool = False
    whole_col: bool = False
    whole_row: bool = False
    pos: int = 0
    def render(self):
        from ..xlsx.refs import num_to_col, quote_sheet
        if self.whole_col:
            s = f"{'$' if self.abs_c1 else ''}{num_to_col(self.c1)}:{'$' if self.abs_c2 else ''}{num_to_col(self.c2)}"
        elif self.whole_row:
            s = f"{'$' if self.abs_r1 else ''}{self.r1:d}:{'$' if self.abs_r2 else ''}{self.r2:d}"
        else:
            s = f"{'$' if self.abs_c1 else ''}{num_to_col(self.c1)}{'$' if self.abs_r1 else ''}{self.r1:d}:{'$' if self.abs_c2 else ''}{num_to_col(self.c2)}{'$' if self.abs_r2 else ''}{self.r2:d}"
        return f"{quote_sheet(self.sheet)}!{s}" if self.sheet else s

@dataclass
class NameNode:
    name: str
    pos: int = 0
    def render(self):
        return self.name

@dataclass
class Unary:
    op: str
    expr: object
    pos: int = 0
    def render(self):
        return f"{self.op}({self.expr.render()})" if self.op in "+-" else f"{self.op}{self.expr.render()}"

@dataclass
class Binary:
    op: str
    left: object
    right: object
    pos: int = 0
    def render(self):
        return f"({self.left.render()}{self.op}{self.right.render()})"

@dataclass
class Percent:
    expr: object
    pos: int = 0
    def render(self):
        return f"({self.expr.render()}%)"

@dataclass
class FuncCall:
    name: str  # normalized uppercase without _xlfn. prefix
    args: list = field(default_factory=list)
    raw_name: str = ""
    pos: int = 0
    def render(self):
        return f"{self.name}({','.join(a.render() if a is not None else '' for a in self.args)})"

@dataclass
class UnsupportedNode:
    construct: str  # array|3d-ref|structured|...
    pos: int = 0
    text: str = ""
    def render(self):
        return self.text or "#UNSUPPORTED!"
