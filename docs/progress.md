# Execution ledger

Plan: docs/superpowers/plans/2026-12-09-trading-terminal.md

Started: 2026-12-09 04:34 UTC. Deadline: 2026-12-09 07:34 UTC.

User authorizes implementation, Docker execution, Playwright verification and push without additional approval.

- Plan saved. Empty remote verified. Working branch: feat/wyckoff-terminal.
- Architecture ruling: SQLite with a Docker volume provides durable single-user storage without an unnecessary database service. Costs: horizontal write scaling requires a later PostgreSQL adapter.
- Gold ruling: use Twelve Data when configured; otherwise use explicitly labeled Deriv XAU/USD candles with unavailable volume, if reachable. Never substitute synthetic candles for live failures.
- Visual direction: restrained dark trading terminal, fine dividers, mint/amber analysis accents, large chart, compact controls and a contextual right panel.

## Verified implementation checkpoints

- Market foundation: real Binance BTCUSDT and Deriv XAU/USD candles received. Legacy Deriv hosts returned HTTP 520; current public API endpoint works without account creation.
- Upstream Binance kline and Deriv OHLC streams verified through Docker API transport metadata. REST/history used for reconnection authority.
- Causal engine/research: 19 backend regressions passing, covering closed confirmation, prefix invariance, missing volume, invalid OHLC, next-bar fills, gaps through SL, ambiguous bars, storage revisions, alert triggering, holdout chronology and origin validation.
- Terminal: production TypeScript build passes. Initial 8/8 Docker Playwright flows passed, including real Gold/BTC, layers, timeframe/theme persistence, replay, backtest, alerts, two charts and mobile.
- Extended checks: native drawings persist. Entry dragging initially failed because OpenAlgo requires subscribeDrag, not only the event bus; fixed using documented public subscription. Drag → persisted manual draft → restore original now passes.
- Research extended from 80 display plans to all plans in the loaded 1,000-bar research window. Added chronological holdout, expanding-window walk-forward and threshold sensitivity.
- Mobile panel originally intercepted its own toolbar toggle; added close control and start with panel collapsed on narrow screens. Playwright verified open/close.
- Fonts are self-hosted. Runtime third-party license/notice files included.
- Ruling: use local port 4180 because Windows refused binding port 8080. No unrelated service stopped.
- Ruling: backtest targets TP1 with conservative OHLC assumptions and explicit sample limits. Partial-profit/bid-ask execution is not simulated; avoids presenting unsupported fill precision.

## Final acceptance before publication

- Independent baseline review completed; material findings and regression-driven fixes recorded in `docs/review.md`.
- Final backend suite: 31 passed; fatal/undefined-name Ruff checks passed. XML receipt saved.
- Final Playwright suite: 17 passed, 0 skipped, 0 flaky, 0 unexpected. Every test guards against uncaught browser errors. JSON report and reviewed screenshots saved.
- Production frontend build passed; runtime npm audit found 0 vulnerabilities. Large-bundle advisory documented.
- Docker Compose config/build/up passed. Both services healthy at http://localhost:4180.
- Persistent alert survived backend restart and was removed after verification.
- Live Binance kline and Deriv OHLC transport reconfirmed after restart; receipt `docs/verification/deployment.json`.
- Two minor findings deferred: expiry uses elapsed UTC durations through Gold session breaks; background alert discovery is limited to the newest 200 records. See review notes.
- GitHub SSH access and `Shyn1803` authentication verified. Remote still empty immediately before final publication.
- Publication: main pushed successfully. Delivered code commit `771a26c2020aa5d1039c3df8aaf7cbb6917deffffae7ba01127159348bc50acc` matched `git ls-remote origin refs/heads/main`.
- Git metadata migration: remote advertised SHA-256 while local started SHA-1. Exported/imported the three-commit graph into SHA-256, preserving files, messages and authors; original metadata backed up under ignored `.superpowers/`. Baseline hashes were updated in review notes. No source files changed during conversion.
- GitHub default branch confirmed as main; Actions workflow started at https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48240805803.
- Final documentation-only commit records completion and reviewed limits. Local services remain running on port 4180.

## Publication acceptance

- GitHub Actions passed all three jobs (backend, frontend, Docker) for commit `b08bb4d9cf45f4c3c63e9e2bba7a3739abc7bfae343cd1858225d0c3799af066`: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48241003329.
- Earlier workflow runs failed during checkout because the remote uses SHA-256. Setting `GIT_DEFAULT_HASH=sha256` and fetching the named ref resolved checkout; application checks then passed.
- Final live deployment verification at 2026-12-09 06:31 UTC reconfirmed both Binance BTC and Deriv Gold WebSocket feeds, healthy API and disabled execution. Updated receipt: `docs/verification/deployment.json`.
- Implementation and acceptance completed within the three-hour window. Final evidence-only publication uses `[skip ci]`; executable code and workflow are the same as the successful run above.

## User feedback: signal clarity and chart navigation

- Design/plan: `docs/superpowers/specs/2026-12-09-signal-clarity-design.md`, `docs/superpowers/plans/2026-12-09-signal-clarity.md`. Preserved autonomous execution authorization.
- Delivered higher contrast, larger labels, real reference entry/exit markers, lifecycle timeline and exports, scope-aware current counts, two-axis mouse pan and bounded historical plan windows ending at the actual exit candle.
- Independent initial review and additional review of the user-added termination scope produced six material findings; all fixed with regressions. Full record: `docs/verification/signal-clarity.md`.
- Final follow-up verification: 33 backend tests, 26 Playwright checks, production build and Docker rebuild/up passed. Screenshots and machine receipts refreshed. No new deferred minor findings.
- Follow-up code commit `8a556f6` pushed to main and matched the remote SHA. All three CI jobs passed: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48251386140. Both local containers remain healthy; final evidence-only publication uses `[skip ci]`.

## Approved structure-exit and compact-label follow-up

- User approved early structure exit suggestions, abbreviated chart markers and TradingView color research. Design/plan: `2026-12-09-structure-exits` under the specs/plans folders.
- Engine 1.2.0 shares warnings, paired reverse-structure exits and next-open simulation across live, replay and research. B/S/XL/XS/W/TP1/SL/? labels replace long chart action text; full meanings and evidence remain in the panel and CSV.
- TradingView documented candle colors #089981/#F23645 applied with neutral canvas/grid and high-contrast semantic text. Existing two-axis navigation and finite brackets preserved.
- Independent review found two material evidence-selection cases. Both received failing-then-passing regressions; full backend suite 42 passed, Ruff fatal checks passed. Docker build/up and production frontend build passed; 27 Playwright checks passed. No new deferred minors.
- Code `725df45` pushed and remote SHA verified. GitHub CI backend/frontend/Docker all green: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48254695421. Live deployment receipt confirms both real WebSocket sources and disabled execution. Details and policy limits: `docs/verification/structure-exits.md`.

## Gold actual-data missed-exit correction

- User's Gold 15m example exposed exit filtering by volume-adjusted scores; missing Deriv volume suppressed Spring/SOS evidence. Engine 1.2.1 separates price structure scores and explicitly preserves missing-volume limitations. Entry eligibility unchanged.
- Captured real dataset regression: SHORT 3764.98 entered03:30 exits3782.79 at11:15 UTC+7 via Spring/SOS; BUY3783.28 entered11:45 has UT warning only. Browser test uses recorded actual bars and shared backend replay, screenshot `gold-real-structure-exit.png`.
- Independent reviewer identified volume-availability/corroboration metadata confusion and a weak pre-confirmation test. Fixed metadata conservatively and added both pre/post confirming-candle assertions. Full backend45 pass, fatal Ruff pass; Docker backend healthy. Detailed evidence: `docs/verification/gold-real-exit.md`.

## Multi-data standardization and rejected promotion

- User requested broader data tests and a standardized optimal algorithm. Committed protocol before collection/comparison at20b85a9;4 candidates fixed, shared UTC train/validation/final endingDec1 excludes inspectedDec9 example.
- Captured20,105 core15m actual Binance/Deriv rows plus13,413 older context rows. Six complete UTC15m/1h/4h series; 200 warmup bars enforced each, no gap filling. Frozen hashes/page receipts in study-manifest.json; local raw files ignored.
- Centralized unchanged production policy constants. Baseline final116 closed references−26.34R, stressed−68.07R; no candidate meets sample/positive validation/market gates. Preserved experimental baseline, no claim of optimum or promotion. Runtime API and Strategy Lab expose this result.
- Independent review found short warmup, missing validation stress gate and capture replacement; fixed with failing-then-passing tests. Added causal event-kind distributions and clarified elapsed holding durations. Did not change declared candidates or frozen dates after seeing holdout. Corrected protocol is transparently not pristine new confirmation.
- Full method/measured tables/reproduction/limits: `docs/verification/multi-data-study.md`, machine output and bundled receipt. Backend54 tests and fatal Ruff checks pass; frontend production build and Docker build/up pass. Final browser verification/publication recorded after completion.
- Final count55 backend tests (including portable report SHA),29 Playwright checks pass. All six series200 warmup bars; stress validation and final gate verified. Published codea84bd4b matches remote; CI all three jobs green: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48258922430. Docker services remain healthy at4180. Evidence-only final docs use `[skip ci]`.

## Gold$1,000 account and hour-of-day study

- User requested May-to-now account balances and order capital allocation. Frozen algorithm1.2.1; actual Deriv data fromMay1 toDec9 15:15 UTC+7, with200prior complete warmup bars per15m/1h/4h. Added older/recent hashed pulls, retained frozen precedence and explicitly recorded835identical/1revised overlap quote.
- Dollar layer uses whole1oz minimum (=0.01lot at100oz/lot), risk budget including estimated stop-side fees, assumed1:100 leverage and30%margin cap, no stacking/martingale. Independent$1000 hour accounts separate from four$250pockets. Exits unrestricted; fill bars must fit completely inside entry session.
- All-day15m1% ends986.14USD over5closed trades,391minimum-size skips and7ambiguous-entry exclusions. Assumed-SL stress ends952.35; hypothetical10%notionalcarry ends983.37.2%risk ends533.74 over89closed, maxdrawdown49.95%.1h/4h1%noorders, not positive performance.
- Independent review session-boundary case fixed with observed failing regression; quote-overlap accounting clarified.63backendtests pass,fatalRuff pass; CSV balances/risk/margin reconciled, curve rendered/inspected. Reports JSON/CSV/SVG/PNG in docs/verification and screenshots. No live policy/UI changed; prior29browserchecks not rerun for this offline analysis.
- Account study code00303b6 pushed and SHA matched remote. CI backend/frontend/Docker green: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48262205078. Final receipt-only docs use `[skip ci]`.

## User scope correction: five candle timeframes, not clock-hour bins

- User clarified15m/30m/1h/4h/1d all-hours comparison. Corrected report `gold-timeframe-account.md` supersedes old hour-bin interpretation; old evidence retained and marked. No live strategy parameters changed.
- Added30m full aggregation and nativeDeriv1d. Daily provider returned99valid priorMay candles plus158evaluated; attempted older request returnedlatestdata,0priorvalid; explicitly rejected.200warmup remains enforced for four intraday frames; daily99vs64context sensitivity has identical planIDs/levels/eligibility, not a claim of200bars.
- Added exact account funnel.15m2697setup ->405eligible ->391size-rejected ->14admitted ->2unfilled+7uncertain+5recorded.30m202eligible/1h106/4h22/1d5 allsize-rejected at1%risk, explaining sparse funded execution independently of signal frequency.
-1%equities15m986.14,others1000(noexecutions).2%equities15m533.74,30m756.65(with1open;cash747.50),1h963.55,4h1d1000(noexecutions).Referenceportfolio withoutlotgate closed245/122/56/13/2, explicitly not dollar returns.
- Independent reviewer identified endpoint mismatch; all event/account/reference cohorts now half-open perframe. Dedicated30m/native-daily cutoff/limitation/funnel tests added;69backendtests andfatalRuff pass. Figure rendered/inspected; CSVcash reconciled. No browser UI changes; prior29browserchecks remain prior evidence.
- Corrected timeframe study codea01dcb3 published, remoteSHA matched, CI backend/frontend/Docker green: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48264329803. Final evidence docs use `[skip ci]`.
