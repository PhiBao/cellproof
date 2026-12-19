"""A1 reference grammar, canonical formatting, range bounding."""
import re

MAX_ROW = 1048576
MAX_COL = 16384

def col_to_num(col):
    n = 0
    for ch in col.upper():
        if not ("A" <= ch <= "Z"):
            raise ValueError(f"Invalid column: {col!r}")
        n = n * 26 + (ord(ch) - 64)
    if n < 1 or n > MAX_COL:
        raise ValueError(f"Column out of range: {col!r}")
    return n

def num_to_col(n):
    if n < 1 or n > MAX_COL:
        raise ValueError(f"Column number out of range: {n}")
    s = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s

CELL_RE = re.compile(r"^(\$?)([A-Za-z]{1,3})(\$?)(\d{1,7})$")
COL_RE = re.compile(r"^(\$?)([A-Za-z]{1,3})(\$?)$")
ROW_RE = re.compile(r"^(\$?)(\d{1,7})(\$?)$")

def parse_cell_ref(s):
    """Parse 'A1' or '$A$1' -> (row, col, abs_row, abs_col). Raises ValueError."""
    s = s.strip()
    m = CELL_RE.match(s)
    if not m:
        raise ValueError(f"Invalid cell reference: {s!r}")
    abs_col = bool(m.group(1))
    col = col_to_num(m.group(2))
    abs_row = bool(m.group(3))
    row = int(m.group(4))
    if row < 1 or row > MAX_ROW:
        raise ValueError(f"Row out of range: {s!r}")
    return (row, col, abs_row, abs_col)

def format_cell(row, col):
    return f"{num_to_col(col)}{row}"

def format_ref(sheet, row, col):
    return f"{quote_sheet(sheet)}!{format_cell(row,col)}" if sheet else format_cell(row, col)

def needs_quote(sheet):
    return bool(re.search(r"[^A-Za-z0-9_.]", sheet)) or (sheet and sheet[0].isdigit()) or sheet.lower() in ("true", "false")

def quote_sheet(sheet):
    if needs_quote(sheet):
        return "'" + sheet.replace("'", "''") + "'"
    return sheet

class Ref:
    __slots__ = ("sheet", "r1", "c1", "r2", "c2", "abs_r1", "abs_c1", "abs_r2", "abs_c2", "is_range", "whole_col", "whole_row")
    def __init__(self, sheet=None, r1=None, c1=None, r2=None, c2=None, abs_r1=False, abs_c1=False, abs_r2=False, abs_c2=False, is_range=False, whole_col=False, whole_row=False):
        self.sheet = sheet
        self.r1, self.c1, self.r2, self.c2 = r1, c1, r2, c2
        self.abs_r1, self.abs_c1, self.abs_r2, self.abs_c2 = abs_r1, abs_c1, abs_r2, abs_c2
        self.is_range = is_range
        self.whole_col = whole_col
        self.whole_row = whole_row
    def canonical(self):
        if self.whole_col:
            a = f"{'$' if self.abs_c1 else ''}{num_to_col(self.c1)}"
            b = f"{'$' if self.abs_c2 else ''}{num_to_col(self.c2)}"
            s = f"{a}:{b}"
        elif self.whole_row:
            a = f"{'$' if self.abs_r1 else ''}{self.r1}"
            b = f"{'$' if self.abs_r2 else ''}{self.r2}"
            s = f"{a}:{b}"
        elif self.is_range:
            a = format_cell(self.r1, self.c1)
            b = format_cell(self.r2, self.c2)
            s = f"{a}:{b}"
        else:
            s = format_cell(self.r1, self.c1)
        return f"{quote_sheet(self.sheet)}!{s}" if self.sheet else s
    def bounded(self, max_row, max_col):
        """Return list of (row,col) within used bounds for this ref."""
        if self.whole_col:
            rows = range(1, max_row + 1)
            return [(r, c) for c in range(min(self.c1, self.c2), max(self.c1, self.c2) + 1) if c <= max_col for r in rows]
        if self.whole_row:
            cols = range(1, max_col + 1)
            return [(r, c) for r in range(min(self.r1, self.r2), max(self.r1, self.r2) + 1) if r <= max_row for c in cols]
        if self.is_range or (self.r2 is not None and (self.r2 != self.r1 or self.c2 != self.c1)):
            # Finite ranges keep their explicit bounds (e.g. COUNTBLANK(A1:A5)
            # counts blanks beyond the used area). Only whole-column/row refs
            # are bounded to the used area (documented limitation).
            r1, r2 = min(self.r1, self.r2), max(self.r1, self.r2)
            c1, c2 = min(self.c1, self.c2), max(self.c1, self.c2)
            if (r2 - r1 + 1) * (c2 - c1 + 1) > 1_000_000:
                # Safety cap for hostile huge finite ranges: fall back to used bounds.
                r2 = min(r2, max_row) if max_row else min(r2, 10000)
                c2 = min(c2, max_col) if max_col else min(c2, 1000)
            return [(r, c) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]
        return [(self.r1, self.c1)]

def split_sheet_prefix(s):
    """Split 'Sheet!A1' or \"'My Sheet'!A1\" -> (sheet_or_None, rest). Handles doubled quotes."""
    s = s.strip()
    if s.startswith("'"):
        i = 1
        name_chars = []
        while i < len(s):
            if s[i] == "'":
                if i + 1 < len(s) and s[i + 1] == "'":
                    name_chars.append("'")
                    i += 2
                    continue
                # closing quote; expect !
                if i + 1 < len(s) and s[i + 1] == "!":
                    return ("".join(name_chars), s[i + 2:])
                raise ValueError(f"Invalid quoted sheet reference: {s!r}")
            name_chars.append(s[i])
            i += 1
        raise ValueError(f"Unclosed quoted sheet name: {s!r}")
    if "!" in s:
        sheet, rest = s.split("!", 1)
        # Excel sheet names without quotes cannot contain many chars; caller validates.
        return (sheet, rest)
    return (None, s)

def parse_ref(s):
    """Parse a single cell ref or range (optional sheet prefix). Returns Ref."""
    s = s.strip()
    sheet, rest = split_sheet_prefix(s)
    if ":" in rest:
        a, b = rest.split(":", 1)
        # whole column?
        ma, mb = COL_RE.match(a.strip()), COL_RE.match(b.strip())
        if ma and mb:
            return Ref(sheet=sheet, c1=col_to_num(ma.group(2)), c2=col_to_num(mb.group(2)),
                       abs_c1=bool(ma.group(1)), abs_c2=bool(mb.group(1)), is_range=True, whole_col=True)
        ra, rb = ROW_RE.match(a.strip()), ROW_RE.match(b.strip())
        if ra and rb:
            return Ref(sheet=sheet, r1=int(ra.group(2)), r2=int(rb.group(2)),
                       abs_r1=bool(ra.group(1)), abs_r2=bool(rb.group(1)), is_range=True, whole_row=True)
        r1, c1, ar1, ac1 = parse_cell_ref(a.strip())
        r2, c2, ar2, ac2 = parse_cell_ref(b.strip())
        return Ref(sheet=sheet, r1=r1, c1=c1, r2=r2, c2=c2, abs_r1=ar1, abs_c1=ac1, abs_r2=ar2, abs_c2=ac2, is_range=True)
    r, c, ar, ac = parse_cell_ref(rest)
    return Ref(sheet=sheet, r1=r, c1=c, r2=r, c2=c, abs_r1=ar, abs_c1=ac, abs_r2=ar, abs_c2=ac, is_range=False)

def parse_cell_address(s):
    """Parse user-supplied 'Sheet!B2' or 'B2' -> (sheet_or_None, row, col)."""
    ref = parse_ref(s)
    if ref.is_range:
        raise ValueError("Expected a single cell address")
    return (ref.sheet, ref.r1, ref.c1)
