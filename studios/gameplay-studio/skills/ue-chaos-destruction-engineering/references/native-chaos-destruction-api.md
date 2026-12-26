# Native Chaos Destruction API Matrix (UE 5.8.4)

Verified by reading local engine headers at `D:\UE_5.8` (Build.version 5.8.4, CL 58902052). Signatures abbreviated; consult headers for full parameter lists. No engine source is copied into this SDK.

## GeometryCollectionEngine (Experimental)

| API | Header | Notes |
| --- | --- | --- |
| `UGeometryCollectionComponent::ApplyExternalStrain(int32 ItemIndex, const FVector& Location, float Radius, int32 PropagationDepth, float PropagationFactor, float Strain)` | `GeometryCollection/GeometryCollectionComponent.h` | Radius/PropagationDepth default 0; use hit `ItemIndex` from event/filters |
| `ApplyInternalStrain(...)` | same | internal strain, same shape |
| `CrumbleCluster(int32)` / `CrumbleActiveClusters()` | same | break cluster to all pieces |
| `SetAnchoredByIndex(int32, bool)` | same | single piece |
| `SetAnchoredByBox(FBox, bool, int32 MaxLevel = -1)` | same | world-space box, level limit |
| `SetAnchoredByTransformedBox(FBox, FTransform, bool, int32)` | same | component-space box |
| `RemoveAllAnchors()` | same | releases everything incl. initial anchors |
| `ApplyBreakingLinearVelocity(int32, const FVector&)` | same | velocity applied to pieces of a breaking cluster |
| `ApplyLinearVelocity(int32, const FVector&)` / `ApplyAngularVelocity` | same | single-piece velocity |
| `GetInitialLevel(int32)` / `GetRootIndex()` / `IsRootBroken()` | same | hierarchy queries |
| `GetLocalRestTransforms(bool bInitialTransforms = false)` | same | persistence hook |
| `SetLocalRestTransforms(const TArray<FTransform>&, bool bOnlyLeaves)` | same | restore poses; overridden by physics once simulating |
| `GetMassAndExtents(int32, float&, FBox&)` / `GetMass()` | same | per-piece mass |
| `SetRestCollection(const UGeometryCollection*, bool bApplyAssetDefaults = true)` | same | swap rest state |
| `ResetState()` | same | back to unbroken (CallInEditor) |
| `SetEnableDamageFromCollision(bool)` | same | impact → strain |
| `SetPerLevelCollisionProfileNames(const TArray<FName>&)` | same | per-level profiles (e.g. no collision for shards) |
| `SetPerParticleCollisionProfileName(const TArray<int32>&, FName)` | same | per-piece override |
| `SetLinearDampingPerTransform` / `SetAngularDampingPerTransform` | same | per-piece damping |
| `ChaosSolverActor`, `InitializationFields`, `DamageThreshold`, `bUseSizeSpecificDamageThreshold` | same | key UPROPERTYs |

## Solver and events

| API | Header |
| --- | --- |
| `AChaosSolverActor::Properties` (`FChaosSolverConfiguration`), `SetAsCurrentWorldSolver()` | `ChaosSolverEngine/Public/Chaos/ChaosSolverActor.h` |
| `FChaosSolverConfiguration::PositionIterations/VelocityIterations/ProjectionIterations` | `Chaos/Public/ChaosSolverConfiguration.h` |
| `FChaosSolverDestructionSettings::PerAdvanceBreaksAllowed/PerAdvanceBreaksRescheduleLimit` | same |
| `bGenerateCollisionData/bGenerateBreakData/bGenerateTrailingData` + `FSolver*FilterSettings` | same |
| `FChaosBreakingEventRequestSettings`, `FChaosCollisionEventRequestSettings`, `EChaosBreakingSortMethod` | `GeometryCollectionEngine/Public/Chaos*EventFilter.h` |
| `UChaosEventListenerComponent`, `UChaosGameplayEventDispatcher` | `ChaosSolverEngine/Public/Chaos/` |
| `UFieldSystemComponent::ApplyLinearForce/ApplyStayDynamicField/SetFieldSystem` | `FieldSystemEngine/Public/Field/FieldSystemComponent.h` |

## Plugins and modules

- `GeometryCollectionPlugin` (Experimental): Fracture Editor, asset broker, rigid-body edit mode — editor-only authoring.
- `GeometryDataflow`/`GeometryFlow`: Dataflow clustering and field nodes (`GeometryCollectionClusteringNodes.h`, `GeometryCollectionFieldNodes.h`) for procedural fracture graphs.
- `Voronoi` (Experimental, `Public/Voronoi/Voronoi.h`): runtime Voronoi utilities.
- `PlanarCutPlugin`, `MeshModelingToolsetExp` (Geometry Script): pre-fracture cutting/boolean.
- `TetMeshing`: tetrahedralization for solid fracture volumes.
- `ChaosCaching`/`GeometryCollectionCache`: baked destruction playback.
- `ChaosRigidPhysicsAsync`: async breaking/solver work.
- `ChaosInsights`, `ChaosVD`: destruction debug draw and visual debugging.
- `ChaosEditor`, `ChaosSolverPlugin`: solver editor UI.

## Module dependencies (Build.cs)

`GeometryCollectionEngine`, `ChaosSolverEngine`, `FieldSystemEngine`, `ChaosCore`, `PhysicsCore`, `Engine`, `GeometryCore` (runtime); editor: `GeometryCollectionEditor`. Plugin descriptors: `GeometryCollectionPlugin.uplugin`, `FieldSystemPlugin.uplugin`, `ChaosSolverPlugin.uplugin` (all Experimental in 5.8 — enable explicitly per project).