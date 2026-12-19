"""Financial functions (ARCHITECTURE §7.2) with Excel sign conventions."""
import math
from . import register, scalar, is_range
from .math import _range_list
from ...model import Value, Kind
from ..values import to_number, is_err, safe_number

def _nums(args, defaults):
    out = []
    for i, dflt in enumerate(defaults):
        if i >= len(args) or args[i] is None:
            out.append(dflt)
            continue
        v = scalar(args[i])
        if is_err(v): return v
        n = to_number(v)
        if is_err(n): return n
        out.append(float(n))
    return out

def _balance_factor(r, n):
    if r == 0:
        return float(n)
    return ((1 + r) ** n - 1) / r

# FV(rate,nper,pmt,[pv=0],[type=0]) ; PV(rate,nper,pmt,[fv=0],[type]) ; PMT(rate,nper,pv,[fv],[type])
# Balance: pv*(1+r)^n + pmt*(1+r*type)*(((1+r)^n-1)/r) + fv = 0

@register("FV")
def _fv(args, ctx):
    if len(args) not in (3, 4, 5): return Value.error("#VALUE!")
    v = _nums(args, [None, None, None, 0.0, 0.0])
    if is_err(v): return v
    r, n, pmt, pv, typ = v
    if r == 0:
        return safe_number(-(pv + pmt * n))
    return safe_number(-(pv * (1 + r) ** n + pmt * (1 + r * typ) * (((1 + r) ** n - 1) / r)))

@register("PV")
def _pv(args, ctx):
    if len(args) not in (3, 4, 5): return Value.error("#VALUE!")
    v = _nums(args, [None, None, None, 0.0, 0.0])
    if is_err(v): return v
    r, n, pmt, fv, typ = v
    if r == 0:
        return safe_number(-(fv + pmt * n))
    return safe_number(-(fv + pmt * (1 + r * typ) * (((1 + r) ** n - 1) / r)) / ((1 + r) ** n))

@register("PMT")
def _pmt(args, ctx):
    if len(args) not in (3, 4, 5): return Value.error("#VALUE!")
    v = _nums(args, [None, None, None, 0.0, 0.0])
    if is_err(v): return v
    r, n, pv, fv, typ = v
    if n == 0: return Value.error("#DIV/0!")
    if r == 0:
        return safe_number(-(pv + fv) / n)
    return safe_number(-(fv + pv * (1 + r) ** n) * r / ((1 + r * typ) * ((1 + r) ** n - 1)))

@register("NPER")
def _nper(args, ctx):
    if len(args) not in (3, 4, 5): return Value.error("#VALUE!")
    v = _nums(args, [None, None, None, 0.0, 0.0])
    if is_err(v): return v
    r, pmt, pv, fv, typ = v
    if r == 0:
        if pmt == 0: return Value.error("#DIV/0!")
        return safe_number(-(pv + fv) / pmt)
    if 1 + r <= 0: return Value.error("#NUM!")
    a = pmt * (1 + r * typ) / r
    num = a - fv
    den = pv + a
    if den == 0 or num == 0: return Value.error("#NUM!")
    ratio = num / den
    if ratio <= 0: return Value.error("#NUM!")
    return safe_number(math.log(ratio) / math.log(1 + r))

@register("RATE")
def _rate(args, ctx):
    if len(args) not in (3, 4, 5, 6): return Value.error("#VALUE!")
    v = _nums(args, [None, None, None, 0.0, 0.0, 0.1])
    if is_err(v): return v
    n, pmt, pv, fv, typ, guess = v
    # Solve f(r) = pv*(1+r)^n + pmt*(1+r*typ)*(((1+r)^n-1)/r) + fv = 0
    def f(r):
        if r == 0:
            return pv + pmt * n + fv
        if 1 + r <= 0:
            return float("nan")
        try:
            return pv * (1 + r) ** n + pmt * (1 + r * typ) * (((1 + r) ** n - 1) / r) + fv
        except OverflowError:
            return float("inf") if pv >= 0 else float("-inf")
    # Newton iterations from guess, with bisection fallback scan
    r = guess
    for _ in range(100):
        if abs(r) < 1e-12:
            r = 1e-12
        fr = f(r)
        if math.isnan(fr):
            break
        if abs(fr) < 1e-10:
            return safe_number(r)
        h = 1e-7
        df = (f(r + h) - f(r - h)) / (2 * h)
        if df == 0 or math.isnan(df) or math.isinf(df):
            break
        step = fr / df
        r_new = r - step
        if r_new <= -0.999999:
            r_new = -0.999999
        if abs(r_new - r) < 1e-12:
            r = r_new
            break
        r = r_new
        if abs(r) > 1e6:
            break
    if abs(f(r)) < 1e-6 * max(1.0, abs(pv), abs(fv)):
        return safe_number(r)
    # Bisection scan
    brackets = [(-0.99, -0.5), (-0.5, -0.1), (-0.1, 0.0), (0.0, 0.1), (0.1, 0.5), (0.5, 1.0), (1.0, 5.0), (5.0, 20.0)]
    for lo, hi in brackets:
        flo, fhi = f(lo), f(hi)
        if math.isnan(flo) or math.isnan(fhi):
            continue
        if flo == 0: return safe_number(lo)
        if flo * fhi < 0:
            for _ in range(200):
                mid = (lo + hi) / 2
                fm = f(mid)
                if abs(fm) < 1e-12:
                    return safe_number(mid)
                if flo * fm < 0:
                    hi, fhi = mid, fm
                else:
                    lo, flo = mid, fm
            return safe_number((lo + hi) / 2)
    return Value.error("#NUM!")

@register("NPV")
def _npv(args, ctx):
    if len(args) < 2: return Value.error("#VALUE!")
    rv = scalar(args[0]) if args[0] is not None else Value.blank()
    if is_err(rv): return rv
    r = to_number(rv)
    if is_err(r): return r
    if 1 + r <= 0 and r != -1:
        # Excel allows r > -1; r <= -1 -> #NUM! for discounts beyond first? Keep compute guard.
        if r <= -1:
            return Value.error("#NUM!")
    vals = []
    for a in args[1:]:
        if is_range(a):
            for v in a.flat():
                if is_err(v): return v
                n = to_number(v)
                if not is_err(n): vals.append(float(n))
                elif isinstance(v, Value) and v.kind is Kind.BLANK:
                    vals.append(0.0)
        else:
            v = scalar(a) if a is not None else Value.blank()
            if is_err(v): return v
            n = to_number(v)
            if is_err(n): return n
            vals.append(float(n))
    total = 0.0
    for i, v in enumerate(vals, start=1):
        try:
            total += v / ((1 + r) ** i)
        except OverflowError:
            return Value.error("#NUM!")
    return safe_number(total)

def _cashflows(args, start_idx=0):
    vals = []
    for a in args[start_idx:]:
        if is_range(a):
            for v in a.flat():
                if is_err(v): return v
                n = to_number(v)
                vals.append(0.0 if is_err(n) else float(n))
        else:
            v = scalar(a) if a is not None else Value.blank()
            if is_err(v): return v
            n = to_number(v)
            if is_err(n): return n
            vals.append(float(n))
    return vals

@register("IRR")
def _irr(args, ctx):
    if len(args) not in (1, 2): return Value.error("#VALUE!")
    cfs = _cashflows(args[:1]) if not is_range(args[0]) and len(args) == 1 else _cashflows(args, 0)
    # _cashflows with 2 args includes guess erroneously; handle: guess is scalar 2nd arg when first is range
    guess = 0.1
    if len(args) == 2:
        gv = scalar(args[1])
        if is_err(gv): return gv
        gn = to_number(gv)
        if is_err(gn): return gn
        guess = float(gn)
        cfs = _cashflows(args[:1], 0)
    if is_err(cfs): return cfs
    if len(cfs) < 2: return Value.error("#NUM!")
    if not (any(x > 0 for x in cfs) and any(x < 0 for x in cfs)):
        return Value.error("#NUM!")
    def f(r):
        if 1 + r <= 0:
            return float("nan")
        return sum(v / ((1 + r) ** i) for i, v in enumerate(cfs))
    r = guess
    for _ in range(100):
        if 1 + r <= 0:
            r = 0.1
        fr = f(r)
        if math.isnan(fr): break
        if abs(fr) < 1e-10:
            return safe_number(r)
        h = 1e-7
        df = (f(r + h) - f(r - h)) / (2 * h)
        if df == 0 or math.isnan(df) or math.isinf(df):
            break
        rn = r - fr / df
        if abs(rn - r) < 1e-12:
            r = rn; break
        r = rn
        if abs(r) > 1e6:
            break
    if abs(f(r)) < 1e-6:
        return safe_number(r)
    # Bisection scan for sign change
    pts = [-0.99, -0.9, -0.5, -0.1, 0.0, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 100.0]
    prev_r, prev_f = pts[0], f(pts[0])
    for pr in pts[1:]:
        fr = f(pr)
        if not math.isnan(fr) and not math.isnan(prev_f) and prev_f * fr < 0:
            lo, hi, flo = prev_r, pr, prev_f
            for _ in range(200):
                mid = (lo + hi) / 2
                fm = f(mid)
                if abs(fm) < 1e-12:
                    return safe_number(mid)
                if flo * fm < 0:
                    hi = mid
                else:
                    lo, flo = mid, fm
            return safe_number((lo + hi) / 2)
        prev_r, prev_f = pr, fr
    return Value.error("#NUM!")

def _pmt_value(r, n, pv, fv, typ):
    if n == 0:
        return None
    if r == 0:
        return -(pv + fv) / n
    return -(fv + pv * (1 + r) ** n) * r / ((1 + r * typ) * ((1 + r) ** n - 1))

def _ipmt_ppmt(args, want_principal):
    if len(args) not in (4, 5, 6): return Value.error("#VALUE!")
    v = _nums(args, [None, None, None, None, 0.0, 0.0])
    if is_err(v): return v
    r, per, n, pv, fv, typ = v
    per_i, n_i = int(per), int(n)
    if per_i < 1 or per_i > n_i or n_i < 1:
        return Value.error("#NUM!")
    pmt = _pmt_value(r, n_i, pv, fv, typ)
    if pmt is None:
        return Value.error("#DIV/0!")
    paid = -pmt
    # Simulate balance; B = amount still owed (pv sign carried)
    B = pv
    interest_per = 0.0
    for k in range(1, per_i + 1):
        if typ == 1:
            if k == 1:
                interest = 0.0
                B_after_pay = B - paid
                B = B_after_pay * (1 + r)
                interest_per = interest
            else:
                # B currently is balance at start of period k (after growth from prev payment)
                # Payment at beginning of k: interest portion counted in previous period accrual:
                # interest for payment k = r * (balance after payment k-1)
                # Balance after payment k-1 was stored in B_prev_after; reconstruct: we kept B as start-of-period balance.
                # interest_k = r * (B_start_k / (1+r))? Simpler track explicitly below (recompute loop differently)
                pass
        else:
            interest = B * r
            interest_per = interest
            B = B * (1 + r) - paid
    # Recompute cleanly with explicit loop (handles both types)
    B = pv
    interest_per = None
    for k in range(1, per_i + 1):
        if typ == 1:
            if k == 1:
                interest = 0.0
            else:
                interest = B_after * r
            interest_per = interest
            B_after = B - paid
            B = B_after * (1 + r)
        else:
            interest = B * r
            interest_per = interest
            B = B * (1 + r) - paid
            B_after = B
    ipmt = -interest_per
    if want_principal:
        return safe_number(pmt - ipmt)
    return safe_number(ipmt)

register("IPMT")(lambda a, c: _ipmt_ppmt(a, False))
register("PPMT")(lambda a, c: _ipmt_ppmt(a, True))
