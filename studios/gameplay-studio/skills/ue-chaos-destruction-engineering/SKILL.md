---
name: ue-chaos-destruction-engineering
description: "Author and tune Chaos Geometry Collection destruction in Unreal Engine 5.8: rest collections, fracture hierarchies, strain/damage APIs, anchor control, event filters, solver destruction settings, debris budgets and persistent destruction state, with offline fracture and structure analysis before native authoring."
---

# UE Chaos Destruction Engineering

## Antigravity & SDK Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Runtime destruction specialist: turn breakable structures into native Chaos Geometry Collections, drive damage/strain at runtime, filter and respond to breaking/collision events, manage debris budgets and persist destruction state across sessions.
- **Associated Capability IDs:** `chaos-destruction-native-authoring` (knowledge-only native authoring recipe), `physics-fracture-propagate` (offline cascade prediction, see `ue-fracture-engineering`), `physics-structure-analyze` (offline load paths, see `ue-structural-failure-engineering`), `physics-budget-estimate` (debris cost tiers, see `ue-physics-performance-validation`)
- **Execution Route:** `UNREAL_CPP` / Editor for all native authoring and simulation; `RUST_NATIVE` offline analysis only (fracture cascade, structure load paths, budgets).
- **Primary MCP Tools:** none required at runtime; planning tools `physics_fracture_propagate`, `physics_structure_analyze`, `physics_budget_estimate`
- **Offline Maturity:** L2 knowledge + L3 executable planning kernel + L4 offline verification. L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-chaos-engineering` (solver configuration, event dispatch), `ue-fracture-engineering` (fragment generation), `ue-structural-failure-engineering` (collapse planning), `ue-material-physics-engineering` (damage thresholds per material), `ue-world-simulation-state` (destruction persistence), `ue-mass-entity` (debris culling at scale), `ue-world-level-streaming` (destruction cells and World Partition), `ue-soft-body-deformation-engineering` (non-rigid deformation alternatives), `ue-profiling-and-optimization` (measured telemetry).

## When To Activate

Activate for destruction, destroyable props, Geometry Collections, breaking walls/buildings/bridges, debris, collapse, crumble, anchored/unanchored pieces, damage propagation, breaking event filters, destruction state, or when a prompt asks how something "comes apart" in Unreal.

## Native Unreal vs Rust Kernel

| Need | Use | Notes |
| --- | --- | --- |
| Authoring breakable assets (rest collection, fracture editor, clustering) | Fracture Editor + Geometry Collection plugin (editor-only, operator-approved session) | Kernel cannot write `.uasset` |
| Runtime damage/strain from scripted hits | `UGeometryCollectionComponent::ApplyExternalStrain` / `ApplyInternalStrain` | Verified 5.8.4 signatures below |
| Predicting cascade/debris counts before authoring | `physics_fracture_propagate` | Offline planning estimate only |
| Validating support/load paths of a standing structure | `physics_structure_analyze` | Offline planning estimate only |
| Debris cost budgeting per hardware tier | `physics_budget_estimate` | Estimates, not measurements |
| Persistent destruction across sessions | Native SaveGame/World Partition + `ue-world-simulation-state` patterns | See coordination section |

**Units:** kernel positions metres (Z up); Unreal uses centimetres — convert at the boundary (`cm = m * 100`). Never write `Content/` from kernel tools; asset creation happens natively only.

## Native UE 5.8.4 API Surface (verified against local headers)

Module `GeometryCollectionEngine` (Experimental), header `GeometryCollection/GeometryCollectionComponent.h`:

- `void ApplyExternalStrain(int32 ItemIndex, const FVector& Location, float Radius = 0, int32 PropagationDepth = 0, float PropagationFactor = 1, float Strain = ...)` — strain a piece from hit results; propagation walks connection levels with per-level falloff.
- `void ApplyInternalStrain(...)` — same shape, internal (self-damage) strain.
- `void CrumbleCluster(int32 ItemIndex)` / `void CrumbleActiveClusters()` — break a cluster into all its pieces.
- `void SetAnchoredByIndex(int32 Index, bool bAnchored)`, `SetAnchoredByBox(FBox, bool, int32 MaxLevel = -1)`, `SetAnchoredByTransformedBox(...)`, `RemoveAllAnchors()`.
- `void ApplyBreakingLinearVelocity(int32 ItemIndex, const FVector&)`, `ApplyBreakingAngularVelocity(...)`, `ApplyLinearVelocity(...)`, `ApplyAngularVelocity(...)` — velocity on breaking pieces vs on a specific piece.
- `int32 GetInitialLevel(int32 ItemIndex)`, `GetRootIndex()`, `GetRootInitialTransform()`, `GetRootCurrentTransform()`, `IsRootBroken()`.
- `TArray<FTransform> GetLocalRestTransforms(bool bInitialTransforms = false)`, `SetLocalRestTransforms(const TArray<FTransform>&, bool bOnlyLeaves)` — restore/override rest poses (persistence hook).
- `void GetMassAndExtents(int32 ItemIndex, float& OutMass, FBox& OutExtents)`, `float GetMass()`.
- `void SetRestCollection(const UGeometryCollection*, bool bApplyAssetDefaults = true)`, `void ResetState()`.
- `void SetEnableDamageFromCollision(bool)`, `SetPerLevelCollisionProfileNames(const TArray<FName>&)`, `SetPerParticleCollisionProfileName(const TArray<int32>&, FName)`, `SetAbandonedParticleCollisionProfileName(FName)`.
- `void SetLinearDampingPerTransform(const TArray<int32>&, float)`, `SetAngularDampingPerTransform(...)`.
- Properties: `ChaosSolverActor` (`TObjectPtr<AChaosSolverActor>`), `InitializationFields` (`TArray<TObjectPtr<const AFieldSystemActor>>`), `DamageThreshold` (`TArray<float>`), `bUseSizeSpecificDamageThreshold`, `bForceMotionBlur`.
- `FGeometryCollectionDamagePropagationData`: `bEnabled = true`, `BreakDamagePropagationFactor = 1.0f`, `ShockDamagePropagationFactor = 0.0f`.

Solver (`ChaosSolverEngine`, `Chaos/ChaosSolverConfiguration.h`): `FChaosSolverConfiguration` exposes `PositionIterations`, `VelocityIterations`, `ProjectionIterations`, `CollisionMaxPushOutVelocity`, `CollisionInitialOverlapDepenetrationVelocity`, clustering settings, `FChaosSolverDestructionSettings DestructionSettings` (`PerAdvanceBreaksAllowed`, `PerAdvanceBreaksRescheduleLimit`, ...), generated-data toggles `bGenerateCollisionData`/`bGenerateBreakData`/`bGenerateTrailingData` with `FSolverCollisionFilterSettings`/`FSolverBreakingFilterSettings`/`FSolverTrailingFilterSettings`. `AChaosSolverActor::SetAsCurrentWorldSolver()` selects the world solver.

Event filters: `FChaosBreakingEventRequestSettings` / `FChaosCollisionEventRequestSettings` (filter criteria + `EChaosBreakingSortMethod`/`EChaosCollisionSortMethod`) consumed by `UChaosEventListenerComponent`; gameplay routing via `UChaosGameplayEventDispatcher`.

Fields: `UFieldSystemComponent::ApplyLinearForce(...)`, `ApplyStayDynamicField(...)`, `SetFieldSystem(UFieldSystem*)`; `UGeometryCollectionComponent::InitializationFields` applies fields at rest-state init.

Runtime support modules: `Voronoi` (Experimental, `Public/Voronoi/Voronoi.h`), `GeometryCollectionCache`/ChaosCaching plugin, `ChaosRigidPhysicsAsync` (async breaking), `ChaosInsights`/`ChaosVD` (debug draw), Geometry Dataflow nodes (`GeometryCollectionClusteringNodes.h`, `GeometryCollectionFieldNodes.h`), Planar Cut plugin, `MeshModelingToolsetExp` (Geometry Script cut/boolean for pre-fracture).

## Authoring Pipeline (native, operator-approved editor session)

1. Model the intact structure; decide fracture granularity from the debris budget (`physics_budget_estimate`, destruction fragments tier).
2. Fracture Editor: source mesh → rest collection; cluster by material/thickness; set connection strength per cluster boundary; add anchors at foundations.
3. Physics: assign `UChaosPhysicalMaterial` per material class (see `ue-material-physics-engineering`), set damage thresholds (`DamageThreshold`, size-specific scaling for small pieces).
4. Solver: dedicated `AChaosSolverActor` with `PerAdvanceBreaksAllowed` capped for frame pacing; enable break/collision event filters only where gameplay reads them.
5. Runtime: drive strain from hit/impact events; use `PropagationDepth`/`PropagationFactor` for localized damage; `CrumbleCluster` for scripted total failures.
6. Persist: capture `GetLocalRestTransforms` + broken/anchored state into SaveGame via `ue-world-simulation-state` patterns; restore with `SetLocalRestTransforms` + anchor APIs (do not `ResetState` on load).

## Failure Diagnosis

- Pieces never break: strain below `DamageThreshold`; check `bUseSizeSpecificDamageThreshold`, solver `bGenerateBreakData`, collision profile on small pieces.
- Instant full collapse: `PropagationDepth` too high or `PropagationFactor` ≥ 1 with large strain; anchors missing at foundations.
- Frame spikes on break: raise `PerAdvanceBreaksAllowed` scheduling (reschedule limit), enable async breaking (ChaosRigidPhysicsAsync), LOD/cull debris via Mass Entity.
- Jitter before break: depenetration velocity too low for overlapping rest pieces; increase `CollisionInitialOverlapDepenetrationVelocity` or fix rest-collection overlaps.

## Hardware Tiers (reference hardware: 6C/12T laptop CPU, 4 GB VRAM GPU, 16 GB RAM)

- **Low:** ≤ 300 active fragments, one solver, break events off except hero props; bake hero destruction with Chaos Cache.
- **Medium:** ≤ 1,500 active fragments; sleep/cull debris beyond render distance; per-level collision profiles.
- **High:** ≤ 4,000 active fragments; async breaking; event filters on for gameplay-critical clusters.
- **Cinematic/Offline:** hero-only full-fidelity destruction; pre-baked caches; no live budget concern but keep determinism for replay.

Treat all counts as planning estimates; validate with `stat physics` and Chaos Insights on target hardware.

## Cross-Skill Coordination

- `ue-structural-failure-engineering`: run `physics_structure_analyze` first to decide *where* the structure should fail; feed unsupported clusters into anchor/break planning.
- `ue-fracture-engineering`: fragment generation (Voronoi/cut) happens before this skill's runtime pipeline; material-dependent fragment shapes come from `ue-material-physics-engineering`.
- `ue-world-simulation-state`: destruction state persistence (rest transforms, broken sets, anchors) uses its snapshot/delta machinery.
- `ue-mass-entity` + `ue-world-level-streaming`: debris pooling, culling and per-cell destruction activation.
- `ue-profiling-and-optimization`: measured vs estimated distinction — kernel budgets are estimates; Insights samples are measurements.
- [ARC 03 specialist validation](references/arc03-external-skill-validation.md)
