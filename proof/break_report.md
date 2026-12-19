# Break report — real workbook proof

Command: `python3 -m cellproof break examples/real_model.xlsx` (exit 1 = findings)

Stats: inputs scanned 20 of 20 discovered; mutations tried 99; break inputs found 79 (top 20 reported).

## Top break (real input, real workbook)

- Input: `Sheet1!B4` (original 10.0)
- Trigger: number = 0.0
- Newly erroring cells: 65 (first: `Sheet1!E2` #DIV/0!)
- Affected: Sheet1!E2, Sheet1!L2, Sheet1!E3, Sheet1!D7, Sheet1!F7, Sheet1!G7, Sheet1!H7, Sheet1!J7, Sheet1!K7, Sheet1!L7, Sheet1!C8, Sheet1!D8 ...

Mechanism: `E2 = 100%/B4` divides by the life input `B4` (=10). Setting
`B4` to 0 makes `E2` `#DIV/0!`, which propagates through `E3 = E2*B5`, the
accumulated depreciation chain (`D7`, `C8`, `D8`, ...), and every VDB/SLN/DB
depreciation column. Cellproof finds this by deterministic single-input
mutation of real input cells — no fixture.

Reproduce: `python3 -m cellproof break examples/real_model.xlsx --inputs Sheet1!B4`
