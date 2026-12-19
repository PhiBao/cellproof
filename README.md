# Cellproof

**Prove the spreadsheet.** Cellproof recalculates any Excel workbook offline, finds the inputs that break it, and compiles an output cell into a standalone, tested Python module.

Discipline: **Precision** · Code Olympics Winter Championship 2026

- Build (no install, no keys, offline): `https://github.com/PhiBao/cellproof`
- Requires: Python 3.10+ only (standard library; zero dependencies)

## Try it in 60 seconds

```bash
git clone https://github.com/PhiBao/cellproof.git && cd cellproof
python3 -m cellproof check examples/real_model.xlsx
python3 -m cellproof break examples/real_model.xlsx
python3 -m cellproof compile examples/real_model.xlsx --cell Sheet1!D11 --cell Sheet1!F7 --out model.py
python3 -m unittest test_model -v
python3 -m unittest discover -s tests -v
```

Expected: `check` prints **PASS** (exit 0) — all 128 formula cells match Excel's
cached values, including VDB/SLN/DB depreciation. `break` prints **FAIL**
(exit 1) with a real finding: `Sheet1!B4 = 0` breaks 65 cells. `compile`
prints **PASS** and the generated tests pass. Full hashes and counts: [`proof/parity_report.md`](proof/parity_report.md),
[`proof/break_report.md`](proof/break_report.md),
[`proof/generated/model.py`](proof/generated/model.py),
[`proof/generated/test_model.py`](proof/generated/test_model.py),
[`docs/CORPUS.md`](docs/CORPUS.md).

## Product

- **What:** an offline spreadsheet proof CLI. It reads `.xlsx`/`.xlsm`,
  recalculates every formula from scratch (no Excel, no LibreOffice, no
  dependencies), verifies against Excel's saved cached values, traces errors
  to root causes, scans input cells for single values that break downstream
  formulas, and compiles an output cell's dependency cone into readable
  standalone Python with generated `unittest` tests.
- **Who:** a data engineer, analyst, or risk/FP&A engineer who inherited a
  critical workbook that must be tested, versioned, or run in a pipeline
  without Excel.
- **Problem:** business logic lives in spreadsheets with no tests, no
  diffable code, silent errors, and stale cached values. Manual
  re-implementation is error-prone; headless Excel is heavy; audit tools are
  static or closed.
- **Value:** turn an untestable workbook into a proof report, a minimal break
  trigger, and tested Python — in one local command.
- **Why now:** `.xlsx` is still the modelling surface, while data teams
  expect everything to be testable code; AI-generated spreadsheets increase
  unreviewed formulas. Cached values inside real `.xlsx` files make
  automated parity proof practical offline.
- **Key insight:** the workbook already contains an oracle — Excel's cached
  values. Cellproof checks its own from-scratch engine against that oracle on
  real files the team did not author, and fails loudly everywhere else.

## User experience

- **Primary workflow:** `check` (verify) -> `trace <cell>` (why) ->
  `break` (what breaks it) -> `compile --cell` (ship it as tested Python).
- **Activation moment:** the first `check` on a real model prints a verdict
  with counts a judge can recount against Excel.
- **Standout moment:** `break` on the bundled real workbook finds that
  setting `Sheet1!B4` (life = 10) to 0 breaks 22 downstream cells through
  `E2 = 100%/B4`, propagating through 65 cells including every depreciation column.
- **Differentiation:** proof + break-scan + standalone code generation in one
  zero-dependency CLI. Console, versioned JSON, and a self-contained HTML
  report (no external requests) for sharing.

## Innovation

- Not "another Excel library": the product is verification, hostile-input
  discovery, and compilation. The engine is from scratch (secure OOXML
  reader, formula parser, dependency graph, Excel-compatible evaluator) so
  the proof is honest: unsupported constructs become `#UNSUPPORTED!` /
  `#BLOCKED!` with diagnostics, never silent wrong numbers.
- Break-scan is deterministic single-input mutation with ranking, not
  random fuzzing: a judge can re-run it and get the identical trigger.
- Generated modules are standalone (stdlib only, no `cellproof` import, no
  `eval`) with `compute()` / `compute_all()` and generated tests asserting
  the cone against Excel's cached values.

## Hackathon relevance

- **Discipline: Precision.** The brief asks for a parser/calculator where
  being right matters, a one-command test suite, named edge cases, and loud
  failure on hostile input. Cellproof ships exactly that test suite
  (`python3 -m unittest discover -s tests -v`) plus fuzz/security tests.
- **Partner prizes:** none exist in this event; no forced integrations.
- **Functionality (30%):** one-command run from a clean clone, no install,
  no keys; real-workbook commands above.
- **Discipline Mastery (30%):** correctness under hostile input (zip bombs,
  DTD entities, cycles, huge ranges, malformed formulas) and test coverage
  named in this README and [`docs/SUPPORTED.md`](docs/SUPPORTED.md).
- **Code Quality (20%):** small single-purpose stdlib modules with typed
  data model, deterministic reports, comments explaining why.
- **Innovation (20%):** cached-value parity proof on real workbooks +
  deterministic break-input discovery + compile-to-tested-Python.

Prior art is acknowledged honestly: `xlcalculator`, `formulas`, `pycel`,
`IronCalc`, `spreadsheet-auditor`, XLSX Cache Doctor, and the Rust project
`recalc-engine/recalc-engine` also recalculate or audit spreadsheets.
Cellproof differentiates on zero-dependency Python, break-scan, tested
code generation, root-cause trace, and Precision hostile-input rigor in one
offline CLI. (See `docs/SUPPORTED.md` for the exact supported set.)

## Provenance

- All project code was written during the hackathon window (18–21 Dec 2026)
  as an AI-assisted build: discovery, specification, and code were produced
  with the OpenCode AI coding agent under founder direction, with
  founder approval gates at direction (Gate 1) and build-package (Gate 2)
  before coding started. The initial agent session landed the task-by-task
  commits quickly inside the window; review-driven fixes followed over the
  next day (see commit history). The team member submitting must be able to
  explain every part; the architecture in `docs/` and modular layout support that.
- Runtime dependencies: **none** (Python standard library only). No starter
  kit code is included.
- Reused (attributed, permissive license): two real Excel workbooks from the
  MIT-licensed `xlcalculator` repository — see [`docs/CORPUS.md`](docs/CORPUS.md)
  and `proof/corpus_manifest.json`. Everything else is new.

## Architecture

```
xlsx (zip+XML) -> workbook model -> formula AST -> dependency graph
  -> evaluator (143 functions) -> parity | trace | break-scan | compile
  -> console / JSON / self-contained HTML
```

No backend, server, database, accounts, or network calls (see
[`docs/architecture.svg`](docs/architecture.svg) and
[`docs/flow.svg`](docs/flow.svg)). The workbook is untrusted input: archive
and XML limits, DTD rejection, bounded ranges, escaped reports, and
whitelisted code generation throughout. Full details: `docs/SUPPORTED.md`
and the module docstrings under `cellproof/`.

## Running

```bash
python3 -m cellproof check  examples/real_model.xlsx            # exit 0 PASS (128/128)
python3 -m cellproof check  examples/real_model.xlsx --html report.html --json report.json
python3 -m cellproof break  examples/real_model.xlsx             # exit 1 (findings) expected here
python3 -m cellproof trace  examples/real_model.xlsx Sheet1!E2
python3 -m cellproof compile examples/real_model.xlsx --cell Sheet1!D11 --cell Sheet1!F7 --out model.py
python3 -m unittest test_model -v                                # generated tests (after compile)
python3 -m unittest discover -s tests -v                         # full suite (one command)
```

- Prerequisites: Python 3.10+. No `pip install`, no environment variables
  (`.env.example` documents this), no build step.
- Exit codes: 0 PASS, 1 findings, 2 partial coverage, 3 invalid input/usage,
  4 internal error. See `docs/SUPPORTED.md`.
- Scenario trace: `python3 -m cellproof trace examples/real_model.xlsx Sheet1!E2 --set Sheet1!B4=0`
- Custom break values: `python3 -m cellproof break examples/real_model.xlsx --values 0,100`
- `compile` overrides: `compute({"Sheet1!B4": 20})` or `compute({"B4": 20})`.
- `compile` self-verifies the generated module against Excel cached values, then
  runs `--stress N` (default 50) randomized input-override scenarios comparing
  the compiled module with the engine; it fails loudly if any scenario diverges.

## Demo

No deployment is needed (the event accepts a runnable build). From a fresh
clone, run the quickstart above. Start with `check` on the real model,
then `break`, then `compile Sheet1!D11 Sheet1!F7` and its generated tests. The HTML
report (`--html`) is a single self-contained file a judge can open offline.

## Verification

- **Implemented and real:** xlsx reader, formula parser, dependency graph,
  evaluator (143 functions), parity vs Excel cached values, trace,
  break-scan, compiler + generated tests, console/JSON/HTML reports.
  Proof on real workbooks: [`proof/parity_report.md`](proof/parity_report.md)
  (128/128 match, 0 mismatches on `real_model.xlsx`) and
  [`proof/break_report.md`](proof/break_report.md).
- **Live/onchain:** not applicable (no deployment, no chain). All processing
  is local and offline.
- **Mocked/simulated:** none in the core claim. Synthetic workbooks in
  `tests/` are labeled test fixtures for edge cases; the shipped proof runs
  on the committed real corpus above. Nothing is stubbed: `--help` has no
  fake commands, and unsupported cells are labeled, never faked as computed.

## Security and reliability

- Threat model: workbook files are untrusted (zip bombs, XML entities,
  formula bombs, malicious strings, output-path collisions). Mitigations:
  archive/XML/size limits, DTD rejection, no extraction to disk, AST-only
  evaluation (no `eval`), whitelisted function dispatch, bounded ranges,
  escaped HTML/JSON, safe generated code, never overwrite the input.
- Permission model: local files only; no network, no secrets, no accounts.
- Failure handling: controlled errors with documented exit codes; hostile
  inputs never crash (fuzz-tested); the hostile corpus lives in
  `tests/test_security_hostile.py` and `tests/test_fuzz_*.py`.

## Limitations and roadmap

- Supported set is exact (see `docs/SUPPORTED.md`): 143 functions including
  depreciation (SLN, DB, DDB, SYD, VDB) and TEXT. Modern dynamic arrays,
  `LET`/`LAMBDA`, `OFFSET`/`INDIRECT`, external links, macros (inventoried,
  never executed), Power Query, and array formulas are reported
  unsupported/blocked. `compile` refuses any unsupported/volatile/cycle cone. Generated modules embed
  only a standalone runtime appendix and are self-verified against cached values
  before `compile` reports PASS.
- Whole-column/row references are bounded to the used area; finite ranges
  keep explicit bounds (capped at 1M cells). Read-only: Cellproof never
  writes back to `.xlsx`. Formats: `.xlsx`/`.xlsm` only (en-US formulas).
- Roadmap: `TEXT` compile template, write-back of verified values, GitHub
  Action for workbook CI, larger function coverage driven by corpus parity.

## Edge-case catalogue (named, tested)

Zip bombs/ratios/encrypted/truncated archives; DTD/ENTITY XML; path
traversal entries; deep formula nesting; cycles and self-references;
shared formulas; defined names (workbook/sheet scope); hidden sheets;
1900 leap-day bug and 1904 dates; text/number/boolean/blank coercion;
wildcards and comparison criteria; volatile functions using cached values;
external/network blocking; macro inventory; missing cached values; huge and
whole-column ranges; Unicode sheet names and strings; XSS strings in
reports; code-injection strings in generated code; output overwriting input;
empty workbooks. Unhandled cases are named in `docs/SUPPORTED.md` rather
than guessed.

## Attribution

Corpus workbooks: Bradley van Ree / `xlcalculator` (MIT) — full license in
[`docs/CORPUS.md`](docs/CORPUS.md). Microsoft/Excel names are used
nominatively for compatibility; Cellproof is independent and unaffiliated.
