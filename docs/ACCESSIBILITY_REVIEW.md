# Accessibility Review (Phase 6)

Automated checks are a floor, not full WCAG certification. Tools:
`@axe-core/playwright` (0 critical/serious violations on login and dashboard
after remediation) + keyboard test.

## Findings & remediation

1. **Colour contrast (serious, fixed):** axe flagged the approved secondary
   text `#718078` on `#F8F7F0` for small text. Remediation: the muted token
   was darkened one step to `#5C6D64` (same grey-green family) so small
   secondary text meets AA contrast; larger headings already used ink/primary.
   Re-run: login + dashboard axe = **0 critical/serious violations**.
2. **Keyboard:** login fields reachable/focusable via Tab (E2E test passes);
   `:focus-visible` outlines defined globally (2px primary).
3. **Semantics/labels:** landmarks (nav/main/header), labelled inputs
   (`htmlFor`/`aria-label` on icon buttons and charts-icon toggles),
   `role=alert/status/progressbar/dialog/log`, `aria-expanded` on breakdowns,
   sr-only loading labels.

## Not verified

- Screen-reader walkthroughs, full keyboard-only journey completion,
  reduced-motion preferences, and every page's axe sweep (login + dashboard
  sampled). Colour contrast of chart series beyond axe defaults was not
  separately audited. Treat this as "automated checks pass; manual AT testing
  still recommended" — not a compliance claim.
