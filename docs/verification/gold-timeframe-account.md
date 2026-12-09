# Corrected scope: Gold15m/30m/1h/4h/1d, not hour-of-day bins

The user clarified that the comparison is between **candle timeframes**, not local entry-hour sessions. This report supersedes the hour-bin interpretation in `gold-account-study.md`. Every scenario here allows entries all day and starts with its own hypothetical$1,000; the table does not split one funded account across five frames.

Same frozen engine1.2.1, May1–Dec9 2026 source capture, 1oz minimum (=0.01lot under100oz/lot), planned risk including estimated SL roundtrip fees, assumed1:100 leverage/30%margin cap,5bps fee+2bps slippage each side, one pending/open slot, no historical swaps. No risk or algorithm parameter was changed to force more trades.

## Dollar-account results

| Candle frame | Detected setup plans | Eligible entry conditions | Closed trades at1% | Final equity at1% | Closed/open at2% | Final equity at2% |
|---|---:|---:|---:|---:|---|---:|
|15m|2,697|405|5|$986.14|89/0|$533.74|
|30m|1,326|202|0|$1,000.00|66/1|$756.65|
|1h|656|106|0|$1,000.00|12/0|$963.55|
|4h|137|22|0|$1,000.00|0/0|$1,000.00|
|1d*|24|5|0|$1,000.00|0/0|$1,000.00|

At0.5% all frames skip every order. Unchanged$1,000 with zero trades means **no execution**, not a successful low-risk strategy. At2%,30m has realized cash$747.50 and one open reference position; $756.65 is marked liquidation equity after estimated exit cost, not closed profit.

The endpoints differ only because complete candles close at different times:15m Dec9 15:15 UTC+7;30m/1h/4h Dec9 15:00;1d Dec9 07:00.4h's first complete eligible candle startsMay1 07:00, and1d's first evaluated native candle startsMay1 07:00. The other intraday frames startMay1 00:00 UTC+7.

*Daily caveat:* Deriv native daily history returned257 aligned closed candles:99 beforeMay1 and158 for evaluation. Attempted earlier-end pagination returned the current history again, **zero candles closed before the requested earlier endpoint**, so it was discarded as a backfill. The daily series explicitly has99 prior candles rather than the200 enforced on the four intraday series. Recomputing with64 prior daily candles gives identical evaluated plan IDs, Entries, SLs, targets and eligibility; this sensitivity does not establish that the histories are universally interchangeable.

Daily candles come directly from the provider. Requiring96 Gold quarter-hour candles every calendar day would incorrectly discard normal days because Gold has market breaks. No synthetic overnight bars or flat daily placeholders were inserted. Metadata/hashes are in `gold-native-daily-manifest.json` and `gold-timeframe-account.json`.

## Why months of data produced only5 executable-account trades

The prior answer reported **capital-admissible trades**, not how many patterns the algorithm detected. That distinction was not explained clearly enough. For15m:

```text
2,697 detected setup plans
 ├─2,292 fail the existing entry conditions (score/R:R/SL-distance)
 └─405 eligible plans
    ├─391 cannot fit minimum1oz within1% risk budget after costs
    └─14 pending orders admitted by sizing
       ├─2 never enter before expiry
       ├─7 have unresolved Entry/exit ordering inside one OHLC candle
       └─5 recorded closed trades
```

At1%, the starting loss budget is only$10. A1oz order with$20 Entry–SL distance already risks$20 before costs, so it is skipped. The small funded-trade count is largely the assumed minimum lot/risk constraint; it does not mean the engine found just5 signals in seven months. The0.01lot minimum is a modeling assumption carried over from the sizing report, not a universal Gold broker requirement.

At1%, all eligible30m/1h/4h/1d plans were skipped by the same minimum-size gate. Larger frames generally imply wider protective stops, so raising the frame does not automatically make a small account able to hold those plans.

## Reconciled1% funnel for all frames

| Frame | Setups | Rejected entry rules | Eligible | Blocked by slot | Skipped minimum size | Admitted pending | Unfilled | Entry ambiguous | Recorded fills |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|15m|2697|2292|405|0|391|14|2|7|5|
|30m|1326|1124|202|0|202|0|0|0|0|
|1h|656|550|106|0|106|0|0|0|0|
|4h|137|115|22|0|22|0|0|0|0|
|1d|24|19|5|0|5|0|0|0|0|

There is **no time-of-day rejection** in this report. Slot blocking is0 at1% because most candidates fail sizing before they can reserve a slot. At2%,15m has15 slot-blocked plans and30m has7, because more minimum-size orders are then admissible.

The counters reconcile: setups = entry-rule rejection + eligible; eligible = slot blocked + outside session + sizing checked; sizing checked = size skipped + admitted pending; admitted pending = recorded fills + unresolved entry exclusions + unfilled + cancelled. Recorded fills = closed + still open. Raw Wyckoff events are counted separately; all counts now use the same per-frame half-open confirmation interval.

## Algorithm-only reference diagnostic

To distinguish signal frequency from account constraints, the same one-slot reference-price simulator was also run **without the minimum-lot/capital gate**. These are normalized research outcomes, **not executable dollar-account returns**:

| Frame | Closed reference trades | Net R after modeled costs |
|---|---:|---:|
|15m|245|−127.13R|
|30m|122|−41.18R|
|1h|56|−14.58R|
|4h|13|+4.13R|
|1d*|2|+5.78R|

The positive4h/1d totals have13 and2 trades respectively, including the daily context limitation. They are not adequate evidence to select those frames as profitable. The diagnostic also selects a different set of plans because without sizing rejections it reserves slots that the funded account never opened.

## How to read this comparison

- Same algorithm across frames does not imply the same number of setups: the strategy needs many bars to form a range and confirm retests, while daily has only158 evaluation candles.
- Equity values retain the prior uncertainty: unresolved Entry paths excluded, reference OHLC fills, hypothetical fees/slippage, no actual historical swap or margin stop-out model. The separate assumed-SL and carry stresses are in machine output.
- More trades cannot be manufactured by silently raising risk, rounding lots up or dropping confirmation rules. Changing account type/minimum unit would be a different explicit sizing experiment, not proof that the existing algorithm improves.
- This is retrospective analysis using previously observed data; it does not replace the failed out-of-sample promotion decision documented in `multi-data-study.md`.

![Five-frame account and signal funnel](../screenshots/gold-timeframe-equity.png)

## Reproduction and verification

Published code `a01dcb3` matched remote main. Backend/frontend/Docker CI all passed: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48264329803. Final evidence-only documentation uses `[skip ci]`.

```powershell
$env:PYTHONPATH='backend'
.\.venv\Scripts\python.exe backend/scripts/collect_gold_frames.py
.\.venv\Scripts\python.exe backend/scripts/run_gold_timeframes.py
# Optional matplotlib installed separately for this offline figure:
.\.venv\Scripts\python.exe backend/scripts/plot_gold_timeframes.py
```

Files: `gold-timeframe-account.json` (all five frames, risk/stress/monthly/funnel/reference diagnostics), `gold-timeframe-trades.csv` (orders across all three risk levels), `gold-timeframe-equity.json` and `.svg` plus rendered `.png`. Existing frozen15m datasets and matching SHA captures remain necessary locally; native1d manifests record the returned-history limitation explicitly.

Independent review confirmed the1% count reconciliation and daily99+158 coverage. It identified mismatched endpoint inclusion between events/accounts/reference comparison; all cohorts now use the same half-open interval, pinned by a regression. Native daily cutoff/partial-bar filtering, context exception, real-receipt sensitivity and complete30m aggregation have dedicated tests. Author verified fixes; no second review of fixes.69 backend tests and fatal Ruff checks passed. No live strategy parameters or UI changed; previous29 browser checks are prior UI evidence, not newly rerun for this offline report.
