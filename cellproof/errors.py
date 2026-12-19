"""Error taxonomy and exit-code policy (DECISIONS D10)."""
EXIT_PASS = 0
EXIT_FINDINGS = 1
EXIT_PARTIAL = 2
EXIT_INPUT = 3
EXIT_INTERNAL = 4

class CellproofError(Exception):
    exit_code = EXIT_INTERNAL
    kind = "internal"
    def __init__(self, message, location=None):
        super().__init__(message)
        self.message = message
        self.location = location

class InputError(CellproofError):
    exit_code = EXIT_INPUT
    kind = "input"

class LimitError(CellproofError):
    exit_code = EXIT_INPUT
    kind = "limit"

class ParseError(CellproofError):
    exit_code = EXIT_PARTIAL
    kind = "parse"

class UnsupportedError(CellproofError):
    exit_code = EXIT_PARTIAL
    kind = "unsupported"

class BlockedError(CellproofError):
    exit_code = EXIT_PARTIAL
    kind = "blocked"

class CompileRefused(CellproofError):
    exit_code = EXIT_PARTIAL
    kind = "compile_refused"

class InternalError(CellproofError):
    exit_code = EXIT_INTERNAL
    kind = "internal"

def check_exit_code(has_findings: bool, has_partial: bool) -> int:
    """Precedence for `check`: partial (2) > findings (1) > pass (0)."""
    if has_partial:
        return EXIT_PARTIAL
    if has_findings:
        return EXIT_FINDINGS
    return EXIT_PASS

def break_exit_code(has_findings: bool, has_partial: bool) -> int:
    if has_findings:
        return EXIT_FINDINGS
    if has_partial:
        return EXIT_PARTIAL
    return EXIT_PASS
