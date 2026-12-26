# Destruction Engineering Principles

## Fracture hierarchies

Chaos Geometry Collections are hierarchical: a root cluster breaks into level-1 pieces, which break into level-2 pieces, and so on. Design granularity top-down from the debris budget, not bottom-up from mesh detail:

- Decide the maximum piece count first (`physics_budget_estimate` → destruction fragments).
- Allocate levels by expected failure depth: a wall might need 2 levels (whole → chunks → shards); a hero vase might need 3.
- Small pieces cost disproportionately (collision + transform updates); prefer fewer, larger pieces with size-specific damage thresholds over uniformly fine fracture.

## Strain and damage model

- **External strain** comes from outside energy (scripted game impacts). `ApplyExternalStrain(ItemIndex, Location, Radius, PropagationDepth, PropagationFactor, Strain)` injects strain at a hit point; propagation walks the connection graph `PropagationDepth` levels, multiplying strain by `PropagationFactor` per level.
- **Internal strain** accumulates from within (fatigue, stress, scripted decay). Use it for pre-damaged props that collapse when touched.
- **Damage from collision** (`SetEnableDamageFromCollision`) converts impact energy into strain automatically; tune with `DamageThreshold` and `bUseSizeSpecificDamageThreshold` so small pieces break more easily than large ones.
- **Damage propagation data** (`FGeometryCollectionDamagePropagationData`): `BreakDamagePropagationFactor` scales strain passed along broken connections; `ShockDamagePropagationFactor` adds shock transmission. Defaults (1.0 / 0.0) are a safe start; tune propagation against the scripted fixture.

## Anchors and support

Anchored pieces ignore gravity and do not break from support loss. Typical scheme: anchor foundation/ground-contact pieces; everything else rests on connections. At runtime, `RemoveAllAnchors()` + selective re-anchor drives scripted collapses. `SetAnchoredByBox`/`SetAnchoredByTransformedBox` with `MaxLevel` lets you release whole regions at once.

## Event filtering

Generating break/collision events for every piece is expensive. `FSolverBreakingFilterSettings` / `FSolverCollisionFilterSettings` on the solver filter by impact energy, piece size/level, and distance; `UChaosEventListenerComponent` + `UChaosGameplayEventDispatcher` route filtered events to gameplay. Sort methods (`EChaosBreakingSortMethod`) prioritize hero events under load. Only enable what gameplay consumes.

## Debris lifecycle

1. **Active:** simulated pieces (solver cost scales with count).
2. **Sleeping:** settled pieces (Chaos sleeping; cheap but still rendered).
3. **Culled/pooled:** beyond budget or distance — remove and recycle (Mass Entity or manual pooling).
4. **Baked:** hero sequences pre-simulated with Chaos Cache / GeometryCollectionCache for determinism and zero runtime cost.

Long-session rubble growth is the main memory leak in destruction scenes: cap active fragments, shrink oldest/least-visible rubble first (the pattern popularized by real-time destruction libraries such as breakable.js).

## Determinism notes

- Same solver settings + same strain sequence → same break order on the same machine; across machines/hardware, floating-point and scheduling differences can diverge cascades.
- For deterministic replay, prefer baked caches for hero destruction and seed all randomness (strain jitter, debris spawn velocities) through the world simulation RNG, not engine globals.