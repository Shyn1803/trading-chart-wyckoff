# Structure exits and compact chart acceptance

Engine `wyckoff-rules/1.2.0`. User authorized early exits, abbreviated chart labels and researched TradingView-inspired colors.

## Policy and presentation

- Eligible opposite events after reference entry create W. A qualifying two-event pair creates an experimental structure-exit decision. BUY: UT/UTAD then SOW, or SOW then linked LPSY. SHORT: Spring then SOS, or SOS then linked LPS. Score floor 65; rejection-to-breakout window 12 timeframe durations.
- A decision uses closed events only. Reference exit is next available closed candle's open. Opening gap SL/TP has priority; otherwise structure exit at open precedes intrabar extrema. Fees and the new outcome are included in portfolio research, chronological validation and equity.
- B/S entries, XL/XS early exits, TP1/SL, W and ? are concise chart actions. SP/T abbreviate Spring/Test. Legend and panel explain full meaning; CSV includes reason, evidence IDs and decision time. Warning alone never ends a trade.
- Closed brackets end at the new exit candle. Manual/watching scenarios have no inherited outcomes. Older stored plans without `exit_policy` retain original policy labels.
- Candle up/down colors follow TradingView's documented #089981/#F23645. The #131722 dark canvas and neutral grid are a local TradingView-inspired choice, not a claim to reproduce every TradingView default. Semantic text retains separate high-contrast colors. Source: https://www.tradingview.com/charting-library-docs/latest/api/interfaces/Charting_Library.ChartPropertiesOverrides/.

## Independent review

Two material findings were fixed with tests observed failing before correction: a paired event straddling Entry suppressed a valid post-entry warning; a same-close standalone warning could hide an actionable exit decision. The first now downgrades to a current-event-only warning, and the second prioritizes executable decision evidence. Author reran the complete backend suite after fixes; no second independent review of fixes. No deferred minor findings reported.

## Evidence and limits

- 42 backend tests pass, including mirrored exits, pre-entry/future suppression, next-open timing, gap priority, warnings, forming-bar exclusion, metrics and the two review regressions. Fatal/undefined-name Ruff checks pass.
- Frontend production build and Docker build/up pass; runtime deployment receipt confirms real Binance BTC and Deriv Gold WebSockets with engine 1.2.0 and execution disabled.
- Playwright checks include streamed warning → XL/XS evidence, actual compact-marker clicks, finite historical brackets, two-axis pan, manual draft editing, dark/light contrast and existing market/replay/research flows. Machine results are in `playwright-results.json`.
- Reviewed `structure-exit.png` (deterministic fixture) and real `desktop-btc.png`. Remaining source/operational constraints in `docs/review.md` remain unchanged.
- Final Playwright result: 27 passed (25 browser flows plus 2 isolated geometry checks), zero flaky/skipped/unexpected. Published code `725df45` passed all three GitHub CI jobs: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48254695421. Final evidence-only documentation uses `[skip ci]`.

This is a heuristic experimental policy, not a calibrated probability or proven trading edge. No automated orders, trailing stops or partial-profit fills were added. Reference exits wait for a closed candle to record the next-open observation; this is not tick-level execution tracking. Independent chart scenarios may overlap while portfolio research enforces one pending/open slot.
