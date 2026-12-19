"""Function registry and shared helpers. Domain modules register here."""
import math as _mth
from ...model import Value, Kind
from ..values import to_number, to_text, to_bool, compare, is_err, safe_number, wildcard_match, criteria_match
from ...formula.ast import FuncCall  # noqa

REGISTRY = {}

def register(name):
    def deco(fn):
        REGISTRY[name.upper()] = fn
        return fn
    return deco

def is_range(v):
    return v is not None and hasattr(v, "grid")

def scalar(v):
    if is_range(v):
        if v.nrows == 1 and v.ncols == 1:
            return v.grid[0][0]
        return Value.error("#VALUE!")
    return v

def flatten(args):
    """Yield (value, from_range) for each arg."""
    for a in args:
        if a is None:
            yield (Value.blank(), False)
        elif is_range(a):
            for v in a.flat():
                yield (v, True)
        else:
            yield (a, False)

def numeric_values(args, scalar_text_coerce=True):
    """Collect numbers per Excel aggregate rules. Returns list[float] or error Value."""
    out = []
    for v, from_range in flatten(args):
        if is_err(v):
            return v
        if isinstance(v, Value) and v.kind is Kind.BLANK:
            continue
        if isinstance(v, Value) and v.kind is Kind.NUMBER:
            out.append(v.data)
            continue
        if from_range:
            continue  # ignore text/bools in ranges
        # scalar arg
        if isinstance(v, Value) and v.kind is Kind.BOOL:
            out.append(1.0 if v.data else 0.0)
            continue
        if scalar_text_coerce:
            n = to_number(v)
            if is_err(n):
                return n
            out.append(n)
    return out

def arg_count_check(args, lo, hi=None):
    n = len(args)
    if n < lo or (hi is not None and n > hi):
        return Value.error("#VALUE!")
    return None

def num_arg(args, i, default=None):
    if i >= len(args) or args[i] is None:
        return default
    v = scalar(args[i])
    if is_err(v):
        return v
    return to_number(v)

def text_arg(args, i):
    if i >= len(args) or args[i] is None:
        return ""
    v = scalar(args[i])
    if is_err(v):
        return v
    return to_text(v)

# --- Core functions (T08 minimal; expanded T10-T13) ---

@register("SUM")
def _sum(args, ctx):
    vals = numeric_values(args)
    if is_err(vals):
        return vals
    return safe_number(sum(vals))

@register("AVERAGE")
def _avg(args, ctx):
    vals = numeric_values(args)
    if is_err(vals):
        return vals
    if not vals:
        return Value.error("#DIV/0!")
    return safe_number(sum(vals) / len(vals))

@register("MIN")
def _min(args, ctx):
    vals = numeric_values(args)
    if is_err(vals):
        return vals
    return safe_number(min(vals) if vals else 0.0)

@register("MAX")
def _max(args, ctx):
    vals = numeric_values(args)
    if is_err(vals):
        return vals
    return safe_number(max(vals) if vals else 0.0)

@register("COUNT")
def _count(args, ctx):
    n = 0
    for v, from_range in flatten(args):
        if is_err(v):
            return v
        if isinstance(v, Value) and v.kind is Kind.NUMBER:
            n += 1
        elif not from_range and isinstance(v, Value) and v.kind is Kind.TEXT:
            if not is_err(to_number(v)):
                n += 1
        elif not from_range and isinstance(v, Value) and v.kind is Kind.BOOL:
            n += 1
    return Value.number(float(n))

@register("COUNTA")
def _counta(args, ctx):
    n = 0
    for v, _ in flatten(args):
        if isinstance(v, Value) and v.kind is Kind.ERROR:
            return v
        if not (isinstance(v, Value) and v.kind is Kind.BLANK):
            n += 1
    return Value.number(float(n))

@register("ABS")
def _abs(args, ctx):
    e = arg_count_check(args, 1, 1)
    if e: return e
    n = num_arg(args, 0)
    if is_err(n): return n
    return safe_number(abs(n))

@register("ROUND")
def _round(args, ctx):
    e = arg_count_check(args, 1, 2)
    if e: return e
    n = num_arg(args, 0)
    if is_err(n): return n
    d = num_arg(args, 1, 0.0)
    if is_err(d): return d
    p = int(d)
    factor = 10 ** p
    # Excel ROUND is half away from zero
    return safe_number(_mth.floor(abs(n) * factor + 0.5) / factor * (1 if n >= 0 else -1))

@register("POWER")
def _power(args, ctx):
    e = arg_count_check(args, 2, 2)
    if e: return e
    from ..values import arith as _arith
    return _arith("^", scalar(args[0]) if args[0] is not None else Value.blank(), scalar(args[1]) if args[1] is not None else Value.blank())

@register("AND")
def _and(args, ctx):
    vals = []
    for v, from_range in flatten(args):
        if is_err(v):
            return v
        if from_range and isinstance(v, Value) and v.kind not in (Kind.BOOL, Kind.NUMBER):
            continue
        if isinstance(v, Value) and v.kind is Kind.BLANK and from_range:
            continue
        b = to_bool(v)
        if is_err(b):
            if from_range:
                continue
            return b
        vals.append(b)
    if not vals:
        return Value.error("#VALUE!")
    return Value.bool(all(vals))

@register("OR")
def _or(args, ctx):
    vals = []
    for v, from_range in flatten(args):
        if is_err(v):
            return v
        if from_range and isinstance(v, Value) and v.kind not in (Kind.BOOL, Kind.NUMBER):
            continue
        if isinstance(v, Value) and v.kind is Kind.BLANK and from_range:
            continue
        b = to_bool(v)
        if is_err(b):
            if from_range:
                continue
            return b
        vals.append(b)
    if not vals:
        return Value.error("#VALUE!")
    return Value.bool(any(vals))

@register("NOT")
def _not(args, ctx):
    e = arg_count_check(args, 1, 1)
    if e: return e
    v = scalar(args[0]) if args[0] is not None else Value.blank()
    if is_err(v): return v
    b = to_bool(v)
    if is_err(b): return b
    return Value.bool(not b)

def load_all():
    """Import domain modules so their @register decorators run. Called lazily by evaluator if needed."""
    from . import math as _m  # noqa
    from . import stats as _s  # noqa
    from . import logical_info  # noqa
    from . import lookup  # noqa
    from . import text as _t  # noqa
    from . import date as _d  # noqa
    from . import financial  # noqa
