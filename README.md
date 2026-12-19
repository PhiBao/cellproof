# Cellproof

Prove the spreadsheet. Cellproof recalculates any Excel workbook offline, finds the input that breaks it, and compiles an output cell into a standalone, tested Python module.

Discipline: Precision, Code Olympics Winter Championship 2026

- Build and source: https://github.com/PhiBao/cellproof
- Demo video: [docs/demo.mp4](docs/demo.mp4) ([subtitles](docs/demo.srt))
- Runs offline with Python 3.10+ only. No install, no API keys, no network.

## Try it in 60 seconds

```bash
git clone https://github.com/PhiBao/cellproof.git && cd cellproof
python3 -m cellproof check examples/real_model.xlsx
python3 -m cellproof break examples/real_model.xlsx
python3 -m cellproof compile examples/real_model.xlsx --cell Sheet1!D11 --cell Sheet1!F7 --out model.py
python3 -m unittest test_model -v
python3 -m unittest discover -s tests -v
```

What you should see:

- `check` prints PASS and exits 0. All 128 formula cells match Excel's cached values, including VDB, SLN, and DB depreciation.
- `break` prints FAIL and exits 1. Setting `Sheet1!B4` to 0 breaks 65 downstream cells, starting at `Sheet1!E2` with `#DIV/0!`.
- `compile` prints PASS, generates `model.py` and `test_model.py`, verifies the module against Excel's cached values, and passes 50 randomized stress scenarios.
- The full test suite runs 125 tests in about three seconds.

Proof files: [proof/parity_report.md](proof/parity_report.md), [proof/break_report.md](proof/break_report.md), [proof/generated/model.py](proof/generated/model.py), [proof/generated/test_model.py](proof/generated/test_model.py), and [docs/CORPUS.md](docs/CORPUS.md).

## How it works

![How Cellproof proves a workbook](docs/architecture.svg)

Cellproof reads a workbook the way a spreadsheet application would, then recomputes every formula with its own engine. The engine covers 143 functions and uses the same value rules as Excel: coercion, comparison order, error propagation, and the 1900 date system with its leap-day bug. Each result is compared with the value Excel stored in the file. If a cell cannot be computed, it is marked unsupported, blocked, volatile, or cyclic, and it never counts as a match.

![Compiling one output cell](docs/flow.svg)

Compilation takes one output cell and its dependency cone. If the cone contains anything Cellproof cannot reproduce faithfully, it refuses and writes no files. Otherwise it emits a readable Python module with generated tests. Before reporting PASS, it checks the module against cached values and runs 50 deterministic input scenarios against the engine.

## The problem it solves

Critical business logic often lives in a spreadsheet that nobody can test. A model can look finished while a broken formula, a stale cached value, or an input that divides by zero sits inside it. Teams usually rewrite the logic by hand, run a full spreadsheet application headlessly, or rely on static audit tools that never recalculate the file.

Cellproof gives that logic a proof and a path into code. You point it at a workbook you inherited, see whether the formulas match Excel's saved results, find the input that breaks the model, and compile the output you care about into Python with tests. It is built for data engineers, analysts, and risk teams who need to trust a workbook before it goes into a pipeline or a report.

## What it does

`check` recalculates the workbook and compares each formula cell with Excel's cached value. It prints a verdict, counts, and findings, and supports JSON and a self-contained HTML report.

`trace` shows a cell's formula, value, precedents, and error origin. Add `--set Sheet1!B4=0` to inspect a scenario without editing the file.

`break` mutates input cells with hostile values (0, -1, blank, 1e12, and text) and reports which input breaks which downstream cells. It is deterministic, so a finding can be reproduced exactly. `--values` accepts a custom list.

`compile` turns an output cell's dependency cone into a standalone Python module with generated `unittest` tests. It uses only the Python standard library, imports nothing from Cellproof, and contains no `eval` or `exec`.

## Proof on real files

The proof runs on two Excel-authored workbooks the team did not create, committed with their MIT license and hashes in [docs/CORPUS.md](docs/CORPUS.md).

| Workbook | Formula cells | Result |
|---|---|---|
| `examples/real_model.xlsx` (depreciation model) | 128 | 128 match, 0 mismatch, 0 unsupported |
| `examples/real_model_2.xlsx` (number-base stress file) | 3,046 | 305 match, 0 mismatch, 2,741 unsupported conversion functions reported clearly |

On `real_model.xlsx`, `Sheet1!B4 = 0` breaks 65 cells through `E2 = 100%/B4`. The compiled module for `Sheet1!D11` and `Sheet1!F7` passes its generated tests and 50 randomized input scenarios against the engine. The full suite has 125 tests covering every supported function, engine-versus-compiled differential checks, hostile archives, malformed formulas, fuzzing, and edge cases.

## Hackathon fit

Cellproof is entered in Precision. The brief asks for a parser or calculator where correctness matters, one command to run the tests, named edge cases, and clear failure on hostile input. The repository includes that test suite, the edge-case list in [docs/SUPPORTED.md](docs/SUPPORTED.md), and a real workbook proof.

There are no partner prizes in this event, so no sponsor integrations were added.

## Running

```bash
python3 -m cellproof check  examples/real_model.xlsx
python3 -m cellproof check  examples/real_model.xlsx --html report.html --json report.json
python3 -m cellproof break  examples/real_model.xlsx --max-findings 3
python3 -m cellproof trace  examples/real_model.xlsx Sheet1!E2 --set Sheet1!B4=0
python3 -m cellproof compile examples/real_model.xlsx --cell Sheet1!D11 --cell Sheet1!F7 --out model.py
python3 -m unittest test_model -v
python3 -m unittest discover -s tests -v
```

Exit codes: 0 PASS, 1 findings, 2 partial coverage, 3 invalid input or usage, 4 internal error. See [docs/SUPPORTED.md](docs/SUPPORTED.md) for the exact function set, limits, and compile behavior.

Compiled modules expose `compute({"Sheet1!B4": 20})` and `compute_all()`. `compile` accepts `--stress N` (default 50, 0 disables) and fails if the compiled module diverges from the engine.

## Verification

Implemented and real: xlsx reader, formula parser, dependency graph, 143-function evaluator, parity check, trace, break scan, compiler, generated tests, stress verification, and console, JSON, and HTML reports.

Not applicable: live deployment and onchain state. All processing is local and offline.

No mocked behavior in the core claim. Synthetic workbooks in `tests/` are labeled test fixtures for edge cases. The shipped proof runs on the committed real workbooks. Unsupported cells are reported as unsupported and never counted as matches.

## Security and reliability

Workbook files are treated as untrusted input. The reader enforces archive size, entry count, and compression ratio limits, rejects encrypted entries and DTD or entity declarations, and never extracts files to disk. Formula evaluation is AST-based with no `eval`, no network calls, and no macro execution. Reports escape workbook text. Generated modules use whitelisted translations and escaped literals. Cellproof never overwrites the input workbook.

User errors return clear messages and exit code 3. Hostile inputs do not crash the tool, which is covered in `tests/test_security_hostile.py` and `tests/test_fuzz_*.py`.

## Limitations and roadmap

The supported set is exact: 143 functions, listed in [docs/SUPPORTED.md](docs/SUPPORTED.md). Dynamic arrays, `LET`, `LAMBDA`, `OFFSET`, `INDIRECT`, external links, Power Query, array formulas, and number-base conversion functions are reported unsupported or blocked. Macros are inventoried and never executed.

Whole-column and whole-row references are bounded to the used area. Finite ranges keep explicit bounds and are capped at one million cells. Cellproof is read-only and never writes back to `.xlsx`. It supports `.xlsx` and `.xlsm` with en-US formula names.

Next steps: number-base conversion functions, write-back of verified values, a GitHub Action for workbook checks, and more real-workbook coverage.

## Edge cases named and tested

Zip bombs, encrypted and truncated archives, DTD and entity XML, path traversal entries, deep formula nesting, cycles and self references, shared formulas, defined names, hidden sheets, the 1900 leap-day bug, 1904 dates, value coercion, wildcard criteria, volatile functions using cached values, blocked external references, macro inventory, missing cached values, huge and whole-column ranges, Unicode sheet names, XSS strings in reports, code-injection strings in generated code, output overwriting the input, and empty workbooks.

## Prior art

`xlcalculator`, `formulas`, `pycel`, `IronCalc`, `spreadsheet-auditor`, XLSX Cache Doctor, and `recalc-engine/recalc-engine` also recalculate or audit spreadsheets. Cellproof differs in combining a zero-dependency Python engine, cached-value parity proof, deterministic break-scan, root-cause trace, and compiled standalone Python with tests in one offline CLI.

## Provenance

All code was written during the hackathon window (18 to 21 December 2026) with the OpenCode AI coding agent under founder direction, after Gate 1 and Gate 2 approval. The initial agent session produced task commits inside the window; review-driven fixes followed over the next day. The team member submitting can explain every part, and the module layout and docs support that.

Runtime dependencies: none. Python standard library only, with no starter-kit code.

Reused with attribution: two Excel workbooks from the MIT-licensed `xlcalculator` repository. See [docs/CORPUS.md](docs/CORPUS.md) and `proof/corpus_manifest.json`.

## Attribution

Corpus workbooks: Bradley van Ree / `xlcalculator` (MIT), full license in [docs/CORPUS.md](docs/CORPUS.md). Microsoft and Excel names are used nominatively for compatibility. Cellproof is independent and unaffiliated.
