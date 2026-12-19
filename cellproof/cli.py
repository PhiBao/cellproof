"""Cellproof CLI: check / break / trace / compile (ARCHITECTURE §6)."""
import argparse, json, os, sys
from pathlib import Path

from . import __version__
from .errors import InputError, LimitError, CellproofError, EXIT_INPUT, EXIT_INTERNAL
from .xlsx.reader import read_workbook
from .xlsx.refs import parse_cell_address
from .report.console import Paint, use_color, block_check, block_break, block_trace, block_compile
from .model import Value

def _err_exit(msg, code=EXIT_INPUT, debug=False, exc=None):
    print(f"error: {msg}", file=sys.stderr)
    if debug and exc is not None:
        import traceback
        traceback.print_exception(exc)
    return code

def _check_output_paths(input_path, outputs):
    inp = os.path.abspath(input_path) if input_path else None
    for o in outputs:
        if o and inp and os.path.abspath(o) == inp:
            raise InputError(f"Refusing to overwrite input workbook: {o}")

def _write_json(path, data):
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    Path(path).write_text(text, encoding="utf-8")

def _load(path, max_uncompressed_mb=None):
    return read_workbook(path=path, source_path=path,
                         max_uncompressed=int(max_uncompressed_mb) * 1024 * 1024 if max_uncompressed_mb else None)

def _parse_cell(text):
    try:
        return parse_cell_address(text)
    except ValueError as e:
        raise InputError(f"Invalid cell reference {text!r}: {e}") from e

def _engine_evaluate(workbook, overrides=None):
    from .engine.evaluator import Engine
    eng = Engine(workbook)
    return eng, eng.evaluate(overrides=overrides)

def _parse_literal(text):
    s = text.strip()
    if s == "" or s.lower() in ("blank", "none", "null"):
        return Value.blank()
    if s.lower() == "true":
        return Value.bool(True)
    if s.lower() == "false":
        return Value.bool(False)
    try:
        return Value.number(float(s))
    except ValueError:
        return Value.text(text)

def _parse_set_args(items, wb):
    overrides = {}
    for item in items or []:
        if "=" not in item:
            raise InputError(f"--set expects CELL=VALUE, got {item!r}")
        cell_s, val_s = item.split("=", 1)
        sn, r, c = _parse_cell(cell_s.strip())
        sn = _sheet_for(wb, sn, cell_s.strip())
        overrides[(sn, r, c)] = _parse_literal(val_s)
    return overrides

def _sheet_for(workbook, sheet_name, cell_str):
    if sheet_name:
        return sheet_name
    if len(workbook.sheets) == 1:
        return workbook.sheets[0].name
    raise InputError(f"Cell {cell_str!r} needs a sheet prefix (workbook has multiple sheets)")

def cmd_check(args):
    paint = Paint(use_color(args.no_color))
    _check_output_paths(args.workbook, [args.json, args.html])
    wb = _load(args.workbook, getattr(args, 'max_uncompressed_mb', None))
    if args.max_cells is not None and wb.total_cells > args.max_cells:
        raise LimitError(f"Workbook has {wb.total_cells} cells; limit is {args.max_cells}")
    if args.max_formulas is not None and wb.formula_count > args.max_formulas:
        raise LimitError(f"Workbook has {wb.formula_count} formula cells; limit is {args.max_formulas}")
    eng, res = _engine_evaluate(wb)
    from .engine.parity import classify
    parity = classify(wb, res, tol_factor=args.tolerance)
    sys.stdout.write(block_check(wb, parity, res.diagnostics + wb.diagnostics, args.workbook, paint))
    if args.json:
        from .report.json_report import check_report
        _write_json(args.json, check_report(wb, parity, res.diagnostics, args.workbook))
    if args.html:
        from .report.html_report import render_check_html
        from .engine.trace import trace_cell, render_trace_lines
        traces = []
        shown = [f for f in parity.findings if f.classification != "match"][:3]
        for f in shown:
            root, causes = trace_cell(eng, res, f.sheet, f.row, f.col)
            if root:
                traces.append((f.ref, "\n".join(render_trace_lines(root)), causes))
        Path(args.html).write_text(render_check_html(wb, parity, res.diagnostics + wb.diagnostics, args.workbook, traces=traces), encoding="utf-8")
    return parity.exit_code

def cmd_trace(args):
    paint = Paint(use_color(args.no_color))
    _check_output_paths(args.workbook, [args.json])
    wb = _load(args.workbook)
    sheet_name, row, col = _parse_cell(args.cell)
    sheet_name = _sheet_for(wb, sheet_name, args.cell)
    if sheet_name not in wb.sheet_by_name:
        raise InputError(f"Sheet not found: {sheet_name}")
    sh = wb.sheet_by_name[sheet_name]
    if (row, col) not in sh.cells:
        raise InputError(f"Cell not found: {args.cell}")
    overrides = _parse_set_args(args.set, wb) if getattr(args, "set", None) else None
    eng, res = _engine_evaluate(wb, overrides=overrides)
    from .engine.trace import trace_cell
    root, causes = trace_cell(eng, res, sheet_name, row, col, max_depth=args.max_depth)
    if root is None:
        raise InputError(f"Cannot trace {args.cell}")
    sys.stdout.write(block_trace(root, causes, paint))
    if args.json:
        from .report.json_report import trace_report
        _write_json(args.json, trace_report(root, causes))
    return 0

def cmd_break(args):
    paint = Paint(use_color(args.no_color))
    _check_output_paths(args.workbook, [args.json, args.html])
    wb = _load(args.workbook)
    eng, res = _engine_evaluate(wb)
    explicit = None
    if args.inputs:
        explicit = []
        for item in args.inputs:
            for piece in item.split(","):
                piece = piece.strip()
                if not piece:
                    continue
                sn, r, c = _parse_cell(piece)
                sn = _sheet_for(wb, sn, piece)
                explicit.append((sn, r, c))
    focus_key = None
    if args.focus:
        sn, r, c = _parse_cell(args.focus)
        sn = _sheet_for(wb, sn, args.focus)
        focus_key = (sn, r, c)
    from .engine.breaks import find_breaks
    from .errors import break_exit_code
    mutations = None
    if getattr(args, "values", None):
        tokens = []
        for chunk in args.values:
            tokens += [x.strip() for x in chunk.split(",") if x.strip() != ""]
        mutations = []
        for tok in tokens:
            v = _parse_literal(tok)
            label = "blank" if v.is_blank else ('"%s"' % v.data if v.kind.value == "text" else str(v.data))
            mutations.append((label, v))
    findings, diags, stats = find_breaks(eng, res, explicit_inputs=explicit, focus=focus_key,
                                         max_inputs=args.max_inputs, max_findings=args.max_findings,
                                         mutations=mutations)
    sys.stdout.write(block_break(wb, findings, diags, stats, args.workbook, paint))
    exit_code = break_exit_code(bool(findings), bool(diags))
    if args.json:
        from .report.json_report import break_report
        _write_json(args.json, break_report(wb, findings, diags, stats, args.workbook))
    if args.html:
        from .report.html_report import render_break_html
        Path(args.html).write_text(render_break_html(wb, findings, diags, stats, args.workbook), encoding="utf-8")
    return exit_code

def cmd_compile(args):
    paint = Paint(use_color(args.no_color))
    cells = args.cell or []
    if not cells:
        raise InputError("compile requires at least one --cell")
    tests_path = args.tests
    _check_output_paths(args.workbook, [args.out, tests_path])
    wb = _load(args.workbook)
    eng, res = _engine_evaluate(wb)
    outputs = []
    for cs in cells:
        sn, r, c = _parse_cell(cs)
        sn = _sheet_for(wb, sn, cs)
        outputs.append((sn, r, c))
    from .compile.codegen import compile_cells, verify_compiled, stress_verify
    from .compile.tests_gen import generate_tests
    result = compile_cells(wb, eng, res, outputs)
    out_labels = [wb.sheet_by_name[s].cells[(r, c)].ref if (r, c) in wb.sheet_by_name[s].cells else f"{s}!{r},{c}" for s, r, c in outputs]
    if result.blocking:
        sys.stdout.write(block_compile(result, out_labels, args.out, tests_path, paint))
        if args.json:
            from .report.json_report import compile_report
            _write_json(args.json, compile_report(result, out_labels, args.out, tests_path))
        return 2
    if not tests_path:
        stem = Path(args.out).stem
        tests_path = str(Path(args.out).with_name(f"test_{stem}.py"))
    Path(args.out).write_text(result.module_text, encoding="utf-8")
    result.tests_text = generate_tests(wb, result, outputs, module_stem=Path(args.out).stem)
    Path(tests_path).write_text(result.tests_text, encoding="utf-8")
    mismatches = verify_compiled(args.out, getattr(result, "cone_detail", []))
    if mismatches:
        for p in (args.out, tests_path):
            try:
                os.unlink(p)
            except OSError:
                pass
        print("Cellproof compile")
        print("")
        print(f"FAIL — compiled module does not reproduce Excel cached values ({len(mismatches)} mismatch(es)); no files kept:")
        for m in mismatches[:20]:
            print(f"  {m}")
        print("")
        return 1
    stress_n = getattr(args, "stress", 50)
    if stress_n and stress_n > 0:
        mism, ran = stress_verify(wb, eng, result, args.out, scenarios=stress_n)
        if mism:
            for p in (args.out, tests_path):
                try:
                    os.unlink(p)
                except OSError:
                    pass
            print("Cellproof compile")
            print("")
            print(f"FAIL — stress verification failed ({len(mism)} mismatch(es) in {ran} scenario(s)); no files kept:")
            for m in mism[:20]:
                print(f"  {m}")
            print("")
            return 1
        result.stress_scenarios = ran
    sys.stdout.write(block_compile(result, out_labels, args.out, tests_path, paint))
    if getattr(result, "stress_scenarios", 0):
        print(f"Stress-verified: {result.stress_scenarios} randomized input scenarios match the engine.")
    if args.json:
        from .report.json_report import compile_report
        rep = compile_report(result, out_labels, args.out, tests_path)
        rep["stress_scenarios"] = getattr(result, "stress_scenarios", 0)
        _write_json(args.json, rep)
    return 0

class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        print(f"error: {message}", file=sys.stderr)
        sys.exit(EXIT_INPUT)

def build_parser():
    p = _Parser(prog="python3 -m cellproof", description="Cellproof — prove the spreadsheet. Recalculate .xlsx offline, verify vs Excel cached values, find break inputs, compile cells to tested Python.")
    p.add_argument("--version", action="version", version=f"cellproof {__version__}")
    p.add_argument("--debug", action="store_true", help="show tracebacks for internal errors")
    sub = p.add_subparsers(dest="command", parser_class=_Parser)

    sp = sub.add_parser("check", help="Recalculate workbook and verify against Excel cached values")
    sp.add_argument("workbook")
    sp.add_argument("--json", dest="json", default=None)
    sp.add_argument("--html", dest="html", default=None)
    sp.add_argument("--tolerance", type=float, default=1e-9)
    sp.add_argument("--max-cells", type=int, default=None)
    sp.add_argument("--max-formulas", type=int, default=None)
    sp.add_argument("--max-uncompressed-mb", type=int, default=None)
    sp.add_argument("--no-color", action="store_true")
    sp.set_defaults(func=cmd_check)

    sp = sub.add_parser("break", help="Find single input values that break downstream formulas")
    sp.add_argument("workbook")
    sp.add_argument("--inputs", action="append", default=None, help="Comma-separated input cells (repeatable); overrides discovery")
    sp.add_argument("--focus", default=None)
    sp.add_argument("--max-inputs", type=int, default=200)
    sp.add_argument("--max-findings", type=int, default=20)
    sp.add_argument("--values", action="append", default=None, help="Comma-separated custom mutation values (default: 0,-1,blank,1000000000000,x)")
    sp.add_argument("--json", dest="json", default=None)
    sp.add_argument("--html", dest="html", default=None)
    sp.add_argument("--no-color", action="store_true")
    sp.set_defaults(func=cmd_break)

    sp = sub.add_parser("trace", help="Trace a cell to its root causes")
    sp.add_argument("workbook")
    sp.add_argument("cell")
    sp.add_argument("--json", dest="json", default=None)
    sp.add_argument("--set", action="append", default=None, help="Override an input cell for the scenario, e.g. Sheet1!B4=0 (repeatable)")
    sp.add_argument("--max-depth", type=int, default=12)
    sp.add_argument("--no-color", action="store_true")
    sp.set_defaults(func=cmd_trace)

    sp = sub.add_parser("compile", help="Compile output cell(s) to standalone tested Python")
    sp.add_argument("workbook")
    sp.add_argument("--cell", action="append", required=True, help="Output cell, e.g. Sheet1!D42 (repeatable)")
    sp.add_argument("--out", required=True)
    sp.add_argument("--tests", default=None)
    sp.add_argument("--stress", type=int, default=50, help="Differential stress scenarios for the generated module (0 disables; default 50)")
    sp.add_argument("--json", dest="json", default=None)
    sp.add_argument("--no-color", action="store_true")
    sp.set_defaults(func=cmd_compile)

    sp = sub.add_parser("version", help="Print version")
    sp.set_defaults(func=lambda a: (print(f"cellproof {__version__}"), 0)[1])
    return p

def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    debug = getattr(args, "debug", False)
    try:
        return args.func(args)
    except CellproofError as e:
        return _err_exit(e.message, e.exit_code, debug=debug, exc=e)
    except BrokenPipeError:
        return 0
    except ValueError as e:
        return _err_exit(str(e), EXIT_INPUT, debug=debug, exc=e)
    except OSError as e:
        return _err_exit(f"Cannot read or write file: {e}", EXIT_INPUT, debug=debug, exc=e)
    except Exception as e:
        return _err_exit(f"Internal error: {e}", EXIT_INTERNAL, debug=debug, exc=e)

if __name__ == "__main__":
    sys.exit(main())
