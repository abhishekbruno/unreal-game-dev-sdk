# Advanced Contact Engineering (UE 5.8.4)

Beyond channel/profile setup (see `collision-channel-setup.md`) and trace patterns
(`trace-patterns.md`): contact quality, solver interaction and destruction-adjacent collision.
Verified against local engine headers; no engine source copied.

## Contact generation quality

- **Proxy choice dominates cost:** convex/box/capsule proxies are 10–100x cheaper than trimesh
  narrowphase. Use simplified convex decomposition for hero meshes; simple primitives for debris.
- **Collision hull quality vs fidelity:** over-simple hulls let contacts "poke through" visually;
  under-simple (full trimesh) explodes solver cost in dense scenes. Match hull complexity to
  contact importance (characters/vehicles: accurate; background debris: crude).
- **Per-level profiles:** `UGeometryCollectionComponent::SetPerLevelCollisionProfileNames` /
  `SetPerParticleCollisionProfileName` — stop shard-vs-shard solving beyond level N
  (big destruction win; see `ue-chaos-destruction-engineering`).
- **Auto-expand / thickness:** `FBodyInstance` auto-expand and collision thickness interact with
  depenetration velocity; too-thin + too-fast = tunnelling, too-thick + tight spaces = jitter.

## Solver interaction

- Iterations (`FChaosSolverConfiguration::PositionIterations`/`VelocityIterations`) govern contact
  convergence: stiff stacks (crates, masonry) need more; single-contact scenes need fewer.
- `CollisionMaxPushOutVelocity` / `CollisionInitialOverlapDepenetrationVelocity`: spawn-overlap
  recovery speed vs explosion risk.
- Sleeping: settled contacts cost ~nothing; tune sleep thresholds so debris/rubble sleeps fast.
- Substeps: only where stability demands — `physics_stability_check` computes minimums
  (constraint springs, buoys, suspensions); substeps multiply all contact costs.

## CCD and tunnelling

- CCD per fast small body (projectiles, high-speed debris, crashed vehicles) — never globally.
- Fast + thin = tunnelling: raise substeps or CCD, thicken collision, or clamp velocity.
- Trace-based fallback: for gameplay-critical fast objects that must never tunnel (e.g. platforming
  collisions), supplement solver contacts with sweeps (`trace-patterns.md`) — the solver alone is
  not a guarantee at extreme speeds.

## Contact-driven gameplay hooks

- `OnComponentHit` / overlap events + impact velocity → damage/strain dispatch
  (`ue-material-physics-engineering` routing on `FHitResult::PhysicalMaterial`).
- Chaos breaking/collision event filters gate solver-generated events by energy/size/distance
  (`ue-chaos-engineering` reference) — filter at the solver, not in gameplay, to save cost.
- Vehicle wheel contact → surface class → friction multipliers (`ue-vehicle-physics-engineering`).
- Foot/wheel contact → deformation stamps (`ue-granular-simulation-engineering`).

## Validation

- `physics_consistency_verify` pre-flight: restitution/friction ranges, mass/density plausibility.
- `physics_budget_estimate`: contact-heavy scenes (dense debris) blow the narrowphase term first —
  check it before raising iterations.
- Native: `stat physics` contact counts, Chaos Insights contact view, ChaosVD shape/velocity debug.

## Coordination

- Channels/profiles/traces: this skill's existing references.
- Destruction collision (levels, anchors, debris profiles): `ue-chaos-destruction-engineering`.
- Solver settings/determinism: `ue-chaos-engineering`.
- Performance gates: `ue-physics-performance-validation`.