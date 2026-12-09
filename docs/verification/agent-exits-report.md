# Exit-management research

No promotion claim. All figures are exploratory on previously observed May–Dec. March15–Apr30 was reserved and not evaluated. Entry family is the fixed range20/risk1.5 breakout candidate; no entry threshold tuning.

Three frozen policies: closed-prefix Chandelier3ATR after1.5R favorable excursion, cost-aware7bps breakeven after1.5R close, and failed-breakout next-open exit after8closes back inside the known range while less than+.5R. Original3R fixed exit is the baseline. Initial stop/entry gates remain unchanged. No partial fills or invented fractional minimum lots.

Stop changes are decided after candle close and become active next candle; gaps through active stops use actual open. Both SL/TP intrabar is ambiguous/SL-first. Chandelier removes the TP cap only after entry; it still uses the baseline entry geometry gate. Breakeven's modeled7bps level remains fixed when repricing to stress15bps, so stress can lose at the same stop. Gold volume is not fabricated.

Paired fixed entries evaluate alternate exits for exactly baseline-admitted plans; these alternate positions can overlap and are not an executable one-slot portfolio. Horizon censoring can change closed counts; matched_closed_pairs in JSON separately compares only pairs where both exits were observed. Continuous one-slot portfolios are rerun separately and may admit different signals when exit timing changes. Gross/base/stress reference metrics share the same entry/exit paths; stress15bps does not change frozen7bps entry gates. Account paths can differ because cost-dependent sizing changes admissions.

|Frame|Policy|Paired closed / Net R|Portfolio closed|Portfolio net7bps R|Portfolio stress15bps R|Portfolio gross R|Max DD R|$1000at1%|$1000at2%|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|15m|fixed3r|241 / -53.03|241|-53.03|-162.13|+42.43|60.92|$1000.00|$678.28|
|15m|chandelier3atr|242 / -56.76|272|-88.41|-217.79|+24.79|106.24|$1000.00|$685.98|
|15m|net_breakeven|242 / -62.69|281|-97.64|-228.39|+16.77|101.79|$1000.00|$679.94|
|15m|failed_breakout|242 / -67.98|317|-128.42|-276.55|+1.18|133.20|$1000.00|$680.60|
|30m|fixed3r|150 / -7.91|150|-7.91|-55.93|+34.10|29.74|$1000.00|$1122.28|
|30m|chandelier3atr|151 / -12.73|155|-21.08|-72.61|+24.01|35.23|$1000.00|$965.09|
|30m|net_breakeven|151 / -3.04|164|-17.87|-71.19|+28.79|32.06|$1000.00|$949.17|
|30m|failed_breakout|150 / -7.11|175|-21.36|-77.96|+28.17|37.05|$1000.00|$1090.58|
|1h|fixed3r|73 / -3.26|73|-3.26|-19.54|+10.98|11.09|$1000.00|$1000.00|
|1h|chandelier3atr|73 / -3.22|71|+0.85|-15.64|+15.27|13.05|$1000.00|$1000.00|
|1h|net_breakeven|73 / -3.63|79|+0.88|-16.92|+16.45|8.55|$1000.00|$1000.00|
|1h|failed_breakout|74 / -6.42|81|-2.61|-20.91|+13.40|13.63|$1000.00|$1000.00|
|4h|fixed3r|13 / +1.64|13|+1.64|+0.37|+2.76|4.25|$1000.00|$1000.00|
|4h|chandelier3atr|13 / -2.50|16|+1.74|+0.03|+3.23|3.30|$1000.00|$1000.00|
|4h|net_breakeven|13 / +0.93|19|+4.56|+2.56|+6.30|3.30|$1000.00|$1000.00|
|4h|failed_breakout|13 / -0.50|12|+0.89|-0.21|+1.85|4.42|$1000.00|$1000.00|
|1d|fixed3r|4 / -0.14|4|-0.14|-0.29|-0.00|2.07|$1000.00|$1000.00|
|1d|chandelier3atr|4 / -1.83|4|-0.95|-1.12|-0.81|1.09|$1000.00|$1000.00|
|1d|net_breakeven|4 / -2.06|4|-1.03|-1.20|-0.88|1.03|$1000.00|$1000.00|
|1d|failed_breakout|4 / +0.86|4|+0.86|+0.70|+1.00|1.37|$1000.00|$1000.00|

## Decision

No general improvement is established. All three exits worsen15m on the baseline-admitted entry cohort and in continuous portfolios.30m net-breakeven improves the paired-entry view but worsens the executable continuous one-slot reference: freeing slots admits more weak entries.1h Chandelier/breakeven become only slightly positive before stress and remain negative at15bps.4h net-breakeven gives+4.56R/stress+2.56R on19closed portfolio trades, but its paired-entry result is below fixed3R and the declared $1000account admits no positions. Do not select that isolated portfolio result as a validated winner.

Open positions and full outcome counts are preserved in JSON, not silently booked as zero-loss closed trades. Intraday200prior bars; native1d99prior exception. Raw source manifests/SHA/gaps and timeframe boundaries are included. No historical bid/ask/financing profile, so7/15bps are declared scenarios, not measured client broker pricing.

Account adapter is isolated research. It keeps actual-open entry, minimum1oz/step1oz,1%or2% risk,100leverage,30%margincap, both-side costs and shared mark-to-market equity. No carry. Dynamic ATR receives the full closed prior context, clipped to evaluation end; equity/sizing remain in evaluation bars. Fixed-exit metrics/account are asserted equal to the shared simulator on every frame/cost/risk scenario, plus deterministic regressions. Optional minimum/step/contract parameters support separately labeled coordinator sensitivities; defaults and this report remain minimum1oz. Root owns shared-engine integration.

Validation:8targeted tests pass, including next-bar stop activation, adverse gaps, same-bar ambiguity, cost-aware breakeven stress, prior-ATR/future-context clipping, actual-open sizing and explicit fractional-contract sensitivity. Script hard assertions verify fixed-baseline reference/account equality against shared simulators across all5frames and7/15bps x1%/2% accounts.

All policy/window/monthly/account metrics: agent-exits-results.json. Paired/portfolio reference ledgers include stop decision timestamps; compact account ledger rows keep actual fills, original risk, quantity and dollar P&L without repeating stop updates. All ledgers: agent-exits-ledgers.json.gz (uncompressed JSON also generated locally). Reproduce with `PYTHONPATH=backend python -m scripts.research_exits`. Tests: backend/tests/test_experimental_exits.py. Do not deploy a policy solely from its best frame in this observed panel.
