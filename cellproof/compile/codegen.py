"""Compile dependency cones to standalone Python modules (DECISIONS D12)."""
from pathlib import Path
from ..model import Value, Kind, CompileResult, literal_value
from ..formula.ast import Num, Str, BoolLit, ErrLit, RefNode, RangeNode, NameNode, Unary, Binary, Percent, FuncCall, UnsupportedNode
from ..xlsx.refs import Ref as A1Ref, format_cell
from ..engine.graph import collect_refs, resolve_defined_name
from ..engine.evaluator import VOLATILE_FUNCS, BLOCKED_FUNCS, contains_volatile, contains_blocked

_RUNTIME_KEYS = None

def runtime_keys():
    """Function names available in the standalone runtime, parsed statically
    from the template source (no exec of any kind in product code)."""
    global _RUNTIME_KEYS
    if _RUNTIME_KEYS is None:
        import re
        src = Path(__file__).with_name("runtime_template.py").read_text(encoding="utf-8")
        keys = set(re.findall(r'@_reg\("([^"]+)"\)', src))
        keys |= set(re.findall(r'_FUNCS\["([^"]+)"\]', src))
        keys |= set(re.findall(r'\("([A-Z][A-Z0-9.]*)",\s*_math\.', src))
        _RUNTIME_KEYS = keys
    return _RUNTIME_KEYS

def _py_literal(v):
    """Excel Value -> Python literal text for generated code."""
    if v is None:
        return "None"
    if isinstance(v, Value):
        if v.kind is Kind.BLANK:
            return "None"
        if v.kind is Kind.NUMBER:
            return repr(float(v.data))
        if v.kind is Kind.TEXT:
            return repr(v.data)
        if v.kind is Kind.BOOL:
            return "True" if v.data else "False"
        if v.kind is Kind.ERROR:
            return f"_Error({v.data!r})"
    return repr(v)

def _var(key, sheet_index):
    sheet, r, c = key
    return f"_v_{sheet_index[sheet]}_{r}_{c}"

class _Translator:
    def __init__(self, workbook, sheet_index):
        self.wb = workbook
        self.sheet_index = sheet_index
        self.blocking = []

    def translate(self, node, cur_sheet, cur_row, cur_col, depth=0):
        if depth > 100:
            self.blocking.append("Formula nesting too deep to compile")
            return "_err('#VALUE!')"
        if node is None:
            return "None"
        if isinstance(node, Num):
            return repr(float(node.value))
        if isinstance(node, Str):
            return repr(node.value)
        if isinstance(node, BoolLit):
            return "True" if node.value else "False"
        if isinstance(node, ErrLit):
            return f"_Error({node.code!r})"
        if isinstance(node, UnsupportedNode):
            self.blocking.append(f"Unsupported construct: {node.construct}")
            return "_Error('#UNSUPPORTED!')"
        if isinstance(node, RefNode):
            sh = node.sheet or cur_sheet
            if sh not in self.wb.sheet_by_name:
                self.blocking.append(f"External or missing sheet reference: {sh}")
                return "_Error('#REF!')"
            return _var((sh, node.row, node.col), self.sheet_index)
        if isinstance(node, RangeNode):
            sh = node.sheet or cur_sheet
            sheet = self.wb.sheet_by_name.get(sh)
            if sheet is None:
                self.blocking.append(f"External or missing sheet reference: {sh}")
                return "_Error('#REF!')"
            ref = A1Ref(sheet=sh, r1=node.r1, c1=node.c1, r2=node.r2, c2=node.c2, whole_col=node.whole_col, whole_row=node.whole_row)
            cells = ref.bounded(sheet.max_row, sheet.max_col)
            if not cells:
                return "[[]]"
            r1 = min(r for r, _ in cells); r2 = max(r for r, _ in cells)
            c1 = min(c for _, c in cells); c2 = max(c for _, c in cells)
            rows = []
            for r in range(r1, r2 + 1):
                rows.append("[" + ", ".join(_var((sh, r, c), self.sheet_index) for c in range(c1, c2 + 1)) + "]")
            return "[" + ", ".join(rows) + "]"
        if isinstance(node, NameNode):
            dn = resolve_defined_name(self.wb, node.name, cur_sheet)
            if dn is None:
                return "_Error('#NAME?')"
            from ..formula.parser import parse_formula
            try:
                sub = parse_formula(dn.refers_to)
            except Exception:
                return "_Error('#NAME?')"
            return self.translate(sub, cur_sheet, cur_row, cur_col, depth + 1)
        if isinstance(node, Unary):
            inner = self.translate(node.expr, cur_sheet, cur_row, cur_col, depth + 1)
            return f"_neg({inner})" if node.op == "-" else f"_pos({inner})"
        if isinstance(node, Percent):
            return f"_pct({self.translate(node.expr, cur_sheet, cur_row, cur_col, depth+1)})"
        if isinstance(node, Binary):
            a = self.translate(node.left, cur_sheet, cur_row, cur_col, depth + 1)
            b = self.translate(node.right, cur_sheet, cur_row, cur_col, depth + 1)
            mapping = {"+": "_add", "-": "_sub", "*": "_mul", "/": "_div", "^": "_pow", "&": "_cat",
                       "=": "_eq", "<>": "_ne", "<": "_lt", "<=": "_le", ">": "_gt", ">=": "_ge"}
            fn = mapping[node.op]
            return f"_bin({fn}, lambda: {a}, lambda: {b})"
        if isinstance(node, FuncCall):
            return self._func(node, cur_sheet, cur_row, cur_col, depth)
        return "_Error('#VALUE!')"

    def _func(self, node, cur_sheet, cur_row, cur_col, depth):
        name = node.name
        args = node.args
        def tr(a):
            return "None" if a is None else self.translate(a, cur_sheet, cur_row, cur_col, depth + 1)
        if name == "IF":
            cond = tr(args[0]) if len(args) > 0 else "None"
            then = tr(args[1]) if len(args) > 1 else "None"
            els = tr(args[2]) if len(args) > 2 else "False"
            return f"({then} if _bool({cond}) else {els})"
        if name == "IFS":
            expr = "_na()"
            for i in range(len(args) - 2, -1, -2):
                cond, val = tr(args[i]), tr(args[i + 1])
                expr = f"({val} if _bool({cond}) else {expr})"
            return expr
        if name == "IFERROR" and len(args) == 2:
            return f"_iferror(lambda: {tr(args[0])}, lambda: {tr(args[1])})"
        if name == "IFNA" and len(args) == 2:
            return f"_ifna(lambda: {tr(args[0])}, lambda: {tr(args[1])})"
        if name == "CHOOSE" and len(args) >= 2:
            thunks = ", ".join(f"(lambda: {tr(a)})" for a in args[1:])
            return f"_choose({tr(args[0])}, [{thunks}])"
        if name in ("ROW", "COLUMN", "ROWS", "COLUMNS"):
            return self._rowcol(name, args, cur_sheet, cur_row, cur_col)
        if name == "NA":
            return "_na()"
        if name == "TEXT" and len(args) == 2:
            fn = "_TEXT1904" if self.wb.date_system == 1904 else "_TEXT1900"
            return f"{fn}({tr(args[0])}, {tr(args[1])})"
        if name not in runtime_keys():
            self.blocking.append(f"No standalone codegen template for function {name}")
            return "_Error('#UNSUPPORTED!')"
        parts = []
        for a in args:
            if a is None:
                parts.append("None")
            else:
                parts.append(f"lambda: {tr(a)}")
        arg_text = ", ".join(parts)
        return f"_call({name!r}{', ' + arg_text if arg_text else ''})"

    def _rowcol(self, name, args, cur_sheet, cur_row, cur_col):
        if not args or args[0] is None:
            return repr(float(cur_row if name == "ROW" else cur_col if name == "COLUMN" else 1))
        a = args[0]
        if isinstance(a, RefNode):
            return repr(float(a.row if name == "ROW" else a.col if name == "COLUMN" else 1))
        if isinstance(a, RangeNode):
            sh = a.sheet or cur_sheet
            sheet = self.wb.sheet_by_name.get(sh)
            if sheet is None:
                return "0.0"
            ref = A1Ref(sheet=sh, r1=a.r1, c1=a.c1, r2=a.r2, c2=a.c2, whole_col=a.whole_col, whole_row=a.whole_row)
            cells = ref.bounded(sheet.max_row, sheet.max_col)
            if not cells:
                return "0.0"
            if name == "ROW":
                return repr(float(min(r for r, _ in cells)))
            if name == "COLUMN":
                return repr(float(min(c for _, c in cells)))
            if name == "ROWS":
                return repr(float(max(r for r, _ in cells) - min(r for r, _ in cells) + 1))
            if name == "COLUMNS":
                return repr(float(max(c for _, c in cells) - min(c for _, c in cells) + 1))
        return "1.0"

def _ast_issues(node, cur_sheet, workbook):
    """Yield blocking messages for volatile/blocked/unsupported/external in AST."""
    out = []
    if node is None:
        return out
    if isinstance(node, FuncCall):
        if node.name in VOLATILE_FUNCS:
            out.append(f"Volatile function {node.name} in dependency cone")
        if node.name in BLOCKED_FUNCS:
            out.append(f"Blocked function {node.name} in dependency cone")
        for a in node.args:
            out += _ast_issues(a, cur_sheet, workbook)
    elif isinstance(node, (RefNode, RangeNode)):
        sh = node.sheet or cur_sheet
        if sh not in workbook.sheet_by_name:
            out.append(f"External reference to sheet {sh}")
    elif isinstance(node, UnsupportedNode):
        out.append(f"Unsupported construct {node.construct}")
    elif isinstance(node, Binary):
        out += _ast_issues(node.left, cur_sheet, workbook); out += _ast_issues(node.right, cur_sheet, workbook)
    elif isinstance(node, Unary):
        out += _ast_issues(node.expr, cur_sheet, workbook)
    elif isinstance(node, Percent):
        out += _ast_issues(node.expr, cur_sheet, workbook)
    elif isinstance(node, NameNode):
        dn = resolve_defined_name(workbook, node.name, cur_sheet)
        if dn is not None:
            from ..formula.parser import parse_formula
            try:
                out += _ast_issues(parse_formula(dn.refers_to), cur_sheet, workbook)
            except Exception:
                pass
    return out


_RUNTIME_CACHE = None

def _runtime_slice(used_text):
    """Return only the runtime top-level blocks needed by generated formula code."""
    global _RUNTIME_CACHE
    import ast, re as _re
    if _RUNTIME_CACHE is None:
        src = Path(__file__).with_name("runtime_template.py").read_text(encoding="utf-8")
        lines = src.splitlines()
        tree = ast.parse(src)
        blocks = []  # (start_line, end_line, source, defined_names, registry_names, ident_refs)
        def seg(start, end):
            return "\n".join(lines[start-1:end])
        for node in tree.body:
            if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                continue  # imports handled separately
            start = min([d.lineno for d in node.decorator_list] + [node.lineno]) if hasattr(node, "decorator_list") else node.lineno
            end = node.end_lineno
            src_seg = seg(start, end)
            defs = set()
            regs = set()
            if isinstance(node, ast.FunctionDef):
                defs.add(node.name)
                for d in node.decorator_list:
                    if isinstance(d, ast.Call) and getattr(d.func, "id", "") == "_reg" and d.args and isinstance(d.args[0], ast.Constant):
                        regs.add(str(d.args[0].value))
            elif isinstance(node, ast.ClassDef):
                defs.add(node.name)
            elif isinstance(node, ast.Assign):
                tgt = node.targets[0]
                if isinstance(tgt, ast.Name):
                    defs.add(tgt.id)
                elif isinstance(tgt, ast.Subscript) and isinstance(tgt.value, ast.Name) and tgt.value.id == "_FUNCS" and isinstance(tgt.slice, ast.Constant):
                    regs.add(str(tgt.slice.value))
            elif isinstance(node, ast.For):
                # math registration loop
                if node.lineno == 293 or (node.lineno == 293):
                    pass
            refs = set(_re.findall(r"[A-Za-z_][A-Za-z0-9_]*", src_seg))
            blocks.append({"start": start, "end": end, "src": src_seg, "defs": defs, "regs": regs, "refs": refs, "node": node, "lineno": node.lineno})
        # Map math registration loop (for _n, _f in ...) to its registry names
        for b in blocks:
            if isinstance(b["node"], ast.For):
                b["regs"].update({"ACOS", "ASIN", "ATAN", "COS", "SIN", "TAN", "EXP"})
        _RUNTIME_CACHE = {"src": src, "lines": lines, "blocks": blocks, "header": "\n".join(lines[:5])}
    cache = _RUNTIME_CACHE
    blocks = cache["blocks"]
    # Map names to blocks
    def_by_name = {}
    reg_by_name = {}
    for i, b in enumerate(blocks):
        for n in b["defs"]:
            def_by_name.setdefault(n, i)
        for n in b["regs"]:
            reg_by_name.setdefault(n, i)
    # Direct helper names / registry calls used in generated formula lines
    used = set(_re.findall(r"_call\('([^']+)'", used_text))
    used |= set(_re.findall(r"[A-Za-z_][A-Za-z0-9_]*", used_text))
    # Always include core _FUNCS/_call/_reg if any function/helper needed
    used |= {"_Error", "_Raise", "_err", "_safe", "_num", "_txt", "_bool", "_scalar", "_cmp", "_adapt_blank", "_rank"}
    if "_call(" in used_text:
        used |= {"_call", "_FUNCS"}
    selected = set()
    queue = list(used)
    seen = set()
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        idxs = []
        if name in reg_by_name:
            idxs.append(reg_by_name[name])
        if name in def_by_name:
            idxs.append(def_by_name[name])
        for idx in idxs:
            if idx in selected:
                continue
            selected.add(idx)
            b = blocks[idx]
            for r in b["refs"]:
                if r not in seen:
                    queue.append(r)
    # If any decorated block selected, ensure _reg included
    if any(blocks[i]["regs"] and isinstance(blocks[i]["node"], ast.FunctionDef) for i in selected):
        if "_reg" in def_by_name:
            idx = def_by_name["_reg"]
            if idx not in selected:
                selected.add(idx)
                for r in blocks[idx]["refs"]:
                    if r in def_by_name:
                        selected.add(def_by_name[r])
    # Always include _FUNCS assignment if any registry blocks selected
    if any(blocks[i]["regs"] for i in selected) and "_FUNCS" in def_by_name:
        selected.add(def_by_name["_FUNCS"])
    # Include _MONTHS init loop if _MONTHS selected (for loop references _MONTHS)
    if "_MONTHS" in used:
        for i, b in enumerate(blocks):
            if isinstance(b["node"], ast.For) and "_MONTHS" in b["refs"]:
                selected.add(i)
    out = [cache["header"], ""]
    for i in sorted(selected):
        b = blocks[i]
        out.append(b["src"])
        out.append("")
    return "\n".join(out)

def compile_cells(workbook, engine, eval_result, outputs):
    """outputs: list of (sheet,row,col). Returns CompileResult (module_text empty if blocking)."""
    result = CompileResult(outputs=[f"{s}!{r},{c}" for s, r, c in outputs])
    # Cone via transitive deps (all cells)
    cone = set(outputs)
    work = list(outputs)
    while work:
        cur = work.pop()
        sh_name, r, c = cur
        sh = workbook.sheet_by_name.get(sh_name)
        if sh is None:
            continue
        cell = sh.cells.get((r, c))
        if cell is None or cell.ast is None:
            continue
        for dep in collect_refs(cell.ast, sh_name, workbook):
            if dep not in cone:
                cone.add(dep); work.append(dep)
    sheet_order = {s.name: i for i, s in enumerate(workbook.sheets)}
    cone_sorted = sorted(cone, key=lambda k: (sheet_order.get(k[0], 99), k[1], k[2]))
    result.cone_refs = []
    for (s, r, c) in cone_sorted:
        sh = workbook.sheet_by_name.get(s)
        cell = sh.cells.get((r, c)) if sh else None
        result.cone_refs.append(cell.ref if cell else f"{s}!{r},{c}")
    inputs = []
    for (s, r, c) in cone_sorted:
        sh = workbook.sheet_by_name.get(s)
        cell = sh.cells.get((r, c)) if sh else None
        if cell is not None and cell.formula is None:
            inputs.append(cell.ref)
    result.inputs = inputs
    # Blocking checks
    blocking = []
    for (s, r, c) in cone_sorted:
        sh = workbook.sheet_by_name.get(s)
        cell = sh.cells.get((r, c)) if sh else None
        if cell is None:
            continue
        if cell.formula is None:
            continue
        if cell.parse_error:
            blocking.append(f"{cell.ref}: parse error ({cell.parse_error})")
            continue
        res = eval_result.results.get((s, r, c))
        if res and res.status in ("unsupported", "blocked", "cycle", "volatile"):
            blocking.append(f"{cell.ref}: cell status is {res.status}")
            continue
        blocking += [f"{cell.ref}: {m}" for m in _ast_issues(cell.ast, s, workbook) if m]
    # Topo order within cone (dependencies first), reusing engine order restricted to cone formulas
    if blocking:
        result.blocking = sorted(set(blocking))
        result.cone_detail = []
        return result
    # Also check runtime template coverage + external refs during translation pre-pass
    sheet_index = {s.name: i for i, s in enumerate(workbook.sheets)}
    tr = _Translator(workbook, sheet_index)
    formula_keys = [k for k in engine.order if k in cone]
    # engine.order includes only formula cells in topo order; cone formulas subset keeps order.
    exprs = {}
    for k in formula_keys:
        s, r, c = k
        cell = workbook.sheet_by_name[s].cells[(r, c)]
        expr = tr.translate(cell.ast, s, r, c)
        exprs[k] = expr
        # Missing-sheet refs to cells outside cone? collect_refs only includes existing sheets; RefNode to missing sheet handled in issues.
    if tr.blocking:
        result.blocking = sorted(set(tr.blocking))
        result.cone_detail = []
        return result
    # Cells in cone not in formula_keys and not literals: blank referenced cells (no stored cell) -> treat as blank literals.
    runtime_src = Path(__file__).with_name("runtime_template.py").read_text(encoding="utf-8")
    lines = []
    lines.append('"""Compiled by Cellproof. Standalone module; standard library only.')
    lines.append(f"Outputs: {', '.join(result.cone_refs[i] for i, k in enumerate(cone_sorted) if k in outputs)}")
    lines.append("compute(overrides=None) -> {ref: value}; compute_all(overrides=None) -> all cone cells.")
    lines.append("Overrides map cell refs ('Sheet1!B4' or 'B4') to Python values (None=blank, float, str, bool).")
    lines.append('Excel errors are _Error instances with .code. Regenerate with: python3 -m cellproof compile')
    lines.append('"""')
    lines.append("")
    lines.append("# Compiled cells first (read this); standalone runtime appendix follows below.")
    lines.append("def compute_all(overrides=None):")
    lines.append("    _ov = dict(overrides or {})")
    # Literals + blanks in cone
    for (s, r, c) in cone_sorted:
        if (s, r, c) in exprs:
            continue
        sh = workbook.sheet_by_name.get(s)
        cell = sh.cells.get((r, c)) if sh else None
        ref = cell.ref if cell else f"{s}!{format_cell(r, c)}"
        short = f"{r}:{c}"  # column letter computed below
        from ..xlsx.refs import num_to_col
        short = format_cell(r, c)
        if cell is not None and cell.formula is None:
            lit = _py_literal(literal_value(cell))
        elif cell is None:
            lit = "None"
        else:
            lit = "None"
        var = _var((s, r, c), sheet_index)
        lines.append(f"    {var} = _ov.get({ref!r}, _ov.get({short!r}, {lit}))")
    for k in formula_keys:
        s, r, c = k
        var = _var(k, sheet_index)
        lines.append(f"    try:")
        lines.append(f"        {var} = {exprs[k]}")
        lines.append(f"    except _Raise as _e:")
        lines.append(f"        {var} = _Error(_e.code)")
    ret_items = ", ".join(f"{(workbook.sheet_by_name[s].cells[(r,c)].ref if (r,c) in workbook.sheet_by_name[s].cells else f'{s}!'+format_cell(r,c))!r}: {_var((s,r,c), sheet_index)}" for (s, r, c) in cone_sorted)
    lines.append(f"    return {{{ret_items}}}")
    lines.append("")
    lines.append("def compute(overrides=None):")
    lines.append("    _all = compute_all(overrides)")
    out_refs = [(workbook.sheet_by_name[s].cells[(r, c)].ref if (r, c) in workbook.sheet_by_name[s].cells else f"{s}!{format_cell(r,c)}") for (s, r, c) in outputs]
    lines.append(f"    return {{k: _all[k] for k in {out_refs!r}}}")
    lines.append("")
    lines.append("# --- Standalone runtime appendix (only helpers used by this module; stdlib only) ---")
    formula_text = "\n".join(lines)
    lines.append(_runtime_slice(formula_text))
    lines.append("")
    module_text = "\n".join(lines) + "\n"
    result.module_text = module_text
    result.blocking = []
    detail = []
    for (s, r, c) in cone_sorted:
        sh = workbook.sheet_by_name.get(s)
        cell = sh.cells.get((r, c)) if sh else None
        if cell is not None and cell.formula is not None:
            detail.append((cell.ref, cell.formula, cell.cached))
    result.cone_detail = detail
    result.cone_cells = cone_sorted
    result.output_refs = out_refs
    result.input_cells = [(s, r, c) for (s, r, c) in cone_sorted if (workbook.sheet_by_name[s].cells.get((r, c)) is not None and workbook.sheet_by_name[s].cells[(r, c)].formula is None)]
    return result

def verify_compiled(module_path, cone_detail):
    """Load a generated module and compare compute_all() against Excel cached values.
    Returns list of mismatch strings (empty = verified). Executing the generated
    module is intentional: it is our own whitelisted translation, verified before PASS."""
    import importlib.util
    mismatches = []
    spec = importlib.util.spec_from_file_location("_cellproof_verify_module", str(module_path))
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
        vals = mod.compute_all()
    except Exception as e:
        return [f"generated module failed to load/run: {type(e).__name__}: {e}"]
    for ref, formula, cached in cone_detail:
        if cached is None:
            continue
        got = vals.get(ref, "<missing>")
        want_kind = cached.kind
        if want_kind is Kind.ERROR:
            code = getattr(got, "code", None)
            if code != cached.data:
                mismatches.append(f"{ref} (={formula}): compiled={got!r} cached={cached.data}")
        elif want_kind is Kind.NUMBER:
            try:
                gv = float(got)
                ok = abs(gv - cached.data) <= max(1e-9, 1e-9 * max(abs(gv), abs(cached.data)))
            except Exception:
                ok = False
            if not ok:
                mismatches.append(f"{ref} (={formula}): compiled={got!r} cached={cached.data!r}")
        elif want_kind is Kind.BLANK:
            if got is not None:
                mismatches.append(f"{ref} (={formula}): compiled={got!r} cached=(blank)")
        else:
            if got != cached.data:
                mismatches.append(f"{ref} (={formula}): compiled={got!r} cached={cached.data!r}")
    return mismatches

def stress_verify(workbook, engine, result, module_path, scenarios=50):
    """Differential stress check: run the generated standalone module and the
    engine on deterministic randomized input overrides; compare every cone cell.
    Returns (mismatches, scenarios_run)."""
    import importlib.util, random
    from ..model import Value, Kind, literal_value
    spec = importlib.util.spec_from_file_location("_cellproof_stress_module", str(module_path))
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        return [f"generated module failed to load: {type(e).__name__}: {e}"], 0
    cone = getattr(result, "cone_cells", None)
    if not cone:
        return [], 0
    input_cells = getattr(result, "input_cells", [])
    sheet_index = {s.name: i for i, s in enumerate(workbook.sheets)}
    # deterministic seed from workbook structure
    seed = 20261219
    for s, r, c in cone:
        seed = (seed * 131 + r * 17 + c * 7 + sheet_index.get(s, 0)) % (2**31 - 1)
    rng = random.Random(seed)
    pool = [Value.number(0), Value.number(-1), Value.number(1), Value.number(10),
            Value.number(100), Value.number(0.5), Value.blank(), Value.text("x"), Value.bool(True)]
    mismatches = []
    scenarios_run = 0
    for scenario in range(scenarios):
        ov_coord = {}
        ov_mod = {}
        for (s, r, c) in input_cells:
            if rng.random() < 0.6:
                v = rng.choice(pool)
                ov_coord[(s, r, c)] = v
                sh = workbook.sheet_by_name[s]
                cell = sh.cells.get((r, c))
                ref = cell.ref if cell else f"{s}!{format_cell(r, c)}"
                if v.kind is Kind.BLANK:
                    pyv = None
                elif v.kind is Kind.NUMBER:
                    pyv = float(v.data)
                elif v.kind is Kind.TEXT:
                    pyv = v.data
                elif v.kind is Kind.BOOL:
                    pyv = bool(v.data)
                else:
                    pyv = v.data
                ov_mod[ref] = pyv
        try:
            er = engine.evaluate(overrides=ov_coord)
            mv = mod.compute_all(ov_mod)
        except Exception as e:
            mismatches.append(f"scenario {scenario}: runtime failure {type(e).__name__}: {e}")
            break
        scenarios_run += 1
        for (s, r, c) in cone:
            sh = workbook.sheet_by_name[s]
            cell = sh.cells.get((r, c))
            if cell is None or cell.formula is None:
                continue
            ref = cell.ref
            want = er.results[(s, r, c)].value
            got = mv.get(ref, "<missing>")
            ok = True
            if want.kind is Kind.ERROR:
                ok = getattr(got, "code", None) == want.data
            elif want.kind is Kind.NUMBER:
                try:
                    gv = float(got)
                    ok = abs(gv - want.data) <= max(1e-9, 1e-9 * max(abs(gv), abs(want.data)))
                except Exception:
                    ok = False
            elif want.kind is Kind.TEXT:
                ok = got == want.data
            elif want.kind is Kind.BOOL:
                ok = got == want.data
            elif want.kind is Kind.BLANK:
                ok = got is None
            if not ok:
                mismatches.append(f"scenario {scenario}: {ref} (={cell.formula}) compiled={got!r} engine={want!r}")
                if len(mismatches) >= 20:
                    break
        if len(mismatches) >= 20:
            break
    return mismatches, scenarios_run
