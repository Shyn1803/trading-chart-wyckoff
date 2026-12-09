# Signal clarity implementation plan

> **For agentic workers:** Use executing-plans to implement inline. Existing user authorization allows autonomous implementation, verification and push.

**Goal:** Make past and current entry/exit decisions understandable on a legible chart.

**Architecture:** Preserve backend simulation as the lifecycle authority. Add frontend lifecycle presentation helpers and a dedicated chart primitive for trade actions, using the existing plan layer. Reuse semantic theme colors throughout.

**Tech Stack:** React, TypeScript, OpenAlgo Charts, Playwright, FastAPI, Docker Compose.

**Spec:** docs/superpowers/specs/2026-12-09-signal-clarity-design.md

## Global constraints

- No order execution; closed-candle reference outcomes only.
- Full reference exit at TP1; TP2/TP3 are extended scenarios.
- Manual and ineligible plans have no inherited fills or exits.
- Preserve source identity and causal replay.

## Review focus

- SL and TP in one bar remain ambiguous.
- Old journal plans outside loaded candles retain metadata without fabricated markers.
- Current status must not imply an old selected plan is still actionable.
- Theme changes must recolor canvas primitives as well as HTML.
- Mobile should keep actions readable without horizontal page overflow.

### Task 1: Lifecycle presentation and chart actions

Files: lib/types.ts, lib/planLifecycle.ts, chart/TradeOverlay.ts, chart/ChartPane.tsx, app/App.tsx, features/PlanLifecycle.tsx, features/AnalysisPanel.tsx, features/SignalTable.tsx, e2e/lifecycle.spec.ts.

- [x] Add deterministic Playwright fixtures for open, TP, SL, pending, watching and ambiguous/manual states; run to observe missing UI.
- [x] Type the existing backend reference outcome and centralize lifecycle labels and action markers.
- [x] Draw selectable entry/exit actions with selected trade connector; add lifecycle timeline, current-state summary, focus controls and table/CSV outcome columns.
- [x] Verify lifecycle fixtures and existing interaction regressions.

### Task 2: Contrast and delivery

Files: app/styles.css, chart/theme.ts, chart/WyckoffOverlay.ts, e2e/lifecycle.spec.ts, docs/verification/signal-clarity.md.

- [x] Increase neutral contrast, small text and candle/axis clarity; make event badges theme-aware.
- [x] Test dark/light contrast, mobile, selected marker interaction and screenshots.
- [x] Run backend suite, frontend build, full Playwright suite against rebuilt Docker; inspect screenshots.
- [ ] Publish reviewed changes and confirm GitHub CI (all local verification complete).

### Task 3: User follow-up on vertical pan and plan termination

Files: chart/PlanWindow.ts, chart/ChartPane.tsx, chart/WyckoffOverlay.ts, lib/planLifecycle.ts, e2e/lifecycle.spec.ts.

- [x] Reproduce with pointer-drag and canvas-boundary tests; confirm current failures.
- [x] Enable OpenAlgo `mousePan: both`, preserve user scaling through feed updates and reset to auto-fit on the fit action.
- [x] Draw finite historical Entry/SL/TP segments and risk zones ending at the actual outcome candle; remove right-axis native lines for ended plans.
- [x] Verify earlier-than-expiry TP/SL, replay and all prior flows on Docker, then publish the same reviewed change.
