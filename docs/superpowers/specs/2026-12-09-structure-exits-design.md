# Structure exits and compact TradingView-inspired chart

User approved adding early exit suggestions when a selected trade's structure changes, requested abbreviated action markers and TradingView color research. Existing authority includes implement, Docker, Playwright and push without further questions.

Engine version 1.2.0 adds an experimental, causal structure-exit rule. Eligible opposite events score >=65. A lone UT/UTAD/SOW/LPSY against BUY, or Spring/SOS/LPS against SHORT, gives a warning after reference entry. An opposite SOW paired with a preceding UT/UTAD within 12 timeframe durations, or an LPSY with its SOW parent, confirms an exit for BUY. Mirror with Spring+SOS or SOS+LPS for SHORT. Both events must occur after the actual reference entry. A setup predating entry cannot close it.

Only closed events are consumed. The exit decision becomes actionable at confirmation; reference exit uses the next available closed bar's open, never an earlier price. Opening gaps beyond SL/TP settle those levels first; otherwise a structure exit at open precedes later intrabar extrema. Existing unknown entry order and simultaneous SL/TP handling remain conservative. Unfilled, watching and manual scenarios do not acquire exits. Store event IDs, confirmation time, reason and decision/reference timestamps. Live analysis, replay and portfolio research share the same simulator, including fees and slot release.

Chart markers: B/S entries, XL/XS structure exits, W warning, TP1/SL fixed exits and ? uncertainty. Explanations remain in the legend and selected-plan panel. Closed zones stop at the actual reference exit. TP2/TP3 remain extensions; no trailing stop or partial-profit fill model is introduced.

Colors use TradingView documented candle green #089981 and red #F23645, neutral dark canvas #131722, subdued grid, readable axis text. Semantic annotation text is brighter/darker than candle paint to maintain >=4.5:1 text contrast. Dark/light and persisted chart workspaces must receive the configured palette.

Acceptance: tests for lone warning, paired exit, mirrored direction, pre-entry suppression, next-open causality, gap priority, prefix invariance, portfolio metrics; browser warning/XL/XS, finite zones, compact canvas labels, selected details, dark/light contrast and all existing interactions. Docker rebuilt, screenshots reviewed, changes pushed with CI verification.
