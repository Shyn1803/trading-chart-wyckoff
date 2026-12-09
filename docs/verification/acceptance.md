# Acceptance evidence

Delivery target: personal Gold/BTC analysis terminal on OpenAlgo Charts, packaged and running in Docker, tested in Playwright, published to the user-owned GitHub repository. No order execution.

## Requirement audit

| Requirement | Authoritative evidence |
|---|---|
| OpenAlgo Charts chosen and reused | `frontend/package.json` pins 2.7.5; `ChartPane.tsx` constructs the actual OpenAlgo widget; Playwright inspects its canvases and operates native drawing/indicator controls |
| TradingView-style chart workspace | `docs/screenshots/desktop-btc.png`, `desktop-gold.png`, `desktop-light.png`, `mobile.png`; manually inspected desktop and mobile captures |
| Real BTC and Gold history/realtime | `deployment.json` records Binance Spot and Deriv XAU/USD, actual bar counts, live transport and health; no synthetic fallback implementation exists |
| Source identity and missing Gold volume | Provider metadata/UI source panel; backend source isolation and missing-volume regressions; real Gold browser test |
| Automatic Wyckoff analysis on chart | `analysis/engine.py`, `WyckoffOverlay.ts`, event/range/swing controls and screenshots; confirmed-event timing, parent invalidation and unique-ID tests |
| Entry/SL/TP plans directly on chart | Native price lines, selectable signal rows, evidence panel; actual canvas pixel location used to drag Entry in Playwright; draft persists and original restores |
| Multi-timeframe charting and workspace | Real 15m/1h/4h context, two charts with crosshair link, native drawing persistence and timeframe/theme reload tests |
| Replay/backtest share causal rules | Same `analyze` function used by live/replay/research; closed-prefix and future-selection regressions; frozen replay UI, holdout/walk-forward browser tests |
| Durable history and in-app alerts | SQLite signal/revision/alert tests, API/notification browser tests, `persistence.json` confirms alert survives Docker backend restart |
| Docker packaging and local operation | `compose.yaml`, Dockerfiles/nginx; both containers healthy on loopback port 4180; `health.json`, `deployment.json` |
| Browser verification | `playwright-results.json`: 29 expected (27 browser flows, 2 isolated geometry checks), 0 unexpected, 0 flaky, 0 skipped. Auto runtime guard checks uncaught page errors |
| Backend verification | `pytest.xml`: 69 tests, 0 failures; backend fatal/undefined-name Ruff checks pass |
| Frontend production build | `frontend-build.txt`; build completed, npm runtime dependency audit reports 0 vulnerabilities. Large-chunk message is an advisory |
| Review and documented limits | Independent baseline review plus regression-driven fixes in `docs/review.md`; algorithm and sources documented in README and `docs/algorithm.md` |
| GitHub publication | Remote branch/SHA verification is recorded in the final delivery message and `docs/progress.md` after push |
| GitHub CI | Backend tests, frontend production build and Docker build all passed: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48241003329 |

## Evidence boundaries

Screenshots prove the observed render, not the profitability of rules. Engine scores are heuristic evidence scores. Gold's public feed has no exchange volume. Backtest is finite-window, TP1-only reference-price research; entry/exit ordering that OHLC cannot resolve is explicitly excluded or conservatively classified. Two deferred minor operational limits are listed in `docs/review.md`.

The reviewed baseline was `220a0e7` (original SHA-1 `96a162e`, rehashed to match the remote SHA-256 repository); subsequent fixes were verified by the author with tests rather than a second independent review. Local deployment remains running for the user.

User feedback on contrast, entry/exit clarity, vertical panning and finite plan windows was addressed in the separately reviewed follow-up: [signal-clarity.md](signal-clarity.md).

Early structure exits and compact chart vocabulary/palette are documented in [structure-exits.md](structure-exits.md).
