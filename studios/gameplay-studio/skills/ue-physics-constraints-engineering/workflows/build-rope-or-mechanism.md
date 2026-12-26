# Workflow: Build a Rope, Cable or Mechanism

From "this thing hangs/pulls/ swings" to a stable, budgeted, replication-aware constraint setup.

## Phase 1 — Choose the approach

1. Set dressing only (no interaction)? → spline/kinematic rope. Done.
2. Interactive rope/cable/tow line? → Physics Control graph (default) or constraint chain (hero, full sim) or XPBD chain (core mechanic).
3. Simple joint (door, piston, flap)? → raw constraint (hinge/prismatic + limits + drive).
4. Grab/carry? → `UPhysicsHandleComponent`.
5. Springy tether? → `UPhysicsSpringComponent` (stability-check first).
6. Powered mechanism (winch, crane, elevator)? → drive modes + constraint chain/Physics Control; animated hybrid if not player-physics.

## Phase 2 — Design parameters

7. Segment count (ropes): 10–20 gameplay, 30+ hero only; uniform segment mass; heavy tip mass if needed.
8. Stiffness: distance constraints stiff-but-not-infinite (slight stretch reads taut); drives: choose mode (velocity = constant speed, force = stallable, position = precise).
9. Limits: workspace bounds; breaking thresholds from the material damage model (`ue-material-physics-engineering`).
10. Damping: ζ ≈ 0.3–0.7 for mechanisms.

## Phase 3 — Stability check (offline)

11. Model dominant constraints as spring-equivalents (stiffness, damping, masses, rest lengths, compliance).
12. `physics_stability_check` → resolve errors; note recommended substeps.
13. Mass ratios ≤ 10:1 between connected bodies (rebalance or compound).

## Phase 4 — Native authoring (operator-approved editor session)

14. Physics Control: build operator graph (rigid bodies, distance constraints/attachments, motors, limits) → `UPhysicsControlComponent` → anim integration if skeletal-adjacent.
    Raw constraints: `UConstraintComponent`/Actor; set type, limits, drives, breaking; attach to primitives.
15. Solver settings: apply recommended substeps/iterations (`FChaosSolverConfiguration`); enable constraint-related debug draw for first pass.
16. Collision: constrained bodies' channels/profiles (`ue-physics-collision`); rope segment collision on/off per budget.

## Phase 5 — Verify

17. Hang test: rope settles without jitter/explosion; stretch under load within feel target.
18. Pull test: mechanism reaches targets, stalls correctly (force drive), breaks at threshold, cascades don't over-collapse.
19. Performance: `stat physics` with N active ropes/mechanisms; budget via `physics_budget_estimate` (constraints term).
20. Replication: events + targets replicate; config static; deterministic parameters from replicated inputs/RNG (`ue-networking-replication`).
21. Persistence: broken joints/attachment state saved (`ue-world-simulation-state`).