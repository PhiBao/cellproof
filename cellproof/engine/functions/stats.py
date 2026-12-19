"""Statistical functions (ARCHITECTURE §7.2)."""
import math, statistics
from . import register, scalar, numeric_values, is_range
from .math import _range_list, _paired
from ...model import Value, Kind
from ..values import to_number, is_err, safe_number, criteria_match

@register("COUNTBLANK")
def _countblank(args, ctx):
    n = 0
    for a in args:
        if a is None:
            n += 1
        elif is_range(a):
            for v in a.flat():
                if isinstance(v, Value) and v.kind is Kind.BLANK:
                    n += 1
                elif isinstance(v, Value) and v.kind is Kind.TEXT and v.data == "":
                    n += 1
        else:
            if isinstance(a, Value) and a.kind is Kind.BLANK:
                n += 1
    return Value.number(float(n))

@register("MEDIAN")
def _median(args, ctx):
    vals = numeric_values(args)
    if is_err(vals): return vals
    if not vals: return Value.error("#NUM!")
    return safe_number(statistics.median(vals))

@register("LARGE")
def _large(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    vals = numeric_values(args[:1])
    if is_err(vals): return vals
    k = to_number(scalar(args[1])) if args[1] is not None else None
    if is_err(k): return k
    k = int(k)
    if k < 1 or k > len(vals): return Value.error("#NUM!")
    return safe_number(sorted(vals, reverse=True)[k - 1])

@register("SMALL")
def _small(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    vals = numeric_values(args[:1])
    if is_err(vals): return vals
    k = to_number(scalar(args[1])) if args[1] is not None else None
    if is_err(k): return k
    k = int(k)
    if k < 1 or k > len(vals): return Value.error("#NUM!")
    return safe_number(sorted(vals)[k - 1])

@register("RANK")
def _rank(args, ctx):
    if len(args) not in (2, 3): return Value.error("#VALUE!")
    num = to_number(scalar(args[0])) if args[0] is not None else None
    if is_err(num): return num
    vals = numeric_values(args[1:2])
    if is_err(vals): return vals
    desc = True
    if len(args) == 3 and args[2] is not None:
        o = to_number(scalar(args[2]))
        if is_err(o): return o
        desc = (o == 0)
    if desc:
        r = 1 + sum(1 for v in vals if v > num)
    else:
        r = 1 + sum(1 for v in vals if v < num)
    return Value.number(float(r))

def _var(args, sample):
    vals = numeric_values(args)
    if is_err(vals): return vals
    if sample and len(vals) < 2: return Value.error("#DIV/0!")
    if not vals: return Value.error("#DIV/0!")
    return safe_number(statistics.variance(vals) if sample else statistics.pvariance(vals))

def _stdev(args, sample):
    v = _var(args, sample)
    if is_err(v): return v
    return safe_number(math.sqrt(v.data))

register("VAR.S")(lambda a, c: _var(a, True))
register("VAR.P")(lambda a, c: _var(a, False))
register("STDEV.S")(lambda a, c: _stdev(a, True))
register("STDEV.P")(lambda a, c: _stdev(a, False))

def _xy(args):
    if len(args) != 2: return Value.error("#VALUE!")
    xs, ys = numeric_values(args[0:1]), numeric_values(args[1:2])
    # numeric_values expects list of args; ranges handled. For paired, use range lists directly:
    return xs, ys

def _paired_numbers(a1, a2):
    x = _range_list(a1); y = _range_list(a2)
    pairs = []
    for xv, yv in zip(x, y):
        if is_err(xv) or is_err(yv): continue
        xn, yn = to_number(xv), to_number(yv)
        if is_err(xn) or is_err(yn): continue
        pairs.append((xn, yn))
    return pairs

@register("CORREL")
def _correl(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    pairs = _paired_numbers(args[0], args[1])
    if len(pairs) < 2: return Value.error("#DIV/0!")
    xs = [p[0] for p in pairs]; ys = [p[1] for p in pairs]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in pairs)
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    if den == 0: return Value.error("#DIV/0!")
    return safe_number(num / den)

@register("SLOPE")
def _slope(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    pairs = _paired_numbers(args[0], args[1])  # SLOPE(known_y, known_x): pairs are (y,x)
    if len(pairs) < 2: return Value.error("#DIV/0!")
    ys = [p[0] for p in pairs]; xs = [p[1] for p in pairs]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0: return Value.error("#DIV/0!")
    return safe_number(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den)

@register("INTERCEPT")
def _intercept(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    pairs = _paired_numbers(args[0], args[1])
    if len(pairs) < 2: return Value.error("#DIV/0!")
    ys = [p[0] for p in pairs]; xs = [p[1] for p in pairs]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0: return Value.error("#DIV/0!")
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
    return safe_number(my - slope * mx)

@register("AVERAGEIF")
def _avgif(args, ctx):
    if len(args) not in (2, 3): return Value.error("#VALUE!")
    rng = _range_list(args[0])
    crit = scalar(args[1]) if args[1] is not None else Value.blank()
    if is_err(crit): return crit
    avg_range = _range_list(args[2]) if len(args) == 3 and args[2] is not None else rng
    vals = []
    for i, cv in enumerate(rng):
        if criteria_match(cv, crit):
            sv = avg_range[i] if i < len(avg_range) else Value.blank()
            n = to_number(sv)
            if not is_err(n): vals.append(n)
    if not vals: return Value.error("#DIV/0!")
    return safe_number(sum(vals) / len(vals))

@register("AVERAGEIFS")
def _avgifs(args, ctx):
    # AVERAGEIFS(avg_range, crit_range1, crit1, ...)
    if len(args) < 3 or len(args) % 2 == 0:
        return Value.error("#VALUE!")
    pairs = [(i, i + 1) for i in range(1, len(args), 2)]
    # _paired with shifted indices expects args as-is with pairs referencing positions; value at 0.
    r = _paired(args, pairs, value_arg_idx=0)
    if is_err(r): return r
    count, total = r
    # count counts matched rows; but average denominator = matched numeric values. Approx: recompute via vals count:
    # Re-derive: count matched numeric in avg range
    avg_range = _range_list(args[0])
    ranges = [_range_list(args[ri]) for ri, _ in pairs]
    n = 0; tot = 0.0
    for i in range(min([len(x) for x in ranges] + [len(avg_range)])):
        ok = True
        for (ri, ci), rng in zip(pairs, ranges):
            crit = scalar(args[ci]) if args[ci] is not None else Value.blank()
            if not criteria_match(rng[i], crit):
                ok = False; break
        if ok:
            v = to_number(avg_range[i])
            if not is_err(v):
                n += 1; tot += v
    if n == 0: return Value.error("#DIV/0!")
    return safe_number(tot / n)

@register("COUNTIF")
def _countif(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    rng = _range_list(args[0])
    crit = scalar(args[1]) if args[1] is not None else Value.blank()
    if is_err(crit): return crit
    return Value.number(float(sum(1 for v in rng if criteria_match(v, crit))))

@register("COUNTIFS")
def _countifs(args, ctx):
    if len(args) < 2 or len(args) % 2 != 0:
        return Value.error("#VALUE!")
    pairs = [(i, i + 1) for i in range(0, len(args), 2)]
    r = _paired(args, pairs, value_arg_idx=None)
    if is_err(r): return r
    return Value.number(float(r[0]))
