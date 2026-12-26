# Chaos Solver Configuration (UE 5.8.4, verified)

Solver-side knowledge for rigid-body architecture. Verified against local engine headers
(`ChaosSolverEngine`, `Chaos`, `GeometryCollectionEngine`); no engine source copied.

## Solver actor and configuration

- `AChaosSolverActor` (`ChaosSolverEngine/Public/Chaos/ChaosSolverActor.h`): world solver actor;
  `Properties` is a `FChaosSolverConfiguration`; `SetAsCurrentWorldSolver()` selects it for the world;
  debug properties include pause/step controls.
- `FChaosSolverConfiguration` (`Chaos/Public/ChaosSolverConfiguration.h`):
  - `PositionIterations`, `VelocityIterations`, `ProjectionIterations` (ClampMin 0) — convergence knobs;
    8/4 is a sane default, 4/2 for crowds; convergence is sublinear in iterations.
  - Collision: `CollisionMaxPushOutVelocity`, `CollisionInitialOverlapDepenetrationVelocity` —
    raise for overlapping rest states (avoids spawn explosions), keep moderate otherwise.
  - Clustering settings; `FChaosSolverDestructionSettings DestructionSettings`:
    `PerAdvanceBreaksAllowed` (breaks per AdvanceClustering call, default INT_MAX — cap it for frame pacing),
    `PerAdvanceBreaksRescheduleLimit` (spillover to next frame).
  - Generated data: `bGenerateCollisionData` + `FSolverCollisionFilterSettings`,
    `bGenerateBreakData` + `FSolverBreakingFilterSettings`, `bGenerateTrailingData` +
    `FSolverTrailingFilterSettings` — event data costs memory/CPU; generate only what gameplay consumes.

## Event dispatch

- `UChaosEventListenerComponent` + `UChaosGameplayEventDispatcher` route filtered breaking/collision events.
- `FChaosBreakingEventRequestSettings` / `FChaosCollisionEventRequestSettings` filter by impact energy,
  piece size/level, distance; `EChaosBreakingSortMethod` / `EChaosCollisionSortMethod` prioritize under load.
- Only enable event data the gameplay actually reads.

## Async and caching

- `ChaosRigidPhysicsAsync` (Experimental plugin): async breaking/solver work — destruction-heavy levels.
- `ChaosCaching` / `UGeometryCollectionCache`: baked destruction playback (deterministic, zero runtime solve).
- `ChaosInsights` / `ChaosVD`: solver debug draw and visual debugging.
- `ChaosDataflowSolver` / Dataflow: dataflow-driven solver authoring.

## Rigid body fundamentals (component side)

- `UPrimitiveComponent::SetSimulatePhysics`, mass/damping via `FBodyInstance` (`BodyInstance.h`),
  collision profiles/channels (`ue-physics-collision`), impulse/force APIs.
- `UPhysicsSettings` (project settings): global defaults, sleeping, substepping policy.
- Sleeping: settled bodies cost ~nothing; tune thresholds so debris sleeps fast; wake on contact/impulse.

## CCD and tunnelling

- CCD per fast small body (projectiles, crashed debris) — never globally.
- `ChaosRigidPhysicsAsync` + per-body CCD settings in 5.8; substeps only where stability demands
  (`physics_stability_check` computes the minimum).

## Determinism notes

- Chaos is deterministic per machine/configuration in practice; cross-hardware cascade divergence is expected.
- Control sources: world simulation RNG (seeded), fixed timestep policy, no frame-delta-dependent forces.

## Coordination

- Destruction authoring/runtime: `ue-chaos-destruction-engineering`.
- Fracture generation: `ue-fracture-engineering`. Collapse planning: `ue-structural-failure-engineering`.
- Constraints/joints: `ue-physics-constraints-engineering`. Cloth/flesh: `ue-chaos-cloth-and-flesh` +
  `ue-soft-body-deformation-engineering`. Performance gates: `ue-physics-performance-validation`.