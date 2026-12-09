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

- [ ] Diagnose gross/net losses by setup/direction and capture additional earlier data if available.
- [ ] Build causal retest v2 + next-open simulator/account semantics with failing-then-passing regressions.
- [ ] Evaluate predeclared candidates, cost stress and sample coverage; document honest before/after.
- [ ] Integrate versioned preview/default per evidence, independent review/fixes, Docker/tests/Playwright and push.
