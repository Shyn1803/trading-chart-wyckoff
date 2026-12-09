# Frequency and cost audit after the sparse V2 failure

V2 +2.89R on11closed trades over May–Dec does not meet the user's goal. Calling reduced exposure an adequate trading improvement was wrong. Its $1000account placed zero orders. This research tests a distinct breakout hypothesis and reports all failures; no new strategy is promoted or added to the live chart.

## What was wrong with the evaluation target

V2 stacked parent-linked retest, EMA alignment/slope, netRR and a25%cost/risk ceiling. At Gold3800 and7bps/side, roundtrip cost is about $5.3per minimum1oz. Limiting that cost to25% of price risk requires roughly $21price risk plus $5.3costs: over the $10/$20budgets of a $1000account at1%/2%. Therefore a positive risk-normalized R result was never sufficient for this user's executable-account goal.

That cost scenario is an uncalibrated assumption, not measured historical Deriv fees. The [Deriv commodities page](https://deriv.com/markets/commodities) advertises zero commission for the account/jurisdiction shown, while its [trading specifications](https://deriv.com/trading-specifications) say conditions vary by jurisdiction/scenario. A [Deriv commodities KID](https://deriv.com/regulatory/kid/kid_deriv_commodities.pdf) illustrates100oz/lot and a floating spread example; it does not prove the historical spread in this capture. Partner commission tables must not be confused with client charges. No historical bid/ask or actual financing schedule is present in our public reference OHLC. Neither7bps nor the2bpssensitivity can be asserted as the user's actual all-in broker cost.

## Frozen experiment

Four variants only: prior20/48bar true range breakout, minimum SL distance1.5/2.0prior ATR14. Direction agrees with EMA20/50 and5bar EMA50 slope, directional candle body>=.3ATR and close near the appropriate extreme. SL beyond candle extreme plus.2ATR, target explicitly3priceR. Next available closed candle open, same-bar SL/TP conservative. NetRR>=1.2and cost/risk<=.75at the original7bps scenario; orders expire3bars after confirmation. No structural-exit or trailing tuning. This is a price breakout inspired by SOS/SOW, not a complete Wyckoff phase/volume detector.

Same capture-verified Gold candles, all five requested frames, one reserved pending/open slot, minimum1oz,1ozstep, leverage100, margin cap30%, $1000initial, risk1%/2%, no swaps in the base account. Intraday200prior complete bars; native1donly99prior, explicitly an exception. Period starts May1UTC+7 and ends at the frozen Dec9capture. Daily/intraday/provider coverage and SHA values are in breakout-research.json; gaps are not synthesized.

May–Dec data were already observed: every result is exploratory, not a fresh holdout. May–Jun, Jul–Aug, Sep–Dec are confirmation cohorts of the same continuous one-slot run, with UTC boundaries and the first starting May1UTC+7. A position may exit after its cohort boundary; its full outcome stays with its confirmation cohort. There are no slot resets or extra admissions between cohorts. Open exposures are reported explicitly and do not book realized R. These cohort numbers are not calendar mark-to-market P&L. Monthly frequency below uses UTC exit month, not entry month.

## All primary results

7bps/side=5fee+2slippage; stress15bps/side=10+5. Gross ignores fees but keeps identical plan eligibility/entry gates. R is a minimum-lot-free reference simulation, not a dollar account. Cross-timeframe totals overlap and must not be summed.

|Frame|Candidate|Closed|Gross R|Net7bps R|Stress15bps R|Expectancy R|Max DD R|
|---|---|---:|---:|---:|---:|---:|---:|
|15m|range20-risk1.5|241|+42.43|-53.03|-162.13|-0.220|60.92|
|15m|range20-risk2.0|225|+64.52|-14.18|-104.11|-0.063|40.49|
|15m|range48-risk1.5|218|+33.95|-48.26|-142.20|-0.221|54.91|
|15m|range48-risk2.0|202|+39.32|-27.55|-103.98|-0.136|44.58|
|30m|range20-risk1.5|150|+34.10|-7.91|-55.93|-0.053|29.74|
|30m|range20-risk2.0|137|+22.80|-9.93|-47.34|-0.072|30.23|
|30m|range48-risk1.5|122|+16.94|-15.15|-51.84|-0.124|27.59|
|30m|range48-risk2.0|116|+14.98|-11.50|-41.78|-0.099|29.17|
|1h|range20-risk1.5|73|+10.98|-3.26|-19.54|-0.045|11.09|
|1h|range20-risk2.0|64|+12.12|+1.50|-10.64|+0.023|13.69|
|1h|range48-risk1.5|66|+17.98|+5.34|-9.12|+0.081|12.60|
|1h|range48-risk2.0|57|+15.05|+5.88|-4.59|+0.103|11.30|
|4h|range20-risk1.5|13|+2.76|+1.64|+0.37|+0.126|4.25|
|4h|range20-risk2.0|11|+5.01|+4.25|+3.39|+0.386|3.16|
|4h|range48-risk1.5|9|-1.17|-1.84|-2.60|-0.204|4.26|
|4h|range48-risk2.0|9|-1.00|-1.59|-2.27|-0.177|4.24|
|1d|range20-risk1.5|4|-0.00|-0.14|-0.29|-0.034|2.07|
|1d|range20-risk2.0|4|-0.02|-0.14|-0.28|-0.035|2.07|
|1d|range48-risk1.5|3|-3.00|-3.12|-3.26|-1.040|3.12|
|1d|range48-risk2.0|4|-0.01|-0.15|-0.30|-0.036|2.07|

15m now has202–241closed trades and30m116–150, so the frequency hypothesis works. All15m/30m variants still lose after the original7bpscosts. Some1h/4h variants are positive, but1h fails stress and the positive4h cases have only11/13closed trades. No candidate meets the combined frequency, net/stress and executable-account requirements.

## Executable $1000account at original costs

|Frame|Candidate|1% equity / closed|2% equity / closed|2% max DD USD|2% stress equity / closed|
|---|---|---:|---:|---:|---:|
|15m|range20-risk1.5|$1000.00 / 0|$678.28 / 50|$390.88|$970.27 / 5|
|15m|range20-risk2.0|$1000.00 / 0|$742.46 / 95|$377.71|$1000.00 / 0|
|15m|range48-risk1.5|$1000.00 / 0|$730.72 / 88|$359.08|$985.65 / 4|
|15m|range48-risk2.0|$1000.00 / 0|$826.62 / 62|$222.19|$1000.00 / 0|
|30m|range20-risk1.5|$1000.00 / 0|$1122.28 / 48|$209.91|$1000.00 / 0|
|30m|range20-risk2.0|$1000.00 / 0|$1009.17 / 5|$39.52|$1000.00 / 0|
|30m|range48-risk1.5|$1000.00 / 0|$904.54 / 21|$203.73|$1000.00 / 0|
|30m|range48-risk2.0|$1000.00 / 0|$964.30 / 2|$35.70|$1000.00 / 0|
|1h|range20-risk1.5|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|1h|range20-risk2.0|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|1h|range48-risk1.5|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|1h|range48-risk2.0|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|4h|range20-risk1.5|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|4h|range20-risk2.0|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|4h|range48-risk1.5|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|4h|range48-risk2.0|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|1d|range20-risk1.5|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|1d|range20-risk2.0|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|1d|range48-risk1.5|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|
|1d|range48-risk2.0|$1000.00 / 0|$1000.00 / 0|$0.00|$1000.00 / 0|

At1%, zero orders remains a cost/contract/geometry constraint: for a3Rtarget and netRR>=1.2, price risk must exceed1.22times roundtrip costs; at these Gold prices the total minimum-oz risk exceeds the $10budget. It is not proof that a real broker prevents trading. No silent min-lot change or risk increase is used.

The positive30m range20/risk1.5 two-percent account is a minimum-size-selected subset of a negative full reference strategy. It cannot be presented as a universally profitable algorithm, and this one observed winner is not grounds to select it after testing20frame/candidate combinations.

## Lower-cost sensitivity, not verified broker pricing

Added after the primary experiment as an explicit economic sensitivity:2bps/side=1fee+1slippage, identical original plan set and7bpsentry gates. No rule is retuned. A positive number here demonstrates cost dependence, not a new validated edge. Actual client spread/commission/financing must be measured before choosing a production cost profile.

|Frame|Candidate|Net2bps R|1% equity / closed|2% equity / closed|
|---|---|---:|---:|---:|
|15m|range20-risk1.5|+15.16|$980.50 / 12|$710.60 / 247|
|15m|range20-risk2.0|+42.03|$970.63 / 3|$1449.63 / 262|
|15m|range48-risk1.5|+10.46|$1071.92 / 19|$697.18 / 200|
|15m|range48-risk2.0|+20.22|$990.01 / 1|$1068.98 / 207|
|30m|range20-risk1.5|+22.10|$990.28 / 1|$1693.77 / 106|
|30m|range20-risk2.0|+13.45|$1000.00 / 0|$1214.82 / 34|
|30m|range48-risk1.5|+7.77|$990.28 / 1|$1496.02 / 77|
|30m|range48-risk2.0|+7.42|$1000.00 / 0|$1258.88 / 22|
|1h|range20-risk1.5|+6.91|$1000.00 / 0|$1059.56 / 8|
|1h|range20-risk2.0|+9.08|$1000.00 / 0|$1000.00 / 0|
|1h|range48-risk1.5|+14.37|$1000.00 / 0|$976.90 / 5|
|1h|range48-risk2.0|+12.43|$1000.00 / 0|$1000.00 / 0|
|4h|range20-risk1.5|+2.44|$1000.00 / 0|$1000.00 / 0|
|4h|range20-risk2.0|+4.79|$1000.00 / 0|$1000.00 / 0|
|4h|range48-risk1.5|-1.36|$1000.00 / 0|$1000.00 / 0|
|4h|range48-risk2.0|-1.17|$1000.00 / 0|$1000.00 / 0|
|1d|range20-risk1.5|-0.04|$1000.00 / 0|$1000.00 / 0|
|1d|range20-risk2.0|-0.05|$1000.00 / 0|$1000.00 / 0|
|1d|range48-risk1.5|-3.03|$1000.00 / 0|$1000.00 / 0|
|1d|range48-risk2.0|-0.05|$1000.00 / 0|$1000.00 / 0|

## Continuous-run cohort consistency

Each cell gives closed count / netR / still-open positions. This partitions the original continuous-run admissions; no re-entry slots are reset.

|Frame|Candidate|May-Jun|Jul-Aug|Sep-Dec|
|---|---|---|---|---|
|15m|range20-risk1.5|70 / -11.99R / 0open|59 / -11.31R / 0open|112 / -29.73R / 1open|
|15m|range20-risk2.0|60 / +5.03R / 0open|63 / -0.14R / 0open|102 / -19.06R / 1open|
|15m|range48-risk1.5|65 / -12.27R / 0open|52 / -11.94R / 0open|101 / -24.05R / 1open|
|15m|range48-risk2.0|56 / -1.35R / 0open|54 / -5.14R / 0open|92 / -21.06R / 1open|
|30m|range20-risk1.5|47 / -12.03R / 0open|36 / +5.62R / 0open|67 / -1.50R / 1open|
|30m|range20-risk2.0|41 / -18.61R / 0open|32 / +3.95R / 0open|64 / +4.73R / 1open|
|30m|range48-risk1.5|36 / -9.43R / 0open|26 / +6.18R / 0open|60 / -11.91R / 0open|
|30m|range48-risk2.0|34 / -13.53R / 0open|24 / +1.57R / 0open|58 / +0.46R / 0open|
|1h|range20-risk1.5|23 / +0.38R / 0open|18 / +2.59R / 0open|32 / -6.24R / 1open|
|1h|range20-risk2.0|20 / +8.72R / 0open|17 / +0.26R / 0open|27 / -7.49R / 1open|
|1h|range48-risk1.5|17 / +7.79R / 0open|18 / +2.51R / 0open|31 / -4.96R / 0open|
|1h|range48-risk2.0|15 / +10.68R / 0open|16 / +1.45R / 0open|26 / -6.25R / 0open|
|4h|range20-risk1.5|3 / +0.78R / 0open|1 / -1.04R / 0open|9 / +1.91R / 0open|
|4h|range20-risk2.0|2 / +1.87R / 0open|1 / -1.04R / 0open|8 / +3.42R / 0open|
|4h|range48-risk1.5|3 / -3.22R / 0open|1 / -1.04R / 0open|5 / +2.43R / 0open|
|4h|range48-risk2.0|3 / -3.19R / 0open|1 / -1.04R / 0open|5 / +2.65R / 0open|
|1d|range20-risk1.5|1 / -1.04R / 0open|1 / -1.03R / 0open|2 / +1.93R / 0open|
|1d|range20-risk2.0|1 / -1.04R / 0open|1 / -1.03R / 0open|2 / +1.93R / 0open|
|1d|range48-risk1.5|1 / -1.04R / 0open|1 / -1.03R / 0open|1 / -1.05R / 1open|
|1d|range48-risk2.0|1 / -1.04R / 0open|1 / -1.03R / 0open|2 / +1.92R / 0open|

## Monthly frequency for every candidate

|Frame|Candidate|UTC exit month: closed count|
|---|---|---|
|15m|range20-risk1.5|2026-05: 40, 2026-06: 30, 2026-07: 37, 2026-08: 21, 2026-09: 25, 2026-10: 44, 2026-11: 34, 2026-12: 10|
|15m|range20-risk2.0|2026-05: 32, 2026-06: 28, 2026-07: 37, 2026-08: 25, 2026-09: 23, 2026-10: 39, 2026-11: 35, 2026-12: 6|
|15m|range48-risk1.5|2026-05: 39, 2026-06: 26, 2026-07: 31, 2026-08: 20, 2026-09: 22, 2026-10: 39, 2026-11: 33, 2026-12: 8|
|15m|range48-risk2.0|2026-05: 33, 2026-06: 23, 2026-07: 30, 2026-08: 23, 2026-09: 20, 2026-10: 34, 2026-11: 33, 2026-12: 6|
|30m|range20-risk1.5|2026-05: 27, 2026-06: 20, 2026-07: 24, 2026-08: 11, 2026-09: 20, 2026-10: 20, 2026-11: 22, 2026-12: 6|
|30m|range20-risk2.0|2026-05: 18, 2026-06: 23, 2026-07: 22, 2026-08: 9, 2026-09: 20, 2026-10: 18, 2026-11: 21, 2026-12: 6|
|30m|range48-risk1.5|2026-05: 17, 2026-06: 19, 2026-07: 16, 2026-08: 9, 2026-09: 18, 2026-10: 19, 2026-11: 19, 2026-12: 5|
|30m|range48-risk2.0|2026-05: 13, 2026-06: 21, 2026-07: 16, 2026-08: 7, 2026-09: 18, 2026-10: 17, 2026-11: 19, 2026-12: 5|
|1h|range20-risk1.5|2026-05: 12, 2026-06: 11, 2026-07: 9, 2026-08: 8, 2026-09: 11, 2026-10: 12, 2026-11: 8, 2026-12: 2|
|1h|range20-risk2.0|2026-05: 11, 2026-06: 9, 2026-07: 9, 2026-08: 7, 2026-09: 10, 2026-10: 9, 2026-11: 7, 2026-12: 2|
|1h|range48-risk1.5|2026-05: 9, 2026-06: 8, 2026-07: 8, 2026-08: 9, 2026-09: 11, 2026-10: 10, 2026-11: 8, 2026-12: 3|
|1h|range48-risk2.0|2026-05: 8, 2026-06: 7, 2026-07: 8, 2026-08: 7, 2026-09: 10, 2026-10: 7, 2026-11: 7, 2026-12: 3|
|4h|range20-risk1.5|2026-05: 2, 2026-08: 1, 2026-09: 4, 2026-10: 2, 2026-11: 4|
|4h|range20-risk2.0|2026-06: 1, 2026-08: 1, 2026-09: 2, 2026-10: 3, 2026-11: 4|
|4h|range48-risk1.5|2026-05: 2, 2026-08: 1, 2026-09: 1, 2026-10: 1, 2026-11: 4|
|4h|range48-risk2.0|2026-05: 2, 2026-08: 1, 2026-09: 1, 2026-10: 1, 2026-11: 4|
|1d|range20-risk1.5|2026-08: 1, 2026-09: 1, 2026-11: 1, 2026-12: 1|
|1d|range20-risk2.0|2026-08: 1, 2026-09: 1, 2026-11: 1, 2026-12: 1|
|1d|range48-risk1.5|2026-08: 1, 2026-09: 1, 2026-11: 1|
|1d|range48-risk2.0|2026-08: 1, 2026-09: 1, 2026-11: 1, 2026-12: 1|

## Decision and next evidence needed

Reject default promotion. The sparse V2 was inadequate, and the more frequent breakout family has not solved net profitability under the primary cost scenario. Report both failures directly. Do not increase risk, remove costs, invent fractional contracts, or select a winning frame after seeing outcomes to make the report green.

The next production prerequisite is an explicit client contract/cost profile and historical bid/ask/financing coverage, followed by genuinely unseen forward paper data. Existing May–Dec/Jan–Feb windows cannot repeatedly become fresh holdouts. New signal/exit hypotheses must be frozen and tested separately; no promise of a profitable algorithm is made.

## Reproduce

```powershell
$env:PYTHONPATH='backend'
.venv/Scripts/python -m scripts.evaluate_breakout
.venv/Scripts/python -m scripts.report_breakout
.venv/Scripts/python -m pytest backend/tests/test_breakout.py -q
```

Raw data/study caches are ignored by git; the loader verifies previously published SHA manifests, and provider recollection may revise data. All20candidate metrics, acceptance flags, account funnels, monthly equity and calendar windows are in breakout-research.json. Each primary reference trade is in breakout-trades.json; actual account summaries are separate because minimum-lot filtering changes the admitted population. No UI or deployed strategy defaults changed.
