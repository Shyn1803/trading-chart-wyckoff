# Signal clarity and contrast

User feedback: chart labels have insufficient contrast; entry levels do not explain when historical or current plans should exit. Existing authorization permits implementation and push without additional questions.

Use the existing terminal layout, with brighter neutral text, larger small labels, stronger candle and axis colors, and theme-aware opaque event badges. Traders reading a dense chart on a laptop in ordinary room light need legible price/time labels and recognizable entry/exit actions. Preserve a restrained palette: blue entry, green TP, red SL, amber unresolved/waiting.

Reuse the causal backend `reference_outcome`; do not recompute fills in the browser. Show BUY/SELL reference-entry markers and TP1/SL exits for eligible plans, selectable on the chart. Link the selected entry and exit. Suppress manual-draft outcomes. Watching plans must explicitly say they are not entry signals. Pending plans show entry expiry, open plans show upcoming TP1 and SL, closed plans show exit price and candle time. OHLC ambiguity must remain unresolved or conservatively classified, never a claimed precise execution.

The reference policy is full exit at TP1. TP2/TP3 remain optional extended scenarios, not extra realized outcomes. State closed-candle assessment, reference-price nature, timezone and bar-time precision. Separate currently open/pending plans from a selected historical plan. Tables include entry and exit time/price and export those fields. Replay derives everything from its closed prefix.

Acceptance: deterministic Playwright fixtures demonstrate pending/open/TP/SL/ambiguous/watching/manual states, selectable chart markers, history times, dark/light contrast >=4.5:1 for UI text, no mobile overflow and no uncaught browser errors. Existing regressions, build and Docker remain green.

Follow-up steering: mouse dragging must pan both time and price, with an explicit reset to auto-fit. A completed plan's shaded zone and all Entry/SL/TP segments end at the candle containing its actual reference exit. They must not extend to the current price axis or the entry-expiry timestamp. Entry expiry controls only unfilled plans; an entered plan can exit earlier or later based on observed prices. Closed plans have finite historical segments; active/manual plans retain draggable lines. Ambiguous/cancelled outcomes end the observation window without implying an executed exit.
