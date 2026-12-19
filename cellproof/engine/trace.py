"""Root-cause tracing for a cell (DECISIONS D13)."""
from ..model import Value, Kind, TraceNode
from .graph import collect_refs

MAX_BREADTH = 100

def trace_cell(engine, eval_result, sheet, row, col, max_depth=12):
    wb = engine.wb
    if sheet not in wb.sheet_by_name:
        return None, [{"ref": f"{sheet}!?", "reason": "Sheet not found"}]
    causes = []

    def build(sh_name, r, c, depth, seen):
        sh = wb.sheet_by_name[sh_name]
        cell = sh.cells.get((r, c))
        res = eval_result.results.get((sh_name, r, c))
        if cell is None:
            return TraceNode(ref=f"{sh_name}!{r},{c}", value=Value.blank(), status="blank", note="Blank cell (no stored value)")
        val = res.value if res else Value.blank()
        status = res.status if res else ("ok" if cell.formula is None else "error")
        node = TraceNode(ref=cell.ref, formula=cell.formula or "", value=val, status=status)
        if cell.formula is None:
            if isinstance(val, Value) and val.kind is Kind.BLANK:
                node.note = "Blank input"
            return node
        if (sh_name, r, c) in seen:
            node.note = "Cycle (already in trace path)"
            return node
        if depth >= max_depth:
            node.note = f"Depth limit ({max_depth}) reached"
            return node
        try:
            deps = sorted(collect_refs(cell.ast, sh_name, wb) if cell.ast else set())
        except Exception:
            deps = []
        seen2 = seen | {(sh_name, r, c)}
        for (ds, dr, dc) in deps[:MAX_BREADTH]:
            node.children.append(build(ds, dr, dc, depth + 1, seen2))
        return node

    root = build(sheet, row, col, 0, set())

    def collect(node, path):
        # Leaves / origins
        is_formula = bool(node.formula)
        if node.status == "cycle":
            causes.append({"ref": node.ref, "reason": "Circular reference"})
        elif node.status == "unsupported":
            causes.append({"ref": node.ref, "reason": "Unsupported function or construct"})
        elif node.status == "blocked":
            causes.append({"ref": node.ref, "reason": "Blocked external/network reference"})
        elif node.status == "volatile":
            causes.append({"ref": node.ref, "reason": "Volatile function (value from Excel cache)"})
        elif isinstance(node.value, Value) and node.value.kind is Kind.ERROR:
            # Error origin if children don't explain (all ok/blank) or leaf formula
            child_err = any(isinstance(ch.value, Value) and ch.value.kind is Kind.ERROR for ch in node.children)
            if not child_err:
                causes.append({"ref": node.ref, "reason": f"Error origin: {node.value.data} in formula ={node.formula}"})
        elif not is_formula and isinstance(node.value, Value) and node.value.kind is Kind.BLANK and path:
            # Blank input feeding an erroring ancestor: only record if root or ancestor has error - handled by caller filter below
            causes.append({"ref": node.ref, "reason": "Blank input"})
        for ch in node.children:
            collect(ch, path + [node.ref])

    collect(root, [])
    # Dedupe causes preserving order; if root is ok, blank-input causes are noise -> keep only non-blank reasons when root ok
    seen_c = set(); uniq = []
    for c in causes:
        key = (c["ref"], c["reason"])
        if key in seen_c: continue
        seen_c.add(key); uniq.append(c)
    root_is_error = isinstance(root.value, Value) and root.value.kind is Kind.ERROR
    if not root_is_error and root.status in ("ok", "volatile"):
        uniq = [c for c in uniq if "Blank input" not in c["reason"]]
    return root, uniq

def render_trace_lines(root, max_depth=12):
    lines = []
    def rec(node, prefix, is_last, depth):
        branch = ("└── " if is_last else "├── ") if depth > 0 else ""
        val = node.value
        val_s = "(blank)" if isinstance(val, Value) and val.kind is Kind.BLANK else str(val.data if isinstance(val, Value) else val)
        f = f" ={node.formula}" if node.formula else ""
        extra = f" [{node.status}]" if node.status not in ("ok",) else ""
        note = f" ({node.note})" if node.note else ""
        lines.append(f"{prefix}{branch}{node.ref} = {val_s}{extra}{f}{note}")
        ext = ("    " if is_last else "│   ") if depth > 0 else ""
        for i, ch in enumerate(node.children):
            rec(ch, prefix + ext, i == len(node.children) - 1, depth + 1)
    if root:
        rec(root, "", True, 0)
    return lines
