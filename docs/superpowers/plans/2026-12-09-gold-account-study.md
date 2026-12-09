# Gold account study plan

> Execute inline under existing autonomous authorization and requesting user's simulation scope.

**Goal:** Reproduce actual historical Gold account balances and defensible order sizes from May to latest closed data.

**Spec:** docs/superpowers/specs/2026-12-09-gold-account-study.md

**Architecture:** frozen historical candles plus verified supplemental capture, shared causal signal engine and dollar-account sizing layer. Reports remain exploratory and do not mutate production policy.

## Review focus

- Hour-of-day filter must constrain signal confirmation and future entry without hindsight.
- Minimum lot rounding must never exceed risk/margin budget; $250 pockets must not be reported as four $1,000 accounts.
- Balance updates, open P&L, entry/exit fees and drawdown must be chronological.
- Historical coverage must include May and adequate200bar warmup, without silently replacing prior captures.
- Unknown swaps, broker execution precision and unresolved OHLC paths must remain explicit.

- [x] Capture/verify additional older and current data; enforce coverage and warmup.
- [x] Implement sizing/session/account simulation with meaningful regression tests.
- [x] Run timeframe/hour/risk scenarios and carry stress; export ledgers and equity plot.
- [x] Independent review/fixes, verify actual report arithmetic, publish and respond with measured balances.

## Corrected scope after user clarification

- [x] Replace clock-hour comparison with15m/30m/1h/4h/1d all-hours report; keep old report labeled superseded scope.
- [x] Add native daily capture, disclose99priorbar limitation and rejected historical backfill; test cutoff and64bar sensitivity.
- [x] Add reconciled setup/eligibility/slot/quantity/fill funnels and no-lot reference diagnostic.
- [x] Review half-open cohorts, verify69backendtests/CSV/plot, publish corrected result and CI receipt.
