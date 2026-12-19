"""OOXML (.xlsx/.xlsm) reader. Never evaluates formulas."""
import re
import posixpath
from .archive import Archive
from .xmlparse import safe_parse, local, children, child, attr
from .refs import parse_cell_ref, format_ref, quote_sheet
from ..model import Workbook, Sheet, Cell, DefinedName, Value, Kind, Diagnostic
from ..errors import InputError

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"

DATE_BUILTIN = set(list(range(14, 23)) + list(range(27, 37)) + [45, 46, 47, 50, 57])

def _is_date_format(num_fmt_id, custom):
    try:
        fid = int(num_fmt_id)
    except Exception:
        return False
    if fid in DATE_BUILTIN:
        return True
    code = custom.get(fid, "")
    if not code:
        return False
    c = code.lower()
    # Strip quoted literals and escaped chars roughly
    c = re.sub(r'"[^"]*"', "", c)
    c = re.sub(r"\\.", "", c)
    # Date-like if contains y/d, or m with / - : h, or h:mm etc. Avoid pure numeric formats.
    if "y" in c or "d" in c:
        return True
    if ("m" in c and ("-" in c or "/" in c or ":" in c or "h" in c or "s" in c)):
        return True
    if "h" in c and ":" in c:
        return True
    return False

def _si_text(si):
    parts = []
    for el in si.iter():
        if local(el.tag) == "t":
            parts.append(el.text or "")
    return "".join(parts)

def _inline_text(is_el):
    if is_el is None:
        return ""
    parts = []
    for el in is_el.iter():
        if local(el.tag) == "t":
            parts.append(el.text or "")
    return "".join(parts)

def shift_formula(formula, drow, dcol):
    """Shift relative cell refs in formula text by (drow,dcol). Respects string literals."""
    if drow == 0 and dcol == 0:
        return formula
    out = []
    i = 0
    n = len(formula)
    in_str = False
    while i < n:
        ch = formula[i]
        if in_str:
            out.append(ch)
            if ch == '"':
                if i + 1 < n and formula[i + 1] == '"':
                    out.append('"')
                    i += 2
                    continue
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        # Try to match a cell ref at i: optional $, letters, optional $, digits
        # Must not be preceded by a letter/digit/underscore/dot (part of longer token) - check prev out char.
        m = re.match(r"(\$?)([A-Za-z]{1,3})(\$?)(\d{1,7})(?![0-9(])", formula[i:])
        if m and (i == 0 or not (formula[i - 1].isalnum() or formula[i - 1] in "_.$")):
            # Exclude if followed by '(' (function name like LOG10) handled by lookahead (?![0-9(]) partially; also exclude ':' handled? ranges: refs separated by ':' still match individually fine.
            # Exclude sheet names: if next char is '!' then this letters+digits is sheet name like Sheet1
            nxt = formula[i + m.end(): i + m.end() + 1]
            if nxt != "!":
                abs_c = bool(m.group(1))
                col_s = m.group(2)
                abs_r = bool(m.group(3))
                row_s = m.group(4)
                try:
                    from .refs import col_to_num, num_to_col
                    col = col_to_num(col_s)
                    row = int(row_s)
                    if not abs_c:
                        col += dcol
                    if not abs_r:
                        row += drow
                    if 1 <= col <= 16384 and 1 <= row <= 1048576:
                        out.append(f"{'$' if abs_c else ''}{num_to_col(col)}{'$' if abs_r else ''}{row}")
                        i += m.end()
                        continue
                except Exception:
                    pass
        out.append(ch)
        i += 1
    return "".join(out)

def read_workbook(path=None, data=None, source_path="", max_uncompressed=None):
    arch = Archive(path=path, data=data, **({"max_uncompressed": max_uncompressed} if max_uncompressed else {}))
    wb = Workbook(source_path=source_path or (path or ""))
    try:
        _read_into(arch, wb)
    finally:
        arch.close()
    # finalize counts
    total = 0
    formulas = 0
    for sh in wb.sheets:
        total += len(sh.cells)
        for c in sh.cells.values():
            if c.formula is not None:
                formulas += 1
    wb.total_cells = total
    wb.formula_count = formulas
    return wb

def _resolve_target(base_dir, target):
    # base_dir like "xl"
    if target.startswith("/"):
        return target.lstrip("/")
    if target.startswith("xl/"):
        return target
    joined = posixpath.normpath(posixpath.join(base_dir, target))
    return joined

def _read_into(arch, wb):
    if arch.has("xl/vbaProject.bin") or arch.has("vbaProject.bin"):
        wb.diagnostics.append(Diagnostic(None, None, "macro", "Workbook contains a VBA project (vbaProject.bin); macros are never executed"))
    wb_xml_bytes = arch.read_optional("xl/workbook.xml")
    if wb_xml_bytes is None:
        raise InputError("Invalid .xlsx: missing xl/workbook.xml")
    wb_root = safe_parse(wb_xml_bytes, "workbook.xml")
    # date1904
    for el in wb_root.iter():
        if local(el.tag) == "workbookPr":
            if (attr(el, "date1904") or "").lower() in ("1", "true"):
                wb.date_system = 1904
        if local(el.tag) == "externalReference":
            wb.diagnostics.append(Diagnostic(None, None, "external", "Workbook contains external links; external references are blocked"))
    # rels
    relmap = {}
    rel_bytes = arch.read_optional("xl/_rels/workbook.xml.rels")
    if rel_bytes is not None:
        rel_root = safe_parse(rel_bytes, "workbook rels")
        for rel in rel_root.iter():
            if local(rel.tag) == "Relationship":
                rid = attr(rel, "Id")
                target = attr(rel, "Target")
                if rid and target:
                    relmap[rid] = _resolve_target("xl", target)
    # shared strings
    shared = []
    ss_bytes = arch.read_optional("xl/sharedStrings.xml")
    if ss_bytes is not None:
        ss_root = safe_parse(ss_bytes, "sharedStrings.xml")
        for si in list(ss_root):
            if local(si.tag) == "si":
                shared.append(_si_text(si))
    # styles date flags
    date_flags = []  # index -> bool
    styles_bytes = arch.read_optional("xl/styles.xml")
    if styles_bytes is not None:
        styles_root = safe_parse(styles_bytes, "styles.xml")
        custom = {}
        for el in styles_root.iter():
            if local(el.tag) == "numFmt":
                try:
                    custom[int(attr(el, "numFmtId"))] = attr(el, "formatCode") or attr(el, "numFmtCode") or ""
                except Exception:
                    pass
        for el in styles_root.iter():
            if local(el.tag) == "cellXfs":
                for xf in list(el):
                    if local(xf.tag) == "xf":
                        date_flags.append(_is_date_format(attr(xf, "numFmtId") or "0", custom))
                break
    def is_date_style(s_attr):
        if s_attr is None:
            return False
        try:
            idx = int(s_attr)
        except Exception:
            return False
        return date_flags[idx] if 0 <= idx < len(date_flags) else False
    # sheets
    sheets_el = child(wb_root, "sheets")
    sheet_els = children(sheets_el, "sheet") if sheets_el is not None else []
    if not sheet_els:
        raise InputError("Invalid .xlsx: workbook has no sheets")
    RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    # defined names collected after sheets known (need sheet order for localSheetId)
    sheet_names_order = []
    for sh_el in sheet_els:
        name = attr(sh_el, "name") or ""
        state = attr(sh_el, "state") or ""
        rid = sh_el.attrib.get(RNS) or attr(sh_el, "id")
        target = relmap.get(rid, "")
        sheet_names_order.append(name)
        sheet = Sheet(name=name, hidden=(state not in ("", "visible")))
        wb.add_sheet(sheet)
        if not target or not arch.has(target):
            wb.diagnostics.append(Diagnostic(name, None, "reader", f"Sheet part not found for {name!r}"))
            continue
        data = arch.read(target)
        root = safe_parse(data, f"worksheet {name}")
        shared_map = {}  # si -> (origin_formula, origin_row, origin_col)
        for el in root.iter():
            if local(el.tag) != "row":
                continue
            for c_el in list(el):
                if local(c_el.tag) != "c":
                    continue
                r_attr = attr(c_el, "r")
                t_attr = attr(c_el, "t") or "n"
                s_attr = attr(c_el, "s")
                f_el = child(c_el, "f")
                v_el = child(c_el, "v")
                is_el = child(c_el, "is")
                # coords
                if r_attr:
                    try:
                        row, col, _, _ = parse_cell_ref(r_attr)
                    except Exception:
                        continue
                else:
                    # sequential fallback: use row attr + position
                    continue
                ref = format_ref(name, row, col)
                cell = Cell(sheet=name, row=row, col=col, ref=ref, is_date_format=is_date_style(s_attr))
                formula_text = None
                shared_si = None
                if f_el is not None:
                    ft = attr(f_el, "t")
                    ftext = (f_el.text or "").strip()
                    si = attr(f_el, "si")
                    if ft == "shared":
                        if ftext:
                            formula_text = ftext
                            if si is not None:
                                shared_map[si] = (ftext, row, col)
                        else:
                            if si is not None and si in shared_map:
                                oform, orow, ocol = shared_map[si]
                                formula_text = shift_formula(oform, row - orow, col - ocol)
                                cell.shared_formula = True
                                cell.shared_origin = (name, orow, ocol)
                            else:
                                formula_text = ""
                                cell.parse_error = "Shared formula origin not found"
                    elif ft in ("array", "dataTable"):
                        formula_text = ftext
                        cell.parse_error = f"Unsupported formula type: {ft}"
                    else:
                        formula_text = ftext
                    cell.formula = formula_text if formula_text is not None else ""
                    cell.literal_kind = "formula"
                # cached / literal
                raw_v = v_el.text if v_el is not None else None
                if cell.formula is not None:
                    cell.cached = _cached_from(t_attr, raw_v, is_el, shared)
                else:
                    if t_attr == "s":
                        cell.literal_kind = "s"
                        try:
                            idx = int(raw_v) if raw_v is not None else -1
                            cell.literal = shared[idx] if 0 <= idx < len(shared) else ""
                        except Exception:
                            cell.literal = ""
                    elif t_attr == "inlineStr":
                        cell.literal_kind = "inlineStr"
                        cell.literal = _inline_text(is_el)
                    elif t_attr == "str":
                        cell.literal_kind = "str"
                        cell.literal = raw_v or ""
                    elif t_attr == "b":
                        cell.literal_kind = "b"
                        cell.literal = raw_v
                    elif t_attr == "e":
                        cell.literal_kind = "e"
                        cell.literal = raw_v or ""
                    else:  # n
                        cell.literal_kind = "n" if raw_v is not None else "blank"
                        cell.literal = raw_v
                        if raw_v is None and is_el is None:
                            cell.literal_kind = "blank"
                sheet.cells[(row, col)] = cell
                sheet.max_row = max(sheet.max_row, row)
                sheet.max_col = max(sheet.max_col, col)
    # defined names
    dns_el = child(wb_root, "definedNames")
    if dns_el is not None:
        for dn in children(dns_el, "definedName"):
            nm = attr(dn, "name") or ""
            refers = (dn.text or "").strip()
            # skip built-in print titles etc starting with _xlnm
            if nm.startswith("_xlnm"):
                continue
            lsi = attr(dn, "localSheetId")
            local_sheet = None
            if lsi is not None:
                try:
                    local_sheet = sheet_names_order[int(lsi)]
                except Exception:
                    local_sheet = None
            if nm:
                wb.defined_names.append(DefinedName(name=nm, refers_to=refers, local_sheet=local_sheet))

def _cached_from(t_attr, raw_v, is_el, shared):
    if t_attr == "str":
        return Value.text(raw_v if raw_v is not None else "")
    if t_attr == "s":
        try:
            idx = int(raw_v) if raw_v is not None else -1
            return Value.text(shared[idx] if 0 <= idx < len(shared) else "")
        except Exception:
            return Value.text("")
    if t_attr == "inlineStr":
        return Value.text(_inline_text(is_el))
    if t_attr == "b":
        return Value.bool(raw_v in ("1", "true", "TRUE", True))
    if t_attr == "e":
        return Value.error(raw_v or "#VALUE!")
    # numeric (default n or missing t on formula)
    if raw_v is None:
        if is_el is not None:
            return Value.text(_inline_text(is_el))
        return None
    try:
        return Value.number(float(raw_v))
    except Exception:
        return Value.text(str(raw_v))
