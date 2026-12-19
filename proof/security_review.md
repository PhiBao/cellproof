# Security review (T34)

Scope: all product code under `cellproof/`, CLI entry points, generated-code
path, HTML/JSON report path, and the test suite's hostile-input coverage.
Method: code read-through against AGENTS.md §16, grep scans, hostile/fuzz
tests (`tests/test_security_hostile.py`, `tests/test_fuzz_formulas.py`,
`tests/test_fuzz_xlsx.py`, `tests/test_repo_hygiene.py`).

## Verified controls

- **Untrusted archives:** ZIP read without extraction; encrypted entries
  rejected; compression-ratio (100:1), per-entry (100 MB), total
  uncompressed (200 MB), entry-count (2,000) and compressed-size (50 MB)
  limits; traversal/absolute/drive-letter member names never opened;
  duplicate members rejected. Corrupt/truncated/deflate-damaged archives
  raise controlled `InputError` (fuzz-found zlib leak fixed by broadening
  archive error handling; regression-covered).
- **XML:** DOCTYPE/ENTITY declarations rejected before parsing; stdlib
  ElementTree with no external resolution; malformed parts are controlled
  errors.
- **Formulas:** AST-only evaluation; no `eval`/`exec` anywhere in product
  code (verified by grep; the one former internal `exec` for template-key
  discovery was replaced with static parsing). Whitelisted function
  dispatch; recursion/depth limits; whole-column/row refs bounded to the
  used area; finite ranges capped at 1M cells; blocked functions
  (`WEBSERVICE`, `RTD`, `STOCKHISTORY`, external refs) never touch network
  or disk; macros inventoried, never executed.
- **Reports:** every workbook-derived string is HTML/JSON-escaped (tested
  with `<script>` sheet values); reports contain no external URLs, scripts,
  fonts, or requests; CSP-friendly (`referrer: no-referrer`).
- **Generated code:** whitelisted AST translation with `repr`-escaped
  literals and index-based identifiers; no `eval`/`exec`/imports beyond
  stdlib in generated modules; tests assert no `cellproof` import and run
  generated code in a subprocess sandbox.
- **CLI/paths:** input workbook is never overwritten (explicit check);
  outputs written only to requested paths; user errors print concise
  messages with exit 3 (no tracebacks); internal errors exit 4.
- **Secrets:** none required or used; `.env.example` carries no values;
  tracked-text secret scan clean (`tests/test_repo_hygiene.py`).
- **No network/subprocess in product code:** grep-verified
  (`requests`/`urllib`/`socket`/`http`/`subprocess` imports: none).

## Known weaknesses (accepted, documented)

- Evaluator per-function exception handling converts unexpected internal
  errors to `#VALUE!` for robustness; fuzz tests bound this, but a novel
  semantic crash path would surface as a value error rather than exit 4.
  Mitigated by table tests per function.
- Break-scan re-evaluates the workbook per mutation (bounded inputs/
  findings); very large workbooks may be slow but cannot hang unbounded
  (caps + archive/cell limits).
- `TEXT` has no compile template (refused loudly, documented).

## Verdict

No critical/high unaddressed findings. Controls above are covered by
automated tests in the one-command suite.
