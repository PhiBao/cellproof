"""Dependency graph extraction, cycle detection (Tarjan SCC), topo order."""
import sys
from ..formula.ast import RefNode, RangeNode, NameNode, FuncCall, Binary, Unary, Percent, UnsupportedNode
from ..xlsx.refs import Ref as A1Ref

def collect_refs(node, current_sheet, workbook, seen_names=None, out=None):
    """Collect dependency coords (sheet,row,col) from AST. Returns set."""
    if out is None:
        out = set()
    if seen_names is None:
        seen_names = set()
    if node is None:
        return out
    if isinstance(node, RefNode):
        sh = node.sheet or current_sheet
        if sh in workbook.sheet_by_name:
            out.add((sh, node.row, node.col))
        return out
    if isinstance(node, RangeNode):
        sh = node.sheet or current_sheet
        sheet = workbook.sheet_by_name.get(sh)
        if sheet is None:
            return out
        ref = A1Ref(sheet=sh, r1=node.r1, c1=node.c1, r2=node.r2, c2=node.c2, whole_col=node.whole_col, whole_row=node.whole_row)
        for (r, c) in ref.bounded(sheet.max_row, sheet.max_col):
            out.add((sh, r, c))
        return out
    if isinstance(node, NameNode):
        dn = resolve_defined_name(workbook, node.name, current_sheet)
        if dn is not None and dn.name.upper() not in seen_names:
            from ..formula.parser import parse_formula
            try:
                sub = parse_formula(dn.refers_to)
                collect_refs(sub, current_sheet, workbook, seen_names | {dn.name.upper()}, out)
            except Exception:
                pass
        return out
    if isinstance(node, FuncCall):
        for a in node.args:
            collect_refs(a, current_sheet, workbook, seen_names, out)
        return out
    if isinstance(node, Binary):
        collect_refs(node.left, current_sheet, workbook, seen_names, out)
        collect_refs(node.right, current_sheet, workbook, seen_names, out)
        return out
    if isinstance(node, Unary):
        return collect_refs(node.expr, current_sheet, workbook, seen_names, out)
    if isinstance(node, Percent):
        return collect_refs(node.expr, current_sheet, workbook, seen_names, out)
    return out

def resolve_defined_name(workbook, name, current_sheet):
    up = name.upper()
    local = None
    global_ = None
    for dn in workbook.defined_names:
        if dn.name.upper() == up:
            if dn.local_sheet == current_sheet:
                local = dn
            elif dn.local_sheet is None:
                global_ = dn
    return local or global_

def tarjan_scc(nodes, edges):
    """Iterative Tarjan. edges: dict node -> iterable of successor nodes (dependencies)."""
    index_counter = [0]
    stack = []
    lowlink = {}
    index = {}
    on_stack = set()
    result = []
    sys.setrecursionlimit(max(10000, len(nodes) * 4 + 1000))
    # Iterative DFS to avoid recursion limits on large graphs
    for root in nodes:
        if root in index:
            continue
        work = [(root, iter(sorted(edges.get(root, ()) & set(nodes))))]
        index[root] = index_counter[0]; lowlink[root] = index_counter[0]; index_counter[0] += 1
        stack.append(root); on_stack.add(root)
        while work:
            node, it = work[-1]
            advanced = False
            for succ in it:
                if succ not in index:
                    index[succ] = index_counter[0]; lowlink[succ] = index_counter[0]; index_counter[0] += 1
                    stack.append(succ); on_stack.add(succ)
                    work.append((succ, iter(sorted(edges.get(succ, ()) & set(nodes)))))
                    advanced = True
                    break
                elif succ in on_stack:
                    lowlink[node] = min(lowlink[node], index[succ])
            if advanced:
                continue
            # finishing node
            work.pop()
            if work:
                parent = work[-1][0]
                lowlink[parent] = min(lowlink[parent], lowlink[node])
            if lowlink[node] == index[node]:
                comp = []
                while True:
                    w = stack.pop(); on_stack.discard(w); comp.append(w)
                    if w == node:
                        break
                result.append(comp)
    return result

def build_graph(workbook):
    """Returns (deps, rev_deps, topo_order_of_formula_cells, cycle_cells_set).
    deps: formula cell key -> set of formula-cell keys it depends on (only formula cells matter for ordering).
    All-cell deps available via collect_refs at eval time."""
    formula_keys = []
    key_set = set()
    for sh in workbook.sheets:
        for (r, c), cell in sh.cells.items():
            if cell.formula is not None:
                k = (sh.name, r, c)
                formula_keys.append(k)
                key_set.add(k)
    deps = {}
    for sh in workbook.sheets:
        for (r, c), cell in sh.cells.items():
            if cell.formula is None or cell.ast is None:
                continue
            k = (sh.name, r, c)
            refs = collect_refs(cell.ast, sh.name, workbook)
            deps[k] = {x for x in refs if x in key_set}
    # Ensure every formula key present
    for k in formula_keys:
        deps.setdefault(k, set())
    sccs = tarjan_scc(key_set, deps)
    cycle_cells = set()
    for comp in sccs:
        if len(comp) > 1:
            cycle_cells.update(comp)
        elif len(comp) == 1:
            n = comp[0]
            if n in deps.get(n, set()):
                cycle_cells.add(n)
    # Topo order (dependencies first) excluding cycle cells: Kahn on acyclic remainder
    acyclic = key_set - cycle_cells
    order = []
    visited = set()
    # Iterative DFS post-order over acyclic subgraph (deps restricted to acyclic)
    for start in sorted(acyclic):
        if start in visited:
            continue
        stack = [(start, False)]
        while stack:
            node, processed = stack.pop()
            if processed:
                if node not in visited:
                    visited.add(node)
                    order.append(node)
                continue
            if node in visited:
                continue
            stack.append((node, True))
            for d in sorted(deps.get(node, set()) & acyclic, reverse=True):
                if d not in visited:
                    stack.append((d, False))
    order.extend(sorted(cycle_cells))
    # Reverse deps for trace/break convenience
    rev = {}
    for k, ds in deps.items():
        for d in ds:
            rev.setdefault(d, set()).add(k)
    return deps, rev, order, cycle_cells, key_set
