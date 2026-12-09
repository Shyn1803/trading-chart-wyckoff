# Frequency research plan

Apply brainstorming/writing-plans inline under the user's continuing authorization; no additional approval gate.

- [x] Audit fee/contract provenance and mathematical V2 account incompatibility.
- [x] Add isolated breakout research builder and causal/prefix/direction tests; preserve deployed strategies.
- [x] Evaluate all four frozen candidates on all five frames,7/15bpscosts and actual $1000account sizing. Publish all outcomes and monthly frequency.
- [x] Reject or promote against declared criteria, review implementation, run relevant tests, commit/push and report clearly.

Files: backend/app/analysis/breakout.py (candidate construction only); backend/tests/test_breakout.py (causality/geometry); backend/scripts/evaluate_breakout.py (capture-verified paired experiment/report); docs/verification/breakout-research.* (complete evidence). Shared simulator/account unchanged unless a demonstrated bug requires correction.

Ruling after independent review: consistency windows partition the existing continuous-run admissions by confirmation date, retaining exits beyond cohort boundaries and explicitly reporting open exposures. Do not reset one-slot selection or call cohort returns calendar P&L. Monthly frequency uses exit month. Persist per-timeframe coverage, including the daily99bar warmup exception. A cross-boundary regression verifies no duplicate admissions or omitted unresolved exposure.

Outcome: no promotion. All15m/30m primary variants lose after7bpscosts despite116–241closed trades. Cost/contract assumptions, not a verified user broker profile, explain much of the executable-account barrier. Full80backend tests pass; independent reviewer verified all20cohort totals/monthly counts/coverage and found no remaining blocking issue. UI and shared deployed execution engine unchanged, so no new browser interaction was introduced. Delivery artifacts: docs/verification/breakout-research.md/json and breakout-trades.json. No profitability claim.
