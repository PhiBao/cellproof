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

# --- Standalone runtime appendix (helpers used above; stdlib only) ---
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

def _is_range(v):
    return isinstance(v, list)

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
def _pow(a, b):
    na, nb = _num(a), _num(b)
    if na == 0 and nb == 0: _err("#NUM!")
    if na < 0 and nb != int(nb): _err("#NUM!")
    try:
        return _safe(na ** nb)
    except OverflowError:
        _err("#NUM!")
def _neg(a): return _safe(-_num(a))
def _pos(a): return _safe(_num(a))
def _pct(a): return _safe(_num(a) / 100.0)
def _cat(a, b): return _txt(a) + _txt(b)
def _eq(a, b): return _cmp(a, b) == 0
def _ne(a, b): return _cmp(a, b) != 0
def _lt(a, b): return _cmp(a, b) < 0
def _le(a, b): return _cmp(a, b) <= 0
def _gt(a, b): return _cmp(a, b) > 0
def _ge(a, b): return _cmp(a, b) >= 0
def _na(): _err("#N/A")
def _iferror(thunk, fallback):
    try:
        v = thunk()
    except _Raise:
        return fallback()
    if isinstance(v, _Error):
        return fallback()
    return v
def _ifna(thunk, fallback):
    try:
        v = thunk()
    except _Raise as e:
        if e.code == "#N/A":
            return fallback()
        raise
    if isinstance(v, _Error) and v.code == "#N/A":
        return fallback()
    return v
def _choose(idx, thunks):
    k = int(_num(idx))
    if k < 1 or k > len(thunks): _err("#VALUE!")
    return thunks[k - 1]()

def _flat(args):
    for a in args:
        if isinstance(a, list):
            for row in a:
                if isinstance(row, list):
                    for v in row: yield v, True
                else:
                    yield row, True
        elif a is None and False:
            yield None, False
        else:
            yield a, False

def _numbers(args):
    out = []
    for v, from_range in _flat(args):
        if isinstance(v, _Error): raise _Raise(v.code)
        if v is None: continue
        if isinstance(v, bool):
            if not from_range: out.append(1.0 if v else 0.0)
            continue
        if isinstance(v, (int, float)):
            out.append(float(v)); continue
        if from_range: continue
        out.append(_num(v))
    return out

def _wild(pat, text):
    rx = ""; i = 0
    while i < len(pat):
        c = pat[i]
        if c == "*": rx += ".*"
        elif c == "?": rx += "."
        elif c == "~" and i + 1 < len(pat) and pat[i+1] in "*?~": rx += _re.escape(pat[i+1]); i += 1
        else: rx += _re.escape(c)
        i += 1
    return _re.fullmatch(rx, text, _re.I | _re.S) is not None

def _crit_match(cell, crit):
    if crit is None:
        return cell is None
    if isinstance(crit, str):
        m = _re.match(r"^(>=|<=|<>|=|>|<)(.*)$", crit, _re.S)
        if m:
            op, rest = m.group(1), m.group(2)
            if rest == "" and op == "=":
                return cell is None
            num = _parse_num_text(rest)
            if num is not None and not isinstance(cell, str):
                try: cv = _num(cell)
                except _Raise: return False
                if op == "=": return cv == num
                if op == "<>": return cv != num
                if op == ">": return cv > num
                if op == "<": return cv < num
                if op == ">=": return cv >= num
                if op == "<=": return cv <= num
            ct = _txt(cell) if not isinstance(cell, _Error) else ""
            if op == "=":
                return _wild(rest, ct) if ("*" in rest or "?" in rest) else ct.upper() == rest.upper()
            if op == "<>":
                return (not _wild(rest, ct)) if ("*" in rest or "?" in rest) else ct.upper() != rest.upper()
            c = _cmp(cell, rest)
            return {">": c > 0, "<": c < 0, ">=": c >= 0, "<=": c <= 0}.get(op, False)
        num = _parse_num_text(crit)
        if num is not None and isinstance(cell, (int, float)) and not isinstance(cell, bool):
            return float(cell) == num
        if isinstance(cell, str):
            return _wild(crit, cell) if ("*" in crit or "?" in crit) else cell.upper() == crit.upper()
        return _txt(cell).upper() == crit.upper() if isinstance(cell, bool) else False
    if isinstance(crit, bool):
        return isinstance(cell, bool) and cell == crit
    if isinstance(crit, (int, float)):
        return isinstance(cell, (int, float)) and not isinstance(cell, bool) and float(cell) == float(crit)
    return False

def _range_list(v):
    if isinstance(v, list):
        return [x for row in v for x in row] if v and isinstance(v[0], list) else list(v)
    return [v]

_FUNCS = {}
def _reg(name):
    def deco(fn):
        _FUNCS[name] = fn
        return fn
    return deco

def _call(name, *args):
    fn = _FUNCS.get(name)
    if fn is None:
        _err("#UNSUPPORTED!")
    return fn(*args)

def _u1(fn):
    def w(a):
        try: return _safe(fn(_num(a)))
        except _Raise: raise
        except Exception: _err("#NUM!")
    return w

for _n, _f in [("ACOS", _math.acos), ("ASIN", _math.asin), ("ATAN", _math.atan), ("COS", _math.cos), ("SIN", _math.sin), ("TAN", _math.tan), ("EXP", _math.exp)]:
    _FUNCS[_n] = _u1(_f)
_FUNCS["SQRT"] = _u1(lambda x: _math.sqrt(x) if x >= 0 else (_ for _ in ()).throw(ValueError()))
_FUNCS["LN"] = _u1(lambda x: _math.log(x) if x > 0 else (_ for _ in ()).throw(ValueError()))
_FUNCS["LOG10"] = _u1(lambda x: _math.log10(x) if x > 0 else (_ for _ in ()).throw(ValueError()))
_FUNCS["DEGREES"] = _u1(lambda x: x * 180.0 / _math.pi)
_FUNCS["RADIANS"] = _u1(lambda x: x * _math.pi / 180.0)
_FUNCS["INT"] = _u1(lambda x: float(_math.floor(x)))
_FUNCS["SIGN"] = _u1(lambda x: 1.0 if x > 0 else (-1.0 if x < 0 else 0.0))

@_reg("PI")
def _pi(): return _math.pi
@_reg("ABS")
def _abs(a): return _safe(abs(_num(a)))
@_reg("SUM")
def _sum(*a): return _safe(sum(_numbers(a)))
@_reg("AVERAGE")
def _avg(*a):
    v = _numbers(a)
    if not v: _err("#DIV/0!")
    return _safe(sum(v) / len(v))
@_reg("MIN")
def _min(*a):
    v = _numbers(a); return _safe(min(v) if v else 0.0)
@_reg("MAX")
def _max(*a):
    v = _numbers(a); return _safe(max(v) if v else 0.0)
@_reg("PRODUCT")
def _prod(*a):
    v = _numbers(a); r = 1.0
    for x in v: r *= x
    return _safe(r) if v else 0.0
@_reg("COUNT")
def _count(*a):
    n = 0
    for v, fr in _flat(a):
        if isinstance(v, _Error): raise _Raise(v.code)
        if isinstance(v, bool):
            if not fr: n += 1
        elif isinstance(v, (int, float)): n += 1
        elif not fr and isinstance(v, str) and _parse_num_text(v) is not None: n += 1
    return float(n)
@_reg("COUNTA")
def _counta(*a):
    n = 0
    for v, _fr in _flat(a):
        if isinstance(v, _Error): raise _Raise(v.code)
        if v is not None: n += 1
    return float(n)
@_reg("COUNTBLANK")
def _countblank(*a):
    n = 0
    for v, _fr in _flat(a):
        if v is None or (isinstance(v, str) and v == ""): n += 1
    return float(n)
@_reg("MEDIAN")
def _median(*a):
    v = sorted(_numbers(a))
    if not v: _err("#NUM!")
    m = len(v) // 2
    return _safe(v[m] if len(v) % 2 else (v[m-1] + v[m]) / 2.0)
@_reg("POWER")
def _power(a, b): return _pow(a, b)
@_reg("MOD")
def _mod(a, b):
    nb = _num(b)
    if nb == 0: _err("#DIV/0!")
    na = _num(a); return _safe(na - nb * _math.floor(na / nb))
@_reg("ROUND")
def _round(a, *rest):
    n = _num(a); d = int(_num(rest[0])) if rest else 0
    f = 10 ** d; return _safe(_math.floor(abs(n) * f + 0.5) / f * (1 if n >= 0 else -1))
@_reg("ROUNDDOWN")
def _rd(a, *rest):
    n = _num(a); d = int(_num(rest[0])) if rest else 0
    f = 10 ** d; return _safe(_math.trunc(n * f) / f)
@_reg("ROUNDUP")
def _ru(a, *rest):
    n = _num(a); d = int(_num(rest[0])) if rest else 0
    f = 10 ** d; return _safe(_math.ceil(abs(n) * f - 1e-9) / f * (1 if n >= 0 else -1))
@_reg("TRUNC")
def _tr(a, *rest):
    n = _num(a); d = int(_num(rest[0])) if rest else 0
    f = 10 ** d; return _safe(_math.trunc(n * f) / f)
def _dirround(a, sig, mode):
    n, s = _num(a), _num(sig)
    if s == 0: _err("#DIV/0!")
    q = n / s
    if mode == "CEILING": r = _math.ceil(q - 1e-9)
    elif mode == "FLOOR": r = _math.floor(q + 1e-9)
    else:
        if n != 0 and (n > 0) != (s > 0): _err("#NUM!")
        r = _math.floor(abs(q) + 0.5) * (1 if q >= 0 else -1)
    return _safe(r * s)
_FUNCS["CEILING"] = lambda a, b: _dirround(a, b, "CEILING")
_FUNCS["FLOOR"] = lambda a, b: _dirround(a, b, "FLOOR")
_FUNCS["MROUND"] = lambda a, b: _dirround(a, b, "MROUND")
@_reg("LOG")
def _log(a, *rest):
    n = _num(a); b = _num(rest[0]) if rest else 10.0
    if n <= 0 or b <= 0 or b == 1: _err("#NUM!")
    return _safe(_math.log(n, b))
@_reg("ATAN2")
def _atan2(x, y): return _safe(_math.atan2(_num(y), _num(x)))
def _evenodd(a, even):
    n = _num(a); r = _math.ceil(abs(n) - 1e-9)
    if even:
        if r % 2 != 0: r += 1
    else:
        if r % 2 == 0: r += 1
    return _safe(float(r) * (1 if n >= 0 else -1))
_FUNCS["EVEN"] = lambda a: _evenodd(a, True)
_FUNCS["ODD"] = lambda a: _evenodd(a, False)
@_reg("LARGE")
def _large(rng, k):
    v = sorted(_numbers((rng,)), reverse=True); k = int(_num(k))
    if k < 1 or k > len(v): _err("#NUM!")
    return _safe(v[k-1])
@_reg("SMALL")
def _small(rng, k):
    v = sorted(_numbers((rng,))); k = int(_num(k))
    if k < 1 or k > len(v): _err("#NUM!")
    return _safe(v[k-1])
@_reg("RANK")
def _rankf(num, rng, *rest):
    n = _num(num); v = _numbers((rng,))
    desc = True
    if rest:
        desc = (_num(rest[0]) == 0)
    return float(1 + sum(1 for x in v if (x > n if desc else x < n)))
def _varp(vals, sample):
    if sample and len(vals) < 2: _err("#DIV/0!")
    if not vals: _err("#DIV/0!")
    m = sum(vals) / len(vals)
    den = (len(vals) - 1) if sample else len(vals)
    return _safe(sum((x - m) ** 2 for x in vals) / den)
_FUNCS["VAR.S"] = lambda *a: _varp(_numbers(a), True)
_FUNCS["VAR.P"] = lambda *a: _varp(_numbers(a), False)
_FUNCS["STDEV.S"] = lambda *a: _safe(_math.sqrt(_varp(_numbers(a), True)))
_FUNCS["STDEV.P"] = lambda *a: _safe(_math.sqrt(_varp(_numbers(a), False)))
def _pairs(a1, a2):
    x, y = _range_list(a1), _range_list(a2); out = []
    for xv, yv in zip(x, y):
        if isinstance(xv, _Error) or isinstance(yv, _Error): continue
        try: xn, yn = _num(xv), _num(yv)
        except _Raise: continue
        out.append((yn, xn))  # (y, x) for SLOPE-style calls
    return out
@_reg("CORREL")
def _correl(a1, a2):
    p = _pairs(a1, a2)
    if len(p) < 2: _err("#DIV/0!")
    xs = [q[1] for q in p]; ys = [q[0] for q in p]
    mx = sum(xs)/len(xs); my = sum(ys)/len(ys)
    num = sum((x-mx)*(y-my) for x, y in zip(xs, ys))
    den = _math.sqrt(sum((x-mx)**2 for x in xs) * sum((y-my)**2 for y in ys))
    if den == 0: _err("#DIV/0!")
    return _safe(num/den)
@_reg("SLOPE")
def _slope(a1, a2):
    p = _pairs(a1, a2)
    if len(p) < 2: _err("#DIV/0!")
    ys = [q[0] for q in p]; xs = [q[1] for q in p]
    mx = sum(xs)/len(xs); my = sum(ys)/len(ys)
    den = sum((x-mx)**2 for x in xs)
    if den == 0: _err("#DIV/0!")
    return _safe(sum((x-mx)*(y-my) for x, y in zip(xs, ys))/den)
@_reg("INTERCEPT")
def _inter(a1, a2):
    p = _pairs(a1, a2)
    if len(p) < 2: _err("#DIV/0!")
    ys = [q[0] for q in p]; xs = [q[1] for q in p]
    mx = sum(xs)/len(xs); my = sum(ys)/len(ys)
    den = sum((x-mx)**2 for x in xs)
    if den == 0: _err("#DIV/0!")
    sl = sum((x-mx)*(y-my) for x, y in zip(xs, ys))/den
    return _safe(my - sl*mx)
@_reg("SUMPRODUCT")
def _sumprod(*a):
    arrs = [_range_list(x) for x in a]
    n = min(len(x) for x in arrs); tot = 0.0
    for i in range(n):
        prod = 1.0
        for lst in arrs:
            v = lst[i]
            if isinstance(v, _Error): raise _Raise(v.code)
            try: prod *= _num(v)
            except _Raise: prod = 0.0; break
        tot += prod
    return _safe(tot)
@_reg("SUMIF")
def _sumif(rng, crit, *rest):
    r = _range_list(rng); sr = _range_list(rest[0]) if rest else r; tot = 0.0
    for i, cv in enumerate(r):
        if isinstance(cv, _Error): continue
        if _crit_match(cv, crit):
            sv = sr[i] if i < len(sr) else None
            if isinstance(sv, _Error): raise _Raise(sv.code)
            try: tot += _num(sv)
            except _Raise: pass
    return _safe(tot)
@_reg("COUNTIF")
def _countif(rng, crit):
    return float(sum(1 for v in _range_list(rng) if _crit_match(v, crit)))
def _ifs(args, value_idx):
    # args: (value_or_None, range1, crit1, ...)
    ranges = []; crits = []
    start = 1 if value_idx == 0 else 0
    idx = start
    while idx + 1 < len(args):
        ranges.append(_range_list(args[idx])); crits.append(args[idx+1]); idx += 2
    vals = _range_list(args[0]) if value_idx == 0 else None
    n = min([len(x) for x in ranges] + ([len(vals)] if vals is not None else []), default=0)
    cnt = 0; tot = 0.0
    for i in range(n):
        if all(_crit_match(ranges[j][i], crits[j]) for j in range(len(ranges))):
            cnt += 1
            if vals is not None:
                try: tot += _num(vals[i])
                except _Raise: pass
    return cnt, tot
@_reg("SUMIFS")
def _sumifs(*a): return _safe(_ifs(a, 0)[1])
@_reg("COUNTIFS")
def _countifs(*a): return float(_ifs(a, None)[0])
@_reg("AVERAGEIF")
def _avgif(rng, crit, *rest):
    r = _range_list(rng); sr = _range_list(rest[0]) if rest else r; vals = []
    for i, cv in enumerate(r):
        if _crit_match(cv, crit):
            try: vals.append(_num(sr[i] if i < len(sr) else None))
            except _Raise: pass
    if not vals: _err("#DIV/0!")
    return _safe(sum(vals)/len(vals))
@_reg("AVERAGEIFS")
def _avgifs(*a):
    cnt, tot = _ifs(a, 0)
    # denominator: matched numeric count (recompute approx via tot path: count numerics)
    # _ifs count includes non-numeric matches; refine by recounting numerics:
    ranges = []; crits = []; idx = 1
    while idx + 1 < len(a):
        ranges.append(_range_list(a[idx])); crits.append(a[idx+1]); idx += 2
    vals = _range_list(a[0]); n = 0; t = 0.0
    for i in range(min([len(x) for x in ranges] + [len(vals)])):
        if all(_crit_match(ranges[j][i], crits[j]) for j in range(len(ranges))):
            try: t += _num(vals[i]); n += 1
            except _Raise: pass
    if n == 0: _err("#DIV/0!")
    return _safe(t/n)
def _bool_vals(args):
    out = []
    for v, fr in _flat(args):
        if isinstance(v, _Error): raise _Raise(v.code)
        if fr and v is None: continue
        if fr and not isinstance(v, (bool, int, float)): continue
        out.append(_bool(v))
    return out
_FUNCS["AND"] = lambda *a: all(_bool_vals(a)) if _bool_vals(a) else _err("#VALUE!")
_FUNCS["OR"] = lambda *a: any(_bool_vals(a)) if _bool_vals(a) else _err("#VALUE!")
@_reg("XOR")
def _xor(*a):
    vals = _bool_vals(a)
    if not vals: _err("#VALUE!")
    return sum(1 for x in vals if x) % 2 == 1
_FUNCS["NOT"] = lambda a: not _bool(a)
_FUNCS["TRUE"] = lambda: True
_FUNCS["FALSE"] = lambda: False
@_reg("ISBLANK")
def _isblank(a): return _scalar(a) is None
@_reg("ISERROR")
def _iserror(a):
    v = _scalar(a); return isinstance(v, _Error)
@_reg("ISERR")
def _iserr(a):
    v = _scalar(a); return isinstance(v, _Error) and v.code != "#N/A"
@_reg("ISNA")
def _isna(a):
    v = _scalar(a); return isinstance(v, _Error) and v.code == "#N/A"
_FUNCS["ISNUMBER"] = lambda a: isinstance(_scalar(a), (int, float)) and not isinstance(_scalar(a), bool)
_FUNCS["ISTEXT"] = lambda a: isinstance(_scalar(a), str)
_FUNCS["ISLOGICAL"] = lambda a: isinstance(_scalar(a), bool)
_FUNCS["ISNONTEXT"] = lambda a: not isinstance(_scalar(a), str)
@_reg("N")
def _nfun(a):
    v = _scalar(a)
    if isinstance(v, _Error): raise _Raise(v.code)
    if isinstance(v, bool): return 1.0 if v else 0.0
    if isinstance(v, (int, float)): return float(v)
    return 0.0
@_reg("T")
def _tfun(a):
    v = _scalar(a)
    return v if isinstance(v, str) else ""
@_reg("TYPE")
def _typef(a):
    v = _scalar(a)
    if isinstance(v, bool): return 4.0
    if isinstance(v, (int, float)): return 1.0
    if isinstance(v, str): return 2.0
    if isinstance(v, _Error): return 16.0
    return 1.0
@_reg("ERROR.TYPE")
def _errtype(a):
    v = _scalar(a)
    codes = {"#NULL!":1, "#DIV/0!":2, "#VALUE!":3, "#REF!":4, "#NAME?":5, "#NUM!":6, "#N/A":7}
    if isinstance(v, _Error) and v.code in codes: return float(codes[v.code])
    _err("#N/A")
def _approx(keys, key):
    best = None
    for i, k in enumerate(keys):
        if isinstance(k, _Error): continue
        if _cmp(k, key) <= 0: best = i
        else: break
    return best
@_reg("VLOOKUP")
def _vlookup(key, tbl, coln, *rest):
    if not isinstance(tbl, list) or not tbl: _err("#VALUE!")
    ci = int(_num(coln))
    if ci < 1 or ci > len(tbl[0]): _err("#REF!")
    approx = True
    if rest: approx = _bool(rest[0]) if isinstance(rest[0], bool) else (_num(rest[0]) != 0)
    keys = [r[0] for r in tbl]
    if approx:
        idx = _approx(keys, key)
        if idx is None: _err("#N/A")
    else:
        idx = None
        for i, k in enumerate(keys):
            if _cmp(k, key) == 0: idx = i; break
        if idx is None: _err("#N/A")
    return tbl[idx][ci-1]
@_reg("HLOOKUP")
def _hlookup(key, tbl, rown, *rest):
    if not isinstance(tbl, list) or not tbl: _err("#VALUE!")
    ri = int(_num(rown))
    if ri < 1 or ri > len(tbl): _err("#REF!")
    approx = True
    if rest: approx = _bool(rest[0]) if isinstance(rest[0], bool) else (_num(rest[0]) != 0)
    keys = tbl[0][:]
    if approx:
        idx = _approx(keys, key)
        if idx is None: _err("#N/A")
    else:
        idx = None
        for i, k in enumerate(keys):
            if _cmp(k, key) == 0: idx = i; break
        if idx is None: _err("#N/A")
    return tbl[ri-1][idx]
@_reg("INDEX")
def _index(tbl, *rest):
    if not isinstance(tbl, list):
        return tbl
    if len(rest) == 1:
        k = int(_num(rest[0]))
        if len(tbl) == 1 and tbl and len(tbl[0]) > 1:
            if k < 1 or k > len(tbl[0]): _err("#REF!")
            return tbl[0][k-1]
        if k < 1 or k > len(tbl): _err("#REF!")
        if len(tbl[0]) == 1: return tbl[k-1][0]
        _err("#REF!")
    r = int(_num(rest[0])); c = int(_num(rest[1])) if len(rest) > 1 else 0
    if r == 0 and c != 0 and len(tbl) == 1:
        if c < 1 or c > len(tbl[0]): _err("#REF!")
        return tbl[0][c-1]
    if c == 0 and len(tbl[0]) == 1:
        if r < 1 or r > len(tbl): _err("#REF!")
        return tbl[r-1][0]
    if r == 0 or c == 0: _err("#VALUE!")
    if r < 1 or r > len(tbl) or c < 1 or c > len(tbl[0]): _err("#REF!")
    return tbl[r-1][c-1]
@_reg("MATCH")
def _match(key, rng, *rest):
    keys = _range_list(rng); mt = int(_num(rest[0])) if rest else 1
    if mt == 0:
        for i, k in enumerate(keys):
            if _cmp(k, key) == 0: return float(i+1)
        _err("#N/A")
    if mt == 1:
        idx = _approx(keys, key)
        if idx is None: _err("#N/A")
        return float(idx+1)
    best = None
    for i, k in enumerate(keys):
        try: c = _cmp(k, key)
        except _Raise: continue
        if c >= 0: best = i
        else: break
    if best is None: _err("#N/A")
    return float(best+1)
@_reg("XLOOKUP")
def _xlookup(key, look, ret, *rest):
    keys = _range_list(look)
    mm = int(_num(rest[1])) if len(rest) > 1 else 0
    sm = int(_num(rest[2])) if len(rest) > 2 else 1
    idx = None
    if mm == 0:
        order = range(len(keys)) if sm >= 0 else range(len(keys)-1, -1, -1)
        for i in order:
            if _cmp(keys[i], key) == 0: idx = i; break
    elif mm == 1:
        cand = [i for i in range(len(keys)) if _cmp(keys[i], key) >= 0]
        if cand: idx = min(cand, key=lambda i: _txt(keys[i]).upper() and i)
        # pick smallest by comparison (scan)
        best = None
        for i in cand:
            if best is None or _cmp(keys[i], keys[best]) < 0: best = i
        idx = best
    elif mm == -1:
        cand = [i for i in range(len(keys)) if _cmp(keys[i], key) <= 0]
        best = None
        for i in cand:
            if best is None or _cmp(keys[i], keys[best]) > 0: best = i
        idx = best
    elif mm == 2:
        kt = _txt(key)
        order = range(len(keys)) if sm >= 0 else range(len(keys)-1, -1, -1)
        for i in order:
            if _wild(kt, _txt(keys[i])): idx = i; break
    else:
        _err("#VALUE!")
    if idx is None:
        if rest: return rest[0]
        _err("#N/A")
    if isinstance(ret, list):
        flat = [x for row in ret for x in row] if ret and isinstance(ret[0], list) else ret
        return flat[idx]
    return _range_list(ret)[idx]
@_reg("LOOKUP")
def _lookup(key, a, *rest):
    if rest:
        keys = _range_list(a); idx = _approx(keys, key)
        if idx is None: _err("#N/A")
        res = _range_list(rest[0])
        return res[idx] if idx < len(res) else _err("#VALUE!")
    tbl = a
    if not isinstance(tbl, list) or not tbl: _err("#VALUE!")
    if len(tbl) >= len(tbl[0]):
        keys = [r[0] for r in tbl]; idx = _approx(keys, key)
        if idx is None: _err("#N/A")
        return tbl[idx][len(tbl[0])-1]
    keys = tbl[0][:]; idx = _approx(keys, key)
    if idx is None: _err("#N/A")
    return tbl[len(tbl)-1][idx]
@_reg("LEN")
def _len(a):
    v = _scalar(a)
    if isinstance(v, _Error): raise _Raise(v.code)
    return float(len(_txt(v)))
@_reg("LEFT")
def _left(a, *rest):
    n = int(_num(rest[0])) if rest else 1
    if n < 0: _err("#VALUE!")
    return _txt(a)[:n]
@_reg("RIGHT")
def _right(a, *rest):
    n = int(_num(rest[0])) if rest else 1
    if n < 0: _err("#VALUE!")
    t = _txt(a); return t[-n:] if n > 0 else ""
@_reg("MID")
def _mid(a, start, num):
    t = _txt(a); s = int(_num(start)); n = int(_num(num))
    if s < 1 or n < 0: _err("#VALUE!")
    return t[s-1:s-1+n]
_FUNCS["UPPER"] = lambda a: _txt(a).upper()
_FUNCS["LOWER"] = lambda a: _txt(a).lower()
@_reg("PROPER")
def _proper(a):
    return _re.sub(r"[A-Za-z]+", lambda m: m.group(0).capitalize(), _txt(a))
@_reg("TRIM")
def _trim(a): return _re.sub(r" +", " ", _txt(a)).strip(" ")
@_reg("CLEAN")
def _clean(a): return "".join(ch for ch in _txt(a) if ord(ch) >= 32)
@_reg("EXACT")
def _exact(a, b): return _txt(a) == _txt(b)
def _find(key, hay, start, wild):
    needle = _txt(key); h = _txt(hay); s = int(_num(start)) if start is not None else 1
    if s < 1: _err("#VALUE!")
    if wild and ("*" in needle or "?" in needle):
        rx = ""
        for ch in needle:
            rx += ".*" if ch == "*" else ("." if ch == "?" else _re.escape(ch))
        m = _re.search(rx, h[s-1:], _re.I | _re.S)
        if not m: _err("#VALUE!")
        return float(s + m.start())
    idx = h.find(needle, s-1) if wild is None else h.upper().find(needle.upper(), s-1)
    if idx < 0: _err("#VALUE!")
    return float(idx+1)
@_reg("FIND")
def _findf(key, hay, *rest):
    needle, h = _txt(key), _txt(hay); s = int(_num(rest[0])) if rest else 1
    if s < 1: _err("#VALUE!")
    idx = h.find(needle, s-1)
    if idx < 0: _err("#VALUE!")
    return float(idx+1)
@_reg("SEARCH")
def _searchf(key, hay, *rest):
    needle, h = _txt(key), _txt(hay); s = int(_num(rest[0])) if rest else 1
    if s < 1: _err("#VALUE!")
    if "*" in needle or "?" in needle:
        rx = ""
        for ch in needle: rx += ".*" if ch == "*" else ("." if ch == "?" else _re.escape(ch))
        m = _re.search(rx, h[s-1:], _re.I | _re.S)
        if not m: _err("#VALUE!")
        return float(s + m.start())
    idx = h.upper().find(needle.upper(), s-1)
    if idx < 0: _err("#VALUE!")
    return float(idx+1)
@_reg("SUBSTITUTE")
def _subst(t, old, new, *rest):
    t, old, new = _txt(t), _txt(old), _txt(new)
    if old == "": return t
    if rest:
        inst = int(_num(rest[0]))
        if inst < 1: _err("#VALUE!")
        pos = -1; start = 0
        for _ in range(inst):
            pos = t.find(old, start)
            if pos < 0: return t
            start = pos + len(old)
        return t[:pos] + new + t[pos+len(old):]
    return t.replace(old, new)
@_reg("REPLACE")
def _replace(t, start, num, new):
    t = _txt(t); s = int(_num(start)); n = int(_num(num))
    if s < 1 or n < 0: _err("#VALUE!")
    return t[:s-1] + _txt(new) + t[s-1+n:]
@_reg("REPT")
def _rept(t, n):
    n = int(_num(n))
    if n < 0: _err("#VALUE!")
    t = _txt(t)
    if len(t) * n > 32767: _err("#VALUE!")
    return t * n
@_reg("CHAR")
def _charf(a):
    n = int(_num(a))
    if n < 1 or n > 65535: _err("#VALUE!")
    return chr(n)
@_reg("CODE")
def _codef(a):
    t = _txt(a)
    if t == "": _err("#VALUE!")
    return float(ord(t[0]))
@_reg("CONCATENATE")
def _concatf(*a):
    parts = []
    for v, _fr in _flat(a):
        if isinstance(v, _Error): raise _Raise(v.code)
        parts.append(_txt(v))
    return "".join(parts)
_FUNCS["CONCAT"] = _concatf
@_reg("TEXTJOIN")
def _textjoin(delim, ign, *rest):
    d = _txt(delim); ignore = _bool(ign); parts = []
    for a in rest:
        for v in _range_list(a):
            if isinstance(v, _Error): raise _Raise(v.code)
            t = _txt(v)
            if ignore and t == "": continue
            parts.append(t)
    return d.join(parts)
_MONTHS = {m.lower(): i+1 for i, m in enumerate(["January","February","March","April","May","June","July","August","September","October","November","December"])}
for _k in list(_MONTHS): _MONTHS[_k[:3]] = _MONTHS[_k]
def _serial_to_ymd(serial):
    s = int(_math.floor(serial))
    if s <= 0: return (1900, 1, 0)
    if s == 60: return (1900, 2, 29)
    if s < 60:
        d = _date(1899, 12, 31) + _td(days=s)
    else:
        d = _date(1899, 12, 30) + _td(days=s)
    return (d.year, d.month, d.day)
def _ymd_to_serial(y, m, d):
    if (y, m, d) == (1900, 2, 29): return 60.0
    if (y, m, d) == (1900, 1, 0): return 0.0
    dt = _date(y, m, d)
    if dt < _date(1900, 3, 1):
        return float((dt - _date(1899, 12, 31)).days)
    return float((dt - _date(1899, 12, 30)).days)
def _parts(serial):
    y, mo, dd = _serial_to_ymd(serial)
    frac = serial - _math.floor(serial)
    secs = int(round(frac * 86400))
    if secs >= 86400: secs -= 86400
    return (y, mo, dd, secs // 3600, (secs % 3600) // 60, secs % 60)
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
def _ser(v):
    # numeric serial or date text
    if isinstance(v, str):
        n = _parse_num_text(v)
        if n is not None: return float(n)
        s = _parse_dt(v)
        if s is not None: return float(s)
        _err("#VALUE!")
    return _num(v)
_FUNCS["DATE"] = lambda y, mo, d: _datef(y, mo, d)
def _datef(y, mo, d):
    y, mo, d = int(_num(y)), int(_num(mo)), int(_num(d))
    if 0 <= y <= 1899: y += 1900
    if (y, mo, d) == (1900, 2, 29): return 60.0
    total = y * 12 + (mo - 1); ny, nm0 = divmod(total, 12); nm = nm0 + 1
    try: return _safe(_ymd_to_serial(ny, nm, 1) + (d - 1))
    except Exception: _err("#NUM!")
@_reg("DATEVALUE")
def _datevalue(a):
    s = _parse_dt(_txt(a))
    if s is None: _err("#VALUE!")
    return float(int(_math.floor(s)))
@_reg("TIMEVALUE")
def _timevalue(a):
    s = _parse_dt(_txt(a))
    if s is None: _err("#VALUE!")
    return _safe(s - _math.floor(s))
_FUNCS["YEAR"] = lambda a: float(_parts(_ser(a))[0])
_FUNCS["MONTH"] = lambda a: float(_parts(_ser(a))[1])
_FUNCS["DAY"] = lambda a: float(_parts(_ser(a))[2])
_FUNCS["HOUR"] = lambda a: float(_parts(_ser(a))[3])
_FUNCS["MINUTE"] = lambda a: float(_parts(_ser(a))[4])
_FUNCS["SECOND"] = lambda a: float(_parts(_ser(a))[5])
@_reg("TIME")
def _timef(h, mi, sec):
    total = int(_num(h)) * 3600 + int(_num(mi)) * 60 + int(float(_num(sec)))
    return _safe((total % 86400) / 86400.0)
def _asdate(serial):
    y, m, d = _serial_to_ymd(serial)
    if (y, m, d) == (1900, 2, 29): return _date(1900, 2, 28) + _td(days=1)
    if (y, m, d) == (1900, 1, 0): return _date(1899, 12, 31)
    return _date(y, m, d)
@_reg("WEEKDAY")
def _weekday(a, *rest):
    s = _ser(a); rt = int(_num(rest[0])) if rest else 1
    # 1900-system serial arithmetic (serial 1 = Sunday; fake day absorbs shift).
    sun0 = (int(_math.floor(s)) - 1) % 7; mon0 = (sun0 + 6) % 7
    if rt == 1: return float(sun0 + 1)
    if rt == 2: return float(mon0 + 1)
    if rt == 3: return float(mon0)
    if 11 <= rt <= 17: return float((mon0 - (rt - 11)) % 7 + 1)
    _err("#NUM!")
def _dim(y, m):
    nxt = _date(y + 1, 1, 1) if m == 12 else _date(y, m + 1, 1)
    return (nxt - _date(y, m, 1)).days
@_reg("EDATE")
def _edate(a, months):
    s = _ser(a); y, mo, d, *_r = _parts(s); frac = s - _math.floor(s)
    total = y * 12 + (mo - 1) + int(_num(months)); ny, nm0 = divmod(total, 12); nm = nm0 + 1
    eff = min(d, _dim(ny, nm))
    return _safe(_ymd_to_serial(ny, nm, eff) + frac)
@_reg("EOMONTH")
def _eomonth(a, months):
    s = _ser(a); y, mo, d, *_r = _parts(s); frac = s - _math.floor(s)
    total = y * 12 + (mo - 1) + int(_num(months)); ny, nm0 = divmod(total, 12); nm = nm0 + 1
    return _safe(_ymd_to_serial(ny, nm, _dim(ny, nm)) + frac)
def _holset(rest):
    s = set()
    for a in rest:
        for v in _range_list(a):
            try: s.add(_asdate(_ser(v)))
            except _Raise: pass
    return s
@_reg("NETWORKDAYS")
def _networkdays(a, b, *rest):
    da, db = _asdate(_ser(a)), _asdate(_ser(b)); hol = _holset(rest); sign = 1
    if da > db: da, db = db, da; sign = -1
    cnt = 0; cur = da
    while cur <= db:
        if cur.weekday() < 5 and cur not in hol: cnt += 1
        cur += _td(days=1)
    return float(sign * cnt)
@_reg("WORKDAY")
def _workday(a, days, *rest):
    s = _ser(a); n = int(_num(days)); hol = _holset(rest); cur = _asdate(s); frac = s - _math.floor(s)
    if n == 0: return _safe(s)
    step = 1 if n > 0 else -1; rem = abs(n)
    while rem > 0:
        cur += _td(days=step)
        if cur.weekday() < 5 and cur not in hol: rem -= 1
    return _safe(_ymd_to_serial(cur.year, cur.month, cur.day) + frac)
@_reg("WEEKNUM")
def _weeknum(a, *rest):
    dt = _asdate(_ser(a)); rt = int(_num(rest[0])) if rest else 1
    if rt == 21: return float(dt.isocalendar()[1])
    jan1 = _date(dt.year, 1, 1)
    if rt == 1:
        ws = jan1 - _td(days=(jan1.weekday() + 1) % 7)
    elif rt == 2:
        ws = jan1 - _td(days=jan1.weekday())
    else: _err("#NUM!")
    return float((dt - ws).days // 7 + 1)
_FUNCS["DAYS"] = lambda a, b: _safe(float(int(_math.floor(_ser(a))) - int(_math.floor(_ser(b)))))
@_reg("DATEDIF")
def _datedif(a, b, unit):
    da, db = _asdate(_ser(a)), _asdate(_ser(b)); u = _txt(unit).upper()
    if db < da: _err("#NUM!")
    if u == "D": return float((db - da).days)
    if u == "Y":
        yrs = db.year - da.year
        if (db.month, db.day) < (da.month, da.day): yrs -= 1
        return float(yrs)
    if u == "M":
        mos = (db.year - da.year) * 12 + (db.month - da.month)
        if db.day < da.day: mos -= 1
        return float(mos)
    if u == "MD":
        if db.day >= da.day: return float(db.day - da.day)
        pm = db.month - 1 or 12; py = db.year if db.month > 1 else db.year - 1
        return float(_dim(py, pm) + db.day - da.day)
    if u == "YM":
        mos = (db.year - da.year) * 12 + (db.month - da.month)
        if db.day < da.day: mos -= 1
        return float(mos % 12)
    if u == "YD":
        try: anniv = _date(db.year, da.month, da.day)
        except ValueError: anniv = _date(db.year - 1, da.month, da.day)
        if db < anniv: anniv = _date(db.year - 1, da.month, da.day)
        return float((db - anniv).days)
    _err("#VALUE!")
def _fin_nums(args, defaults):
    out = []
    for i, dflt in enumerate(defaults):
        if i >= len(args) or args[i] is None: out.append(dflt)
        else: out.append(float(_num(args[i])))
    return out
@_reg("FV")
def _fv(*a):
    r, n, pmt, pv, typ = _fin_nums(a, [None, None, None, 0.0, 0.0])
    if r == 0: return _safe(-(pv + pmt * n))
    return _safe(-(pv * (1+r)**n + pmt * (1+r*typ) * (((1+r)**n - 1)/r)))
@_reg("PV")
def _pvf(*a):
    r, n, pmt, fv, typ = _fin_nums(a, [None, None, None, 0.0, 0.0])
    if r == 0: return _safe(-(fv + pmt * n))
    return _safe(-(fv + pmt * (1+r*typ) * (((1+r)**n - 1)/r)) / ((1+r)**n))
@_reg("PMT")
def _pmtf(*a):
    r, n, pv, fv, typ = _fin_nums(a, [None, None, None, 0.0, 0.0])
    if n == 0: _err("#DIV/0!")
    if r == 0: return _safe(-(pv + fv) / n)
    return _safe(-(fv + pv * (1+r)**n) * r / ((1+r*typ) * ((1+r)**n - 1)))
@_reg("NPER")
def _nperf(*a):
    r, pmt, pv, fv, typ = _fin_nums(a, [None, None, None, 0.0, 0.0])
    if r == 0:
        if pmt == 0: _err("#DIV/0!")
        return _safe(-(pv + fv) / pmt)
    if 1 + r <= 0: _err("#NUM!")
    aa = pmt * (1 + r * typ) / r; num = aa - fv; den = pv + aa
    if den == 0 or num == 0: _err("#NUM!")
    ratio = num / den
    if ratio <= 0: _err("#NUM!")
    return _safe(_math.log(ratio) / _math.log(1 + r))
@_reg("NPV")
def _npvf(r, *vals):
    r = _num(r)
    if r <= -1: _err("#NUM!")
    out = []
    for a in vals:
        for v in _range_list(a):
            if isinstance(v, _Error): raise _Raise(v.code)
            try: out.append(_num(v))
            except _Raise:
                if v is None: out.append(0.0)
                else: raise
    return _safe(sum(v / ((1+r)**i) for i, v in enumerate(out, start=1)))
@_reg("RATE")
def _ratef(*a):
    n, pmt, pv, fv, typ, guess = _fin_nums(a, [None, None, None, 0.0, 0.0, 0.1])
    def f(r):
        if r == 0: return pv + pmt * n + fv
        if 1 + r <= 0: return float("nan")
        try: return pv * (1+r)**n + pmt * (1+r*typ) * (((1+r)**n - 1)/r) + fv
        except OverflowError: return float("inf")
    r = guess
    for _ in range(100):
        if abs(r) < 1e-12: r = 1e-12
        fr = f(r)
        if fr != fr: break
        if abs(fr) < 1e-10: return _safe(r)
        h = 1e-7; df = (f(r+h) - f(r-h)) / (2*h)
        if df == 0 or df != df: break
        rn = r - fr/df
        if rn <= -0.999999: rn = -0.999999
        if abs(rn - r) < 1e-12: r = rn; break
        r = rn
    if abs(f(r)) < 1e-6 * max(1.0, abs(pv), abs(fv)): return _safe(r)
    _err("#NUM!")
@_reg("IRR")
def _irrf(rng, *rest):
    cfs = []
    for v in _range_list(rng):
        if isinstance(v, _Error): raise _Raise(v.code)
        cfs.append(_num(v))
    guess = _num(rest[0]) if rest else 0.1
    if len(cfs) < 2: _err("#NUM!")
    if not (any(x > 0 for x in cfs) and any(x < 0 for x in cfs)): _err("#NUM!")
    def f(r):
        if 1 + r <= 0: return float("nan")
        return sum(v / ((1+r)**i) for i, v in enumerate(cfs))
    r = guess
    for _ in range(100):
        if 1 + r <= 0: r = 0.1
        fr = f(r)
        if fr != fr: break
        if abs(fr) < 1e-10: return _safe(r)
        h = 1e-7; df = (f(r+h) - f(r-h)) / (2*h)
        if df == 0 or df != df: break
        rn = r - fr/df
        if abs(rn - r) < 1e-12: r = rn; break
        r = rn
    if abs(f(r)) < 1e-6: return _safe(r)
    _err("#NUM!")
def _pmt_val(r, n, pv, fv, typ):
    if r == 0: return -(pv + fv) / n
    return -(fv + pv * (1+r)**n) * r / ((1+r*typ) * ((1+r)**n - 1))
def _ipmt_ppmt(args, principal):
    r, per, n, pv, fv, typ = _fin_nums(args, [None, None, None, None, 0.0, 0.0])
    per_i, n_i = int(per), int(n)
    if per_i < 1 or per_i > n_i or n_i < 1: _err("#NUM!")
    pmt = _pmt_val(r, n_i, pv, fv, typ); paid = -pmt
    B = pv; B_after = B; interest_per = 0.0
    for k in range(1, per_i + 1):
        if typ == 1:
            interest_per = 0.0 if k == 1 else B_after * r
            B_after = B - paid; B = B_after * (1 + r)
        else:
            interest_per = B * r; B = B * (1 + r) - paid; B_after = B
    ipmt = -interest_per
    return _safe(pmt - ipmt) if principal else _safe(ipmt)
_FUNCS["IPMT"] = lambda *a: _ipmt_ppmt(a, False)
_FUNCS["PPMT"] = lambda *a: _ipmt_ppmt(a, True)
_FUNCS["VALUE"] = lambda a: _valuef(a)
def _valuef(a):
    if isinstance(a, str):
        n = _parse_num_text(a)
        if n is not None: return float(n)
        s = _parse_dt(a)
        if s is not None: return float(s)
    return _num(a)
# --- TEXT formatting (same documented subset as the engine) ---
_MONTHS_F = ["January","February","March","April","May","June","July","August","September","October","November","December"]
_MONTHS_S = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
def _parts1904(serial):
    s = int(_math.floor(serial))
    d = _date(1904, 1, 1) + _td(days=s)
    frac = serial - _math.floor(serial)
    secs = int(round(frac * 86400))
    if secs >= 86400: secs -= 86400
    return (d.year, d.month, d.day, secs // 3600, (secs % 3600) // 60, secs % 60)
def _fmt_date_sec(fmt, serial, system):
    y, mo, dd, hh, mi, ss = _parts(serial) if system == 1900 else _parts1904(serial)
    ampm = "AM" if hh < 12 else "PM"; h12 = hh % 12 or 12
    out = []; i = 0
    while i < len(fmt):
        if fmt[i] == '"':
            j = fmt.find('"', i + 1)
            if j < 0: j = len(fmt) - 1
            out.append(fmt[i+1:j]); i = j + 1; continue
        if fmt[i] == "\\" and i + 1 < len(fmt):
            out.append(fmt[i+1]); i += 2; continue
        low = fmt[i:].lower()
        if low.startswith("am/pm"): out.append(ampm); i += 5; continue
        if low.startswith("a/p"): out.append(ampm[0]); i += 3; continue
        if low.startswith("yyyy"): out.append(f"{y:04d}"); i += 4; continue
        if low.startswith("yy"): out.append(f"{y % 100:02d}"); i += 2; continue
        if low.startswith("mmmm"): out.append(_MONTHS_F[mo-1] if 1 <= mo <= 12 else ""); i += 4; continue
        if low.startswith("mmm"): out.append(_MONTHS_S[mo-1] if 1 <= mo <= 12 else ""); i += 3; continue
        if low.startswith("mm"):
            before = fmt[max(0, i-3):i].lower(); ismin = ("h" in before) or (i > 0 and fmt[i-1] == ":") or fmt[i+2:i+4].lower().startswith(":s")
            out.append(f"{mi:02d}" if ismin else f"{mo:02d}"); i += 2; continue
        if low.startswith("dd"): out.append(f"{dd:02d}"); i += 2; continue
        if low.startswith("hh"):
            use12 = "am/pm" in fmt.lower() or "a/p" in fmt.lower(); out.append(f"{(h12 if use12 else hh):02d}"); i += 2; continue
        if low.startswith("ss"): out.append(f"{ss:02d}"); i += 2; continue
        ch = low[0]
        if ch == "m":
            before = fmt[max(0, i-3):i].lower(); ismin = ("h" in before) or (i > 0 and fmt[i-1] == ":") or (i + 1 < len(fmt) and fmt[i+1] == ":")
            out.append(str(mi) if ismin else str(mo)); i += 1; continue
        if ch == "d": out.append(str(dd)); i += 1; continue
        if ch == "h":
            use12 = "am/pm" in fmt.lower() or "a/p" in fmt.lower(); out.append(str(h12 if use12 else hh)); i += 1; continue
        if ch == "s": out.append(str(ss)); i += 1; continue
        out.append(fmt[i]); i += 1
    return "".join(out)
def _fmt_num_sec(fmt, num):
    literals = []; work = ""; i = 0
    while i < len(fmt):
        if fmt[i] == '"':
            j = fmt.find('"', i + 1)
            if j < 0: j = len(fmt)
            literals.append(fmt[i+1:j]); work += f"\x00{len(literals)-1}\x00"; i = j + 1; continue
        if fmt[i] == "\\" and i + 1 < len(fmt):
            literals.append(fmt[i+1]); work += f"\x00{len(literals)-1}\x00"; i += 2; continue
        work += fmt[i]; i += 1
    percent = "%" in work; val = num * 100 if percent else num
    m = _re.search(r"\.(0+|#+)", work); decimals = len(m.group(1)) if m else 0
    use_grouping = "," in work
    core = f"{abs(val):,.{decimals}f}" if (use_grouping and decimals) else (f"{abs(val):.{decimals}f}" if decimals else (f"{abs(val):,.0f}" if use_grouping else f"{abs(val):.0f}"))
    int_m = _re.search(r"[0#,\$]+(?:\.[0#]*)?", work)
    if int_m:
        pat = int_m.group(0).split(".")[0].replace(",", "").replace("$", ""); zeros = pat.count("0")
        intpart = core.split(".")[0].replace(",", "")
        if len(intpart) < zeros: intpart = "0" * (zeros - len(intpart)) + intpart
        if decimals:
            frac = f"{abs(val):.{decimals}f}".split(".")[1]
            core = (f"{int(intpart):,}" if use_grouping and intpart.isdigit() else intpart) + "." + frac
        else:
            core = f"{int(intpart):,}" if use_grouping and intpart.isdigit() else intpart
    result = ("$" if "$" in work else "") + core + ("%" if percent else "")
    for idx, lit in enumerate(literals):
        result = result.replace(f"\x00{idx}\x00", lit)
    return result
def _text_fmt(value, fmt, system):
    sections = fmt.split(";"); low = fmt.lower(); clean = _re.sub(r'"[^"]*"', "", low)
    is_date = ("y" in clean or "d" in clean or ("m" in clean and ("/" in clean or "-" in clean or ":" in clean or "h" in clean)) or ("h" in clean and ":" in clean))
    if is_date:
        return _fmt_date_sec(sections[0], value, system)
    if len(sections) == 1:
        sec = sections[0]
        return ("-" + _fmt_num_sec(sec, abs(value))) if value < 0 else _fmt_num_sec(sec, value)
    if value > 0: return _fmt_num_sec(sections[0], value)
    if value < 0:
        s = sections[1] if len(sections) > 1 else "-0"
        if "(" in s and ")" in s:
            return "(" + _fmt_num_sec(s.replace("(", "").replace(")", ""), abs(value)) + ")"
        return _fmt_num_sec(s, abs(value))
    return _fmt_num_sec(sections[2], 0.0) if len(sections) >= 3 else _fmt_num_sec(sections[0], 0.0)
def _TEXT1900(a, b):
    n = _num(a); f = _txt(b)
    return _text_fmt(n, f, 1900)
def _TEXT1904(a, b):
    n = _num(a); f = _txt(b)
    return _text_fmt(n, f, 1904)
_FUNCS["TEXT"] = _TEXT1900

# --- Depreciation ---
def _slnf(cost, salvage, life):
    if life == 0: _err("#DIV/0!")
    return _safe((cost - salvage) / life)
_FUNCS["SLN"] = _slnf
@_reg("SYD")
def _sydf(cost, salvage, life, per):
    cost, salvage, life, per = _num(cost), _num(salvage), _num(life), _num(per)
    if life <= 0 or per < 1 or per > life: _err("#NUM!")
    return _safe((cost - salvage) * (life - per + 1) * 2.0 / (life * (life + 1.0)))
@_reg("DB")
def _dbf(cost, salvage, life, per, *rest):
    cost, salvage, life, per = _num(cost), _num(salvage), _num(life), _num(per)
    month = _num(rest[0]) if rest else 12.0
    if cost < 0 or salvage < 0 or life <= 0 or per <= 0 or month < 1 or month > 12: _err("#NUM!")
    if cost == 0: return 0.0
    rate = 1.0 if salvage == 0 else round(1.0 - (salvage / cost) ** (1.0 / life), 3)
    p = int(per)
    max_per = int(life) + (1 if month < 12 else 0)
    if p < 1 or p > max_per: _err("#NUM!")
    total = 0.0; dep = 0.0
    for k in range(1, p + 1):
        if k == 1: dep = cost * rate * month / 12.0
        elif k == int(life) + 1: dep = (cost - total) * rate * (12.0 - month) / 12.0
        else: dep = (cost - total) * rate
        if k < p: total += dep
    return _safe(dep)
@_reg("DDB")
def _ddbf(cost, salvage, life, per, *rest):
    cost, salvage, life, per = _num(cost), _num(salvage), _num(life), _num(per)
    factor = _num(rest[0]) if rest else 2.0
    if cost < 0 or salvage < 0 or life <= 0 or per <= 0 or factor <= 0 or per > life: _err("#NUM!")
    p = int(per); book = cost; dep = 0.0
    for k in range(1, p + 1):
        d = min(book * factor / life, max(book - salvage, 0.0))
        dep = d; book -= d
    return _safe(dep)
@_reg("VDB")
def _vdbf(cost, salvage, life, start_period, end_period, *rest):
    cost, salvage, life, start_period, end_period = _num(cost), _num(salvage), _num(life), _num(start_period), _num(end_period)
    factor = _num(rest[0]) if len(rest) > 0 and rest[0] is not None else 2.0
    no_switch = _bool(rest[1]) if len(rest) > 1 and rest[1] is not None else False
    if cost < 0 or salvage < 0 or life <= 0 or start_period < 0 or start_period > end_period or (end_period > life and factor < 0) or factor <= 0:
        _err("#NUM!")
    def sln(c, s, l):
        return (c - s) / l if l != 0 else 0.0
    depr_rate = factor / life; acc_depr = 0.0; depr = 0.0; switch_to_sln = False; sln_depr = 0.0; result = 0.0
    end_life = int(life + 1) if life % 1 > 0 else int(life)
    periods = list(range(0, end_life))
    if int(start_period) != start_period:
        delta_start = abs(int(start_period) - start_period)
        depr = (cost - acc_depr) * depr_rate * delta_start; acc_depr += depr
        periods = [x + 0.5 for x in periods]
    for current_year in periods:
        if not no_switch:
            if switch_to_sln:
                depr = sln_depr
            else:
                depr = (cost - acc_depr) * depr_rate; acc_depr += depr
                temp = sln(cost, salvage, life)
                if depr < temp:
                    switch_to_sln = True
                    fixed_remaining_years = life - current_year - 1
                    fixed_remaining_cost = cost - acc_depr
                    sln_depr = sln(fixed_remaining_cost, salvage, fixed_remaining_years)
                    if sln_depr > depr:
                        acc_depr -= depr; fixed_remaining_years += 1
                        fixed_remaining_cost = cost - acc_depr
                        sln_depr = sln(fixed_remaining_cost, salvage, fixed_remaining_years)
                        depr = sln_depr; acc_depr += depr
        else:
            depr = (cost - acc_depr) * depr_rate; acc_depr += depr
        delta_start = abs(current_year - start_period)
        if delta_start < 1 and delta_start != 0:
            result += depr * (1 - delta_start)
        elif current_year >= start_period and current_year < end_period:
            delta_end = abs(end_period - current_year)
            if delta_end < 1 and delta_end != 0: result += depr * delta_end
            else: result += depr
    return _safe(result)

