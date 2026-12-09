# Algorithm v2 implementation plan

> Implement inline under user's continuing full authorization; independent review after implementation.

**Goal:** Repair adverse entry selection, local invalidation and cost-aware trade geometry rather than merely changing a score threshold.

**Spec:** docs/superpowers/specs/2026-12-09-algorithm-v2.md

## Review focus

- Future next-open quotes must not enter signal construction or portfolio sizing before that open.
- Actual fill/gap prices must reach account risk/fees/R/UI consistently.
- Retest parents, trend and targets must use only closed prefix evidence.
- Historical v1 reports/IDs must remain reproducible; observed data cannot be relabeled fresh holdout.
- Sparse/no-trade outcomes from cost/minimum-size gates cannot be disguised as performance improvement.

- [x] Diagnose gross/net losses by setup/direction and capture additional earlier data if available.
- [x] Build causal retest v2 + next-open simulator/account semantics with failing-then-passing regressions.
- [x] Evaluate predeclared candidates, cost stress and sample coverage; document honest before/after.
- [x] Integrate versioned preview/default per evidence, independent review/fixes, Docker/tests/Playwright and push.

Implementation pushed as2bba3dd. Evidence: docs/verification/algorithm-v2.md and v2-validation.md. V2 remains a preview because final cross-period losses and sample scarcity prevent promotion.76backend tests,30Playwright flows and Docker build/up passed; no claim of optimized profitability.
