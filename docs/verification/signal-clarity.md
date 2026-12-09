# Signal clarity follow-up acceptance

Verified 2026-12-09 07:20 UTC against Docker at http://localhost:4180.

## Delivered behavior

- Brighter text, axes and candles; larger small labels. Dark/light semantic text colors pass >=4.5:1 contrast against the panel surface. Canvas event badges use theme-specific opaque backgrounds.
- Selectable BUY/SELL reference entries and TP1/SL exits on the candle timeline, with a connector for the selected resolved trade. Panel and table show entry/exit price and candle time in UTC+7; CSV includes the same metadata.
- Watching/manual scenarios have no inherited entry or exit. Unresolved entry/exit ordering has a time-only annotation; cancellation has its own timestamp. Current-state counts use all evaluated plans, show the window scope, and do not report zero plans while data/replay is pending.
- Historical shaded brackets and Entry/SL/TP segments stop at the actual outcome candle, including a streamed open-to-SL transition before entry expiry. They do not extend to today's price axis. The terminal cap appears only when its actual candle edge is visible. Historical brackets outside the visible interval do not expand auto-fit.
- Mouse plot dragging pans both time and price; Fit restores auto-scaling. Active/manual lines remain draggable. Completed brackets are historical read-only segments.

## Verification

- 33 backend tests passed, including TP and SL before the entry-expiry timestamp. Existing simulation rules were unchanged.
- 26 Playwright-run checks passed: 24 browser flows and 2 isolated bracket-geometry/autoscale regressions. Zero unexpected, skipped or flaky results. Browser fixtures guard uncaught page errors.
- New coverage: lifecycle states, actual canvas marker clicking, manual outcome isolation, cancellation CSV fields, exact historical timestamp focus, loading/replay state, score-filter scope, vertical pointer pan, finite exit boundaries, streamed early SL, dark/light contrast and mobile overflow.
- Frontend production build and Docker rebuild/up passed. Vite's existing large-bundle advisory remains.
- Manually inspected updated real BTC/light-market screenshots and the deterministic finite-bracket illustration. `lifecycle-*` screenshots use fixtures; other market screenshots use actual feeds.
- Machine receipts: `playwright-results.json`, `pytest.xml`; screenshots under `docs/screenshots`.
- Published code: `8a556f64a5572939420cf8ebde78fa74d344989866e91102a5beae959ebaea88`. GitHub CI backend, frontend and Docker jobs all passed: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48251386140. Final evidence-only documentation is published with `[skip ci]`.

## Independent reviews and fixes

Initial review found four material issues. Fixed unknown exit prices producing a marker at Entry, missing exact-candle validation in historical focus, cancellation being exported as a trade exit, and a definitive zero-count banner during loading/filter changes. Regression tests cover each case.

User-added pan/termination scope received a separate review. Fixed a false terminal cap pinned to the viewport edge when the real exit is offscreen, and historical levels expanding auto-fit outside their visible interval. Both isolated regressions failed before the fix and passed after it. Follow-up fixes were verified by the author, without a second independent review of the fixes.

## Decisions and remaining boundaries

Full reference exit is TP1 or SL, with closed-candle confirmation; TP2/TP3 are extended scenarios. Trade annotations evaluate plans independently, while portfolio research retains its one-pending/open-plan policy. This can show multiple overlapping or opposite scenarios. It does not claim actual account fills or tick-level exit precision. Historical candles outside loaded data require loading history; the UI reports their absence rather than focusing another candle. No new deferred minor findings were reported; original data/operational limits in `docs/review.md` still apply.
