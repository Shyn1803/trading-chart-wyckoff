# Gold: what a hypothetical $1,000 account became from May to Dec9

**Scope correction:** the user meant15m/30m/1h/4h/1d candle frames, not clock-hour bins. The corrected primary comparison and explanation of low trade counts are in [gold-timeframe-account.md](gold-timeframe-account.md). This older report is retained as the original exploratory hour-bin study.

## Direct result

With the app's frozen engine1.2.1 Gold suggestions, a **$1,000 account at1% planned risk**, real minimum lot constraints and the stated cost model ended at **$986.14** trading the15m timeframe all hours. This is **−$13.86 (−1.39%)**, not a profitable result. There were only5 closed admissible trades;391 candidates were skipped for minimum-size/risk limits and7 unresolved entry paths were excluded. Therefore $986.14 is a model result with substantial execution uncertainty, not a claim about a real broker statement.

At2% risk, the same15m all-hours account ended at **$533.74 (−46.63%)** over89 closed trades, with49.95% maximum closed-bar drawdown. Higher risk admitted many more minimum-lot trades; it was not merely doubling the dollar outcome of the1% case.

No favorable hour group is promoted to a strategy. These are retrospective exploratory partitions, not untouched validation, and include data already inspected in earlier studies. No production rule was changed.

## Coverage and data quality

- Actual Deriv XAUUSD OHLC,15m source, March–Dec2026 including warmup.18,052 aligned source bars retained across frozen core/warmup and separately hashed older/recent captures.24 partial/off-grid rows excluded.201 session/gap intervals retained without synthetic candles.
- Requested start **May1 2026 00:00 UTC+7**. Actual15m evaluation ends **Dec9 2026 15:15 UTC+7**,1h ends15:00.4h has its first complete eligible bar atMay1 07:00 and endsDec9 15:00. Each timeframe has200 prior complete bars for causal ranges/ATR; incomplete higher-timeframe session buckets are excluded.
- Supplemental recent history overlaps836 frozen bars:835 identical,1 revised close at epoch1795182300 (3572.56 frozen vs3572.44 recollected). Frozen historical precedence is retained and both values are recorded in the machine report. No prior manifest was overwritten.
- Manifests: `study-manifest.json` and `gold-account-manifest.json`. Raw historical files remain in ignored local `data/study`; SHA256 receipts are committed. Results require the matching captures for exact reproduction.

## Assumptions fixed before account comparisons

| Setting | Model |
|---|---|
| Initial account |$1,000 for each independent comparison row |
| Algorithm |same eligible Entry / TP1 / SL / structure exit as chart, score floor60 |
| Main risk |1% of balance available at the plan decision; compare0.5% and2% separately |
| Position slot |one pending/open plan; no martingale or stacking |
| Contract |assumed100 troy ounces/lot; minimum/step0.01lot =1oz |
| Leverage / margin cap |assumed1:100; entry margin<=30% balance |
| Costs |5bps fee +2bps slippage each side; model reference prices, not historical bid/ask |
| Swaps / financing |unknown historical swaps excluded in baseline; separate10%annual-notional carrying-cost stress |
| Entry hours |fixed UTC+7 bins; confirmation and full fill candle must fit within that occurrence of the bin |
| Exit hours |always active, including outside entry window; positions may remain overnight/weekends |
| Ambiguity |unresolved Entry/SL/TP ordering excluded and counted; post-entry simultaneousSL/TP usesSL |
| Open positions |entry fees booked; final liquidation equity includes estimated exit cost and mark-to-market |
| Drawdown |closed-candle-close liquidation equity, not intrabar stop-out or tick equity |

The100oz/lot and0.01lot minimum assumptions correspond to a commonly listed XAUUSD contract, including the [Deriv commodity specification page](https://deriv.me/ae/markets/commodities). Availability, leverage, spread and swap depend on entity/account/date. These assumptions do not assert that the public history feed is a tradable account quote or reproduce a particular broker's historical conditions.

## Results by entry hour,1% risk

All hours are **UTC+7**. Each row below starts with its **own hypothetical$1,000**, not a simultaneous allocation of$5,000. Exits remain unrestricted;00–06 etc are fixed clock bins, not DST-adjusted London/NewYork session names.

| Gold15m entry window | Final equity | Change | Closed trades | Max drawdown |
|---|---:|---:|---:|---:|
| All day |$986.14|−$13.86|5|2.75%|
|00–06|$981.31|−$18.69|2|1.87%|
|06–12|$1,023.90|+$23.90|1|0.44%|
|12–18|$991.02|−$8.98|1|0.90%|
|18–24|$1,000.00|$0.00|0|0.00%|

Gold1h and4h at1% both remain$1,000 with **zero trades**, across all entry windows. This is not evidence of safety or successful trading: minimum lot risk exceeded the budget. At0.5% all three timeframes likewise make no accepted trades under this cost/lot model.

## Risk/timeframe sensitivity: all-hours accounts

| Risk per order |15m final / closed |1h final / closed |4h final / closed |
|---|---|---|---|
|0.5%|$1,000.00 /0|$1,000.00 /0|$1,000.00 /0|
|1%|$986.14 /5|$1,000.00 /0|$1,000.00 /0|
|2%|$533.74 /89|$963.55 /12|$1,000.00 /0|

At2% risk, fixed entry-hour partitions give:

| Entry window |15m final / closed |1h final / closed |
|---|---|---|
|00–06|$710.88 /37|$963.89 /2|
|06–12|$805.16 /45|$1,072.40 /5|
|12–18|$634.68 /51|$935.24 /4|
|18–24|$723.42 /45|$968.00 /2|

The1h06–12 result has only5 closed trades, and is selected here only for comparison. It is not a validated trading schedule. Different isolated windows can admit different orders than all-day because pending/open occupancy and account balance differ.

## Sizing each order

Do not divide the$1,000 equally among signals or treat margin as the maximum possible loss. The model uses:

```text
risk_budget = current_balance × risk_fraction
planned_risk_per_oz = abs(Entry − SL) + (Entry + SL) × 0.0007
quantity_oz = floor(min(risk_budget / planned_risk_per_oz,
                        current_balance × 0.30 × 100 / Entry))
lots = quantity_oz / 100
margin = quantity_oz × Entry / 100
```

Quantity is rounded **down** to whole ounces (0.01lot), never rounded up to force a trade. If it is0, the order is skipped. Cost reserves use Entry and intendedSL; actual gaps and financing can exceed that planned loss. No balance multiplier after a loss.

Actual first admissible15m trade in the replay:

- Balance$1,000, budget$10; SHORT Entry4161.32, SL4165.405857.
- Price risk$4.085857/oz plus estimated two-sided cost$5.828708/oz = **$9.914565/oz**.
- Quantity1oz = **0.01lot**, notional$4,161.32, modeled margin **$41.61** at1:100.
- It hitSL, modeled total loss$9.91, balance$990.09. The$41.61 margin was collateral, not the planned loss.

Splitting the original capital into four$250 hour pockets, each risking1%, leaves only$2.50 risk budget per pocket. Under these assumptions all pockets skip every order, so their combined balance stays$1,000. That is inactivity, not a risk-free return. Do not confuse this separate allocation with four independent$1,000 backtests.

## Monthly balance:15m all-hours,1%

| Last observed point in month | Realized balance / equity |
|---|---:|
|May|$1,000.00|
|June|$1,000.00|
|July|$1,013.99|
|August|$1,013.99|
|September|$1,013.99|
|October|$994.92|
|November|$986.14|
|December9 partial month|$986.14|

All main1% scenarios end flat, so realized balance and liquidation equity coincide. Full machine output still distinguishes them for open-position cases.

![Gold account equity](../screenshots/gold-account-equity.png)

## Uncertainty and carrying-cost sensitivity

Baseline15m all-day result excludes7 unresolved entry bars. If each otherwise admissible unresolved entry is charged as an assumed stop loss, independently replaying sizes/skips, final equity becomes **$952.35**. This is a deliberately hypothetical loss-charge stress, not a reconstructed intrabar path or guaranteed mathematical lower bound; an SL may be outside that bar's range and changed balances alter later admissions.

If instead the baseline pays hypothetical10%annual notional carry on elapsed holding time, equity ends **$983.37**. This is **not actual historical Deriv swap data**, includes no directional credits or broker triple-swap calendar, and must not be presented as precise broker net return. The two stresses are separate, not combined.

We have no historical bid/ask, stop-out rules, financing schedule, order rejection or execution records. Minimum lot, margin and position sizing materially affect results. The retrospective hour comparisons and tiny1% sample do not establish a profitable or optimal trading plan.

## Artifacts, verification and reproduction

- `gold-account-study.json`: all45 risk/timeframe/hour comparisons,15 carry stresses,15 ambiguity stresses and3 pocket splits, monthly balances, coverage/revision receipts and assumptions.
- `gold-account-trades.csv`: actual accepted baseline1% trades for each independent timeframe/window, including risk, units, lots, notional, margin, fees, price, timestamps and balance.
- `gold-account-equity.json`: daily last-observation curves for primary sessions and all-hours risk comparisons; `.svg` and `.png` are standalone plots. Starting equity is always$1,000.
- `backend/app/analysis/account.py`: research-only dollar layer; production algorithm and default risk settings unchanged.

```powershell
$env:PYTHONPATH='backend'
.\.venv\Scripts\python.exe backend/scripts/collect_gold_account.py
.\.venv\Scripts\python.exe backend/scripts/run_gold_account.py
# Optional plotting dependency (research only, not production image):
.\.venv\Scripts\python.exe -m pip install matplotlib
.\.venv\Scripts\python.exe backend/scripts/plot_gold_account.py
```

Collector default verifies existing capture hashes and does not replace them. Matching earlier study captures are required locally. Public responses may be revised; this study's raw snapshots and SHA receipts are authoritative for the reported numbers.

Independent review verified chronological balance sizing, both-sided costs, floor quantity and slot accounting. It identified a4h bar that could straddle a session boundary; now entries require the complete fill candle inside the window (no reported4h executions were affected). It also found an unreported recent-history revision; overlap counters now explicitly record835 identical and1 revised quote with frozen precedence. Both changes were verified by the author; no second review of fixes.

Verification:63 backend tests passed (8 new account regressions), fatal Ruff checks pass. Primary CSV ledgers reconcile to reported final balances, every accepted order respects planned risk/margin budgets and capture-hash verification makes no changes. Standalone plot was rendered and inspected. Production policy/UI were not changed by this offline study; the prior29 browser checks remain the latest UI evidence, not a newly rerun browser suite for a new feature.

Published code00303b6 matched remote main; CI backend/frontend/Docker passed: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48262205078. Final receipt documentation uses `[skip ci]`.
