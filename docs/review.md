# Independent review and resolution

Reviewed baseline: `220a0e7` (original SHA-1 `96a162e`, rehashed to match the remote SHA-256 repository). A separate read-only reviewer inspected the complete source, tested deterministic backtest cases and read stored market candles. The fixes below were made by the implementer and verified with regressions; the reviewer did not re-review the changed branch.

## Material findings addressed

| Finding | Change | Evidence |
|---|---|---|
| Future entry could retroactively suppress another completed trade | Reserve the single pending/open slot from confirmation, deterministic time/ID priority | `test_one_pending_plan_policy_is_invariant_to_future_fill` |
| Entry-bar OHLC cannot determine whether target/stop preceded entry | Explicit `ambiguous_entry`, excluded from closed performance metrics; do not charge pre-entry open as a stop fill | Entry ordering regressions in `test_review_regressions.py` |
| Touching stop without entering did not cancel the pending plan | Cancel on stop touch for bars that never trade Entry | `test_pending_invalidation_on_stop_touch_prevents_later_entry` |
| Replay promoted an unclosed last candle | Replay endpoints and frozen frontend snapshot use originally closed candles only | `test_replay_never_promotes_original_forming_candle`, Playwright replay regression |
| Replay rewind briefly showed later data; live research/journal could reveal future results | Clear old prefix while new analysis is pending, hide live context/drafts, disable journal/research/alerts, pause notifications; use separate unsaved replay chart | Playwright `review.spec.ts` |
| Cache/source identity could switch providers | Select source and historical end in SQL before applying limit; source-specific chart workspace and alert identity | Source/cache regressions and source-specific native drawing persistence |
| Old provider data could fire alerts or enable live analysis | Gate REST alert observations on current 1m bars; check stream event age and candle age before live/observe | Delayed-history/stream regressions, alert source isolation |
| Parent structure broken between event and retest still generated Test/LPS | Check all intervening bars against parent extreme | `test_retest_cannot_claim_an_interveningly_broken_parent` |
| Two retest parents could produce duplicate event/plan IDs | Deterministic parent priority per kind/direction/bar; include direction in IDs | Seeded price-path uniqueness regression |
| Symbol switch initially returned previous symbol data; empty chart update did not clear canvas | Synchronously filter snapshot identity; clear data on empty/pending updates | Delayed Gold switch Playwright regression |
| Journal selected unrelated fallback or lost selection across timeframe | Resolve explicit selection from all analysis plans or its source-matched persisted record, preserve navigation intent, disclose out-of-window event | Journal timeframe/filter Playwright regression |
| Manually edited prices inherited original outcome/eligibility | Label as untracked manual scenario; do not claim original outcome or rule eligibility; original remains restorable | Manual-draft Playwright regression |

Rules version after these correctness changes: `wyckoff-rules/1.1.0`. Prior journal versions remain separately identified and are not rebranded as current-engine results.

## Deliberate decisions

- SQLite + Docker volume for the personal workspace. Scaling concurrent writes across replicas would require moving storage to PostgreSQL.
- Use real public Deriv XAU/USD when Twelve Data is not configured; volume-dependent conclusions are restricted. Accuracy remains relative to that provider, not a user's broker execution quote.
- Local port 4180 because Windows rejected binding 8080. No unrelated process was stopped.
- Research simulates TP1, one pending/open reference plan, finite sample windows and explicit ambiguous fills. No precision claim about partial exits, bid/ask, broker fills or actual orders.

## Deferred minor findings

- Entry expiry is **12 timeframe durations in elapsed UTC time**, not 12 observed bars. Gold session closures consume this time budget. The UI displays the exact expiry time.
- The background alert monitor currently discovers pending symbols from the newest **200 alert records**. An older pending alert can be outside monitoring if more than 200 newer records exist. Keep fewer than 200 records in this personal workspace; triggered records can be removed in the UI.

Other operational limits: no authentication/multi-user access; published on loopback by default. The full chart/indicator bundle is about 0.5 MB gzip and Vite reports a large-chunk advisory. Twelve Data requires a suitable key and was not live-tested in this session; default Binance and Deriv were live-tested.
