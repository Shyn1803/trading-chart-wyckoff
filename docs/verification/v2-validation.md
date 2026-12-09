# V2 delivery checks

- Backend: `python -m pytest -q` —76passed. Includes causal retest construction, next-open gap cancellation, actual-fill R and account sizing, pre-limit strategy history isolation, and replay strategy validation.
- Frontend: production TypeScript/Vite build passed through Docker Compose.
- Docker: `docker compose up -d --build` passed; frontend/backend healthy at localhost:4180.
- Playwright: full30tests passed. Real Gold V2 test passed again after final copy changes. The full suite covers chart, lifecycle, drawings, persistence, replay, history, backtest, alerts, split chart and mobile. The new V2 flow verifies real Deriv provenance and strategy consistency/persistence across requests.
- A previous full run had one timing failure in the existing streamed-SL canvas assertion; it captured marker coordinates before autoscale settled. The assertion now clears old paint records and polls marker/bracket coordinates together. Full suite passed after this fix; no product lifecycle rule was relaxed.
- Screenshot inspected: `docs/screenshots/v2-gold.png`, actual Gold feed, V2 preview notice and no-active-plan state.
- Independent review: all four findings fixed (strategy-aware assumptions, fixed-exit metadata, actual-fill netRR metadata, history filtering before limit). Final review found no blocking issue; reviewer independently ran31related tests successfully.
- Research: both fixed candidates compared across all five requested frames and the separately declared earlier three-frame chronological panel. Thresholds unchanged after outcomes. See `algorithm-v2.md`; preview only, no profitability promotion.1%/2% $1,000 V2 accounts have zero executable trades under the declared minimum lot/costs.

Existing provider-dependent live tests require Binance/Deriv availability. These checks establish implementation behavior, not a profitable trading edge.
