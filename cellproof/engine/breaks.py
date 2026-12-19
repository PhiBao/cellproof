"""Deterministic single-input break-scan (DECISIONS D11)."""
from ..model import Value, Kind, BreakFinding, Diagnostic
from .graph import collect_refs

MUTATIONS = [
    ("0", Value.number(0.0)),
    ("-1", Value.number(-1.0)),
    ("blank", Value.blank()),
    ("1000000000000", Value.number(1000000000000.0)),
    ("\"x\"", Value.text("x")),
]

def is_error_value(v):
    return isinstance(v, Value) and v.kind is Kind.ERROR and v.data not in ("#UNSUPPORTED!", "#BLOCKED!", "#CYCLE!", "#VOLATILE!")

def discover_inputs(engine, explicit=None):
    """Inputs: non-formula numeric/blank cells referenced (transitively via formula deps) by formulas.
    Explicit: list of (sheet,row,col) overrides discovery."""
    wb = engine.wb
    if explicit:
        return list(explicit)
    # Transitively referenced cells: all deps of all formula cells (collect_refs is direct; direct referenced literals are the inputs that matter for single mutation).
    refs = set()
    for sh in wb.sheets:
        for (r, c), cell in sh.cells.items():
            if cell.formula is not None and cell.ast is not None:
                try:
                    refs |= collect_refs(cell.ast, sh.name, wb)
                except Exception:
                    pass
    inputs = []
    sheet_order = {s.name: i for i, s in enumerate(wb.sheets)}
    for (sh_name, r, c) in sorted(refs, key=lambda k: (sheet_order.get(k[0], 99), k[1], k[2])):
        sh = wb.sheet_by_name.get(sh_name)
        if sh is None:
            continue
        cell = sh.cells.get((r, c))
        if cell is None:
            # Blank referenced cell (implicit input): include for mutation to non-blank? Original blank -> trigger blank is no-op; skip implicit blanks to keep findings meaningful.
            continue
        if cell.formula is not None:
            continue
        from ..model import literal_value
        v = literal_value(cell)
        if isinstance(v, Value) and v.kind is Kind.TEXT:
            continue  # only numeric/blank inputs per spec
        inputs.append((sh_name, r, c))
    return inputs

def find_breaks(engine, baseline, explicit_inputs=None, focus=None, max_inputs=200, max_findings=20, mutations=None):
    """baseline: EvaluationResult without overrides. Returns (findings, diagnostics, stats)."""
    wb = engine.wb
    inputs = discover_inputs(engine, explicit_inputs)
    diagnostics = []
    discovered = len(inputs)
    if len(inputs) > max_inputs:
        diagnostics.append(Diagnostic(None, None, "limit", f"Input discovery found {len(inputs)} inputs; scanning first {max_inputs} (limit)."))
        inputs = inputs[:max_inputs]
    sheet_order = {s.name: i for i, s in enumerate(wb.sheets)}
    findings = []
    tried = 0
    focus_key = None
    if focus:
        focus_key = focus  # (sheet,row,col)
    # Baseline error refs (pre-existing Excel errors)
    baseline_errors = {}
    for k, res in baseline.results.items():
        if is_error_value(res.value):
            baseline_errors[k] = res.value.data
    sh_by_name = wb.sheet_by_name
    mut_list = mutations if mutations else MUTATIONS
    for (sh_name, r, c) in inputs:
        sh = sh_by_name[sh_name]
        cell = sh.cells.get((r, c))
        from ..model import literal_value
        original = cell and literal_value(cell)
        if original is None:
            original = Value.blank()
        for label, trigger in mut_list:
            # Skip no-op mutation (trigger equals original for numbers/blank)
            if isinstance(original, Value) and original.kind is Kind.BLANK and trigger.kind is Kind.BLANK:
                continue
            if isinstance(original, Value) and original.kind is Kind.NUMBER and trigger.kind is Kind.NUMBER and original.data == trigger.data:
                continue
            tried += 1
            res2 = engine.evaluate(overrides={(sh_name, r, c): trigger})
            newly = []
            for k in sorted(res2.results.keys(), key=lambda kk: (sheet_order.get(kk[0], 99), kk[1], kk[2])):
                v2 = res2.results[k].value
                if not is_error_value(v2):
                    continue
                if k not in baseline_errors:
                    newly.append(k)
            if newly:
                first = newly[0]
                focus_hit = focus_key is not None and focus_key in newly
                cell_ref = sh.cells[(r, c)].ref if (r, c) in sh.cells else f"{sh_name}!{r},{c}"
                affected_refs = []
                for (s2, r2, c2) in newly:
                    sh2 = sh_by_name[s2]
                    cc = sh2.cells.get((r2, c2))
                    affected_refs.append(cc.ref if cc else f"{s2}!{r2},{c2}")
                findings.append(BreakFinding(
                    input_sheet=sh_name, input_ref=cell_ref, input_row=r, input_col=c,
                    original=original, trigger=trigger, affected=affected_refs,
                    first_error_ref=affected_refs[0], first_error_code=res2.results[first].value.data,
                    focus_hit=focus_hit))
            # Continue other mutations for same input (each trigger is separate finding candidate)
    # Rank: focus hits first? Spec: count desc, focus affected, then coords. Apply: primary focus_hit desc only if focus given, then count desc, then input coords, then trigger label order.
    def rank_key(f):
        return (0 if f.focus_hit else 1, -len(f.affected), sheet_order.get(f.input_sheet, 99), f.input_row, f.input_col, str(f.trigger.data))
    findings.sort(key=rank_key)
    total_found = len(findings)
    if total_found > max_findings:
        diagnostics.append(Diagnostic(None, None, "limit", f"Found {total_found} break inputs; reporting top {max_findings} (limit)."))
        findings = findings[:max_findings]
    stats = {"inputs_discovered": discovered, "inputs_scanned": len(inputs), "mutations_tried": tried, "breaks_found": total_found}
    return findings, diagnostics, stats
