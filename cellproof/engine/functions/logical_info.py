"""Logical and information functions (ARCHITECTURE §7.2). IF/IFS/IFERROR/IFNA/AND/OR/NOT handled in evaluator/__init__."""
from . import register, scalar
from ...model import Value, Kind
from ..values import is_err, to_number, to_bool, safe_number

register("XOR")(lambda args, ctx: _xor(args))

def _xor(args):
    vals = []
    from . import flatten
    for v, from_range in flatten(args):
        if is_err(v): return v
        if from_range and isinstance(v, Value) and v.kind not in (Kind.BOOL, Kind.NUMBER):
            continue
        if from_range and isinstance(v, Value) and v.kind is Kind.BLANK:
            continue
        b = to_bool(v)
        if is_err(b):
            if from_range: continue
            return b
        vals.append(b)
    if not vals: return Value.error("#VALUE!")
    return Value.bool(sum(1 for x in vals if x) % 2 == 1)

register("TRUE")(lambda a, c: Value.bool(True) if len(a) == 0 else Value.error("#VALUE!"))
register("FALSE")(lambda a, c: Value.bool(False) if len(a) == 0 else Value.error("#VALUE!"))
register("NA")(lambda a, c: Value.error("#N/A") if len(a) == 0 else Value.error("#VALUE!"))

def _one(args):
    if len(args) != 1: return Value.error("#VALUE!")
    return scalar(args[0]) if args[0] is not None else Value.blank()

@register("ISBLANK")
def _isblank(args, ctx):
    v = _one(args)
    if isinstance(v, Value) and v.kind is Kind.ERROR:
        return Value.bool(False)
    return Value.bool(isinstance(v, Value) and v.kind is Kind.BLANK)

def _is(kind_pred):
    def f(args, ctx):
        v = _one(args)
        if isinstance(v, Value) and isinstance(v, Value) and v.kind is Kind.ERROR:
            # ISERROR family handled below; generic IS* on error returns FALSE (Excel: ISNUMBER(#DIV/0!)=FALSE)
            return Value.bool(False)
        return Value.bool(kind_pred(v))
    return f

register("ISNUMBER")(_is(lambda v: isinstance(v, Value) and v.kind is Kind.NUMBER))
register("ISTEXT")(_is(lambda v: isinstance(v, Value) and v.kind is Kind.TEXT))
register("ISLOGICAL")(_is(lambda v: isinstance(v, Value) and v.kind is Kind.BOOL))
register("ISNONTEXT")(_is(lambda v: not (isinstance(v, Value) and v.kind is Kind.TEXT)))

@register("ISERROR")
def _iserror(args, ctx):
    v = _one(args)
    return Value.bool(isinstance(v, Value) and v.kind is Kind.ERROR)

@register("ISERR")
def _iserr(args, ctx):
    v = _one(args)
    return Value.bool(isinstance(v, Value) and v.kind is Kind.ERROR and v.data != "#N/A")

@register("ISNA")
def _isna(args, ctx):
    v = _one(args)
    return Value.bool(isinstance(v, Value) and v.kind is Kind.ERROR and v.data == "#N/A")

@register("N")
def _n(args, ctx):
    v = _one(args)
    if isinstance(v, Value) and v.kind is Kind.ERROR: return v
    if isinstance(v, Value) and v.kind is Kind.NUMBER: return v
    if isinstance(v, Value) and v.kind is Kind.BOOL: return Value.number(1.0 if v.data else 0.0)
    if isinstance(v, Value) and v.kind is Kind.BLANK: return Value.number(0.0)
    return Value.number(0.0)

@register("T")
def _t(args, ctx):
    v = _one(args)
    if isinstance(v, Value) and v.kind is Kind.TEXT: return v
    return Value.text("")

@register("TYPE")
def _type(args, ctx):
    v = _one(args)
    if isinstance(v, Value):
        if v.kind is Kind.NUMBER: return Value.number(1.0)
        if v.kind is Kind.TEXT: return Value.number(2.0)
        if v.kind is Kind.BOOL: return Value.number(4.0)
        if v.kind is Kind.ERROR: return Value.number(16.0)
        return Value.number(1.0)  # blank treated as number value 0 in TYPE? Excel TYPE("")=... blank ref -> 1. Keep 1.
    return Value.number(1.0)

@register("ERROR.TYPE")
def _error_type(args, ctx):
    v = _one(args)
    if not (isinstance(v, Value) and v.kind is Kind.ERROR):
        return Value.error("#N/A")
    codes = {"#NULL!": 1, "#DIV/0!": 2, "#VALUE!": 3, "#REF!": 4, "#NAME?": 5, "#NUM!": 6, "#N/A": 7}
    if v.data in codes:
        return Value.number(float(codes[v.data]))
    return Value.error("#N/A")
