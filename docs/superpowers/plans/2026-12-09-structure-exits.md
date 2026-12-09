# Structure exits implementation plan

> **For agentic workers:** Execute inline using executing-plans. User has authorized implementation and publication without additional questions.

**Goal:** Add evidence-based early exit suggestions for the selected trade and readable abbreviated chart actions.

**Architecture:** Build causal exit candidates from engine events, consume them in the shared simulator, expose outcome/evidence through typed frontend lifecycle helpers and chart markers. Research reuses the same plan payload and simulator.

**Tech Stack:** FastAPI/Python, React/TypeScript, OpenAlgo Charts, Docker, Playwright.

**Spec:** docs/superpowers/specs/2026-12-09-structure-exits-design.md

## Global constraints

- No execution integration, profitability claims, trailing stop or partial-profit model.
- Warnings alone do not close a trade. Both confirming events must follow actual entry.
- Decision requires a closed event; exit is next available bar open with opening-gap SL/TP priority.
- B/S/XL/XS/W/TP1/SL/? are the chart action vocabulary; full explanations in panel.

## Review focus

- Future event candidates leaking into historical or holdout outcomes.
- Opposite evidence from before entry causing an immediate exit.
- Same-bar ambiguity or gap priority falsely awarding a structure exit.
- Portfolio slot/equity statistics omitting the new closed outcome.
- Theme restoration and compact labels breaking canvas hit/drag interactions.

### Task 1: Causal shared exit policy

Files: backend/app/analysis/exits.py, engine.py, backtest.py, backend/tests/test_structure_exits.py.

- [ ] Write and observe failing behavioral tests for the new policy and simulator outcome.
- [ ] Implement candidates, warnings, next-open exits, engine version/status and research metrics.
- [ ] Run full backend suite and independent review.

### Task 2: Chart vocabulary and palette

Files: frontend/src/lib/types.ts, planLifecycle.ts, chart/theme.ts, ChartPane.tsx, TradeOverlay.ts, WyckoffOverlay.ts, features/PlanLifecycle.tsx, AnalysisPanel.tsx, ResearchPanel.tsx, app/styles.css, App.tsx, frontend/e2e.

- [ ] Present W and XL/XS with reasons/timing, bounded zones and concise legend.
- [ ] Apply researched candle colors and restrained grid with contrast-preserving annotation text.
- [ ] Verify deterministic warning/exit fixtures, compact canvas hit tests, contrast and existing flows against rebuilt Docker.
- [ ] Review screenshots/diff, fix material findings, document boundaries, commit/push and confirm CI.
