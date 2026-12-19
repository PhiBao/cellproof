# Design review (T28)

Method: rendered `check` and `break` HTML reports for `examples/real_model.xlsx`
in headless Chromium at 1280x1000 (desktop) and 390x844 (mobile); inspected
screenshots against `build/DESIGN.md` and AGENTS.md frontend review.

## Checklist

- Typography: serif display verdict/headings, sans body, mono data. Hierarchy verdict > metrics > findings holds at both widths. PASS.
- Hierarchy/composition: masthead, verdict banner, metric strip, findings, coverage, footer. Verdict is first content after masthead. PASS.
- Color consistency: paper `#F7F4EC`, ink, green/red/amber banner tints with left accent bars; status tags paired with text (never color-only). PASS.
- Shape language: square corners, hairline rules, 2-3px left accents, no shadows/gradients/pills. PASS.
- Density: high data density in tables balanced by margins; mono cells/formulas aligned. PASS.
- Responsive: metrics 4-col -> 2x2 under 1024px; masthead stacks; tables scroll horizontally with caption. PASS (mobile screenshot).
- States: PASS (green), FAIL (red break banner), PARTIAL (amber check banner), empty findings panel present in code for clean workbooks. PASS.
- Accessibility: lang=en, viewport, single h1-equivalent wordmark + h2 sections, table captions + scope=col, status text labels, focus outline token, prefers-reduced-motion block, print styles. PASS (automated checks in tests/test_report_accessibility.py).
- Motion: none by default (static). CSS contains reduced-motion guard. PASS.
- Anti-slop: no gradients/glass/bento/cards-with-shadows/emoji/illustrations/external assets; no JS. PASS.

## Fixes applied during review

- None required to hierarchy/tokens. Verified favicon renders (cell-grid + checked green cell legible at masthead size; data-URI in head).
- Break report trigger variants (0 / blank / text on same input) listed separately by design (deterministic scan); noted here as intended.

## Screenshots

Desktop/mobile captures taken locally during build (not committed as binaries;
regenerate with README quickstart `--html` commands + headless Chromium).
