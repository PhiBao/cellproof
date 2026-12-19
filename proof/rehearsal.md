# Rehearsal — clean-clone verification (T33)

Date: 2026-12-19 (UTC), during build window. Method: fresh clone of the
public repository into an empty directory, followed the README quickstart
exactly, no install step, no network beyond the clone itself.

## Commands run (fresh clone)

```bash
git clone https://github.com/PhiBao/cellproof /tmp/opencode/cellproof-clone
cd /tmp/opencode/cellproof-clone
python3 -m cellproof check examples/real_model.xlsx      # exit 2 PARTIAL (expected), ~0.1s
python3 -m cellproof break examples/real_model.xlsx      # exit 1 FAIL findings (expected), ~0.2s
python3 -m cellproof compile examples/real_model.xlsx --cell Sheet1!D11 --out model.py   # PASS
python3 -m unittest test_model -v                        # generated tests: OK (2 tests)
python3 -m unittest discover -s tests                    # Ran 102 tests — OK (~2s)
python3 -m cellproof check examples/real_model_2.xlsx    # exit 2; 305 match / 0 mismatch / 2741 unsupported
```

## Results

- `check` on `real_model.xlsx`: 49 match, 0 mismatch, 79 unsupported
  (VDB/SLN/DB), exit 2. Matches `proof/parity_report.md`.
- `break` on `real_model.xlsx`: top finding `Sheet1!B4 = 0` breaks 22 cells
  (first error `Sheet1!E2 #DIV/0!`), exit 1. Matches `proof/break_report.md`.
- `compile Sheet1!D11`: PASS (15 cells, 3 inputs); generated `test_model`
  passes standalone (no `cellproof` import).
- Full suite: **102 tests OK** in ~2s on a clean checkout.
- Stress workbook: 3,046 formulas evaluated with 0 crashes, 0 mismatches on
  supported cells.

## Validation notes

- HTML reports rendered and inspected at desktop (1280px) and mobile
  (390px) widths in headless Chromium (see `proof/design_review.md`).
- No external target-user session was obtained during the build window;
  feedback loop was self-rehearsal plus the test suite. Recorded honestly:
  judge-simulation was the founder/agent following only the README.
- Friction found and fixed during rehearsal: none blocking. README
  quickstart exit-code expectations (2 for check, 1 for break) are stated
  explicitly so a PARTIAL/FAIL verdict is not mistaken for a broken install.
