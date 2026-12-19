# Finalist-bar self-review (T35)

Scored the built product the way a calibrated judge would (AGENTS.md §23
anchors: solid working built-in-event product = 7; works end to end today
for its audience = 8+; WOW starts at 5, rises only for a named standout;
top-10 averages 8+ with WOW downloadable at 8+). Scores are honest
self-assessment, not inflated.

| Axis | Score | Evidence |
|---|---|---|
| Technicality | 9 | From-scratch secure OOXML reader, formula parser, dependency graph with cycle detection, 138-function evaluator, cached-value parity, deterministic break-scan, standalone code generator. 102 tests + fuzz. Deduct 1: `TEXT` compile template missing; whole-column refs bounded to used area. |
| Practicality | 9 | Offline, zero dependencies, no keys/accounts; runs from clean clone in seconds on real models (README quickstart verified T33). Deduct 1: judge workbooks using dynamic arrays/LET/LAMBDA/OFFSET get loud partial coverage instead of full parity. |
| Originality | 7 | Weakest axis. Excel engines/libraries exist (xlcalculator, formulas, pycel, IronCalc, recalc-engine). The combined product — parity proof vs Excel cached values + single-input break discovery + compile-to-tested-Python + trace, in one zero-dep CLI — does not appear among recent series winners. Named gap: judges may initially file it as "another Excel engine" until the break/compile proof lands. |
| UI/UX | 8 | Audit-ledger CLI + self-contained HTML report; verdict-first, accessible, responsive, print-friendly (design review T28). No GUI editor by design. |
| WOW | 8 | Named standout: on a real workbook the team never authored, `break` finds `Sheet1!B4 = 0` breaks 22 cells via `E2=100%/B4`, and `compile Sheet1!D11` emits a standalone module whose generated tests pass against Excel's cached values. |
| Demo (async judge run) | 8 | README "Try it in 60 seconds" verified from a fresh clone (T33): check/break/compile/generated tests/full suite all pass with documented exit codes. |
| Presentation (README) | 8 | Above-the-fold identity + quickstart + proof links; supported matrix, diagrams, corpus attribution, AI disclosure. Deduct: generated module embeds a large runtime (~41 KB), skim-heavy for judges. |

**Average: 8.1. WOW: 8.** Meets the top-10 bar on paper, with the
originality gap (7) explicitly named above rather than hidden. The two
named standout claims (real break trigger, compiled-and-tested cell) are
both reproduced by one-command runs on committed real workbooks.

## Known gaps carried to submission (honest)

- Unsupported modern Excel surface (dynamic arrays, LET/LAMBDA, OFFSET/
  INDIRECT, external links, macros executed = never) — loud partial coverage.
- `TEXT` functions verify in `check` but refuse in `compile`.
- Whole-column/row refs bounded to used area.
- No write-back to `.xlsx`; read-only by design.
