"""Lookup & reference functions (ARCHITECTURE §7.2). CHOOSE handled lazily in evaluator."""
from . import register, scalar, is_range
from .math import _range_list
from ...model import Value, Kind
from ..values import to_number, to_text, compare, is_err

def _grid(arg):
    if is_range(arg):
        return arg
    return None

def _approx_match_row(keys, lookup):
    """Excel approximate MATCH/VLOOKUP: largest key <= lookup (keys assumed ascending). Returns index or None."""
    best = None
    for i, k in enumerate(keys):
        if is_err(k): continue
        c = compare(k, lookup)
        if is_err(c): return None
        if c <= 0:
            best = i
        else:
            break
    return best

@register("VLOOKUP")
def _vlookup(args, ctx):
    if len(args) not in (3, 4): return Value.error("#VALUE!")
    key = scalar(args[0]) if args[0] is not None else Value.blank()
    if is_err(key): return key
    tbl = _grid(args[1])
    if tbl is None: return Value.error("#VALUE!")
    coln = to_number(scalar(args[2])) if args[2] is not None else None
    if is_err(coln): return coln
    col_idx = int(coln)
    if col_idx < 1 or col_idx > tbl.ncols: return Value.error("#REF!")
    approx = True
    if len(args) == 4 and args[3] is not None:
        b = scalar(args[3])
        if is_err(b): return b
        # range_lookup FALSE/0 -> exact
        if isinstance(b, Value) and b.kind is Kind.BOOL:
            approx = b.data
        else:
            n = to_number(b)
            if is_err(n): return n
            approx = (n != 0)
    keys = [row[0] for row in tbl.grid]
    if approx:
        idx = _approx_match_row(keys, key)
        if idx is None: return Value.error("#N/A")
    else:
        idx = None
        for i, k in enumerate(keys):
            if is_err(k): continue
            if compare(k, key) == 0:
                idx = i; break
        if idx is None: return Value.error("#N/A")
    return tbl.grid[idx][col_idx - 1]

@register("HLOOKUP")
def _hlookup(args, ctx):
    if len(args) not in (3, 4): return Value.error("#VALUE!")
    key = scalar(args[0]) if args[0] is not None else Value.blank()
    if is_err(key): return key
    tbl = _grid(args[1])
    if tbl is None: return Value.error("#N/A") if False else Value.error("#VALUE!")
    rown = to_number(scalar(args[2])) if args[2] is not None else None
    if is_err(rown): return rown
    row_idx = int(rown)
    if row_idx < 1 or row_idx > tbl.nrows: return Value.error("#REF!")
    approx = True
    if len(args) == 4 and args[3] is not None:
        b = scalar(args[3])
        if isinstance(b, Value) and b.kind is Kind.BOOL:
            approx = b.data
        else:
            n = to_number(b)
            if is_err(n): return n
            approx = (n != 0)
    keys = tbl.grid[0][:] if tbl.grid else []
    if approx:
        idx = _approx_match_row(keys, key)
        if idx is None: return Value.error("#N/A")
    else:
        idx = None
        for i, k in enumerate(keys):
            if compare(k, key) == 0:
                idx = i; break
        if idx is None: return Value.error("#N/A")
    return tbl.grid[row_idx - 1][idx]

@register("INDEX")
def _index(args, ctx):
    if len(args) not in (2, 3, 4): return Value.error("#VALUE!")
    tbl = _grid(args[0])
    if tbl is None:
        # INDEX(single value, ...)
        v = scalar(args[0]) if args[0] is not None else Value.blank()
        return v
    def argnum(i, default=None):
        if i >= len(args) or args[i] is None: return default
        n = to_number(scalar(args[i]))
        return n
    if len(args) == 2:
        # Could be row_num for 1D or (row) ... Excel INDEX(array,row,[col]): 2-arg treats as row for vertical / col for horizontal?
        n = argnum(1)
        if is_err(n): return n
        k = int(n)
        if tbl.nrows == 1 and tbl.ncols > 1:
            if k < 1 or k > tbl.ncols: return Value.error("#REF!")
            return tbl.grid[0][k - 1]
        if k < 1 or k > tbl.nrows: return Value.error("#REF!")
        if tbl.ncols == 1:
            return tbl.grid[k - 1][0]
        return Value.error("#REF!")  # ambiguous 2D needs col; Excel returns whole row (array) - scalar context #VALUE!
    rn = argnum(1)
    if is_err(rn): return rn
    cn = argnum(2, 0.0)
    if is_err(cn): return cn
    r, c = int(rn), int(cn)
    # Excel: row 0 / col 0 returns whole row/col (array). Scalar -> #VALUE! unless 1D.
    if r == 0 and c == 0:
        return Value.error("#VALUE!")
    if c == 0:
        if tbl.ncols == 1:
            if r < 1 or r > tbl.nrows: return Value.error("#REF!")
            return tbl.grid[r - 1][0]
        return Value.error("#VALUE!")
    if r == 0:
        if tbl.nrows == 1:
            if c < 1 or c > tbl.ncols: return Value.error("#REF!")
            return tbl.grid[0][c - 1]
        return Value.error("#VALUE!")
    if r < 1 or r > tbl.nrows or c < 1 or c > tbl.ncols:
        return Value.error("#REF!")
    return tbl.grid[r - 1][c - 1]

@register("MATCH")
def _match(args, ctx):
    if len(args) not in (2, 3): return Value.error("#VALUE!")
    key = scalar(args[0]) if args[0] is not None else Value.blank()
    if is_err(key): return key
    rng_v = args[1]
    if is_range(rng_v):
        keys = rng_v.flat()
    else:
        keys = [scalar(rng_v)] if rng_v is not None else []
    mtype = 1
    if len(args) == 3 and args[2] is not None:
        n = to_number(scalar(args[2]))
        if is_err(n): return n
        mtype = int(n)
    if mtype == 0:
        for i, k in enumerate(keys):
            if compare(k, key) == 0:
                return Value.number(float(i + 1))
        return Value.error("#N/A")
    if mtype == 1:
        idx = _approx_match_row(keys, key)
        if idx is None: return Value.error("#N/A")
        return Value.number(float(idx + 1))
    # -1: smallest >= key, descending
    best = None
    for i, k in enumerate(keys):
        c = compare(k, key)
        if not is_err(c) and c >= 0:
            best = i
        elif not is_err(c) and c < 0:
            break
    if best is None: return Value.error("#N/A")
    return Value.number(float(best + 1))

@register("XLOOKUP")
def _xlookup(args, ctx):
    # XLOOKUP(lookup, lookup_array, return_array, [if_not_found], [match_mode], [search_mode])
    if len(args) not in (3, 4, 5, 6): return Value.error("#VALUE!")
    key = scalar(args[0]) if args[0] is not None else Value.blank()
    if is_err(key): return key
    look = _range_list(args[1])
    ret = args[2]
    match_mode = 0
    if len(args) >= 5 and args[4] is not None:
        n = to_number(scalar(args[4]))
        if is_err(n): return n
        match_mode = int(n)
    search_mode = 1
    if len(args) >= 6 and args[5] is not None:
        n = to_number(scalar(args[5]))
        if is_err(n): return n
        search_mode = int(n)
    idx = None
    order = range(len(look)) if search_mode >= 0 else range(len(look) - 1, -1, -1)
    if match_mode == 0:
        for i in order:
            if compare(look[i], key) == 0:
                idx = i; break
    elif match_mode == 1:  # next larger
        best = None
        for i in range(len(look)):
            c = compare(look[i], key)
            if not is_err(c) and c >= 0:
                if best is None or compare(look[i], look[best]) < 0:
                    best = i
        idx = best
    elif match_mode == -1:  # next smaller
        best = None
        for i in range(len(look)):
            c = compare(look[i], key)
            if not is_err(c) and c <= 0:
                if best is None or compare(look[i], look[best]) > 0:
                    best = i
        idx = best
    elif match_mode == 2:  # wildcard
        kt = to_text(key)
        if is_err(kt): return kt
        from ..values import wildcard_match
        for i in order:
            t = to_text(look[i])
            if not is_err(t) and wildcard_match(kt, t):
                idx = i; break
    else:
        return Value.error("#VALUE!")
    if idx is None:
        if len(args) >= 4 and args[3] is not None:
            return args[3] if not is_range(args[3]) else scalar(args[3])
        return Value.error("#N/A")
    if is_range(ret):
        # return_array same length along search dimension; return cell at idx (scalar context: if return is 1-col row vector etc.)
        flat = ret.flat()
        # For vertical arrays flat index == row; for horizontal (1 row) also works.
        if idx < len(flat):
            return flat[idx]
        return Value.error("#VALUE!")
    lst = _range_list(ret)
    return lst[idx] if idx < len(lst) else Value.error("#VALUE!")

@register("LOOKUP")
def _lookup(args, ctx):
    # LOOKUP(lookup, lookup_vector, [result_vector]) or LOOKUP(lookup, array)
    if len(args) == 2:
        key = scalar(args[0]) if args[0] is not None else Value.blank()
        tbl = _grid(args[1])
        if tbl is None: return Value.error("#VALUE!")
        if tbl.nrows >= tbl.ncols:
            keys = [r[0] for r in tbl.grid]
            idx = _approx_match_row(keys, key)
            if idx is None: return Value.error("#N/A")
            return tbl.grid[idx][tbl.ncols - 1]
        keys = tbl.grid[0][:]
        idx = _approx_match_row(keys, key)
        if idx is None: return Value.error("#N/A")
        return tbl.grid[tbl.nrows - 1][idx]
    if len(args) == 3:
        key = scalar(args[0]) if args[0] is not None else Value.blank()
        if is_err(key): return key
        keys = _range_list(args[1])
        idx = _approx_match_row(keys, key)
        if idx is None: return Value.error("#N/A")
        res = _range_list(args[2])
        return res[idx] if idx < len(res) else Value.error("#VALUE!")
    return Value.error("#VALUE!")

@register("ROW")
def _row(args, ctx):
    if not args or args[0] is None:
        return Value.number(float(ctx.row))
    a = args[0]
    if is_range(a):
        return Value.number(float(a.r1))
    return Value.error("#VALUE!")

@register("COLUMN")
def _col(args, ctx):
    if not args or args[0] is None:
        return Value.number(float(ctx.col))
    a = args[0]
    if is_range(a):
        return Value.number(float(a.c1))
    return Value.error("#VALUE!")

@register("ROWS")
def _rows(args, ctx):
    if len(args) != 1: return Value.error("#VALUE!")
    a = args[0]
    if is_range(a): return Value.number(float(a.nrows))
    return Value.number(1.0)

@register("COLUMNS")
def _cols(args, ctx):
    if len(args) != 1: return Value.error("#VALUE!")
    a = args[0]
    if is_range(a): return Value.number(float(a.ncols))
    return Value.number(1.0)
