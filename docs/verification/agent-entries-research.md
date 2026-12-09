# Three causal entry/regime hypotheses

All rules were declared in agent-entries-protocol.md before measuring outcomes. This is a three-candidate exploratory experiment, not an optimizer. Existing chart/API strategies are unchanged. March15–Apr30 remains reserved for coordinator verification; this agent did not measure that period's outcomes.

The design separates balance/range rejection from trend continuation instead of requiring trend alignment for every Spring/Test reversal.48bar episode boundaries are frozen, and breakout invalidation/expiry ends the episode. Trend continuation requires the higher candle to have closed by signal confirmation. Gold volume remains absent; score75is not probability.

## Every primary result

|Frame|Candidate|Eligible|Closed|Gross R|Net7bps R|Stress15bps R|Expectancy|Max DD R|1% account / closed|2% account / closed|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|15m|range_test|268|191|+40.33|-47.59|-148.07|-0.249|74.08|$1000.00/0|$700.08/87|
|15m|trend_pullback|335|146|+20.05|-37.29|-102.83|-0.255|46.37|$1000.00/0|$690.78/22|
|15m|regime_hybrid|294|196|+59.90|-28.15|-128.78|-0.144|61.64|$1000.00/0|$700.47/94|
|30m|range_test|162|109|-4.04|-43.80|-89.25|-0.402|61.16|$1000.00/0|$784.41/23|
|30m|trend_pullback|137|76|-2.22|-24.79|-50.58|-0.326|34.44|$1000.00/0|$969.66/21|
|30m|regime_hybrid|169|115|-5.99|-47.44|-94.81|-0.413|64.79|$1000.00/0|$784.41/23|
|1h|range_test|71|45|+13.10|+3.47|-7.52|+0.077|13.52|$1000.00/0|$962.20/2|
|1h|trend_pullback|76|43|+4.12|-4.26|-13.84|-0.099|8.59|$1000.00/0|$980.69/1|
|1h|regime_hybrid|73|45|+17.14|+7.61|-3.28|+0.169|13.52|$1000.00/0|$962.20/2|
|4h|range_test|17|13|+11.20|+10.05|+8.74|+0.773|4.31|$1000.00/0|$1000.00/0|
|4h|trend_pullback|19|11|+0.23|-0.74|-1.84|-0.067|4.37|$1000.00/0|$1000.00/0|
|4h|regime_hybrid|18|14|+10.20|+8.99|+7.61|+0.642|4.31|$1000.00/0|$1000.00/0|
|1d|range_test|6|3|-3.00|-3.09|-3.20|-1.031|3.09|$1000.00/0|$1000.00/0|
|1d|trend_pullback|unsupported: no closed higher source|||||||||
|1d|regime_hybrid|6|3|-3.00|-3.09|-3.20|-1.031|3.09|$1000.00/0|$1000.00/0|

## Coverage and execution

Capture-verified Deriv reference OHLC only.15m/30m/1h/4h each use200prior complete bars; native daily only99prior bars, an explicit exception. The full capture starts March2, but all reported outcomes start May1UTC+7. Earlier rows are only causal warmup. Higher15m→1h,30m/1h→4h,4h→native1d; all higher confirmations use close_time<=signal confirmation and at least55closed higher candles. Daily trend is unsupported; daily hybrid has only the range branch and is not an independently different daily signal family.

One-slot shared next-open simulator and actual-open account sizing are unchanged.7bpsbase/15stress are research costs, not a calibrated user's Gold broker spread.1ozminimum/1ozstep blocks many small accounts; account results use that old default for comparison, not a claim about every broker.2% is sensitivity, not a recommendation. No swaps here; missing actual bid/ask/financing prevents a real-fill profitability claim.

Cohorts May–Jun, Jul–Aug, Sep–Dec partition the continuous-run admissions by confirmation. Exits after a cohort boundary remain with that cohort. These are not calendar mark-to-market P&L and are not fresh holdouts. Monthly frequency uses UTC exit month. Open/unfilled/cancelled and size rejections remain in JSON; positive reference R cannot be converted into dollars when account sizing rejects trades.

## Cohorts and frequency

|Frame|Candidate|May-Jun closed / R / open|Jul-Aug closed / R / open|Sep-Dec closed / R / open|Monthly exits UTC|
|---|---|---|---|---|---|
|15m|range_test|47/+9.29/0|58/-41.99/0|86/-14.89/0|2026-05:22, 2026-06:24, 2026-07:31, 2026-08:27, 2026-09:33, 2026-10:26, 2026-11:22, 2026-12:6|
|15m|trend_pullback|43/-9.67/0|31/-7.52/0|72/-20.11/0|2026-05:23, 2026-06:20, 2026-07:20, 2026-08:11, 2026-09:24, 2026-10:24, 2026-11:18, 2026-12:6|
|15m|regime_hybrid|50/+17.62/0|49/-23.22/0|97/-22.55/0|2026-05:22, 2026-06:27, 2026-07:32, 2026-08:17, 2026-09:33, 2026-10:30, 2026-11:28, 2026-12:7|
|30m|range_test|25/-11.11/0|29/-8.12/0|55/-24.58/1|2026-05:14, 2026-06:11, 2026-07:15, 2026-08:14, 2026-09:14, 2026-10:24, 2026-11:10, 2026-12:7|
|30m|trend_pullback|22/-0.41/0|21/-13.54/0|33/-10.84/0|2026-05:10, 2026-06:12, 2026-07:10, 2026-08:11, 2026-09:12, 2026-10:9, 2026-11:10, 2026-12:2|
|30m|regime_hybrid|29/-11.88/0|30/-9.61/0|56/-25.95/1|2026-05:15, 2026-06:14, 2026-07:15, 2026-08:15, 2026-09:14, 2026-10:24, 2026-11:11, 2026-12:7|
|1h|range_test|10/+2.50/0|13/-7.09/0|22/+8.07/1|2026-05:8, 2026-06:2, 2026-07:6, 2026-08:6, 2026-09:11, 2026-10:5, 2026-11:5, 2026-12:2|
|1h|trend_pullback|14/+2.45/0|13/-3.84/0|16/-2.87/0|2026-05:6, 2026-06:8, 2026-07:5, 2026-08:8, 2026-09:6, 2026-10:3, 2026-11:6, 2026-12:1|
|1h|regime_hybrid|11/+1.35/0|13/-7.09/0|21/+13.35/1|2026-05:8, 2026-06:3, 2026-07:6, 2026-08:6, 2026-09:11, 2026-10:5, 2026-11:4, 2026-12:2|
|4h|range_test|5/+3.20/0|3/+8.59/0|5/-1.74/0|2026-05:4, 2026-06:1, 2026-08:2, 2026-09:3, 2026-10:2, 2026-11:1|
|4h|trend_pullback|5/+1.74/0|3/-3.26/0|3/+0.79/0|2026-05:2, 2026-06:2, 2026-07:3, 2026-09:1, 2026-10:1, 2026-11:2|
|4h|regime_hybrid|5/+3.20/0|3/+8.59/0|6/-2.81/0|2026-05:4, 2026-06:1, 2026-08:2, 2026-09:3, 2026-10:2, 2026-11:2|
|1d|range_test|1/-1.03/0|1/-1.03/0|1/-1.03/0|2026-06:1, 2026-10:1, 2026-11:1|
|1d|regime_hybrid|1/-1.03/0|1/-1.03/0|1/-1.03/0|2026-06:1, 2026-10:1, 2026-11:1|

## Economic sensitivity, not verified lower broker costs

|Frame|Candidate|Net2bps R|1% equity / closed|2% equity / closed|
|---|---|---:|---:|---:|
|15m|range_test|+15.21|$948.24/9|$936.27/161|
|15m|trend_pullback|+3.67|$993.63/4|$872.48/148|
|15m|regime_hybrid|+34.75|$948.24/9|$1088.00/179|
|30m|range_test|-15.40|$990.05/1|$1163.84/86|
|30m|trend_pullback|-8.67|$990.33/1|$832.42/34|
|30m|regime_hybrid|-17.83|$990.05/1|$1132.85/88|
|1h|range_test|+10.35|$1000.00/0|$919.23/5|
|1h|trend_pullback|+1.73|$1000.00/0|$995.75/4|
|1h|regime_hybrid|+14.41|$1000.00/0|$919.23/5|
|4h|range_test|+10.87|$1000.00/0|$1000.00/0|
|4h|trend_pullback|-0.05|$1000.00/0|$1000.00/0|
|4h|regime_hybrid|+9.85|$1000.00/0|$1000.00/0|
|1d|range_test|-3.03|$1000.00/0|$1000.00/0|
|1d|regime_hybrid|-3.03|$1000.00/0|$1000.00/0|

No candidate is promoted from this already-observed panel. All candidates, not only favorable frames, are published. A source-specific minimum-lot/cost profile and independent historical/forward checks remain coordinator tasks. A positive sparse case alone is not a completed improvement.

Reproduce from the captured ignored data/study cache: `$env:PYTHONPATH='backend'; .venv/Scripts/python -m scripts.research_entries`. Loader checks frozen SHA manifests. Tests: `.venv/Scripts/python -m pytest backend/tests/test_experimental_entries.py -q`. Full metrics/account funnels/coverage/diagnostics: agent-entries-research.json; individual primary reference and all account-scenario records: agent-entries-trades.json.gz (uncompressed JSON also generated locally).
