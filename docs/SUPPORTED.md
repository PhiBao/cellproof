# Supported Excel semantics

Cellproof recalculates `.xlsx`/`.xlsm` formulas offline with Excel-compatible
semantics and verifies them against Excel's cached values. It is **never
silently wrong**: anything it cannot compute is reported as unsupported,
blocked, volatile, cycle, or missing-cached — never counted as a match.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | PASS / success |
| 1 | Completed with findings (check: mismatches/cycles; break: break inputs found) |
| 2 | Partial coverage (unsupported/blocked/volatile/missing cached) or compile refused |
| 3 | Invalid input or usage (missing/corrupt/encrypted file, bad arguments, unsafe output path) |
| 4 | Internal error (`--debug` shows traceback) |

`check` precedence: 3 > 4 > 2 > 1 > 0. `break`: findings (1) before partial (2).

## Values and dates

- Numbers are IEEE-754 doubles (like Excel). Text, booleans, blanks, and Excel
  errors `#NULL! #DIV/0! #VALUE! #REF! #NAME? #NUM! #N/A` are distinguished,
  plus internal `#UNSUPPORTED! #BLOCKED! #CYCLE! #VOLATILE!`.
- Coercion/comparison follow Excel: numbers < text (case-insensitive) <
  booleans; blanks adapt to the other operand's type in comparisons.
- Date systems: 1900 (including the fake 1900-02-29 leap-day bug, serial 60)
  and 1904. Formula names are en-US.
- Parity tolerance (default): numbers match when
  `|computed-cached| <= max(1e-9, 1e-9 * max(|computed|,|cached|))`
  (`--tolerance` overrides). Text/booleans/error kinds/blanks match exactly.
  A missing cached value is "missing cached" (partial), never a match.

## Supported functions (143)

Implemented and tested. Special forms `IF`, `IFS`, `IFERROR`, `IFNA`,
`CHOOSE` are evaluated lazily by the evaluator; the other 133 are in the
function registry, each returning Excel errors (never silent approximations)
for invalid arguments.

- **Math (34):** ABS, ACOS, ASIN, ATAN, ATAN2, CEILING, COS, DEGREES, EVEN,
  EXP, FLOOR, INT, LN, LOG, LOG10, MOD, MROUND, ODD, PI, POWER, PRODUCT,
  RADIANS, ROUND, ROUNDDOWN, ROUNDUP, SIGN, SIN, SQRT, SUM, SUMIF, SUMIFS,
  SUMPRODUCT, TAN, TRUNC.
- **Stats (21):** AVERAGE, AVERAGEIF, AVERAGEIFS, COUNT, COUNTA, COUNTBLANK,
  COUNTIF, COUNTIFS, MAX, MEDIAN, MIN, LARGE, SMALL, RANK, STDEV.S, STDEV.P,
  VAR.S, VAR.P, CORREL, SLOPE, INTERCEPT.
- **Logical & info (22):** AND, OR, NOT, XOR, IF, IFS, IFERROR, IFNA, TRUE,
  FALSE, ISBLANK, ISERR, ISERROR, ISLOGICAL, ISNA, ISNONTEXT, ISNUMBER,
  ISTEXT, N, NA, TYPE, ERROR.TYPE.
- **Text (23):** CHAR, CODE, CONCAT, CONCATENATE, EXACT, FIND, LEFT, LEN,
  LOWER, MID, PROPER, REPLACE, REPT, RIGHT, SEARCH, SUBSTITUTE, T, TEXT,
  TEXTJOIN, TRIM, UPPER, VALUE, CLEAN.
- **Lookup & reference (11):** CHOOSE, HLOOKUP, INDEX, LOOKUP, MATCH,
  VLOOKUP, XLOOKUP, ROW, COLUMN, ROWS, COLUMNS.
- **Date & time (18):** DATE, DATEVALUE, DAY, DAYS, DATEDIF, EDATE, EOMONTH,
  HOUR, MINUTE, MONTH, NETWORKDAYS, SECOND, TIME, TIMEVALUE, WEEKDAY,
  WEEKNUM, WORKDAY, YEAR.
- **Financial (9):** FV, IPMT, IRR, NPER, NPV, PMT, PPMT, PV, RATE.
- **Depreciation (5):** DB, DDB, SLN, SYD, VDB.

Criteria in `*IF`/`*IFS` functions support `= <> > < >= <=` operators,
numeric/text equality, `*`/`?` wildcards (with `~` escape), blank criteria,
and `=` alone meaning blank.

`TEXT` supports this format subset: number tokens `0 # , . % $`, quoted
literals and `\` escapes, up to four `;` sections (positive;negative;zero;text);
date/time tokens `yyyy yy mmmm mmm mm m dd d hh h ss s AM/PM`. Unknown format
codes produce `#VALUE!` (see tests). Minute `m` is recognised after `h:` or
before `:ss`.

## Unsupported / blocked / volatile

- **Unsupported (`#UNSUPPORTED!`):** any other function name (e.g. `DEC2HEX`,
  `VDB`, `FORECAST.ETS`), array constants, 3-D references, structured table
  references, R1C1-style text, and dynamic-array/spill behaviour.
- **Blocked (`#BLOCKED!`):** `WEBSERVICE`, `RTD`, `STOCKHISTORY`, and external
  workbook references. No network or file access is ever attempted from formulas.
- **Volatile:** `NOW`, `TODAY`, `RAND`, `RANDBETWEEN` are not recomputed.
  Their cached Excel values feed dependents; the cells are reported volatile
  and `check` exits PARTIAL; `compile` refuses cones containing them.
- **Not evaluated:** `OFFSET`, `INDIRECT`, `LET`, `LAMBDA`, `XMATCH`, array
  formulas — detected and reported unsupported (they are not given approximate
  semantics).
- Macros (`vbaProject.bin`) are inventoried and reported, never executed.
- Whole-column/whole-row references (`A:A`, `1:1`) are bounded to the used
  area for evaluation. Finite ranges keep their explicit bounds.
- Finite ranges larger than 1,000,000 cells fall back to used-area bounding.

## Limits (defaults)

Compressed input 50 MB; total uncompressed 200 MB; 2,000 archive entries;
100 MB per entry; 100:1 compression ratio. XML with DTD/ENTITY/DOCTYPE is
rejected. Break-scan defaults: 200 inputs, 20 findings, mutations
`0, -1, blank, 1e12, "x"` (override with `--values`). Trace depth default 12;
`trace --set CELL=VALUE` evaluates a scenario override (e.g. `Sheet1!B4=0`).

## Compile templates

`compile` emits standalone Python for cones using all supported functions above
(including `TEXT` and depreciation); any unsupported/volatile/cycle cone is
refused loudly (exit 2, no files written) rather than approximated. Before
reporting PASS it verifies the generated module against cached values and runs
`--stress N` (default 50, 0 disables) deterministic randomized input-override
scenarios comparing compiled output with the engine.
