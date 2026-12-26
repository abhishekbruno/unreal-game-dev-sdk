# Native Deformation API Matrix (UE 5.8.4)

Verified against local headers/plugins. Paths relative to engine install; no engine source copied.

## Chaos Cloth

| Item | Location | Notes |
| --- | --- | --- |
| `UChaosClothConfig` | `Plugins/ChaosCloth/Source/ChaosCloth/Public/ChaosCloth/ChaosClothConfig.h` | `UniformMass=0.00015`, `TotalMass=0.5`, `Density=0.35`, `MinPerParticleMass=0.0001`, `bUseBendingElements=false`, `BucklingRatio=0`, `VolumeStiffness=0`, `bUseGeodesicDistance=true`, `ShapeTargetStiffness` family |
| `ChaosClothAsset` plugin | `Plugins/ChaosClothAsset` | Cloth asset authoring (cards, stitching, thickness) |
| `ChaosClothEditor` | `Plugins/Experimental/ChaosClothEditor` (5.8 path verified) | Editor UI |
| Character cloth | `ue-chaos-cloth-and-flesh` skill | MetaHuman pipeline, AnimMuscle, leader poses |

## Chaos Flesh

| Item | Location | Notes |
| --- | --- | --- |
| `UFleshComponent` | `Plugins/Experimental/ChaosFlesh/Source/ChaosFleshEngine/Public/ChaosFlesh/FleshComponent.h` | Runtime component |
| `UFleshAsset` | same dir, `FleshAsset.h` | Tetrahedralized volume asset |
| Dataflow constraint nodes | `ChaosFleshNodes/Public/Dataflow/`: `ChaosFleshVertexConstraintNode.h`, `ChaosFleshSkeletalMeshConstraintNode.h`, `ChaosFleshMakeFleshAssetNode.h`, `ChaosFleshGetFleshAssetNode.h`, `ChaosFleshFleshAssetTerminalNode.h` | Graph-driven flesh setup |
| Cache adapter | `ChaosFleshEngine/Public/ChaosCache/FleshComponentCacheAdapter.h` | Baked playback |
| TetMeshing | `Plugins/Experimental/TetMeshing` | Import-time tetrahedralization |

## Physics Control (skeletal secondary motion)

| Item | Location | Notes |
| --- | --- | --- |
| `UPhysicsControlComponent` | `Plugins/Animation/PhysicsControl/Source/PhysicsControl/Public/PhysicsControlComponent.h` | Operator-graph driven rigid control on bones |
| `UPhysicsControlAsset`, `FPhysicsControlData`, `FRigidBodyControlData` | same module | Asset + per-rigid-body data |
| `AnimNode_RigidBodyWithControl` | same module (`Public/AnimNode_RigidBodyWithControl.h`) | Anim-graph integration |
| `PhysicsControlBPLibrary` | same module | Blueprint helpers |

## Runtime mesh deformation paths

| Path | Module | Use |
| --- | --- | --- |
| Morph targets | `Engine`/`SkeletalMesh` | Authored deformation, zero solver cost |
| Vertex animation | `Engine` (vertex factories) | Streaming CPU/GPU vertex displacement |
| Geometry Script `UDynamicMesh` | `MeshModelingToolsetExp`/`GeometryCore` | Procedural mesh edits at runtime (dents, craters, cuts) |
| Custom vertex factory | `Engine`/`RHI` | High-throughput per-frame vertex programs |
| Niagara + mesh particles | `Niagara` | GPU particle-driven surface effects (paired with vertex displacement) |

## Solver/settings touchpoints

- `UPrimitiveComponent` physics handle/force APIs for applying forces to deformable-adjacent bodies.
- `UChaosSceneComponent`/solver settings for iteration counts shared with rigid physics.
- Chaos Insights (`Plugins/Experimental/ChaosInsights`) + `ChaosVD` for solver debug draw.
- `stat physics`, `stat namedPlanes` for cloth/flesh timing.

## Plugin enablement (5.8)

`ChaosCloth`, `ChaosClothAsset`, `ChaosFlesh`, `PhysicsControl` (Animation category, not Experimental), `TetMeshing`, `MeshModelingToolsetExp`. Experimental ones must be enabled explicitly per project; pin signatures to 5.8.4 and re-verify on upgrade.