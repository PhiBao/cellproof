"""Console reports. Color only on TTY (and NO_COLOR unset); labels always present."""
import os, sys
from ..model import Value, Kind

def use_color(no_color_flag=False):
    if no_color_flag:
        return False
    if os.environ.get("NO_COLOR") is not None:
        return False
    return sys.stdout.isatty()

class Paint:
    def __init__(self, enabled):
        self.enabled = enabled
    def wrap(self, code, s):
        return f"\x1b[{code}m{s}\x1b[0m" if self.enabled else s
    def green(self, s): return self.wrap("32", s)
    def red(self, s): return self.wrap("31", s)
    def yellow(self, s): return self.wrap("33", s)
    def bold(self, s): return self.wrap("1", s)

def fmt_value(v):
    if v is None:
        return "(no cached value)"
    if isinstance(v, Value):
        if v.kind is Kind.BLANK:
            return "(blank)"
        return str(v.data)
    return str(v)

def verdict_word(report):
    if report.exit_code == 0:
        return "PASS"
    if report.exit_code == 1:
        return "FAIL"
    if report.exit_code == 2:
        return "PARTIAL"
    return "ERROR"

def _verdict_line(word, paint):
    if word == "PASS":
        return paint.green(paint.bold("PASS"))
    if word == "FAIL":
        return paint.red(paint.bold("FAIL"))
    if word == "PARTIAL":
        return paint.yellow(paint.bold("PARTIAL"))
    return paint.red(paint.bold(word))

def block_check(workbook, parity, diagnostics, source_name, paint):
    counts = parity.counts
    word = verdict_word(parity)
    lines = []
    lines.append(f"Cellproof check  {source_name}")
    lines.append(f"Sheets: {len(workbook.sheets)}  Formula cells: {counts.get('total', 0)}  Date system: {workbook.date_system}")
    lines.append("")
    parts = [f"{counts.get('match',0)} match"]
    if counts.get("mismatch"): parts.append(f"{counts['mismatch']} mismatch")
    if counts.get("unsupported"): parts.append(f"{counts['unsupported']} unsupported")
    if counts.get("blocked"): parts.append(f"{counts['blocked']} blocked")
    if counts.get("cycle"): parts.append(f"{counts['cycle']} cycles")
    if counts.get("volatile"): parts.append(f"{counts['volatile']} volatile")
    if counts.get("missing_cached"): parts.append(f"{counts['missing_cached']} missing cached")
    if counts.get("total", 0) == 0:
        summary = "0 formula cells; nothing to verify."
    elif word == "PASS":
        summary = f"All {counts.get('match',0)} formula cells match Excel's cached values."
    elif word == "FAIL":
        summary = "Findings: " + ", ".join(parts) + "."
    else:
        summary = "Partial coverage: " + ", ".join(parts) + ". Unsupported/volatile/missing cells are excluded from match counts."
    lines.append(f"{_verdict_line(word, paint)} — {summary}")
    lines.append("")
    # Metrics row
    lines.append(f"  match={counts.get('match',0)}  mismatch={counts.get('mismatch',0)}  unsupported={counts.get('unsupported',0)}  blocked={counts.get('blocked',0)}  cycles={counts.get('cycle',0)}  volatile={counts.get('volatile',0)}  missing_cached={counts.get('missing_cached',0)}")
    # Grouped findings (non-match)
    order = ["mismatch", "unsupported", "blocked", "cycle", "volatile", "missing_cached"]
    titles = {"mismatch": "Mismatches", "unsupported": "Unsupported", "blocked": "Blocked", "cycle": "Cycles", "volatile": "Volatile", "missing_cached": "Missing cached values"}
    for cls in order:
        items = [f for f in parity.findings if f.classification == cls]
        if not items:
            continue
        lines.append("")
        lines.append(f"{titles[cls]} ({len(items)}):")
        for f in items:
            lines.append(f"  {f.ref}  ={f.formula}")
            lines.append(f"    cached={fmt_value(f.cached)}  computed={fmt_value(f.computed)}" + (f"  {f.detail}" if f.detail else ""))
    # Reader/other diagnostics not already represented
    extra_diags = [d for d in diagnostics if d.kind in ("reader", "external", "macro")]
    if extra_diags:
        lines.append("")
        lines.append("Workbook notes:")
        for d in extra_diags:
            loc = f" {d.cell}" if d.cell else ""
            lines.append(f"  [{d.kind}]{loc} {d.message}")
    lines.append("")
    lines.append("Trace a cell:  python3 -m cellproof trace <workbook> <cell>")
    lines.append("Find breaks:   python3 -m cellproof break <workbook>")
    lines.append("Write HTML:    --html report.html   JSON: --json report.json")
    return "\n".join(lines) + "\n"

def block_break(workbook, findings, diagnostics, stats, source_name, paint):
    lines = []
    lines.append(f"Cellproof break  {source_name}")
    lines.append(f"Inputs scanned: {stats.get('inputs_scanned',0)} of {stats.get('inputs_discovered',0)} discovered  Mutations tried: {stats.get('mutations_tried',0)}")
    lines.append("")
    if findings:
        lines.append(f"{paint.red(paint.bold('FAIL'))} — {len(findings)} break input(s) found.")
    elif diagnostics:
        lines.append(f"{paint.yellow(paint.bold('PARTIAL'))} — no break inputs found, but coverage was limited (see notes).")
    else:
        lines.append(f"{paint.green(paint.bold('PASS'))} — no single-input breaks found.")
    lines.append("")
    for f in findings:
        trig = fmt_value(f.trigger)
        lines.append(f"{f.input_ref} = {trig}  breaks {len(f.affected)} cell(s)" + ("  [focus]" if f.focus_hit else ""))
        lines.append(f"  first error: {f.first_error_ref} {f.first_error_code}")
        shown = f.affected[:12]
        suffix = f" ... (+{len(f.affected)-12} more)" if len(f.affected) > 12 else ""
        lines.append(f"  affected: {', '.join(shown)}{suffix}")
        lines.append(f"  original: {fmt_value(f.original)}")
        lines.append("")
    for d in diagnostics:
        lines.append(f"  note [{d.kind}] {d.message}")
    return "\n".join(lines) + "\n"

def block_trace(root, causes, paint):
    from ..engine.trace import render_trace_lines
    lines = []
    lines.append("Cellproof trace")
    lines.append("")
    lines.extend(render_trace_lines(root))
    lines.append("")
    if causes:
        lines.append("Root causes:")
        for c in causes:
            lines.append(f"  {c['ref']}: {c['reason']}")
    else:
        lines.append("Root causes: none (cell computes without error).")
    lines.append("")
    return "\n".join(lines) + "\n"

def block_compile(result, outputs, out_path, tests_path, paint):
    lines = []
    lines.append("Cellproof compile")
    lines.append("")
    if result.blocking:
        lines.append(f"{paint.yellow(paint.bold('REFUSED'))} — dependency cone contains cells that cannot be compiled:")
        for b in result.blocking:
            lines.append(f"  {b}")
        lines.append("No files were written.")
    else:
        lines.append(f"{paint.green(paint.bold('PASS'))} — compiled {', '.join(outputs)} ({len(result.cone_refs)} cells, {len(result.inputs)} inputs).")
        lines.append(f"  module: {out_path}")
        if tests_path:
            lines.append(f"  tests:  {tests_path}")
    lines.append("")
    return "\n".join(lines) + "\n"
