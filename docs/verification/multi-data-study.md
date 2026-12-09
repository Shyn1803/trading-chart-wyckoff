# Multi-data validation: no candidate qualified for promotion

## Decision

Do not call the algorithm optimal or profitable. Retain `structure60` as the existing **experimental analysis baseline**, not as a validated trading recommendation. No automatic promotion occurred. No entry/exit parameters were retuned after viewing validation or final results.

The user requested a single standardized algorithm after broader testing. The auditable production policy is now centralized in `backend/app/analysis/policy.py`: entry score >=60, R:R >=1.5, risk <=5 ATR, entry expiry12 timeframe durations, price-structure exit score>=65 and rejection/breakout pairing<=12 durations. Entry touch, next-open structure exit, conservative OHLC ambiguity, missing-volume treatment and one pending/open research slot are unchanged. Live/replay/research import the same constants. Strategy Lab exposes the negative validation status instead of suggesting a proven edge.

## Data and protocol

- Actual public Binance BTCUSDT Spot and Deriv XAUUSD 15m reference candles: **20,105 core rows** (12,000 BTC,8,105 Gold), plus **13,413 earlier context rows**. Raw files are ignored under `data/study`; `study-manifest.json` records page receipts, SHA256, source, bounds and gaps. There is no synthetic backfill.
- Gold pagination produced11 off-grid edge rows in the core; complete-bucket aggregation excludes these. Gaps/session closures are retained. Higher timeframes require every constituent UTC15m candle, so partial session buckets are excluded rather than treated as full 1h/4h bars.
- Six series: BTC and Gold ×15m/1h/4h. The same lower-timeframe candles are reused, so counts and R sums across frames are **correlated**. They are not independent significance samples or a deployable multi-asset portfolio return.
- Every series has exactly200 preceding complete bars as warmup. Earlier context was backfilled after review without moving frozen evaluation dates or changing candidates. All six warmup assertions are enforced by the runner.
- Common UTC calendar partitions for all markets/frames: train **July29–Oct12 2026**, validation **Oct12–Nov6**, final **Nov6–Dec1**, endpoints exclusive. December9 previously inspected examples are excluded. Historical endpoints were not chosen for favorable returns.
- Four candidates predeclared in committed spec before comparison: `structure60`, `structure70`, `fixed60`, `fixed70`. All use identical original entry eligibility. Fixed variants omit only structure-exit candidates; neither scores nor TP/SL levels are rebuilt to favor them.
- Each partition starts flat and only admits plans confirmed inside it. Prior candles provide causal ranges/ATR and event context, never a carried position. An open trade at the partition end is not a closed win/loss. No trades can fill from later partition bars. Unresolved OHLC entry paths are excluded, with counts recorded.
- Base cost:5bps fee +2bps slippage each side. Stress:10+5bps each side, applied separately to validation and final. Gold broker-specific bid/ask, financing and BTC short borrowing are not modeled. BTC SHORT is a reference downside scenario, not a Binance Spot execution claim.
- Train-only objective: equal-series mean of expectancy minus0.5×drawdown/closed trade; require>=30 pooled closed trades and>=3 per series. Promotion also requires validation/final>=30 closed trades, positive base and stress results, no market loss in final and improvement over the existing baseline. No candidate was eligible for training selection across all six series.

## Predeclared candidate comparison

R is normalized to original Entry–SL risk. Numbers are rounded sums of per-series reports; they do not represent account equity.

| Candidate | Train closed | Train net R | Validation closed | Validation net R | Final closed | Final net R |
|---|---:|---:|---:|---:|---:|---:|
| structure60 (baseline) |386|−214.94|122|−36.07|116|−26.34|
| structure70 |179|−63.50|56|−12.66|57|−10.79|
| fixed60 |278|−128.33|82|+3.64|79|−11.31|
| fixed70 |127|−30.65|50|−12.73|47|+9.16|

**Why not choose fixed70:** it has no closed Gold trades in train, negative validation, and only two of six final series positive. Choosing it from its final +9.16R would be selecting on the holdout. It remains an exploratory comparison, not the production winner.

The baseline had only2 Gold4h closed training trades, below the predeclared minimum3. The global result therefore reports insufficient training coverage, even though the pooled count is large. A higher score filter suppresses Gold because its uncorroborated-volume setup scores cluster near66; this is a documented comparability limitation, not a reason to tune it after the fact.

## Baseline final by market/frame

| Series | Closed | Win rate | Net R | Maximum drawdown R | Mean R |
|---|---:|---:|---:|---:|---:|
| BTC15m |64|28.1%|−25.51|25.61|−0.399|
| BTC1h |19|36.8%|+18.32|4.37|+0.964|
| BTC4h |5|20.0%|−2.33|4.31|−0.465|
| Gold15m |24|25.0%|−16.63|17.12|−0.693|
| Gold1h |3|33.3%|+0.90|2.65|+0.301|
| Gold4h |1|0.0%|−1.09|1.09|−1.093|

BTC1h's19 trades and Gold1h's3 are not enough to declare a robust edge. Under stressed costs the selected fallback baseline final sum is **−68.07R**, expectancy **−0.587R** over116 closed reference trades. Higher costs materially worsen the result.

`multi-data-study.json` includes event-kind distributions by partition (SC/BC,AR,Spring/UT/UTAD,SOS/SOW,LPS/LPSY,Test), monthly closed results, entry/exit outcome counts, open/unfilled/ambiguous counts, up/down candle counts and elapsed holding durations. Candle direction counts are not labeled Wyckoff phases. Holding intervals are elapsed UTC duration divided by timeframe, including Gold closures.

## Reproduction and evidence

PowerShell, from repo root with backend requirements installed:

```powershell
$env:PYTHONPATH='backend'
.\.venv\Scripts\python.exe backend/scripts/collect_study.py
.\.venv\Scripts\python.exe backend/scripts/run_study.py
```

The collector's default mode verifies frozen local hashes and never replaces captures. Initial acquisition uses `--capture` and refuses an existing manifest; `--warmup` adds earlier context separately while preserving core receipts. Raw dataset files must be retained locally or supplied with matching hashes. Public providers may revise or limit historical responses; a future recollection is a new study, not automatically equivalent evidence. The raw captures are not committed to avoid assuming redistribution rights; manifests and measurements are committed.

Study output: `multi-data-study.json`; runtime summary `backend/app/analysis/study_receipt.json` references its SHA256 and is available through `/api/algorithm`. Strategy Lab displays the experimental result and links to this report.

Independent review found incomplete warmup, missing stressed validation gating and unsafe capture replacement. All were corrected with regression tests; event-kind distributions were added and elapsed duration labeling clarified. Author reran the fixed protocol without changing candidates or calendar bounds. The final holdout was observed during the initial run, so this is a transparent corrected protocol run, not a fresh pristine external confirmation. No further tuning on it is permitted.

## What the result supports

It supports a reproducible implementation and a clear rejection of promotion on these samples. It does **not** support a claim that adding more exit conditions will make the system profitable. A subsequent strategy revision needs a newly declared hypothesis and genuinely new future/provider data for confirmation. More broker-aligned history and adequate per-market samples are necessary before treating any candidate as a trading strategy.

Final local verification:55 backend tests and fatal Ruff checks passed; frontend production build and Docker build/up passed;29 Playwright checks passed with zero unexpected/skipped/flaky. Manually inspected `multi-data-validation.png`; this screenshot shows a live chart plus historical study results. Receipt/report SHA uses portable LF bytes so Git checkout does not invalidate it. The raw-capture verification command passed without modifying evidence.

Published code `a84bd4b` matched remote main. GitHub CI backend/frontend/Docker all passed: https://github.com/Shyn1803/trading-chart-wyckoff/actions/runs/48258922430. Final documentation receipt is published with `[skip ci]`; executable code is unchanged from that successful run.
