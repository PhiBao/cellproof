"""Compiled by Cellproof. Standalone module; standard library only.
Outputs: Sheet1!D11
compute(overrides=None) -> {ref: value}; compute_all(overrides=None) -> all cone cells.
Overrides map cell refs ('Sheet1!B4' or 'B4') to Python values (None=blank, float, str, bool).
Excel errors are _Error instances with .code. Regenerate with: python3 -m cellproof compile
"""

# Compiled cells first (read this); standalone runtime appendix follows below.
def compute_all(overrides=None):
    _ov = dict(overrides or {})
    _v_0_2_2 = _ov.get('Sheet1!B2', _ov.get('B2', 575000.0))
    _v_0_4_2 = _ov.get('Sheet1!B4', _ov.get('B4', 10.0))
    _v_0_5_2 = _ov.get('Sheet1!B5', _ov.get('B5', 1.5))
    _v_0_7_3 = _ov.get('Sheet1!C7', _ov.get('C7', None))
    try:
        _v_0_2_5 = _div(_pct(100.0), _v_0_4_2)
    except _Raise as _e:
        _v_0_2_5 = _Error(_e.code)
    try:
        _v_0_3_5 = _mul(_v_0_2_5, _v_0_5_2)
    except _Raise as _e:
        _v_0_3_5 = _Error(_e.code)
    try:
        _v_0_7_4 = _mul(_v_0_3_5, _sub(_v_0_2_2, _v_0_7_3))
    except _Raise as _e:
        _v_0_7_4 = _Error(_e.code)
    try:
        _v_0_8_3 = _add(_v_0_7_4, _v_0_7_3)
    except _Raise as _e:
        _v_0_8_3 = _Error(_e.code)
    try:
        _v_0_8_4 = _mul(_v_0_3_5, _sub(_v_0_2_2, _v_0_8_3))
    except _Raise as _e:
        _v_0_8_4 = _Error(_e.code)
    try:
        _v_0_9_3 = _add(_v_0_8_4, _v_0_8_3)
    except _Raise as _e:
        _v_0_9_3 = _Error(_e.code)
    try:
        _v_0_9_4 = _mul(_v_0_3_5, _sub(_v_0_2_2, _v_0_9_3))
    except _Raise as _e:
        _v_0_9_4 = _Error(_e.code)
    try:
        _v_0_10_3 = _add(_v_0_9_4, _v_0_9_3)
    except _Raise as _e:
        _v_0_10_3 = _Error(_e.code)
    try:
        _v_0_10_4 = _mul(_v_0_3_5, _sub(_v_0_2_2, _v_0_10_3))
    except _Raise as _e:
        _v_0_10_4 = _Error(_e.code)
    try:
        _v_0_11_3 = _add(_v_0_10_4, _v_0_10_3)
    except _Raise as _e:
        _v_0_11_3 = _Error(_e.code)
    try:
        _v_0_11_4 = _mul(_v_0_3_5, _sub(_v_0_2_2, _v_0_11_3))
    except _Raise as _e:
        _v_0_11_4 = _Error(_e.code)
    return {'Sheet1!B2': _v_0_2_2, 'Sheet1!E2': _v_0_2_5, 'Sheet1!E3': _v_0_3_5, 'Sheet1!B4': _v_0_4_2, 'Sheet1!B5': _v_0_5_2, 'Sheet1!C7': _v_0_7_3, 'Sheet1!D7': _v_0_7_4, 'Sheet1!C8': _v_0_8_3, 'Sheet1!D8': _v_0_8_4, 'Sheet1!C9': _v_0_9_3, 'Sheet1!D9': _v_0_9_4, 'Sheet1!C10': _v_0_10_3, 'Sheet1!D10': _v_0_10_4, 'Sheet1!C11': _v_0_11_3, 'Sheet1!D11': _v_0_11_4}

def compute(overrides=None):
    _all = compute_all(overrides)
    return {k: _all[k] for k in ['Sheet1!D11']}

# --- Standalone runtime appendix (only helpers used by this module; stdlib only) ---
# Standalone runtime embedded verbatim into generated modules by Cellproof codegen.
# Self-contained: imports only math, re, datetime. No cellproof imports.
import math as _math
import re as _re
from datetime import date as _date, timedelta as _td

class _Error:
    __slots__ = ("code",)
    def __init__(self, code):
        self.code = code
    def __repr__(self):
        return self.code
    def __eq__(self, other):
        return isinstance(other, _Error) and other.code == self.code
    def __hash__(self):
        return hash(self.code)

class _Raise(Exception):
    def __init__(self, code):
        self.code = code

def _err(code):
    raise _Raise(code)

def _scalar(v):
    if isinstance(v, list):
        flat = [x for row in v for x in row] if v and isinstance(v[0], list) else list(v)
        if len(flat) == 1:
            return flat[0]
        _err("#VALUE!")
    return v

def _parse_num_text(s):
    t = str(s).strip()
    if t == "":
        return None
    mult = 1.0
    if t.endswith("%"):
        mult = 0.01; t = t[:-1].strip()
    t = t.replace(",", "").replace("$", "").strip()
    neg = False
    if t.startswith("(") and t.endswith(")"):
        neg = True; t = t[1:-1].strip()
    try:
        v = float(t)
    except Exception:
        return None
    return (-v if neg else v) * mult

def _num(v):
    v = _scalar(v)
    if isinstance(v, _Error):
        raise _Raise(v.code)
    if v is None:
        return 0.0
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        n = _parse_num_text(v)
        if n is None:
            _err("#VALUE!")
        return n
    _err("#VALUE!")

def _fmt_num(x):
    if x == 0:
        return "0"
    return "%.15g" % x

def _txt(v):
    v = _scalar(v)
    if isinstance(v, _Error):
        raise _Raise(v.code)
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return _fmt_num(float(v))
    return str(v)

def _bool(v):
    v = _scalar(v)
    if isinstance(v, _Error):
        raise _Raise(v.code)
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return float(v) != 0
    if isinstance(v, str):
        t = v.strip().upper()
        if t == "TRUE": return True
        if t == "FALSE": return False
        n = _parse_num_text(v)
        if n is not None: return n != 0
        _err("#VALUE!")
    _err("#VALUE!")

def _rank(v):
    if isinstance(v, bool): return 2
    if isinstance(v, (int, float)): return 0
    return 1

def _adapt_blank(a, b):
    if a is None and b is not None and not isinstance(b, list):
        if isinstance(b, bool): return False, b
        if isinstance(b, (int, float)): return 0.0, b
        if isinstance(b, str): return "", b
    if b is None and a is not None and not isinstance(a, list):
        if isinstance(a, bool): return a, False
        if isinstance(a, (int, float)): return a, 0.0
        if isinstance(a, str): return a, ""
    return a, b

def _cmp(a, b):
    a = _scalar(a); b = _scalar(b)
    if isinstance(a, _Error): raise _Raise(a.code)
    if isinstance(b, _Error): raise _Raise(b.code)
    a, b = _adapt_blank(a, b)
    ra, rb = _rank(a), _rank(b)
    if ra != rb:
        return -1 if ra < rb else 1
    if isinstance(a, bool):
        return -1 if (not a and b) else (1 if (a and not b) else 0)
    if isinstance(a, str) and isinstance(b, str):
        la, lb = a.upper(), b.upper()
        return -1 if la < lb else (1 if la > lb else 0)
    fa, fb = float(a), float(b)
    return -1 if fa < fb else (1 if fa > fb else 0)

def _safe(x):
    if x != x or x in (float("inf"), float("-inf")):
        _err("#NUM!")
    return float(x)

def _add(a, b): return _safe(_num(a) + _num(b))

def _sub(a, b): return _safe(_num(a) - _num(b))

def _mul(a, b): return _safe(_num(a) * _num(b))

def _div(a, b):
    nb = _num(b)
    if nb == 0: _err("#DIV/0!")
    return _safe(_num(a) / nb)

def _pct(a): return _safe(_num(a) / 100.0)

_FUNCS = {}

_FUNCS["TRUE"] = lambda: True

_FUNCS["FALSE"] = lambda: False

_MONTHS = {m.lower(): i+1 for i, m in enumerate(["January","February","March","April","May","June","July","August","September","October","November","December"])}

def _ymd_to_serial(y, m, d):
    if (y, m, d) == (1900, 2, 29): return 60.0
    if (y, m, d) == (1900, 1, 0): return 0.0
    dt = _date(y, m, d)
    if dt < _date(1900, 3, 1):
        return float((dt - _date(1899, 12, 31)).days)
    return float((dt - _date(1899, 12, 30)).days)

def _parse_dt(text):
    s = str(text).strip()
    m = _re.fullmatch(r"(\d{1,2}):(\d{2})(?::(\d{2}(?:\.\d+)?))?\s*([AaPp][Mm])?", s)
    if m:
        h, mi = int(m.group(1)), int(m.group(2)); sec = float(m.group(3)) if m.group(3) else 0.0
        ap = (m.group(4) or "").upper()
        if ap == "PM" and h < 12: h += 12
        if ap == "AM" and h == 12: h = 0
        return (h*3600 + mi*60 + sec) / 86400.0
    date_part, tf = s, 0.0
    m = _re.search(r"\s+(\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?\s*(?:[AaPp][Mm])?)$", s)
    if m:
        ts = _parse_dt(m.group(1))
        if ts is not None: date_part = s[:m.start()].strip(); tf = ts
    y = mo = d = None
    m = _re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", date_part)
    if m: y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = _re.fullmatch(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4}|\d{2})", date_part)
        if m:
            mo, d, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if y < 100: y += 2000 if y < 30 else 1900
        else:
            m = _re.fullmatch(r"(\d{1,2})[- ]([A-Za-z]+)[- ](\d{4}|\d{2})", date_part)
            if m and m.group(2).lower() in _MONTHS:
                d, mo, y = int(m.group(1)), _MONTHS[m.group(2).lower()], int(m.group(3))
                if y < 100: y += 2000 if y < 30 else 1900
            else:
                return None
    try: return _ymd_to_serial(y, mo, d) + tf
    except Exception: return None

_FUNCS["VALUE"] = lambda a: _valuef(a)

def _valuef(a):
    if isinstance(a, str):
        n = _parse_num_text(a)
        if n is not None: return float(n)
        s = _parse_dt(a)
        if s is not None: return float(s)
    return _num(a)


