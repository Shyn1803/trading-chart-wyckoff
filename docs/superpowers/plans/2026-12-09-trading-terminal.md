# Wyckoff Terminal Implementation Plan

> **For agentic workers:** Execute inline with executing-plans; final independent review after verification.

**Goal:** Deliver a Dockerized Gold/BTC analysis terminal using OpenAlgo Charts, verified in Playwright and pushed to the user's repository within three hours.

**Architecture:** React/TypeScript hosts OpenAlgo widget and custom analysis overlays. FastAPI owns market adapters, causal Wyckoff analysis, replay/backtest and SQLite persistence. Nginx serves the frontend and proxies the API/WebSocket; Docker Compose persists the database.

**Tech Stack:** OpenAlgo Charts 2.7.5, React, TypeScript, Vite, Python/FastAPI, SQLite, Docker Compose, Playwright, pytest.

**Spec:** docs/product-design.md, narrowed to chart analysis only by the user's subsequent instructions.

## Global Constraints

- No order execution, account credentials or broker trading callbacks.
- Never label synthetic data live. Missing volume disables volume-dependent evidence.
- Use only information available at confirmation time; preserve original signals and source identity.
- User authorizes autonomous implementation, local execution and GitHub push without further questions.
- Deadline: three hours from the user's time-budget instruction; record start/deadline in progress.md.

## File Structure

- frontend/src/app: terminal shell, persisted workspace and navigation.
- frontend/src/chart: OpenAlgo lifecycle, datafeed, chart overlays and replay.
- frontend/src/features: analysis, trade plans, history, alerts and backtest panels.
- frontend/src/lib: API contracts, formatters, theme and storage.
- backend/app/market: Binance, Deriv/Twelve Data adapters, cache and feed quality.
- backend/app/analysis: causal features, events, trade plans and backtest.
- backend/app/storage.py: SQLite persistence and signal revisions.
- backend/app/main.py: REST/WebSocket endpoints and application lifecycle.
- backend/tests: engine, lifecycle, provider and API regression tests.
- frontend/e2e: Playwright terminal flows and screenshots.
- compose.yaml, frontend/Dockerfile, backend/Dockerfile: deployment.

## Review Focus

1. Replay/future-bar leakage: prefix analysis cannot expose events confirmed later.
2. Provider outage/missing volume: explicit status; do not fabricate or silently relabel data.
3. Same-bar SL/TP ambiguity and unrealistically early fills: conservative and documented simulation.
4. Chart remount, timeframe changes and stale async responses: correct instrument and overlay lifecycle.
5. Docker routing/persistent volume: frontend API and WebSockets work through the published port.

## Tasks

### Task 1: Market/backend foundation
- [x] Initialize Git without overwriting remote work, establish dependencies and contracts.
- [x] Add source-aware candles, SQLite storage, real Binance and Gold adapters with explicit degraded states.
- [x] Test validation, caching and API failure behavior; verify real BTC/Gold connectivity.

### Task 2: Causal analysis and research
- [x] Add tests first for confirmed-event timing, missing-volume evidence, risk plans and ambiguous fills.
- [x] Implement past-only range/swing/event analysis, multi-timeframe context, scored plans with SL/TP and invalidation.
- [x] Add replay-prefix analysis, shared-engine backtest, signal history and alerts.
- [x] Run backend suite and commit tested backend.

### Task 3: Interactive terminal
- [x] Build OpenAlgo widget adapter and original dark terminal shell with symbol/timeframe/drawings/indicator controls.
- [x] Add automatic Wyckoff/range/entry/SL/TP overlays with selectable explanation and layer controls.
- [x] Add persisted workspace, synchronized multi-chart, replay, history, alerts and backtest views.
- [x] Verify production TypeScript build and real API integration.

### Task 4: Docker and browser acceptance
- [x] Build and run Compose with healthchecks, proxy and persistent database.
- [x] Playwright: chart rendering, BTC/Gold switch, timeframe, layer/plan selection, replay, backtest, alerts and reload persistence.
- [x] Inspect desktop/mobile screenshots, browser errors and API failures; repair material findings.

### Task 5: Review, documentation and push
- [x] Independent whole-branch review; fix correctness/security issues and rerun affected checks.
- [x] Document architecture, startup, data credentials, algorithm rules, limitations and test evidence.
- [ ] Commit and push to git@github.com:Shyn1803/trading-chart-wyckoff.git; verify remote commit and running URL.
