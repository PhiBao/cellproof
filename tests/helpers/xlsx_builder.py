"""Stdlib-only minimal .xlsx writer for tests (no openpyxl)."""
import io, zipfile
from xml.sax.saxutils import escape

def _col_row(ref):
    import re
    m = re.match(r"([A-Za-z]+)(\d+)", ref)
    col = 0
    for ch in m.group(1).upper():
        col = col * 26 + (ord(ch) - 64)
    return int(m.group(2)), col

def build_xlsx(sheets, defined_names=None, date1904=False, shared_formulas=None):
    """sheets: dict name -> list of cell dicts.

    Cell dict: {"ref": "A1", "value": 5} literal number
               {"ref": "A2", "text": "hi"} shared string
               {"ref": "B1", "bool": True}
               {"ref": "B2", "formula": "A1*2", "cached": 10}
               {"ref": "B3", "formula": "1/0", "cached_error": "#DIV/0!"}
               {"ref": "B4", "formula": "TEXT(...)", "cached_text": "..."}
    shared_formulas: list of {"sheet":..., "ref_range":..., "si":..., "origin_ref":..., "formula":...}
      followers given as cells with {"shared_si": 0} and cached values.
    Returns bytes.
    """
    defined_names = defined_names or []
    shared_formulas = shared_formulas or []
    sheet_names = list(sheets.keys())
    # collect shared strings
    shared = []
    shared_index = {}
    def intern(s):
        if s not in shared_index:
            shared_index[s] = len(shared)
            shared.append(s)
        return shared_index[s]
    # Pre-intern
    for name, cells in sheets.items():
        for c in cells:
            if "text" in c:
                intern(c["text"])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # [Content_Types].xml
        overrides = "".join(
            f'<Override PartName="/xl/worksheets/sheet{i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(len(sheet_names)))
        ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
              '<Default Extension="xml" ContentType="application/xml"/>'
              '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
              '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
              + ('<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>' if shared else '')
              + overrides + '</Types>')
        zf.writestr("[Content_Types].xml", ct)
        zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        # styles: one xf date (index 1) + default
        zf.writestr("xl/styles.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="1"><numFmt numFmtId="164" formatCode="yyyy-mm-dd"/></numFmts><cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/><xf numFmtId="164" fontId="0" fillId="0" borderId="0" applyNumberFormat="1"/></cellXfs><fonts count="1"><font/></fonts><fills count="1"><fill/></fills><borders count="1"><border/></borders></styleSheet>')
        if shared:
            sis = "".join(f"<si><t>{escape(s)}</t></si>" for s in shared)
            zf.writestr("xl/sharedStrings.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="{len(shared)}" uniqueCount="{len(shared)}">{sis}</sst>')
        # workbook
        datepr = ' date1904="1"' if date1904 else ''
        sheettags = "".join(f'<sheet name="{escape(n)}" sheetId="{i+1}" r:id="rId{i+1}"/>' for i, n in enumerate(sheet_names))
        dnxml = ""
        if defined_names:
            parts = []
            for dn in defined_names:
                local = f' localSheetId="{dn["local"]}"' if "local" in dn else ""
                parts.append(f'<definedName name="{escape(dn["name"])}"{local}>{escape(dn["refers"])}</definedName>')
            dnxml = "<definedNames>" + "".join(parts) + "</definedNames>"
        wbxml = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 f'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                 f'<workbookPr{datepr}/><sheets>{sheettags}</sheets>{dnxml}</workbook>')
        zf.writestr("xl/workbook.xml", wbxml)
        rels = "".join(f'<Relationship Id="rId{i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i+1}.xml"/>' for i in range(len(sheet_names)))
        # styles + sharedStrings rels ids after sheets (ids must be unique document-wide; use rId100+)
        extra = ""
        nid = len(sheet_names) + 1
        extra += f'<Relationship Id="rId{nid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        nid += 1
        if shared:
            extra += f'<Relationship Id="rId{nid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
        zf.writestr("xl/_rels/workbook.xml.rels", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}{extra}</Relationships>')
        # sheets
        shared_by_ref = {}
        for sf in shared_formulas:
            shared_by_ref[(sf["sheet"], sf["origin_ref"])] = sf
        for idx, name in enumerate(sheet_names):
            cells = sheets[name]
            # group by row
            rows = {}
            for c in cells:
                r, _col = _col_row(c["ref"])
                rows.setdefault(r, []).append(c)
            rowxml = []
            for r in sorted(rows):
                cxml = []
                for c in rows[r]:
                    ref = c["ref"]
                    s_attr = ' s="1"' if c.get("date") else ""
                    if "shared_si" in c:
                        f = f'<f t="shared" si="{c["shared_si"]}"/>'
                        if "cached" in c:
                            v = f'<v>{escape(str(c["cached"]))}</v>'
                            t = f' t="str"' if isinstance(c["cached"], str) else ''
                            cxml.append(f'<c r="{ref}"{t}{s_attr}>{f}{v}</c>')
                        else:
                            cxml.append(f'<c r="{ref}"{s_attr}>{f}</c>')
                        continue
                    if "formula" in c:
                        sf = shared_by_ref.get((name, ref))
                        if sf:
                            f = f'<f t="shared" ref="{sf["ref_range"]}" si="{sf["si"]}">{escape(c["formula"])}</f>'
                        else:
                            f = f'<f>{escape(c["formula"])}</f>'
                        if "cached_error" in c:
                            cxml.append(f'<c r="{ref}" t="e"{s_attr}>{f}<v>{escape(c["cached_error"])}</v></c>')
                        elif "cached_text" in c:
                            cxml.append(f'<c r="{ref}" t="str"{s_attr}>{f}<v>{escape(c["cached_text"])}</v></c>')
                        elif "cached" in c:
                            if isinstance(c["cached"], bool):
                                cxml.append(f'<c r="{ref}" t="b"{s_attr}>{f}<v>{1 if c["cached"] else 0}</v></c>')
                            else:
                                cxml.append(f'<c r="{ref}"{s_attr}>{f}<v>{escape(str(c["cached"]))}</v></c>')
                        else:
                            cxml.append(f'<c r="{ref}"{s_attr}>{f}</c>')
                        continue
                    if "text" in c:
                        cxml.append(f'<c r="{ref}" t="s"{s_attr}><v>{intern(c["text"])}</v></c>')
                    elif "bool" in c:
                        cxml.append(f'<c r="{ref}" t="b"{s_attr}><v>{1 if c["bool"] else 0}</v></c>')
                    elif "error" in c:
                        cxml.append(f'<c r="{ref}" t="e"{s_attr}><v>{escape(c["error"])}</v></c>')
                    elif "value" in c:
                        cxml.append(f'<c r="{ref}"{s_attr}><v>{escape(str(c["value"]))}</v></c>')
                    else:
                        cxml.append(f'<c r="{ref}"{s_attr}/>')
                rowxml.append(f'<row r="{r}">{"".join(cxml)}</row>')
            sheetxml = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                        f'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{"".join(rowxml)}</sheetData></worksheet>')
            zf.writestr(f"xl/worksheets/sheet{idx+1}.xml", sheetxml)
    return buf.getvalue()

def write_xlsx(path, sheets, **kw):
    data = build_xlsx(sheets, **kw)
    with open(path, "wb") as f:
        f.write(data)
    return path
