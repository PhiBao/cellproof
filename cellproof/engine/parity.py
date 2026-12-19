"""Parity comparison: computed vs Excel cached values (DECISIONS D09, D10)."""
from dataclasses import dataclass, field
from ..model import Value, Kind, ParityFinding
from ..errors import check_exit_code
from .values import is_err

@dataclass
class ParityReport:
    findings: list = field(default_factory=list)  # all formula cells classified
    counts: dict = field(default_factory=dict)
    exit_code: int = 0
    has_findings: bool = False
    has_partial: bool = False
    tolerance: float = 1e-9

def values_match(computed, cached, tol_factor=1e-9):
    if computed.kind is not cached.kind:
        return False
    if computed.kind is Kind.BLANK:
        return True
    if computed.kind is Kind.NUMBER:
        return abs(computed.data - cached.data) <= max(tol_factor, tol_factor * max(abs(computed.data), abs(cached.data)))
    if computed.kind is Kind.ERROR:
        return computed.data == cached.data
    return computed.data == cached.data

def classify(workbook, eval_result, tol_factor=1e-9):
    counts = {"total": 0, "match": 0, "mismatch": 0, "missing_cached": 0, "unsupported": 0, "blocked": 0, "cycle": 0, "volatile": 0, "error": 0}
    findings = []
    for sh in workbook.sheets:
        for (r, c) in sorted(sh.cells.keys()):
            cell = sh.cells[(r, c)]
            if cell.formula is None:
                continue
            counts["total"] += 1
            res = eval_result.results.get((sh.name, r, c))
            computed = res.value if res else Value.error("#VALUE!")
            status = res.status if res else "error"
            cached = cell.cached
            if cell.parse_error or status == "unsupported":
                cls = "unsupported"; detail = cell.parse_error or "Unsupported function or construct"
            elif status == "blocked":
                cls = "blocked"; detail = "Blocked external/network reference"
            elif status == "cycle":
                cls = "cycle"; detail = "Circular reference"
            elif status == "volatile":
                cls = "volatile"; detail = "Volatile function; not recomputed"
            elif cached is None:
                cls = "missing_cached"; detail = "No cached value stored by Excel"
            elif values_match(computed, cached, tol_factor):
                cls = "match"; detail = ""
            elif isinstance(computed, Value) and computed.kind is Kind.ERROR and computed.data in ("#UNSUPPORTED!", "#BLOCKED!", "#CYCLE!", "#VOLATILE!"):
                cls = computed.data.strip("#!").lower(); detail = computed.data
            else:
                cls = "mismatch"
                if isinstance(computed, Value) and computed.kind is Kind.ERROR:
                    detail = f"Recomputed error {computed.data}; cached {_fmt(cached)}"
                    cls = "mismatch"
                else:
                    detail = f"computed {_fmt(computed)} vs cached {_fmt(cached)}"
            counts[cls] = counts.get(cls, 0) + 1
            findings.append(ParityFinding(sheet=sh.name, ref=cell.ref, row=r, col=c, classification=cls,
                                          computed=computed, cached=cached, formula=cell.formula or "", detail=detail))
    has_partial = counts.get("unsupported", 0) > 0 or counts.get("blocked", 0) > 0 or counts.get("volatile", 0) > 0 or counts.get("missing_cached", 0) > 0
    has_findings = counts.get("mismatch", 0) > 0 or counts.get("cycle", 0) > 0
    report = ParityReport(findings=findings, counts=counts, has_partial=has_partial, has_findings=has_findings, tolerance=tol_factor)
    report.exit_code = check_exit_code(has_findings, has_partial)
    return report

def _fmt(v):
    if v is None:
        return "(none)"
    if isinstance(v, Value):
        if v.kind is Kind.BLANK:
            return "(blank)"
        return str(v.data)
    return str(v)
