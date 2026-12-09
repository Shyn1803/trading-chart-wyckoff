# Exit-policy research protocol (frozen before outcomes)

Entry source is the predeclared range20/risk1.5 breakout family, not a candidate picked from its outcome. Keep its closed-prefix signals, initial SL, original3R geometry/next-open entry gates, and minimum-lot account sizing unchanged. May–Dec2026 is already observed exploratory data. March15–Apr30 is reserved for the coordinator's later cross-period check and is not evaluated here.

Compare the existing fixed3R TP/SL baseline with only these three new policies:

1. **Chandelier3ATR:** no TP cap after entry. Initial SL remains. Once a closed bar's favorable high/low excursion reaches1.5initial price R, ratchet the stop using highest high minus3ATR14 for longs / lowest low plus3ATR14 for shorts. ATR includes only the just-closed prefix. Ratchet never loosens. New stop becomes effective next candle, never retrospectively in the candle that raised it.
2. **Net breakeven:** retain original3R target. Only after a close reaches1.5initial price R, lock a stop at net breakeven for modeled7bps/side, using actual entry. This modeled cost is fixed across base/gross/stress runs so exit paths remain comparable; a stress exit at that level can still lose after larger costs. Stop effective next candle.
3. **Failed breakout:** retain original3R target and initial SL. After at least8completed holding bars, if price closes back inside the already-known breakout boundary and current favorable close return is less than+.5R, schedule exit at next available closed candle's open. Open gaps through SL/TP are handled first. No exit price uses a future close.

Every policy is causal: first available closed candle's open fills after the common next-open gap/geometry gates; unfavorable gaps through an active stop use open, not the old stop; intrabar simultaneous SL/TP is ambiguous and conservatively books SL. There are no partial exits or invented fractional lots. Gold missing volume remains missing.

Two comparisons must remain separate: (a) baseline-admitted entry cohort, all policies simulated on exactly those entries to isolate exit-path quality; alternative exits may overlap here, so this is NOT a one-slot portfolio/account; (b) continuous one-slot portfolio rerun for each policy with pending-slot reservation from confirmation. Different exits can free or retain slots and legitimately change admitted signals. Preserve all admissions/outcomes/open exposure and monthly counts by exit month. Do not call a better R total proof of a tradable account.

Report all5timeframes (15m/30m/1h/4h/1d) if coverage permits, base7bps/side, stress15bps/side and gross0bps. No threshold sweep, no selection of just the best frame/policy, no promotion based on known data. Minimum200prior intraday candles; native daily99prior exception remains explicit.

The shared dollar simulator does not yet know these dynamic exits. Research may produce actual-open, minimum1oz-step/1%and2% $1000account ledgers in an isolated adapter, but only if entry costs, financing assumptions and equity/account selection reconcile. Otherwise state account support is not implemented; do not reuse fixed-exit account numbers as if dynamic exits were executed. Coordinator owns any shared integration.
