"""Deterministic versioned JSON reports."""
import hashlib
from ..model import Value, Kind

def _v(v):
    if v is None:
        return None
    if isinstance(v, Value):
        if v.kind is Kind.BLANK:
            return {"kind": "blank", "value": None}
        return {"kind": v.kind.value, "value": v.data}
    return {"kind": "value", "value": v}

def _source_meta(path):
    h = ""
    size = 0
    try:
        data = open(path, "rb").read()
        h = hashlib.sha256(data).hexdigest()
        size = len(data)
    except Exception:
        pass
    import os
    return {"file": os.path.basename(path) if path else "", "sha256": h, "size_bytes": size}

def check_report(workbook, parity, diagnostics, source_path):
    return {
        "schema": "cellproof.check/v1",
        "source": _source_meta(source_path),
        "date_system": workbook.date_system,
        "sheets": [s.name for s in workbook.sheets],
        "counts": parity.counts,
        "tolerance": parity.tolerance,
        "exit_code": parity.exit_code,
        "findings": [
            {"cell": f.ref, "sheet": f.sheet, "formula": f.formula, "classification": f.classification,
             "computed": _v(f.computed), "cached": _v(f.cached), "detail": f.detail}
            for f in parity.findings if f.classification != "match"],
        "matches": parity.counts.get("match", 0),
        "diagnostics": [{"sheet": d.sheet, "cell": d.cell, "kind": d.kind, "message": d.message} for d in diagnostics],
    }

def break_report(workbook, findings, diagnostics, stats, source_path):
    return {
        "schema": "cellproof.break/v1",
        "source": _source_meta(source_path),
        "stats": stats,
        "findings": [
            {"input": f.input_ref, "original": _v(f.original), "trigger": _v(f.trigger),
             "affected_count": len(f.affected), "affected": f.affected,
             "first_error_ref": f.first_error_ref, "first_error_code": f.first_error_code, "focus_hit": f.focus_hit}
            for f in findings],
        "diagnostics": [{"sheet": d.sheet, "cell": d.cell, "kind": d.kind, "message": d.message} for d in diagnostics],
    }

def trace_report(root, causes):
    def node_dict(n):
        return {"ref": n.ref, "formula": n.formula, "value": _v(n.value), "status": n.status,
                "note": n.note, "children": [node_dict(c) for c in n.children]}
    return {"schema": "cellproof.trace/v1", "root": node_dict(root) if root else None, "root_causes": causes}

def compile_report(result, outputs, out_path, tests_path):
    return {
        "schema": "cellproof.compile/v1",
        "outputs": outputs,
        "cone_cells": len(result.cone_refs),
        "inputs": result.inputs,
        "blocking": result.blocking,
        "module": out_path,
        "tests": tests_path,
    }
