# Multi-data validation implementation plan

> Execute inline with existing autonomous authorization; independent final review required by executing-plans.

**Goal:** Test actual BTC/Gold data across timeframes and choose a single evidence-supported default, or explicitly retain the experimental baseline.

**Architecture:** Shared policy module defines entry/exit score floors; offline study collects actual15m bars, aggregates frames and evaluates predeclared policies under common chronological boundaries. Production semantics stay unchanged unless predeclared promotion gates pass.

**Spec:** docs/superpowers/specs/2026-12-09-multi-data-validation.md

## Constraints and review focus

- No future selection, cross-frame date leakage or repeat tuning on final holdout.
- Exact source identities, no synthetic fallback or unsupported Gold volume.
- Missing/partial candle buckets, stale pages and duplicates must be rejected or reported.
- Low sample counts cannot be reported as evidence of optimality.
- Portfolio costs and ambiguous OHLC semantics match production.

- [x] Collect actual bounded historical datasets and report coverage/hashes.
- [x] Implement shared policy, complete aggregation, common splits and train-only selection with regressions.
- [x] Run declared candidates and cost stress over multiple chronological datasets; write measured report and promotion decision.
- [x] Independent review, fix material findings, backend/build/Docker/Playwright verification, push and CI.
