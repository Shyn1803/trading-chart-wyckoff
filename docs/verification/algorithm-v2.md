# V2 retest: implementation and measured limits

V2 is shipped as a selectable preview, not promoted as profitable or optimal. V1 remains available to reproduce old reports. Neither strategy is validated for real-money use. No automatic orders.

## Why V1 lost

The15m Test BUY group lost before costs, so fees alone cannot explain the problem. Test SHORT had positive gross R but a large cost/risk burden erased it. Direction, stop geometry and realistic execution must improve together.

|15m V1 group|Closed|Gross R|Net R (5+2bps/side)|
|---|---:|---:|---:|
|Test_SHORT|89|+11.69|-51.01|
|Test_BUY|91|-9.48|-72.42|
|LPS_BUY|29|+3.64|-1.25|
|LPSY_SHORT|36|+3.83|-2.45|

## Changed rules

Only confirmed linked Test/LPS/LPSY retests. EMA20/50 direction and5bar EMA50 slope must agree. SL uses retest/parent invalidation plus0.2ATR; TP uses the known range boundary or range-width measured move. No arbitrary target chosen to manufacture a desired R ratio.

Require score>=60, netR:R>=1.5 at modeled7bps/side, roundtrip cost<=25% of price risk, SL<=5ATR. Entry is next available closed candle's open with the same gap checks. Expiry3bars. Fixed SL/TP plus the existing optional structural exit; no partial fills or trailing changes. Simultaneous SL/TP stays SL-first/ambiguous. Rules were frozen before evaluation; no subsequent parameter tuning.

Actual open drives R, fees, quantity, margin and chart Entry. Planned Entry/netRR are kept separately. Missing Gold volume remains missing, never fabricated. Chart/history/replay/backtest share the selected strategy; V2 IDs cannot inherit V1 outcomes.

## May1–Dec9 exploratory results

Same frozen Deriv candles as the prior account study; exact coverage/capture SHA values are in v2-comparison.json.15m/30m/1h/4h use200prior complete bars. Native daily has only99prior candles, explicitly an exception. This period was already observed before design, so this is exploratory, not a fresh holdout.

Risk-normalized one-slot reference simulation below ignores minimum lot. Closed trades only contribute to netR; nonclosed/cancelled outcomes are retained in JSON and ledgers. Different timeframes overlap and their R totals must not be added into a portfolio.

|Frame|Variant|Closed|Net R|Stress R (10+5bps/side)|Expectancy R|Max DD R|
|---|---|---:|---:|---:|---:|---:|
|15m|legacy|245|-127.13|-283.49|-0.519|141.14|
|15m|v2_structure|11|+2.89|+0.21|+0.263|4.13|
|15m|v2_fixed|11|+2.89|+0.21|+0.263|4.13|
|30m|legacy|122|-41.18|-101.82|-0.338|53.53|
|30m|v2_structure|15|-9.86|-13.38|-0.657|9.86|
|30m|v2_fixed|15|-7.73|-11.25|-0.515|7.73|
|1h|legacy|56|-14.58|-30.65|-0.260|21.62|
|1h|v2_structure|22|-6.15|-11.04|-0.279|13.40|
|1h|v2_fixed|22|-6.15|-11.04|-0.279|13.40|
|4h|legacy|13|+4.13|+2.41|+0.317|3.27|
|4h|v2_structure|11|-4.29|-5.63|-0.390|5.70|
|4h|v2_fixed|11|-4.29|-5.63|-0.390|5.70|
|1d|legacy|2|+5.78|+5.70|+2.890|0.00|
|1d|v2_structure|1|-1.07|-1.15|-1.068|1.07|
|1d|v2_fixed|1|-1.07|-1.15|-1.068|1.07|

15m V2 structure improves from −127.13R/245closed to +2.89R/11closed, stress +0.21R. This is a large reduction in exposure, not evidence of robust profitability.30m/1h remain negative;4h/daily become worse than V1. Filtering lowers total loss without universally improving expectancy.

## $1,000 account reality

Min0.01lot=1oz, lot step1oz, leverage100 and margin cap30%, the same5bps fee+2bps slippage per side, no swaps in this base scenario. Broker-specific real spreads/financing still need calibration. These are declared research assumptions, not an assertion about a particular live broker.

|Frame|Variant|1% equity / closed|2% equity / closed|
|---|---|---:|---:|
|15m|legacy|$986.14 / 5|$533.74 / 89|
|15m|v2_structure|$1000.00 / 0|$1000.00 / 0|
|30m|legacy|$1000.00 / 0|$756.65 / 66|
|30m|v2_structure|$1000.00 / 0|$1000.00 / 0|
|1h|legacy|$1000.00 / 0|$963.55 / 12|
|1h|v2_structure|$1000.00 / 0|$1000.00 / 0|
|4h|legacy|$1000.00 / 0|$1000.00 / 0|
|4h|v2_structure|$1000.00 / 0|$1000.00 / 0|
|1d|legacy|$1000.00 / 0|$1000.00 / 0|
|1d|v2_structure|$1000.00 / 0|$1000.00 / 0|

V2 makes zero account trades at both1% and2%: every eligible plan fails the minimum-lot risk budget. $1,000 unchanged means no orders, not investment profit or a successful strategy. Do not convert +2.89R into a dollar return for this account. A broker with fractional ounce sizing would be a different scenario requiring its own declared contract and costs; no risk increase or invented micro-lot was used here.

## Separate earlier historical panel

5,108raw15m bars captured from Deriv; partial unaligned edges discarded, source gaps retained, only complete aggregates used.200prior bars for15m/30m/1h.4h/daily excluded for insufficient context. SHA/capture pages in v2-earlier-manifest.json. Frozen UTC splits: development Jan1–25, validation Jan25–Feb10, final Feb10–Mar1 2026. Each window admits only plans confirmed inside it, stops observation at window end and does not carry earlier positions. Open outcomes are not booked as wins/losses. Earlier data were newly evaluated after rule freeze, but still historical, not prospective.

|Frame|Split|Variant|Closed|Net R|Stress R|
|---|---|---|---:|---:|---:|
|15m|development|legacy|33|-17.12|-42.47|
|15m|development|v2_structure|0|+0.00|+0.00|
|15m|development|v2_fixed|0|+0.00|+0.00|
|15m|validation|legacy|19|-27.95|-34.20|
|15m|validation|v2_structure|5|+7.06|+6.30|
|15m|validation|v2_fixed|5|+7.06|+6.30|
|15m|final|legacy|22|-18.43|-31.63|
|15m|final|v2_structure|1|-1.16|-1.35|
|15m|final|v2_fixed|1|-1.16|-1.35|
|30m|development|legacy|12|-3.44|-10.21|
|30m|development|v2_structure|3|-2.77|-3.51|
|30m|development|v2_fixed|3|-3.65|-4.38|
|30m|validation|legacy|11|-9.62|-13.44|
|30m|validation|v2_structure|5|+4.04|+3.34|
|30m|validation|v2_fixed|5|+3.75|+3.05|
|30m|final|legacy|7|+3.25|+1.38|
|30m|final|v2_structure|3|-3.50|-4.07|
|30m|final|v2_fixed|3|-3.50|-4.07|
|1h|development|legacy|4|-5.73|-6.65|
|1h|development|v2_structure|1|-0.63|-0.87|
|1h|development|v2_fixed|1|-1.21|-1.45|
|1h|validation|legacy|5|+4.96|+4.18|
|1h|validation|v2_structure|3|+4.30|+3.93|
|1h|validation|v2_fixed|3|+4.30|+3.93|
|1h|final|legacy|4|-5.07|-6.30|
|1h|final|v2_structure|2|-2.35|-2.74|
|1h|final|v2_fixed|2|-2.35|-2.74|

All three V2 final frames lose and have only1/3/2closed trades. Positive validation therefore does not justify promotion. No timeframe was selected after seeing this result. Default was not replaced with a claimed winner. A useful next experiment requires a separately frozen rule change, sufficient independent history and broker-calibrated sizing/costs; repeatedly tuning these same windows would overfit.

## Reproduce and inspect

From repository root with the previously captured data/study files:

```powershell
$env:PYTHONPATH='backend'
.venv/Scripts/python -m scripts.evaluate_v2
.venv/Scripts/python -m scripts.evaluate_v2_earlier
.venv/Scripts/python -m scripts.report_v2
```

Raw provider caches are ignored by git; manifests verify their exact SHA before use. Provider recollection may revise candles and is not an exact reproduction. Full metrics/account funnels: v2-comparison.json; individual reference trades: v2-reference-trades.json; earlier metrics/trades: v2-earlier-comparison.json and v2-earlier-trades.json. Old V1 receipts are unchanged.

UI: toolbar → Thuật toán → V2 · retest thử nghiệm. Plan evidence explains gate rejection, actual/planned entry and cost-adjusted R:R. Strategy choice persists; replay freezes it; history is filtered before the200row limit. Screenshot: ../screenshots/v2-gold.png.

Execution-cost modeling is consistent with [TradingView's broker emulator guidance](https://www.tradingview.com/support/solutions/43000786181-broker-emulator/) on commission/slippage/fill timing. Simulation is not an actual trading record; see [CFTC trading-system performance guidance](https://www.cftc.gov/LearnAndProtect/AdvisoriesAndArticles/fraudadv_tradingsystem.html).
