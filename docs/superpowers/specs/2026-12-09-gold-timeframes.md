# Corrected Gold timeframe account comparison

User clarifies frames15m/30m/1h/4h/1d, not time-of-day sessions, and asks why few trades. This replaces hour-bin interpretation for the new report; preserve prior reports as historical evidence with a superseded-scope notice.

Same$1000 initial per independent timeframe, May1 UTC+7 through the frozen Dec9 capture, all-hours entries, risk1% plus0.5/2% sensitivity, lot/cost/margin rules unchanged. Add30m complete aggregation. Daily Gold requires provider-native1d history because daily session closures mean a full96constituent15m-day aggregation would discard normal market days. Capture hash-verified native daily bars, use closed candles as-of the same cutoff and200 prior complete bars; report actual timeframe endpoints and source difference explicitly.

Add mutually reconcilable counts: detected plan setups, eligible entry conditions, blocked by pending/open slot, quantity below minimum, admitted pending orders, unfilled/invalidated pending, unresolved entry paths, actual filled/closed/open. Show raw Wyckoff events separately from trade plans. Report reference portfolio closed count without lot constraints as a diagnostic only; it is not an executable account or extra set of live orders.

Export per-frame all-hours account summary/monthly/ledgers/equity, update sizing explanation and draw a frame comparison. Daily must not be silently treated as zero trades because of bad aggregation or insufficient warmup. Tests pin funnel reconciliation and native daily context. Independent review, tests, publish and report measured results without changing live algorithm.
