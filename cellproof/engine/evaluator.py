"""Evaluator: Engine parses once, builds graph once, evaluates many times (overrides for break-scan)."""
from ..model import Value, Kind, CellResult, EvaluationResult, Diagnostic, literal_value
from ..formula.parser import parse_formula, FormulaParseError
from ..formula.ast import Num, Str, BoolLit, ErrLit, RefNode, RangeNode, NameNode, Unary, Binary, Percent, FuncCall, UnsupportedNode
from ..xlsx.refs import Ref as A1Ref, format_ref
from .values import to_number, to_text, to_bool, compare, arith, is_err, safe_number
from .graph import build_graph, resolve_defined_name, collect_refs

VOLATILE_FUNCS = {"NOW", "TODAY", "RAND", "RANDBETWEEN"}
BLOCKED_FUNCS = {"WEBSERVICE", "RTD", "STOCKHISTORY"}

class RangeData:
    __slots__ = ("grid", "sheet", "r1", "c1", "r2", "c2")
    def __init__(self, grid, sheet, r1, c1, r2, c2):
        self.grid = grid  # list of rows, each list of Value
        self.sheet = sheet; self.r1 = r1; self.c1 = c1; self.r2 = r2; self.c2 = c2
    @property
    def nrows(self):
        return len(self.grid)
    @property
    def ncols(self):
        return len(self.grid[0]) if self.grid else 0
    def flat(self):
        return [v for row in self.grid for v in row]
    def __repr__(self):
        return f"RangeData({self.nrows}x{self.ncols})"

def to_scalar(v):
    if isinstance(v, RangeData):
        if v.nrows == 1 and v.ncols == 1:
            return v.grid[0][0]
        return Value.error("#VALUE!")
    return v

def contains_volatile(node):
    if node is None:
        return False
    if isinstance(node, FuncCall):
        if node.name in VOLATILE_FUNCS:
            return True
        return any(contains_volatile(a) for a in node.args)
    if isinstance(node, Binary):
        return contains_volatile(node.left) or contains_volatile(node.right)
    if isinstance(node, Unary):
        return contains_volatile(node.expr)
    if isinstance(node, Percent):
        return contains_volatile(node.expr)
    return False

def contains_blocked(node):
    if node is None:
        return False
    if isinstance(node, FuncCall):
        if node.name in BLOCKED_FUNCS:
            return True
        return any(contains_blocked(a) for a in node.args)
    if isinstance(node, Binary):
        return contains_blocked(node.left) or contains_blocked(node.right)
    if isinstance(node, Unary):
        return contains_blocked(node.expr)
    if isinstance(node, Percent):
        return contains_blocked(node.expr)
    return False

class _Ctx:
    def __init__(self, engine, sheet, row, col, overrides, results, depth=0):
        self.engine = engine; self.sheet = sheet; self.row = row; self.col = col
        self.overrides = overrides; self.results = results; self.depth = depth

class Engine:
    def __init__(self, workbook):
        self.wb = workbook
        self.diagnostics = list(workbook.diagnostics)
        self._internal = []
        self._parse_all()
        self.deps, self.rev_deps, self.order, self.cycle_cells, self.formula_keys = build_graph(workbook)
        from .functions import REGISTRY, load_all
        try:
            load_all()
        except ImportError:
            pass
        self.registry = REGISTRY

    def _parse_all(self):
        for sh in self.wb.sheets:
            for (r, c), cell in list(sh.cells.items()):
                if cell.formula is not None and cell.ast is None:
                    if cell.parse_error:
                        continue
                    if cell.formula.strip() == "":
                        cell.parse_error = "Empty formula"
                        continue
                    try:
                        cell.ast = parse_formula(cell.formula)
                    except FormulaParseError as e:
                        cell.parse_error = e.message
                    except Exception as e:
                        cell.parse_error = str(e)

    def evaluate(self, overrides=None):
        overrides = overrides or {}
        self._internal = []
        wb = self.wb
        results = {}
        diags = []
        # Literals first (with overrides)
        for sh in wb.sheets:
            for (r, c), cell in sh.cells.items():
                if cell.formula is None:
                    k = (sh.name, r, c)
                    v = overrides.get(k)
                    if v is None:
                        v = literal_value(cell)
                    results[k] = CellResult(sh.name, r, c, cell.ref, v, "ok")
        # Formula cells in topo order (cycle cells last)
        cycle_set = self.cycle_cells
        for key in self.order:
            sheet, r, c = key
            sh = wb.sheet_by_name[sheet]
            cell = sh.cells[(r, c)]
            if key in cycle_set:
                results[key] = CellResult(sheet, r, c, cell.ref, Value.error("#CYCLE!"), "cycle")
                continue
            if cell.parse_error:
                results[key] = CellResult(sheet, r, c, cell.ref, Value.error("#UNSUPPORTED!"), "unsupported")
                diags.append(Diagnostic(sheet, cell.ref, "parse", cell.parse_error))
                continue
            ctx = _Ctx(self, sheet, r, c, overrides, results)
            try:
                v = self._eval(cell.ast, ctx)
            except RecursionError:
                v = Value.error("#VALUE!")
            except Exception as e:
                self._internal.append(Diagnostic(sheet, cell.ref, "internal", f"{type(e).__name__}: {e}"))
                v = Value.error("#VALUE!")
            v = to_scalar(v) if isinstance(v, RangeData) and v.nrows * v.ncols == 1 else v
            if isinstance(v, RangeData):
                v = Value.error("#VALUE!")
            status = self._status_for(cell, v)
            results[key] = CellResult(sheet, r, c, cell.ref, v, status)
        # Diagnostics for statuses (unsupported/blocked/volatile/cycle) - deterministic order by sheet order then coords
        sheet_order = {s.name: i for i, s in enumerate(wb.sheets)}
        for key in sorted(results.keys(), key=lambda k: (sheet_order.get(k[0], 99), k[1], k[2])):
            res = results[key]
            cell = wb.sheet_by_name[key[0]].cells.get((key[1], key[2]))
            if cell is None or cell.formula is None:
                continue
            if res.status == "unsupported":
                fn = self._first_unsupported_name(cell.ast)
                msg = f"Unsupported function {fn}" if fn else "Unsupported formula construct"
                diags.append(Diagnostic(key[0], res.ref, "unsupported", msg))
            elif res.status == "blocked":
                diags.append(Diagnostic(key[0], res.ref, "blocked", "Blocked external/network reference or function"))
            elif res.status == "volatile":
                diags.append(Diagnostic(key[0], res.ref, "volatile", "Volatile function (NOW/TODAY/RAND/RANDBETWEEN) not recomputed"))
            elif res.status == "cycle":
                diags.append(Diagnostic(key[0], res.ref, "cycle", "Circular reference"))
        diags = list(self._internal) + diags
        stats = {"cells": len(results), "formulas": len(self.formula_keys), "internal_errors": len(self._internal)}
        return EvaluationResult(workbook=wb, results=results, diagnostics=diags, stats=stats)

    def _first_unsupported_name(self, node):
        if isinstance(node, FuncCall):
            if node.name not in self.registry and node.name not in ("IF", "IFS", "IFERROR", "IFNA", "CHOOSE"):
                return node.name
            for a in node.args:
                r = self._first_unsupported_name(a)
                if r: return r
        if isinstance(node, Binary):
            return self._first_unsupported_name(node.left) or self._first_unsupported_name(node.right)
        if isinstance(node, Unary):
            return self._first_unsupported_name(node.expr)
        if isinstance(node, Percent):
            return self._first_unsupported_name(node.expr)
        if isinstance(node, UnsupportedNode):
            return node.construct
        return None

    def _status_for(self, cell, v):
        if cell.ast is not None and contains_volatile(cell.ast):
            return "volatile"
        if isinstance(v, Value) and v.kind is Kind.ERROR:
            if v.data == "#UNSUPPORTED!":
                return "unsupported"
            if v.data == "#BLOCKED!":
                return "blocked"
            if v.data == "#CYCLE!":
                return "cycle"
            return "error"
        return "ok"

    def _cell_value(self, sheet, row, col, ctx):
        k = (sheet, row, col)
        if k in ctx.overrides:
            return ctx.overrides[k]
        res = ctx.results.get(k)
        if res is not None:
            return res.value
        # Literal not yet in results? (should be pre-filled) or formula not yet evaluated (cycle/forward ref in bad topo)
        sh = self.wb.sheet_by_name.get(sheet)
        if sh is None:
            return Value.error("#REF!")
        cell = sh.cells.get((row, col))
        if cell is None:
            return Value.blank()
        if cell.formula is None:
            return literal_value(cell)
        if k in self.cycle_cells:
            return Value.error("#CYCLE!")
        # Forward reference not yet computed: compute on demand via cached if available else cycle-ish
        if cell.cached is not None:
            return cell.cached
        return Value.error("#CYCLE!")

    def _eval(self, node, ctx):
        if node is None:
            return Value.blank()
        if isinstance(node, Num):
            return safe_number(node.value)
        if isinstance(node, Str):
            return Value.text(node.value)
        if isinstance(node, BoolLit):
            return Value.bool(node.value)
        if isinstance(node, ErrLit):
            return Value.error(node.code)
        if isinstance(node, UnsupportedNode):
            return Value.error("#UNSUPPORTED!")
        if isinstance(node, RefNode):
            sh = node.sheet or ctx.sheet
            if sh not in self.wb.sheet_by_name:
                if "[" in sh or ".xls" in sh.lower():
                    return Value.error("#BLOCKED!")
                return Value.error("#REF!")
            return self._cell_value(sh, node.row, node.col, ctx)
        if isinstance(node, RangeNode):
            sh = node.sheet or ctx.sheet
            sheet = self.wb.sheet_by_name.get(sh)
            if sheet is None:
                if "[" in (sh or "") or ".xls" in (sh or "").lower():
                    return Value.error("#BLOCKED!")
                return Value.error("#REF!")
            ref = A1Ref(sheet=sh, r1=node.r1, c1=node.c1, r2=node.r2, c2=node.c2, whole_col=node.whole_col, whole_row=node.whole_row)
            cells = ref.bounded(sheet.max_row, sheet.max_col)
            if not cells:
                return RangeData([], sh, node.r1 or 1, node.c1 or 1, node.r2 or 1, node.c2 or 1)
            r1 = min(r for r, _ in cells); r2 = max(r for r, _ in cells)
            c1 = min(c for _, c in cells); c2 = max(c for _, c in cells)
            # For whole col/row bounded lists are already row-major per cell; build grid by coords
            grid = []
            cellset = set(cells)
            for r in range(r1, r2 + 1):
                rowvals = []
                for c in range(c1, c2 + 1):
                    if (r, c) in cellset or not (node.whole_col or node.whole_row):
                        rowvals.append(self._cell_value(sh, r, c, ctx))
                    else:
                        rowvals.append(self._cell_value(sh, r, c, ctx))
                grid.append(rowvals)
            return RangeData(grid, sh, r1, c1, r2, c2)
        if isinstance(node, NameNode):
            if ctx.depth > 50:
                return Value.error("#VALUE!")
            dn = resolve_defined_name(self.wb, node.name, ctx.sheet)
            if dn is None:
                return Value.error("#NAME?")
            try:
                sub = parse_formula(dn.refers_to)
            except Exception:
                return Value.error("#NAME?")
            subctx = _Ctx(self, ctx.sheet, ctx.row, ctx.col, ctx.overrides, ctx.results, ctx.depth + 1)
            return self._eval(sub, subctx)
        if isinstance(node, Unary):
            v = to_scalar(self._eval(node.expr, ctx))
            if is_err(v):
                return v
            n = to_number(v)
            if is_err(n):
                return n
            return safe_number(-n if node.op == "-" else n)
        if isinstance(node, Percent):
            v = to_scalar(self._eval(node.expr, ctx))
            if is_err(v):
                return v
            n = to_number(v)
            if is_err(n):
                return n
            return safe_number(n / 100.0)
        if isinstance(node, Binary):
            if node.op in ("=", "<>", "<", ">", "<=", ">="):
                a = to_scalar(self._eval(node.left, ctx))
                b = to_scalar(self._eval(node.right, ctx))
                if is_err(a): return a
                if is_err(b): return b
                cmpv = compare(a, b)
                if is_err(cmpv): return cmpv
                if node.op == "=": return Value.bool(cmpv == 0)
                if node.op == "<>": return Value.bool(cmpv != 0)
                if node.op == "<": return Value.bool(cmpv < 0)
                if node.op == ">": return Value.bool(cmpv > 0)
                if node.op == "<=": return Value.bool(cmpv <= 0)
                if node.op == ">=": return Value.bool(cmpv >= 0)
            if node.op == "&":
                a = self._eval(node.left, ctx); b = self._eval(node.right, ctx)
                a = to_scalar(a); b = to_scalar(b)
                if is_err(a): return a
                if is_err(b): return b
                ta, tb = to_text(a), to_text(b)
                if is_err(ta): return ta
                if is_err(tb): return tb
                return Value.text(ta + tb)
            a = to_scalar(self._eval(node.left, ctx)); b = to_scalar(self._eval(node.right, ctx))
            return arith(node.op, a, b)
        if isinstance(node, FuncCall):
            return self._eval_func(node, ctx)
        return Value.error("#VALUE!")

    def _eval_func(self, node, ctx):
        name = node.name
        if name in BLOCKED_FUNCS:
            return Value.error("#BLOCKED!")
        if name in VOLATILE_FUNCS:
            # Return cached value of current cell if available (dependents use it); else volatile error.
            sh = self.wb.sheet_by_name.get(ctx.sheet)
            cell = sh.cells.get((ctx.row, ctx.col)) if sh else None
            if cell is not None and cell.cached is not None:
                return cell.cached
            return Value.error("#VOLATILE!")
        # Lazy / special forms
        if name == "IF":
            if len(node.args) < 2:
                return Value.error("#VALUE!")
            cond = to_scalar(self._eval(node.args[0], ctx)) if node.args[0] is not None else Value.blank()
            if is_err(cond):
                return cond
            b = to_bool(cond)
            if is_err(b):
                return b
            if b:
                return self._eval(node.args[1], ctx)
            if len(node.args) >= 3 and node.args[2] is not None:
                return self._eval(node.args[2], ctx)
            return Value.bool(False)
        if name == "IFS":
            i = 0
            while i + 1 < len(node.args):
                cond_node, val_node = node.args[i], node.args[i + 1]
                cond = to_scalar(self._eval(cond_node, ctx)) if cond_node is not None else Value.blank()
                if is_err(cond):
                    return cond
                b = to_bool(cond)
                if is_err(b):
                    return b
                if b:
                    return self._eval(val_node, ctx)
                i += 2
            return Value.error("#N/A")
        if name == "IFERROR":
            if len(node.args) != 2:
                return Value.error("#VALUE!")
            v = self._eval(node.args[0], ctx)
            vs = to_scalar(v)
            if is_err(vs) and vs.data not in ("#UNSUPPORTED!", "#BLOCKED!", "#CYCLE!", "#VOLATILE!"):
                return self._eval(node.args[1], ctx)
            return v
        if name == "IFNA":
            if len(node.args) != 2:
                return Value.error("#VALUE!")
            v = self._eval(node.args[0], ctx)
            vs = to_scalar(v)
            if is_err(vs) and vs.data == "#N/A":
                return self._eval(node.args[1], ctx)
            return v
        if name in ("ROW", "COLUMN"):
            if not node.args or node.args[0] is None:
                return Value.number(float(ctx.row if name == "ROW" else ctx.col))
            a = node.args[0]
            if isinstance(a, RefNode):
                return Value.number(float(a.row if name == "ROW" else a.col))
            if isinstance(a, RangeNode):
                sh = a.sheet or ctx.sheet
                sheet = self.wb.sheet_by_name.get(sh)
                if sheet is None:
                    return Value.error("#REF!")
                ref = A1Ref(sheet=sh, r1=a.r1, c1=a.c1, r2=a.r2, c2=a.c2, whole_col=a.whole_col, whole_row=a.whole_row)
                cells = ref.bounded(sheet.max_row, sheet.max_col)
                if not cells:
                    return Value.error("#REF!")
                if name == "ROW":
                    return Value.number(float(min(r for r, _ in cells)))
                return Value.number(float(min(c for _, c in cells)))
            return Value.error("#VALUE!")
        if name == "CHOOSE":
            if len(node.args) < 2:
                return Value.error("#VALUE!")
            idxv = to_scalar(self._eval(node.args[0], ctx)) if node.args[0] is not None else Value.blank()
            if is_err(idxv):
                return idxv
            n = to_number(idxv)
            if is_err(n):
                return n
            k = int(n)
            if k < 1 or k > len(node.args) - 1:
                return Value.error("#VALUE!")
            return self._eval(node.args[k], ctx)
        fn = self.registry.get(name)
        if fn is None:
            return Value.error("#UNSUPPORTED!")
        args = []
        for a in node.args:
            if a is None:
                args.append(None)
            else:
                args.append(self._eval(a, ctx))
        try:
            return fn(args, ctx)
        except RecursionError:
            return Value.error("#VALUE!")
        except Exception as e:
            # Unexpected internal failure: visible mismatch (parity will flag it),
            # never silently counted correct. Recorded as internal diagnostic.
            try:
                self._internal.append(Diagnostic(ctx.sheet, f"{ctx.sheet}!{ctx.row},{ctx.col}", "internal", f"{name}: {type(e).__name__}: {e}"))
            except Exception:
                pass
            return Value.error("#VALUE!")
