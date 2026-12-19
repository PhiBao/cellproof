"""Excel value semantics: coercion, comparison, dates (DECISIONS D06)."""
import math, re
from datetime import date, timedelta
from ..model import Value, Kind

def err(code):
    return Value.error(code)

def is_err(v):
    return isinstance(v, Value) and v.kind is Kind.ERROR

def safe_number(x):
    try:
        f = float(x)
    except Exception:
        return err("#VALUE!")
    if math.isnan(f) or math.isinf(f):
        return err("#NUM!")
    return Value.number(f)

def _parse_number_text(s):
    t = str(s).strip()
    if t == "":
        return None
    mult = 1.0
    if t.endswith("%"):
        mult = 0.01
        t = t[:-1].strip()
    # Currency / thousands (en-US)
    t = t.replace(",", "").replace("$", "").strip()
    # Parentheses negative e.g. (5) -> -5 (accounting) - Excel coerces? Keep simple: handle.
    neg = False
    if t.startswith("(") and t.endswith(")"):
        neg = True
        t = t[1:-1].strip()
    try:
        v = float(t)
    except ValueError:
        return None
    return (-v if neg else v) * mult

def to_number(v):
    """Return float or error Value."""
    if isinstance(v, Value):
        if v.kind is Kind.ERROR:
            return v
        if v.kind is Kind.BLANK:
            return 0.0
        if v.kind is Kind.NUMBER:
            return v.data
        if v.kind is Kind.BOOL:
            return 1.0 if v.data else 0.0
        if v.kind is Kind.TEXT:
            n = _parse_number_text(v.data)
            return err("#VALUE!") if n is None else n
    if isinstance(v, (int, float)):
        return float(v)
    return err("#VALUE!")

def to_text(v):
    if isinstance(v, Value):
        if v.kind is Kind.ERROR:
            return v
        if v.kind is Kind.BLANK:
            return ""
        if v.kind is Kind.TEXT:
            return v.data
        if v.kind is Kind.BOOL:
            return "TRUE" if v.data else "FALSE"
        if v.kind is Kind.NUMBER:
            return format_number_general(v.data)
    return str(v)

def format_number_general(x):
    if x == 0:
        return "0"
    if abs(x) >= 1e21 or (abs(x) != 0 and abs(x) < 1e-4):
        return ("%.10E" % x)  # rough scientific; Excel uses 11 sig digits
    s = "%.15g" % x
    return s

def to_bool(v):
    """Return bool or error Value."""
    if isinstance(v, Value):
        if v.kind is Kind.ERROR:
            return v
        if v.kind is Kind.BLANK:
            return False
        if v.kind is Kind.BOOL:
            return v.data
        if v.kind is Kind.NUMBER:
            return v.data != 0
        if v.kind is Kind.TEXT:
            t = v.data.strip().upper()
            if t == "TRUE":
                return True
            if t == "FALSE":
                return False
            n = _parse_number_text(v.data)
            if n is not None:
                return n != 0
            return err("#VALUE!")
    return bool(v)

def _norm_blank(a, b):
    """Return (a,b) with blanks adapted to other's kind for comparison."""
    if isinstance(a, Value) and a.kind is Kind.BLANK and isinstance(b, Value):
        if b.kind is Kind.NUMBER:
            return Value.number(0.0), b
        if b.kind is Kind.TEXT:
            return Value.text(""), b
        if b.kind is Kind.BOOL:
            return Value.bool(False), b
    if isinstance(b, Value) and b.kind is Kind.BLANK and isinstance(a, Value):
        if a.kind is Kind.NUMBER:
            return a, Value.number(0.0)
        if a.kind is Kind.TEXT:
            return a, Value.text("")
        if a.kind is Kind.BOOL:
            return a, Value.bool(False)
    return a, b

def compare(a, b):
    """Excel comparison: return -1/0/1 or error Value. Numbers < text < booleans."""
    if is_err(a):
        return a
    if is_err(b):
        return b
    a, b = _norm_blank(a, b)
    # booleans: TRUE > FALSE; bool kind sorts after text
    def rank(v):
        if v.kind is Kind.NUMBER:
            return 0
        if v.kind is Kind.TEXT:
            return 1
        if v.kind is Kind.BOOL:
            return 2
        return 0
    ra, rb = rank(a), rank(b)
    if ra != rb:
        return -1 if ra < rb else 1
    if a.kind is Kind.NUMBER:
        return -1 if a.data < b.data else (1 if a.data > b.data else 0)
    if a.kind is Kind.TEXT:
        la, lb = a.data.upper(), b.data.upper()
        return -1 if la < lb else (1 if la > lb else 0)
    if a.kind is Kind.BOOL:
        return -1 if (not a.data and b.data) else (1 if (a.data and not b.data) else 0)
    return 0

def values_equal(a, b):
    c = compare(a, b)
    if is_err(c):
        return c
    return c == 0

def arith(op, a, b):
    na, nb = to_number(a), to_number(b)
    if is_err(na):
        return na
    if is_err(nb):
        return nb
    try:
        if op == "+": r = na + nb
        elif op == "-": r = na - nb
        elif op == "*": r = na * nb
        elif op == "/":
            if nb == 0:
                return err("#DIV/0!")
            r = na / nb
        elif op == "^":
            if na == 0 and nb == 0:
                return err("#NUM!")
            if na < 0 and nb != int(nb):
                return err("#NUM!")
            r = na ** nb
        else:
            return err("#VALUE!")
    except OverflowError:
        return err("#NUM!")
    except Exception:
        return err("#NUM!")
    return safe_number(r)

def wildcard_match(pattern, text):
    """Excel * ? ~ wildcards, case-insensitive. pattern/text are strings."""
    # Convert to regex
    rx = ""
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "*":
            rx += ".*"
        elif ch == "?":
            rx += "."
        elif ch == "~" and i + 1 < len(pattern) and pattern[i + 1] in "*?~":
            rx += re.escape(pattern[i + 1]); i += 1
        else:
            rx += re.escape(ch)
        i += 1
    return re.fullmatch(rx, text, re.I | re.S) is not None

def criteria_match(cell_value, criteria):
    """Excel *IF criteria semantics. criteria is a Value (number/text/bool/blank)."""
    if is_err(criteria):
        return False
    if isinstance(criteria, Value) and criteria.kind is Kind.BLANK:
        return isinstance(cell_value, Value) and cell_value.kind is Kind.BLANK
    # Comparison criteria text like ">=5", "<>x", "=5", "apple*"
    if isinstance(criteria, Value) and criteria.kind is Kind.TEXT:
        s = criteria.data
        m = re.match(r"^(>=|<=|<>|=|>|<)(.*)$", s, re.S)
        if m:
            op, rest = m.group(1), m.group(2)
            if rest == "" and op == "=":
                # "=" criteria means blank
                return isinstance(cell_value, Value) and cell_value.kind is Kind.BLANK
            # Try numeric
            num = _parse_number_text(rest)
            if num is not None and not (isinstance(cell_value, Value) and cell_value.kind is Kind.TEXT):
                cv = to_number(cell_value)
                if is_err(cv):
                    return False
                if op == "=": return cv == num
                if op == "<>": return cv != num
                if op == ">": return cv > num
                if op == "<": return cv < num
                if op == ">=": return cv >= num
                if op == "<=": return cv <= num
            # text comparison (case-insensitive, wildcards for = and <>)
            ct = to_text(cell_value)
            if is_err(ct):
                return False
            if op == "=":
                return wildcard_match(rest, ct) if ("*" in rest or "?" in rest) else ct.upper() == rest.upper()
            if op == "<>":
                if "*" in rest or "?" in rest:
                    return not wildcard_match(rest, ct)
                return ct.upper() != rest.upper()
            cmpv = compare(cell_value if isinstance(cell_value, Value) else Value.text(ct), Value.text(rest))
            if is_err(cmpv):
                return False
            if op == ">": return cmpv > 0
            if op == "<": return cmpv < 0
            if op == ">=": return cmpv >= 0
            if op == "<=": return cmpv <= 0
            return False
        # Plain equality with wildcards; numeric criteria already handled? criteria text numeric equality:
        num = _parse_number_text(s)
        if num is not None and isinstance(cell_value, Value) and cell_value.kind is Kind.NUMBER:
            return cell_value.data == num
        ct = to_text(cell_value)
        if is_err(ct):
            return False
        if "*" in s or "?" in s:
            return wildcard_match(s, ct)
        # Excel: text criteria matches text case-insensitively; also matches numbers stored? Keep text only + bool text.
        if isinstance(cell_value, Value) and cell_value.kind is Kind.BOOL:
            return ct.upper() == s.upper()
        return ct.upper() == s.upper() if isinstance(cell_value, Value) and cell_value.kind is Kind.TEXT else False
    if isinstance(criteria, Value) and criteria.kind is Kind.NUMBER:
        return isinstance(cell_value, Value) and cell_value.kind is Kind.NUMBER and cell_value.data == criteria.data
    if isinstance(criteria, Value) and criteria.kind is Kind.BOOL:
        return isinstance(cell_value, Value) and cell_value.kind is Kind.BOOL and cell_value.data == criteria.data
    return False

# --- Dates ---
def serial_to_ymd(serial, system=1900):
    """Return (y,m,d) or error string parts handled by caller. Float serial: date part int."""
    s = int(math.floor(serial))
    if system == 1904:
        base = date(1904, 1, 1)
        d = base + timedelta(days=s)
        return (d.year, d.month, d.day)
    # 1900 system with fake leap day
    if s <= 0:
        # Excel displays serial 0 as 1900-01-00; represent as 1900,1,0
        return (1900, 1, 0)
    if s == 60:
        return (1900, 2, 29)
    if s < 60:
        base = date(1899, 12, 31)
        d = base + timedelta(days=s)
        return (d.year, d.month, d.day)
    base = date(1899, 12, 30)
    d = base + timedelta(days=s)
    return (d.year, d.month, d.day)

def ymd_to_serial(y, m, d, system=1904 if False else 1900):
    if system == 1904:
        return float((date(y, m, d) - date(1904, 1, 1)).days) if not (y == 1900 and m == 2 and d == 29) else None
    if (y, m, d) == (1900, 2, 29):
        return 60.0
    if y == 1900 and m == 1 and d == 0:
        return 0.0
    dt = date(y, m, d)
    if dt < date(1900, 3, 1):
        return float((dt - date(1899, 12, 31)).days)
    return float((dt - date(1899, 12, 30)).days)

def serial_parts(serial, system=1900):
    y, m, d = serial_to_ymd(serial, system)
    frac = serial - math.floor(serial)
    secs = int(round(frac * 86400))
    if secs >= 86400:
        secs -= 86400
        # next day handled by caller if needed; keep simple
    h = secs // 3600; mi = (secs % 3600) // 60; sec = secs % 60
    return (y, m, d, h, mi, sec)
