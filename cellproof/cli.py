"""Cellproof CLI skeleton. Full commands added in later tasks."""
import argparse
import sys

from . import __version__

EPILOG = """commands:
  check     Recalculate workbook and verify against Excel cached values
  break     Find single input values that break downstream formulas
  trace     Trace a cell to its root causes
  compile   Compile an output cell to standalone tested Python

Planned commands check/break/trace/compile are implemented progressively.
Try: python3 -m cellproof check examples/real_model.xlsx
"""

def build_parser():
    p = argparse.ArgumentParser(prog="python3 -m cellproof", description="Cellproof — prove the spreadsheet. Recalculate .xlsx offline, verify vs Excel cached values, find break inputs, compile cells to tested Python.")
    p.add_argument("--version", action="version", version=f"cellproof {__version__}")
    sub = p.add_subparsers(dest="command")
    for name, help_text in [("check", "Recalculate and verify"), ("break", "Find break inputs"), ("trace", "Trace a cell"), ("compile", "Compile cell to Python")]:
        sp = sub.add_parser(name, help=help_text)
        sp.add_argument("args", nargs="*", help="arguments")
    return p

def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    # Full dispatch is implemented in later tasks; keep skeleton honest.
    print(f"cellproof {args.command}: not yet implemented (build in progress)", file=sys.stderr)
    return 3

if __name__ == "__main__":
    sys.exit(main())
