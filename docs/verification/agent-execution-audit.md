# Independent execution, cost and data audit

Audit date:2026-12-09. Scope: shared reference simulator/account implementation, frozen Gold provenance and practical client-cost/bid-ask sources. This is not a strategy optimization or an endorsement of a broker.

## Confirmed execution defect

The pending touch-entry branch checked `low <= entry <= high` before checking whether the opening quote had already invalidated the protective stop. BUY Entry100/SL95 with the next candle open90/high102/low89 has a known sequence: the opening quote breaches SL before any subsequent retouch of Entry. The old simulator classified this as `ambiguous_entry`, although it should cancel without entry. The SHORT mirror has the same defect.

Two regressions in `backend/tests/test_execution_audit.py` were observed failing against the original shared simulator. Root then fixed the pending branch, retained the next-open branch and versioned execution as `reference-fill/1.1.0`; both audit regressions now pass. No shared simulator/account edits were made by this audit worker.

Materiality check on the frozen May–Dec V1 reference run: ambiguous-entry counts were21/9/6/1/1for15m/30m/1h/4h/1d; **zero** of those cases had a known opening-through-stop quote. This correction matters for correctness and future gap handling, but does not explain or reverse the reported historical losses. Root owns the formal old/new impact receipt.

Other reviewed mechanics: next-open actual price reaches risk, fees and account quantity; risk sizing rounds down; pending plans reserve a slot causally; fixed SL/TP and adverse stop gaps are accounted for. No additional reproducible future-data leak was found in these shared paths during this audit.

## Cost and contract findings

The project currently models the base round trip as `(entry+exit)*7/10000` per ounce:5bps commission and2bps slippage charged on each side. At Gold3800, that is approximately$5.32/oz round trip. This is a declared benchmark, **not measured historical client cost**. Zero-commission commodity marketing does not imply zero spread, slippage or financing. [Deriv commodities](https://deriv.com/markets/commodities).

The official commodities KID illustrates100XAU/lot, a5%margin example, a0.0098%round-trip spread example, and direction-dependent overnight swaps. Those figures are illustrations, not a historical quote stream or a universal account profile. The same document says swap rates can change over time. Thus the current100:1leverage and flat positive annual carry sensitivity cannot be called an exact Deriv account reconstruction. [Deriv commodities KID](https://docs.deriv.com/regulatory/kid/kid_deriv_commodities.pdf).

The V2 gate also creates a mathematical account incompatibility. With priceP, cost ratec=.0007per side, price-stop distancer and cost/risk ceilinga=.25, round-trip stop costs are `(2P-r)c`; passing the gate requires `r >= 2Pc/(a+c)`. NearP3800, the minimum1oz stop risk plus costs is about$26.53. Neither the$10budget at1% nor$20at2%can admit it. This is an intersection of the chosen cost, contract and rule settings; it is not proof that a real broker prevents all$1000Gold trades.

### Published micro contract lead, with explicit evidence limits

The search-indexed primary Arabic Deriv commodities table includes the following rows, under columns contract size/base/minimum lots/volume limit/minimum spread/target spread/leverage/margin/swaps. The indexed page was reported as crawled approximately2months before this audit:

|Symbol|Contract XAU/lot|Minimum lots|Minimum ounces|Published minimum spread USD/oz|Published maximum leverage|
|---|---:|---:|---:|---:|---|
|XAUUSD|100|0.01|1|0.16|1:800|
|XAUUSDmicro|1|0.1|0.1|0.27|1:800|

The micro row's compact numeric sequence is `1 | XAU | 0.1 | 100 | 0.27 | 0.01% | 1:800 | 0.13% | -45.00 | 20.00`. This documents a published smaller contract candidate; it does not establish the user's account eligibility, current specifications, historical costs, minimum stop distance, or quantity step. The table does **not** publish a lot-step column. A0.1ozstep must remain a separate sensitivity assumption until verified against the actual account's symbol specification. [Primary indexed Deriv table](https://deriv.com/ar/markets/commodities).

Live `web.open` of that URL rendered only the first10paginated instruments, so the live rendered extract did not independently confirm the gold rows. A direct headless Chromium page load timed out20seconds. Do not upgrade indexed evidence into a claim of a live terminal specification. Reproduction query: `site:deriv.com/ar/markets/commodities "XAUUSDmicro"`. The page itself cautions that specifications depend on circumstances and may not represent current conditions.

Never use the partner-help-centre commission table as client commission: its purpose is partner remuneration. No partner commission rate is used as execution cost in this audit.

## Price source mismatch and usable historical data

The code obtains `frxXAUUSD` candles from the **options public** WebSocket endpoint and stores one OHLC price per candle with missing volume. Deriv documents `ticks_history` as no-auth market-data history, and its schema returns tick prices/times rather than executable bid/ask pairs. [Ticks History documentation](https://developers.deriv.com/docs/data/ticks-history/), [official response schema](https://github.com/deriv-com/deriv-api-schemas/blob/master/schemas/ticks_history_response.schema.json).

Deriv's trading terms explain OTC feed differences, quote generation from bid/ask averages, tick filtering and possible data corrections; the options section states chart data is indicative. Consequently, an options reference-candle touch cannot be asserted to equal an MT5 BUY ask fill or a SHORT ask stop. There is no verified price-side, spread or MT5 account-history identity in the current capture. [Deriv trading terms, sections2.2–2.3](https://docs.deriv.com/tnc/trading-terms.pdf).

Practical upgrade: Dukascopy's official historical export explicitly provides bid/ask history; its historical-data page describes free CSV and tick-to-monthly export for commodities and other instruments. This can validate intrabar order and spread on a **Dukascopy-source** model, not reconstruct Deriv MT5 execution. [Dukascopy historical export](https://www.dukascopy.com/api/data/get/historical-data-export), [official historical-data page](https://www.dukascopy.com/swiss/english/marketwatch/historical/).

Two bounded direct network probes were attempted without credentials:

- `https://datafeed.dukascopy.com/datafeed/XAUUSD/2026/04/04/10h_ticks.bi5` returned HTTP429. The binary path uses a zero-based month in common download tooling; no file was successfully downloaded or decoded by this audit.
- `https://jetta.dukascopy.com/v1/candles/minute/XAU-USD/BID/2026/5/4` returned HTTP202with0bytes. This was an availability probe, not verified data acquisition or proof of the endpoint's date semantics.

No tick spread estimates or profitability conclusions are based on those unsuccessful probes. A collector should obey retry/backoff, verify timestamps/quote ordering and preserve provider/source identity. Obtain matching ask and bid, then execute BUY at ask/close at bid and SHORT at bid/close at ask, with separate commission, slippage and rollover costs. Do not combine the new broker's spread with the old reference candles as if it were measured historical execution.

## Frozen capture integrity and limits

`scripts.run_gold_account.load()` verifies each published SHA before merging. The merged aligned, closed15m capture has18,052bars, from2026-03-02T15:00:00Zthrough2026-12-09T08:00:00Z, with201gaps. Most gaps are158daily1.25hour intervals and36weekend51.25hour intervals, consistent with ordinary closures. Other observed gaps occur around April2–6, May25–26, June19–22, July3–6, September7–8 and November26–30. They were not filled; do not classify every closure as erroneous missing market data without a calendar comparison.

One overlap revision was recorded:2026-11-20T13:45:00Z(candle epoch1795182300) close3572.56in the frozen capture versus3572.44on recollection; all other OHLC fields matched. The loader preserves the frozen value before the original study boundary and records the difference. This supports retaining immutable captures and SHA manifests rather than re-fetching a supposedly identical backtest.

Complete aggregation drops any higher-frame bucket whose expected15mchildren are missing. That is conservative but creates a different observation calendar for each timeframe. Native daily has only99prior candles rather than the standard200; current receipts correctly mark this exception. Neither aggregate coverage nor that daily exception proves uniform statistical comparability.

The Jul–Dec study, May–Dec V2/breakout panels, and Jan–Feb earlier panel have all been inspected. Reusing their labels or tuning new rules against them does not create a fresh holdout. March–April is present in the raw capture and supplied prior context; if newly evaluated, label it a previously captured historical cross-period test, not forward validation. A prospective paper stream should be version-frozen before future signals arrive.

## Reporting clarifications and actionable integration

1. Keep the existing7/15bpsbenchmark and1ozdefault receipts immutable. Add explicit contract/cost profiles with source, capture date, units, minimum quantity, step, contract ounces, leverage and financing convention. A published micro-contract sensitivity is justified; user eligibility and the step remain unverified.
2. Do not treat a minimum spread as an average or constant historical spread. Cost sensitivity must change the assumed economics visibly and cannot be promoted as a strategy improvement.
3. Current `max_drawdown_usd` is measured on the candle-close equity curve, not full intrabar liquidation equity. Label it close-to-close; do not compare it with tick-based drawdown without an explicit convention. Stop-out and dynamic margin/liquidation are not reconstructed from the current OHLC.
4. Report closed-only R alongside open exposures and marked account equity. Fixed-dollar account minimum-lot filtering selects a different trade population from the risk-normalized reference, so their profitability can diverge without an implementation error.
5. Preserve execution-model version separately from event classification. The confirmed pre-entry gap fix changes lifecycle interpretation while leaving the underlying Wyckoff event identifiers unchanged.
