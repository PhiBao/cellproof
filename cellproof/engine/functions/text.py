"""Text functions (ARCHITECTURE §7.2) incl. documented TEXT format subset."""
import re, math
from . import register, scalar, is_range
from ...model import Value, Kind
from ..values import to_number, to_text, is_err, safe_number, serial_to_ymd, serial_parts, format_number_general

def _t(args, i=0, default=""):
    if i >= len(args) or args[i] is None:
        return default
    v = scalar(args[i])
    if is_err(v): return v
    return to_text(v)

def _n(args, i=0):
    if i >= len(args) or args[i] is None:
        return 0.0
    v = scalar(args[i])
    if is_err(v): return v
    return to_number(v)

@register("LEN")
def _len(args, ctx):
    if len(args) != 1: return Value.error("#VALUE!")
    t = _t(args)
    if is_err(t): return t
    return Value.number(float(len(t)))

@register("LEFT")
def _left(args, ctx):
    if len(args) not in (1, 2): return Value.error("#VALUE!")
    t = _t(args)
    if is_err(t): return t
    n = _n(args, 1) if len(args) == 2 else 1.0
    if is_err(n): return n
    n = int(n)
    if n < 0: return Value.error("#VALUE!")
    return Value.text(t[:n])

@register("RIGHT")
def _right(args, ctx):
    if len(args) not in (1, 2): return Value.error("#VALUE!")
    t = _t(args)
    if is_err(t): return t
    n = _n(args, 1) if len(args) == 2 else 1.0
    if is_err(n): return n
    n = int(n)
    if n < 0: return Value.error("#VALUE!")
    return Value.text(t[-n:] if n > 0 else "")

@register("MID")
def _mid(args, ctx):
    if len(args) != 3: return Value.error("#VALUE!")
    t = _t(args)
    if is_err(t): return t
    start, num = _n(args, 1), _n(args, 2)
    if is_err(start): return start
    if is_err(num): return num
    start, num = int(start), int(num)
    if start < 1 or num < 0: return Value.error("#VALUE!")
    return Value.text(t[start - 1:start - 1 + num])

@register("UPPER")
def _upper(args, ctx):
    t = _t(args)
    return t if is_err(t) else Value.text(t.upper())

@register("LOWER")
def _lower(args, ctx):
    t = _t(args)
    return t if is_err(t) else Value.text(t.lower())

@register("PROPER")
def _proper(args, ctx):
    t = _t(args)
    if is_err(t): return t
    return Value.text(re.sub(r"[A-Za-z]+", lambda m: m.group(0).capitalize(), t))

@register("TRIM")
def _trim(args, ctx):
    t = _t(args)
    if is_err(t): return t
    return Value.text(re.sub(r" +", " ", t).strip(" "))

@register("CLEAN")
def _clean(args, ctx):
    t = _t(args)
    if is_err(t): return t
    return Value.text("".join(ch for ch in t if ord(ch) >= 32))

@register("EXACT")
def _exact(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    a, b = _t(args, 0), _t(args, 1)
    if is_err(a): return a
    if is_err(b): return b
    return Value.bool(a == b)

@register("FIND")
def _find(args, ctx):
    return _find_impl(args, case_sensitive=True)

@register("SEARCH")
def _search(args, ctx):
    return _find_impl(args, case_sensitive=False)

def _find_impl(args, case_sensitive):
    if len(args) not in (2, 3): return Value.error("#VALUE!")
    needle, hay = _t(args, 0), _t(args, 1)
    if is_err(needle): return needle
    if is_err(hay): return hay
    start = 1
    if len(args) == 3:
        s = _n(args, 2)
        if is_err(s): return s
        start = int(s)
    if start < 1: return Value.error("#VALUE!")
    n, h = (needle, hay) if case_sensitive else (needle.upper(), hay.upper())
    # SEARCH supports wildcards * ? in Excel; FIND does not. Implement SEARCH wildcards.
    if not case_sensitive and ("*" in needle or "?" in needle):
        rx = ""
        for ch in needle:
            if ch == "*": rx += ".*"
            elif ch == "?": rx += "."
            elif ch == "~": rx += "~"
            else: rx += re.escape(ch)
        # ~ handling simplified: ~* literal handled by escape above imperfectly; acceptable.
        m = re.search(rx, hay[start - 1:], re.I | re.S)
        if not m: return Value.error("#VALUE!")
        return Value.number(float(start + m.start()))
    idx = h.find(n, start - 1)
    if idx < 0: return Value.error("#VALUE!")
    return Value.number(float(idx + 1))

@register("SUBSTITUTE")
def _subst(args, ctx):
    if len(args) not in (3, 4): return Value.error("#VALUE!")
    t, old, new = _t(args, 0), _t(args, 1), _t(args, 2)
    if is_err(t): return t
    if is_err(old): return old
    if is_err(new): return new
    if old == "":
        return Value.text(t)
    if len(args) == 4:
        inst = _n(args, 3)
        if is_err(inst): return inst
        inst = int(inst)
        if inst < 1: return Value.error("#VALUE!")
        # replace only nth occurrence
        pos = -1; start = 0
        for _ in range(inst):
            pos = t.find(old, start)
            if pos < 0: return Value.text(t)
            start = pos + len(old)
        return Value.text(t[:pos] + new + t[pos + len(old):])
    return Value.text(t.replace(old, new))

@register("REPLACE")
def _replace(args, ctx):
    if len(args) != 4: return Value.error("#VALUE!")
    t = _t(args, 0)
    if is_err(t): return t
    start, num, new = _n(args, 1), _n(args, 2), _t(args, 3)
    if is_err(start): return start
    if is_err(num): return num
    if is_err(new): return new
    start, num = int(start), int(num)
    if start < 1 or num < 0: return Value.error("#VALUE!")
    return Value.text(t[:start - 1] + new + t[start - 1 + num:])

@register("REPT")
def _rept(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    t = _t(args, 0)
    if is_err(t): return t
    n = _n(args, 1)
    if is_err(n): return n
    n = int(n)
    if n < 0: return Value.error("#VALUE!")
    if len(t) * n > 32767:
        return Value.error("#VALUE!")
    return Value.text(t * n)

@register("CHAR")
def _char(args, ctx):
    n = _num1(args)
    if is_err(n): return n
    n = int(n)
    if n < 1 or n > 65535: return Value.error("#VALUE!")
    return Value.text(chr(n))

@register("CODE")
def _code(args, ctx):
    t = _t(args)
    if is_err(t): return t
    if t == "": return Value.error("#VALUE!")
    return Value.number(float(ord(t[0])))

def _num1(args):
    if len(args) != 1: return Value.error("#VALUE!")
    v = scalar(args[0]) if args[0] is not None else Value.blank()
    if is_err(v): return v
    return to_number(v)

@register("CONCATENATE")
def _concat(args, ctx):
    parts = []
    for a in args:
        if a is None:
            parts.append("")
        elif is_range(a):
            for v in a.flat():
                if is_err(v): return v
                parts.append(to_text(Value.text(v.data) if isinstance(v, Value) and v.kind is Kind.TEXT else v) if not isinstance(v, Value) else to_text(v))
                if is_err(parts[-1]): return parts[-1]
        else:
            v = scalar(a)
            if is_err(v): return v
            parts.append(to_text(v))
    return Value.text("".join(parts))

@register("CONCAT")
def _concat2(args, ctx):
    return _concat(args, ctx)

@register("TEXTJOIN")
def _textjoin(args, ctx):
    if len(args) < 3: return Value.error("#VALUE!")
    delim = _t(args, 0)
    if is_err(delim): return delim
    ign = scalar(args[1]) if args[1] is not None else Value.bool(False)
    if is_err(ign): return ign
    from ..values import to_bool as _tb
    ignore_empty = _tb(ign)
    if is_err(ignore_empty): return ignore_empty
    parts = []
    for a in args[2:]:
        if is_range(a):
            vals = a.flat()
        else:
            vals = [scalar(a) if a is not None else Value.blank()]
        for v in vals:
            if is_err(v): return v
            t = to_text(v)
            if ignore_empty and t == "":
                continue
            parts.append(t)
    return Value.text(delim.join(parts))

@register("VALUE")
def _value(args, ctx):
    t = _t(args)
    if is_err(t): return t
    from .date import parse_datetime_value
    from ..values import _parse_number_text
    n = _parse_number_text(t)
    if n is not None:
        return Value.number(float(n))
    serial = parse_datetime_value(t)
    if serial is not None:
        return Value.number(float(serial))
    return Value.error("#VALUE!")

# --- TEXT formatting subset (documented in docs/SUPPORTED.md) ---
MONTHS_F = ["January","February","March","April","May","June","July","August","September","October","November","December"]
MONTHS_S = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
DAYS_F = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]

def _format_date_section(fmt, serial, system):
    y, mo, d, h, mi, sec = serial_parts(serial, system)
    ampm = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    # Token replacement longest first, respecting quoted literals and backslash escapes.
    out = []
    i = 0
    # Determine minute slots: 'm' immediately after h token or before ':' + s is minutes.
    while i < len(fmt):
        if fmt[i] == '"':
            j = fmt.find('"', i + 1)
            if j < 0: j = len(fmt) - 1
            out.append(fmt[i + 1:j]); i = j + 1; continue
        if fmt[i] == "\\" and i + 1 < len(fmt):
            out.append(fmt[i + 1]); i += 2; continue
        low = fmt[i:].lower()
        if low.startswith("am/pm"):
            out.append(ampm); i += 5; continue
        if low.startswith("a/p"):
            out.append(ampm[0]); i += 3; continue
        if low.startswith("yyyy"):
            out.append(f"{y:04d}"); i += 4; continue
        if low.startswith("yy"):
            out.append(f"{y % 100:02d}"); i += 2; continue
        if low.startswith("mmmm"):
            out.append(MONTHS_F[mo - 1] if 1 <= mo <= 12 else ""); i += 4; continue
        if low.startswith("mmm"):
            out.append(MONTHS_S[mo - 1] if 1 <= mo <= 12 else ""); i += 3; continue
        if low.startswith("mm"):
            # minute if preceded by h: in output logic - check raw fmt before i for h/: pattern
            before = fmt[max(0, i - 3):i].lower()
            is_min = ("h" in before) or (fmt[i:i+2].lower() == "mm" and i > 0 and fmt[i-1] == ":")
            # also m before :ss is minutes
            after = fmt[i + 2:i + 4].lower()
            if after.startswith(":s"):
                is_min = True
            out.append(f"{mi:02d}" if is_min else f"{mo:02d}"); i += 2; continue
        if low.startswith("dd"):
            out.append(f"{d:02d}"); i += 2; continue
        if low.startswith("hh"):
            use12 = "am/pm" in fmt.lower() or "a/p" in fmt.lower()
            out.append(f"{(h12 if use12 else h):02d}"); i += 2; continue
        if low.startswith("ss"):
            out.append(f"{sec:02d}"); i += 2; continue
        ch = low[0]
        if ch == "m":
            before = fmt[max(0, i - 3):i].lower()
            is_min = ("h" in before) or (i > 0 and fmt[i - 1] == ":") or fmt[i + 1:i + 2] == ":"
            out.append(str(mi) if is_min else str(mo)); i += 1; continue
        if ch == "d":
            out.append(str(d)); i += 1; continue
        if ch == "h":
            use12 = "am/pm" in fmt.lower() or "a/p" in fmt.lower()
            out.append(str(h12 if use12 else h)); i += 1; continue
        if ch == "s":
            out.append(str(sec)); i += 1; continue
        out.append(fmt[i]); i += 1
    return "".join(out)

def _format_number_section(fmt, num):
    # Handle quoted literals: extract and reinsert placeholders.
    literals = []
    work = ""
    i = 0
    while i < len(fmt):
        if fmt[i] == '"':
            j = fmt.find('"', i + 1)
            if j < 0: j = len(fmt)
            literals.append(fmt[i + 1:j]); work += f"\x00{len(literals)-1}\x00"; i = j + 1; continue
        if fmt[i] == "\\" and i + 1 < len(fmt):
            literals.append(fmt[i + 1]); work += f"\x00{len(literals)-1}\x00"; i += 2; continue
        work += fmt[i]; i += 1
    percent = "%" in work
    val = num * 100 if percent else num
    # decimals
    m = re.search(r"\.(0+|#+)", work)
    decimals = len(m.group(1)) if m else 0
    # integer pattern
    int_m = re.search(r"[0#,\$]+(?:\.[0#]*)?", work)
    use_grouping = "," in work
    core = f"{abs(val):,.10f}" if decimals else f"{abs(val):,.0f}"
    if not use_grouping:
        core = core.replace(",", "")
    # rounding to decimals via format then strip?
    if decimals:
        core = f"{abs(val):,.{decimals}f}" if use_grouping else f"{abs(val):.{decimals}f}"
    # integer zero padding: count leading 0s in pattern before dot
    if int_m:
        pat = int_m.group(0).split(".")[0].replace(",", "").replace("$", "")
        zeros = pat.count("0")
        intpart = core.split(".")[0].replace(",", "")
        if len(intpart) < zeros:
            intpart = "0" * (zeros - len(intpart)) + intpart
        if use_grouping:
            # regroup
            neg = "-" if val < 0 else ""
            intpart = f"{int(intpart):,}" if intpart.isdigit() else intpart
        core = intpart + (core[len(core.split(".")[0].replace(",", "")):] if "." in core else "")
        if decimals:
            frac = f"{abs(val):.{decimals}f}".split(".")[1]
            core = intpart + "." + frac
    prefix = "$" if "$" in work else ""
    suffix = "%" if percent else ""
    # Literal text outside number pattern (non-quoted chars like spaces, -, /) simplified: keep prefix $ and suffix %
    result = prefix + core + suffix
    for idx, lit in enumerate(literals):
        result = result.replace(f"\x00{idx}\x00", lit)
    return result

def excel_text_format(value, fmt, system=1900):
    sections = fmt.split(";")
    # Date detection on whole format
    low = fmt.lower()
    clean = re.sub(r'"[^"]*"', "", low)
    is_date = ("y" in clean or "d" in clean or ("m" in clean and ("/" in clean or "-" in clean or ":" in clean or "h" in clean)) or ("h" in clean and ":" in clean))
    if is_date:
        # pick section by sign like numeric (first section for >=0)
        sec = sections[0]
        return _format_date_section(sec, value, system)
    if len(sections) == 1:
        sec = sections[0]
        if value < 0:
            return "-" + _format_number_section(sec, abs(value)) if not sec.startswith("-") else _format_number_section(sec, value)
        return _format_number_section(sec, value)
    if value > 0:
        return _format_number_section(sections[0], value)
    if value < 0:
        s = sections[1] if len(sections) > 1 else "-0"
        if "(" in s and ")" in s:
            return _format_number_section(s.replace("(", "").replace(")", ""), abs(value)).join(["(", ")"]) if False else "(" + _format_number_section(s.replace("(", "").replace(")", ""), abs(value)) + ")"
        return _format_number_section(s, abs(value)) if not s.startswith("-") else _format_number_section(s, value)
    # zero
    if len(sections) >= 3:
        return _format_number_section(sections[2], 0.0)
    return _format_number_section(sections[0], 0.0)

@register("TEXT")
def _text(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    v = scalar(args[0]) if args[0] is not None else Value.blank()
    if is_err(v): return v
    fmt = _t(args, 1)
    if is_err(fmt): return fmt
    n = to_number(v)
    if is_err(n): return n
    system = ctx.engine.wb.date_system if ctx is not None and hasattr(ctx, "engine") else 1900
    if fmt == "" :
        return Value.text(format_number_general(n))
    try:
        return Value.text(excel_text_format(n, fmt, system))
    except Exception:
        return Value.error("#VALUE!")
