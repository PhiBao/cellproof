"""Date/time functions (ARCHITECTURE §7.2). TODAY/NOW volatile in evaluator."""
import re, math
from datetime import date, timedelta
from . import register, scalar
from ...model import Value, Kind
from ..values import to_number, to_text, is_err, safe_number, serial_to_ymd, ymd_to_serial, serial_parts

def _system(ctx):
    try:
        return ctx.engine.wb.date_system
    except Exception:
        return 1900

def _serial_arg(args, i, ctx):
    if i >= len(args) or args[i] is None:
        return 0.0
    v = scalar(args[i])
    if is_err(v): return v
    n = to_number(v)
    if is_err(n):
        # Try date text
        t = to_text(v) if not is_err(to_text(v)) else None
        if t is not None:
            s = parse_datetime_value(t, _system(ctx))
            if s is not None:
                return float(s)
        return n
    return float(n)

MONTH_NAMES = {m.lower(): i + 1 for i, m in enumerate(["January","February","March","April","May","June","July","August","September","October","November","December"])}
for _k, _v in list(MONTH_NAMES.items()):
    MONTH_NAMES[_k[:3]] = _v

def parse_datetime_value(text, system=1900):
    """Parse common date/time text to Excel serial. Returns float or None."""
    s = str(text).strip()
    if not s:
        return None
    # Time only h:mm:ss AM/PM
    m = re.fullmatch(r"(\d{1,2}):(\d{2})(?::(\d{2}(?:\.\d+)?))?\s*([AaPp][Mm])?", s)
    if m and (":" in s):
        h, mi = int(m.group(1)), int(m.group(2))
        sec = float(m.group(3)) if m.group(3) else 0.0
        ap = (m.group(4) or "").upper()
        if ap == "PM" and h < 12: h += 12
        if ap == "AM" and h == 12: h = 0
        return (h * 3600 + mi * 60 + sec) / 86400.0
    date_part, time_frac = s, 0.0
    # Split trailing time
    m = re.search(r"\s+(\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?\s*(?:[AaPp][Mm])?)$", s)
    if m:
        tserial = parse_datetime_value(m.group(1), system)
        if tserial is not None:
            date_part = s[:m.start()].strip()
            time_frac = tserial
    y = mo = d = None
    m = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", date_part)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    else:
        m = re.fullmatch(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4}|\d{2})", date_part)
        if m:
            mo, d, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if y < 100: y += 2000 if y < 30 else 1900
        else:
            m = re.fullmatch(r"(\d{1,2})[- ]([A-Za-z]+)[- ](\d{4}|\d{2})", date_part)
            if m and m.group(2).lower() in MONTH_NAMES:
                d, mo, y = int(m.group(1)), MONTH_NAMES[m.group(2).lower()], int(m.group(3))
                if y < 100: y += 2000 if y < 30 else 1900
            else:
                m = re.fullmatch(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4}|\d{2})", date_part)
                if m and m.group(1).lower() in MONTH_NAMES:
                    mo, d, y = MONTH_NAMES[m.group(1).lower()], int(m.group(2)), int(m.group(3))
                    if y < 100: y += 2000 if y < 30 else 1900
                else:
                    return None
    try:
        serial = ymd_to_serial(y, mo, d, system)
    except Exception:
        return None
    if serial is None:
        return None
    return serial + time_frac

@register("DATE")
def _date(args, ctx):
    if len(args) != 3: return Value.error("#VALUE!")
    def num(i):
        v = scalar(args[i]) if args[i] is not None else Value.blank()
        if is_err(v): return v
        return to_number(v)
    y, mo, d = num(0), num(1), num(2)
    for v in (y, mo, d):
        if is_err(v): return v
    y, mo, d = int(y), int(mo), int(d)
    # Excel: year 0..1899 adds 1900; month/day overflow rolls over.
    if 0 <= y <= 1899:
        y += 1900
    # Normalize month overflow
    total_m = y * 12 + (mo - 1)
    ny, nm = divmod(total_m, 12)
    nm += 1
    try:
        base_serial = ymd_to_serial(ny, nm, 1, _system(ctx))
        if base_serial is None: return Value.error("#NUM!")
        serial = base_serial + (d - 1)
        # Fake Feb29 1900: DATE(1900,2,29) -> 60 handled by ymd when d==29,m==2? Our overflow path: Mar1 base - ... DATE(1900,2,29) should be 60. Handle:
        if (y, mo, d) == (1900, 2, 29):
            serial = 60.0
        if serial < 0:
            return Value.error("#NUM!")
        return safe_number(serial)
    except Exception:
        return Value.error("#NUM!")

@register("DATEVALUE")
def _datevalue(args, ctx):
    t = to_text(scalar(args[0])) if args and args[0] is not None else ""
    if is_err(t): return t
    s = parse_datetime_value(t, _system(ctx))
    if s is None: return Value.error("#VALUE!")
    return safe_number(float(int(math.floor(s))))

@register("TIMEVALUE")
def _timevalue(args, ctx):
    t = to_text(scalar(args[0])) if args and args[0] is not None else ""
    if is_err(t): return t
    s = parse_datetime_value(t, _system(ctx))
    if s is None: return Value.error("#VALUE!")
    return safe_number(s - math.floor(s))

def _part(args, ctx, idx):
    s = _serial_arg(args, 0, ctx)
    if is_err(s): return s
    y, mo, d, h, mi, sec = serial_parts(s, _system(ctx))
    return Value.number(float([y, mo, d, h, mi, sec][idx]))

register("YEAR")(lambda a, c: _part(a, c, 0))
register("MONTH")(lambda a, c: _part(a, c, 1))
register("DAY")(lambda a, c: _part(a, c, 2))
register("HOUR")(lambda a, c: _part(a, c, 3))
register("MINUTE")(lambda a, c: _part(a, c, 4))
register("SECOND")(lambda a, c: _part(a, c, 5))

@register("TIME")
def _time(args, ctx):
    if len(args) != 3: return Value.error("#VALUE!")
    vals = []
    for i in range(3):
        v = scalar(args[i]) if args[i] is not None else Value.blank()
        if is_err(v): return v
        n = to_number(v)
        if is_err(n): return n
        vals.append(int(n))
    h, mi, sec = vals
    total = h * 3600 + mi * 60 + sec
    # Excel TIME wraps days: excess days discarded in time fraction? TIME(27,..) -> 3 AM next... serial = fraction of total days modulo 1? Excel TIME(24,0,0)=0. Use modulo day.
    frac = (total % 86400) / 86400.0
    return safe_number(frac)

def _ymd(serial, system):
    y, m, d = serial_to_ymd(serial, system)
    # serial 60 fake: treat as Mar 1 1900 minus 1? For weekday Jan1 1900 was Monday in Excel's broken reckoning (serial1 weekday Mon?). Excel WEEKDAY(1)=1 (Sunday)?? Excel 1900 system: Jan1 1900 displayed weekday Sunday (bug). Python date(1900,1,1) is Monday. Caller adjusts for 1900 system pre Mar1900: Excel weekday = python weekday +1 (shift) for serials <61. Handle in WEEKDAY via serial arithmetic instead.
    try:
        return date(y, m, d)
    except Exception:
        # fake Feb29 -> Mar1 for weekday purposes (Excel: Feb29 1900 weekday Wednesday; Mar1 1900 Thursday)
        return date(1900, 2, 28) + timedelta(days=1)

@register("WEEKDAY")
def _weekday(args, ctx):
    if len(args) not in (1, 2): return Value.error("#VALUE!")
    s = _serial_arg(args, 0, ctx)
    if is_err(s): return s
    rtype = 1
    if len(args) == 2 and args[1] is not None:
        n = to_number(scalar(args[1]))
        if is_err(n): return n
        rtype = int(n)
    system = _system(ctx)
    if system == 1900:
        # Excel 1900 calendar: serial 1 is Sunday (bug), fake Feb-29 at 60
        # absorbs the shift from serial 61 on, so one formula fits all serials.
        sun0 = (int(math.floor(s)) - 1) % 7  # Sun=0..Sat=6
        mon0 = (sun0 + 6) % 7  # Mon=0..Sun=6
        if rtype == 1:
            return Value.number(float(sun0 + 1))
        if rtype == 2:
            return Value.number(float(mon0 + 1))
        if rtype == 3:
            return Value.number(float(mon0))
        if 11 <= rtype <= 17:
            start = rtype - 11
            return Value.number(float((mon0 - start) % 7 + 1))
        return Value.error("#NUM!")
    dt = _ymd(s, system)
    if rtype == 1:  # Sun=1..Sat=7
        return Value.number(float((dt.weekday() + 1) % 7 + 1))
    if rtype == 2:  # Mon=1..Sun=7
        return Value.number(float(dt.weekday() + 1))
    if rtype == 3:  # Mon=0..Sun=6
        return Value.number(float(dt.weekday()))
    if 11 <= rtype <= 17:
        start = rtype - 11
        return Value.number(float((dt.weekday() - start) % 7 + 1))
    return Value.error("#NUM!")

def _days_in_month(y, m):
    if m == 12:
        nxt = date(y + 1, 1, 1)
    else:
        nxt = date(y, m + 1, 1)
    return (nxt - date(y, m, 1)).days

@register("EDATE")
def _edate(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    s = _serial_arg(args, 0, ctx)
    if is_err(s): return s
    months = to_number(scalar(args[1])) if args[1] is not None else 0.0
    if is_err(months): return months
    y, mo, d, hh, mi, sec = serial_parts(s, _system(ctx))
    frac = s - math.floor(s)
    total = y * 12 + (mo - 1) + int(months)
    ny, nm0 = divmod(total, 12)
    nm = nm0 + 1
    eff_d = min(d, _days_in_month(ny, nm)) if not (y == 1900 and mo == 2 and d == 29) else min(29, _days_in_month(ny, nm))
    try:
        serial = ymd_to_serial(ny, nm, eff_d, _system(ctx))
    except Exception:
        return Value.error("#NUM!")
    if serial is None: return Value.error("#NUM!")
    return safe_number(serial + frac)

@register("EOMONTH")
def _eomonth(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    s = _serial_arg(args, 0, ctx)
    if is_err(s): return s
    months = to_number(scalar(args[1])) if args[1] is not None else 0.0
    if is_err(months): return months
    y, mo, d, hh, mi, sec = serial_parts(s, _system(ctx))
    total = y * 12 + (mo - 1) + int(months)
    ny, nm0 = divmod(total, 12)
    nm = nm0 + 1
    last = _days_in_month(ny, nm)
    try:
        serial = ymd_to_serial(ny, nm, last, _system(ctx))
    except Exception:
        return Value.error("#NUM!")
    frac = s - math.floor(s)
    return safe_number(serial + frac)

def _is_workday(dt, holidays):
    return dt.weekday() < 5 and dt not in holidays

def _holiday_set(args_from, ctx):
    s = set()
    for a in args_from:
        if a is None: continue
        if hasattr(a, "flat"):
            vals = a.flat()
        else:
            vals = [scalar(a)]
        for v in vals:
            n = to_number(v)
            if is_err(n): continue
            s.add(_ymd(float(n), _system(ctx)))
    return s

@register("NETWORKDAYS")
def _networkdays(args, ctx):
    if len(args) not in (2, 3): return Value.error("#VALUE!")
    a, b = _serial_arg(args, 0, ctx), _serial_arg(args, 1, ctx)
    if is_err(a): return a
    if is_err(b): return b
    da, db = _ymd(a, _system(ctx)), _ymd(b, _system(ctx))
    hol = _holiday_set(args[2:], ctx)
    if da > db:
        da, db = db, da
        sign = -1
    else:
        sign = 1
    total = (db - da).days + 1
    if total > 366000:
        return Value.error("#NUM!")
    count = 0
    cur = da
    # Fast weeks then remainder (holidays complicate; iterate days bounded)
    while cur <= db:
        if cur.weekday() < 5 and cur not in hol:
            count += 1
        cur += timedelta(days=1)
    return Value.number(float(sign * count))

@register("WORKDAY")
def _workday(args, ctx):
    if len(args) not in (2, 3): return Value.error("#VALUE!")
    s = _serial_arg(args, 0, ctx)
    if is_err(s): return s
    days = to_number(scalar(args[1])) if args[1] is not None else 0.0
    if is_err(days): return days
    days = int(days)
    hol = _holiday_set(args[2:], ctx)
    cur = _ymd(s, _system(ctx))
    frac = s - math.floor(s)
    if days == 0:
        # Excel returns start even if weekend/holiday? WORKDAY with 0 returns start date as-is (documented behavior: returns start). Keep.
        return safe_number(s)
    step = 1 if days > 0 else -1
    remaining = abs(days)
    guard = 0
    while remaining > 0:
        cur += timedelta(days=step)
        guard += 1
        if guard > 732000:
            return Value.error("#NUM!")
        if cur.weekday() < 5 and cur not in hol:
            remaining -= 1
    serial = ymd_to_serial(cur.year, cur.month, cur.day, _system(ctx))
    if serial is None: return Value.error("#NUM!")
    return safe_number(serial + frac)

@register("WEEKNUM")
def _weeknum(args, ctx):
    if len(args) not in (1, 2): return Value.error("#VALUE!")
    s = _serial_arg(args, 0, ctx)
    if is_err(s): return s
    rtype = 1
    if len(args) == 2 and args[1] is not None:
        n = to_number(scalar(args[1]))
        if is_err(n): return n
        rtype = int(n)
    dt = _ymd(s, _system(ctx))
    if rtype == 21:
        return Value.number(float(dt.isocalendar()[1]))
    if rtype == 1:
        # Excel type 1: week 1 contains Jan 1; weeks run Sunday-Saturday.
        jan1 = date(dt.year, 1, 1)
        # Sunday on/before Jan1 (Python Mon0: sun offset = (jan1.weekday()+1)%7 days back)
        start_offset = (jan1.weekday() + 1) % 7
        week1_start = jan1 - timedelta(days=start_offset)
        wk = (dt - week1_start).days // 7 + 1
        return Value.number(float(wk))
    if rtype == 2:
        jan1 = date(dt.year, 1, 1)
        week1_start = jan1 - timedelta(days=jan1.weekday())
        wk = (dt - week1_start).days // 7 + 1
        return Value.number(float(wk))
    return Value.error("#NUM!")

@register("DAYS")
def _days(args, ctx):
    if len(args) != 2: return Value.error("#VALUE!")
    a, b = _serial_arg(args, 0, ctx), _serial_arg(args, 1, ctx)
    if is_err(a): return a
    if is_err(b): return b
    return safe_number(float(int(math.floor(a)) - int(math.floor(b))))

@register("DATEDIF")
def _datedif(args, ctx):
    if len(args) != 3: return Value.error("#VALUE!")
    a, b = _serial_arg(args, 0, ctx), _serial_arg(args, 1, ctx)
    if is_err(a): return a
    if is_err(b): return b
    unit_v = scalar(args[2])
    if is_err(unit_v): return unit_v
    unit = to_text(unit_v).upper()
    da, db = _ymd(a, _system(ctx)), _ymd(b, _system(ctx))
    if db < da:
        return Value.error("#NUM!")
    if unit == "D":
        return Value.number(float((db - da).days))
    if unit == "Y":
        years = db.year - da.year
        if (db.month, db.day) < (da.month, da.day):
            years -= 1
        return Value.number(float(years))
    if unit == "M":
        months = (db.year - da.year) * 12 + (db.month - da.month)
        if db.day < da.day:
            months -= 1
        return Value.number(float(months))
    if unit == "MD":
        # days ignoring months/years: if db.day >= da.day: db.day-da.day else days in prior month + db.day - da.day
        if db.day >= da.day:
            return Value.number(float(db.day - da.day))
        prev_m = db.month - 1 or 12
        prev_y = db.year if db.month > 1 else db.year - 1
        return Value.number(float(_days_in_month(prev_y, prev_m) + db.day - da.day))
    if unit == "YM":
        months = (db.year - da.year) * 12 + (db.month - da.month)
        if db.day < da.day:
            months -= 1
        return Value.number(float(months % 12))
    if unit == "YD":
        # days ignoring years
        try:
            anniv = date(db.year, da.month, da.day)
        except ValueError:
            anniv = date(db.year - 1, da.month, da.day)
        if db < anniv:
            anniv = date(db.year - 1, da.month, da.day) if da.month != 2 or da.day != 29 else date(db.year - 1, 2, 28)
        return Value.number(float((db - anniv).days))
    return Value.error("#VALUE!")
