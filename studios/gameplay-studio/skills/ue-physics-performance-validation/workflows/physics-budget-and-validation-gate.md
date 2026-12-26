# Workflow: Physics Budget Plan and Validation Gate

From level content list to a gated, tiered physics budget with measured certification.

## Phase 1 — Inventory the workload

1. List per-level physics content: active rigid bodies, constraints/joints, cloth/flesh particle counts, destruction fragment counts, fluid particle counts, solver iterations/substeps, target fps.
2. Run `physics_consistency_verify` on every body document (masses, densities, friction/restitution ranges, budgets) — errors block.
3. Run `physics_stability_check` on constraint inventories (vehicles, ropes, buoyancy, springs) — errors block.

## Phase 2 — Estimate per tier

4. Run `physics_budget_estimate` for each target tier (low/medium/high/cinematic/offline) with the inventory.
5. For tiers that don't fit: apply kernel recommendations in order (iterations → substeps → content LOD → baking); re-run.
6. Record per-tier envelopes in the level physics document (templates/budget-plan-example.json shape); mark all numbers as estimates.

## Phase 3 — Native configuration

7. Set solver settings per tier (`FChaosSolverConfiguration` iterations, break pacing, filter settings); enable async breaking for destruction-heavy levels.
8. Configure sleeping thresholds, per-level collision profiles, debris pooling/shrink policy, World Partition/activity-level activation.
9. Wire tier selection (scalability/settings-driven) so the same content ships across hardware classes.

## Phase 4 — Measure (operator-approved session)

10. Unreal Insights + `stat physics` + Chaos Insights on target hardware: measured solver ms, break events/frame, memory.
11. Compare measured vs estimated; if >2x systematic divergence, investigate content (collision complexity is the usual suspect) — do not "fix" the kernel coefficients per project.
12. Record measured numbers beside estimates in the level document (measured/estimated distinction is mandatory).

## Phase 5 — Gate

13. CI gates (offline): consistency verify + budget estimate + stability check on changed documents/levels — fingerprints tracked; changed fingerprints require deliberate review.
14. In-engine gate (operator-approved): smoke test hero scenes — no asserts, solver ms within measured budget, save/load round-trip clean, replay determinism spot-check.
15. Regression: `cargo test --workspace` + pytest suite + release-binary routing checks on every SDK change.

## Phase 6 — Maintain

16. New physics content → repeat Phase 1–2 before authoring (budget-first, not fix-after).
17. Hardware class change → re-measure; kernel coefficients stay (they are reference-hardware estimates), tier envelopes get re-validated.
18. Quarterly: review fingerprint diffs for unintended parameter drift.