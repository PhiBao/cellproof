# Corpus attribution

Cellproof's proof runs on real workbooks the team did not author. Both files
below were created in Microsoft Excel (cached formula values written by Excel)
and are committed under the MIT License terms of their source repository.
Copyright notice and license text are reproduced here as required.

## Files

| Committed file | Source | Sheets | Formula cells | Cached |
|---|---|---|---|---|
| `examples/real_model.xlsx` | https://github.com/bradbase/xlcalculator/blob/main/tests/resources/VDB.xlsx | Sheet1 | 128 | 128 |
| `examples/real_model_2.xlsx` | https://github.com/bradbase/xlcalculator/blob/main/tests/resources/BASES.xlsx | dec2, bin2, oct2, hex2, places, places-dec2, non-numeric | 3,046 | 3,046 |

Hashes and further metadata: `proof/corpus_manifest.json`
(schema `cellproof.corpus/v1`).

`real_model.xlsx` is a depreciation model. It contains division formulas
(e.g. `E2 = 100%/B4`) used for the real break-scan proof, plus `VDB`/`SLN`/`DB`
functions that Cellproof does not support and therefore reports loudly as
unsupported (never silently wrong).

`real_model_2.xlsx` is a number-base conversion stress workbook
(`DEC2HEX`, `DEC2BIN`, ...). Most conversion functions are outside Cellproof's
supported set and are reported as unsupported; the arithmetic and `POWER`
cells are verified against Excel's cached values.

## License

MIT License

Copyright (c) 2020 Bradley van Ree

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
