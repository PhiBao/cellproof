"""Math functions (ARCHITECTURE §7.2). SUM/ABS/POWER/ROUND registered in __init__."""
import math
from . import register, scalar, num_arg, arg_count_check, numeric_values, flatten
from ...model import Value, Kind
from ..values import to_number, is_err, safe_number, criteria_match

def _unary(fn):
    def wrap(args, ctx):
        e = arg_count_check(args, 1, 1)
        if e: return e
        n = num_arg(args, 0)
        if is_err(n): return n
        try:
            return safe_number(fn(n))
        except Exception:
            return Value.error("#NUM!")
    return wrap

register("ACOS")(_unary(math.acos))
register("ASIN")(_unary(math.asin))
register("ATAN")(_unary(math.atan))
register("COS")(_unary(math.cos))
register("SIN")(_unary(math.sin))
register("TAN")(_unary(math.tan))
register("EXP")(_unary(math.exp))
register("LN")(_unary(lambda x: math.log(x) if x > 0 else (_ for _ in ()).throw(ValueError())))
register("LOG10")(_unary(lambda x: math.log10(x) if x > 0 else (_ for _ in ()).throw(ValueError())))
register("SQRT")(_unary(lambda x: math.sqrt(x) if x >= 0 else (_ for _ in ()).throw(ValueError())))
register("DEGREES")(_unary(lambda x: x * 180.0 / math.pi))
register("RADIANS")(_unary(lambda x: x * math.pi / 180.0))
register("PI")(lambda args, ctx: Value.number(math.pi) if len(args) == 0 else Value.error("#VALUE!"))
register("INT")(_unary(lambda x: float(math.floor(x))))
register("TRUNC")(lambda args, ctx: _trunc(args))
register("SIGN")(_unary(lambda x: 1.0 if x > 0 else (-1.0 if x < 0 else 0.0)))
register("EVEN")(_unary(lambda x: _evenodd(x, True)))
register("ODD")(_unary(lambda x: _evenodd(x, False)))

def _trunc(args):
    e = arg_count_check(args, 1, 2)
    if e: return e
    n = num_arg(args, 0)
    if is_err(n): return n
    d = num_arg(args, 1, 0.0)
    if is_err(d): return d
    p = int(d)
    f = 10 ** p
    return safe_number(math.trunc(n * f) / f)

def _evenodd(x, even):
    ax = abs(x)
    r = math.ceil(ax - 1e-9)
    if even:
        if r % 2 != 0: r += 1
    else:
        if r % 2 == 0: r += 1
    return float(r) * (1 if x >= 0 else -1)

@register("ATAN2")
def _atan2(args, ctx):
    e = arg_count_check(args, 2, 2)
    if e: return e
    x, y = num_arg(args, 0), num_arg(args, 1)
    if is_err(x): return x
    if is_err(y): return y
    return safe_number(math.atan2(y, x))

@register("LOG")
def _log(args, ctx):
    e = arg_count_check(args, 1, 2)
    if e: return e
    n = num_arg(args, 0)
    if is_err(n): return n
    b = num_arg(args, 1, 10.0)
    if is_err(b): return b
    if n <= 0 or b <= 0 or b == 1:
        return Value.error("#NUM!")
    return safe_number(math.log(n, b))

@register("MOD")
def _mod(args, ctx):
    e = arg_count_check(args, 2, 2)
    if e: return e
    a, b = num_arg(args, 0), num_arg(args, 1)
    if is_err(a): return a
    if is_err(b): return b
    if b == 0:
        return Value.error("#DIV/0!")
    return safe_number(a - b * math.floor(a / b))

@register("PRODUCT")
def _product(args, ctx):
    vals = numeric_values(args)
    if is_err(vals): return vals
    r = 1.0
    for v in vals: r *= v
    return safe_number(r) if vals else Value.number(0.0)

def _round_dir(args, mode):
    e = arg_count_check(args, 2, 2)
    if e: return e
    n, sig = num_arg(args, 0), num_arg(args, 1)
    if is_err(n): return n
    if is_err(sig): return sig
    if sig == 0:
        return Value.error("#DIV/0!")
    q = n / sig
    if mode == "CEILING":
        r = math.ceil(q - 1e-9)
    elif mode == "FLOOR":
        r = math.floor(q + 1e-9)
    else:  # MROUND: nearest multiple, half away from zero; signs must match else #NUM!
        if sig != 0 and (n > 0) != (sig > 0) and n != 0:
            return Value.error("#NUM!")
        r = math.floor(abs(q) + 0.5) * (1 if q >= 0 else -1)
    return safe_number(r * sig)

register("CEILING")(lambda a, c: _round_dir(a, "CEILING"))
register("FLOOR")(lambda a, c: _round_dir(a, "FLOOR"))
register("MROUND")(lambda a, c: _round_dir(a, "MROUND"))

@register("ROUNDDOWN")
def _rd(args, ctx):
    e = arg_count_check(args, 1, 2)
    if e: return e
    n = num_arg(args, 0)
    if is_err(n): return n
    d = num_arg(args, 1, 0.0)
    if is_err(d): return d
    f = 10 ** int(d)
    return safe_number(math.trunc(n * f) / f)

@register("ROUNDUP")
def _ru(args, ctx):
    e = arg_count_check(args, 1, 2)
    if e: return e
    n = num_arg(args, 0)
    if is_err(n): return n
    d = num_arg(args, 1, 0.0)
    if is_err(d): return d
    f = 10 ** int(d)
    return safe_number(math.ceil(abs(n) * f - 1e-9) / f * (1 if n >= 0 else -1))

def _range_list(arg):
    if arg is None:
        return [Value.blank()]
    if hasattr(arg, "flat"):
        return arg.flat()
    return [arg]

@register("SUMIF")
def _sumif(args, ctx):
    e = arg_count_check(args, 2, 3)
    if e: return e
    rng = _range_list(args[0])
    crit = scalar(args[1]) if args[1] is not None else Value.blank()
    if is_err(crit): return crit
    sum_rng = _range_list(args[2]) if len(args) >= 3 and args[2] is not None else rng
    total = 0.0
    for i, cv in enumerate(rng):
        if is_err(cv): continue
        if criteria_match(cv, crit):
            sv = sum_rng[i] if i < len(sum_rng) else Value.blank()
            if is_err(sv): return sv
            n = to_number(sv)
            if not is_err(n):
                total += n
    return safe_number(total)

def _paired(args, crit_pairs, value_arg_idx=None):
    """SUMIFS/COUNTIFS/AVERAGEIFS core. crit_pairs: list of (range_idx, crit_idx). value at value_arg_idx or None for count."""
    ranges = []
    for ri, ci in crit_pairs:
        ranges.append(_range_list(args[ri]))
    length = min((len(r) for r in ranges), default=0)
    count = 0
    total = 0.0
    vals = _range_list(args[value_arg_idx]) if value_arg_idx is not None else None
    for i in range(length):
        ok = True
        for (ri, ci), rng in zip(crit_pairs, ranges):
            crit = scalar(args[ci]) if args[ci] is not None else Value.blank()
            if is_err(crit): return crit
            if not criteria_match(rng[i], crit):
                ok = False; break
        if ok:
            count += 1
            if vals is not None:
                sv = vals[i] if i < len(vals) else Value.blank()
                if is_err(sv): return sv
                n = to_number(sv)
                if not is_err(n): total += n
    return count, total

@register("SUMIFS")
def _sumifs(args, ctx):
    # SUMIFS(sum_range, crit_range1, crit1, ...)
    if len(args) < 3 or len(args) % 2 == 0:
        return Value.error("#VALUE!")
    pairs = [(i, i + 1) for i in range(1, len(args), 2)]
    r = _paired(args, pairs, value_arg_idx=0)
    if is_err(r): return r
    return safe_number(r[1])

@register("SUMPRODUCT")
def _sumproduct(args, ctx):
    if not args:
        return Value.error("#VALUE!")
    arrays = []
    for a in args:
        lst = _range_list(a)
        arrays.append(lst)
    n = min(len(x) for x in arrays)
    # Excel requires same dimensions; use min length defensively but error if grids differ in 2D? Keep min.
    total = 0.0
    for i in range(n):
        prod = 1.0
        for lst in arrays:
            v = lst[i]
            if is_err(v): return v
            num = to_number(v)
            if is_err(num):
                prod = 0.0; break
            prod *= num
        total += prod
    return safe_number(total)
