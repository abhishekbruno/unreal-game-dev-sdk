# Native Fracture Toolchain (UE 5.8.4)

Verified plugin/module inventory for fracture generation. Paths relative to the engine install; headers read-only inspected, no engine source copied.

## Editor authoring

| Tool | Plugin/module | Role |
| --- | --- | --- |
| Fracture Editor | `GeometryCollectionPlugin` (Experimental) | Manual/automatic clustering of a source mesh into a `UGeometryCollection` rest collection; connection strength; anchors; preview |
| Geometry Collection asset | `GeometryCollectionEngine` | Rest collection data, piece hierarchy, damage thresholds |
| Chaos solver asset | `ChaosSolverPlugin` / `ChaosSolverEngine` | Break/collision event filter settings, iteration counts |

## Procedural / programmatic

| Tool | Plugin/module | Role |
| --- | --- | --- |
| Geometry Collection Dataflow nodes | `GeometryDataflow`, `GeometryFlow` (`GeometryCollectionNodes/Public/Dataflow/GeometryCollectionClusteringNodes.h`, `GeometryCollectionFieldNodes.h`) | Dataflow graphs for procedural clustering and field-driven fracture parameters |
| Voronoi utilities | `Voronoi` (Experimental, `Public/Voronoi/Voronoi.h`) | Runtime Voronoi computation for C++ fracture tools |
| Planar Cut | `PlanarCutPlugin` (Experimental) | Planar mesh splitting for cut-based fracture |
| Geometry Script / Mesh Modeling | `MeshModelingToolsetExp` | Boolean/cut/extrude operations on meshes (pre-fracture shaping, tear lines) |
| TetMeshing | `TetMeshing` | Tetrahedralization for solid fracture volumes |
| Runtime Voronoi + DynamicMesh | `GeometryCollectionEngine` + `GeometryCore` | Building fragment meshes at runtime from convex pieces |

## Runtime consumption

- `UGeometryCollectionComponent` — strain/crumble/anchor/velocity API (verified in `ue-chaos-destruction-engineering/references/native-chaos-destruction-api.md`).
- `UGeometryCollectionCache` + ChaosCaching — baked fragment playback (deterministic hero fracture).
- `ChaosRigidPhysicsAsync` — async breaking for large fragment sets.
- `ChaosInsights` / `ChaosVD` — fragment-level debug draw.

## Plugin enablement (5.8)

All of `GeometryCollectionPlugin`, `FieldSystemPlugin`, `ChaosSolverPlugin`, `PlanarCutPlugin`, `GeometryDataflow`/`GeometryFlow`, `TetMeshing`, `MeshModelingToolsetExp` are Experimental in 5.8 — enable explicitly in the `.uplugin`/project settings and record the choice in the project's plugin policy. Experimental status means API surface can change between engine minor versions; pin to 5.8.4 signatures and re-verify on upgrade (see `ue-engine-version-compatibility`).

## Offline alternative (no editor)

For batch/pre-computed fracture outside the editor: generate fragment graphs offline (kernel `physics_fracture_propagate` validates counts), build convex fragment meshes in a DCC or via Geometry Script, then import as static fragment sets or a baked cache. The kernel does not write `.uasset` files; native import is an operator-approved step.