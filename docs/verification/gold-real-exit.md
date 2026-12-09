# Actual Gold exit regression

User supplied a live Gold 15m signal table with SHORT Entry 3764.98 and BUY Entry 3783.28 still tracking. Captured 668 actual Deriv candles in `backend/tests/fixtures/gold-15m-2026-12-09.json`, including an explicitly open last candle. Regression uses closed bars only.

Root cause: exit floor 65 consumed volume-adjusted event scores. Deriv has no volume, so Spring 58 / SOS 55 failed the filter, while LPS 66 survived as a lone warning. This was an inappropriate reuse of the entry evidence score for a price-structure exit policy.

Engine 1.2.1 captures `structure_score` before volume bonuses/penalties and uses it for structure-v1.1 exits. Entry scores/eligibility remain unchanged. Exit evidence explicitly says price structure without volume confirmation. `volume_available` and event-specific `volume_confirmed` are separate; legacy missing metadata is never assumed corroborated, and fallback scores are identified as `legacy_score`.

Recorded data result (UTC+7, reference prices):

| Plan | Result | Reason |
|---|---|---|
| SHORT 3764.98, entered 03:30 Dec 9 | XS at 3782.79, 11:15 Dec 9; original SL 3787.901 | Spring then SOS opposite structure confirmed, next available open |
| BUY 3783.28, entered 11:45 Dec 9 | Remains open with W, no exit yet | UT opposite event only; no confirming pair, TP1/SL not reached in captured closed data |

This corrects a missed historical reference exit, not an actual brokerage fill or a profitable recommendation. Stream updates can subsequently alter the still-open plan's lifecycle.

Tests use this real captured data to assert exact exit price/time, warning-only BUY, no exit signal before the confirming candle, pending exit after confirmation but before the next observed open, and no false volume corroboration. Independent review identified the metadata distinction and insufficient pre-confirmation assertion; both were corrected and the author reran the suite.

Final verification: 45 backend tests, fatal Ruff checks, 28 Playwright checks passed with zero flaky/skipped/unexpected. Backend Docker rebuilt and both services healthy. Code `4fceaba` matched remote main; CI backend/frontend/Docker passed: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48256176135. Final documentation-only receipt uses `[skip ci]`.
