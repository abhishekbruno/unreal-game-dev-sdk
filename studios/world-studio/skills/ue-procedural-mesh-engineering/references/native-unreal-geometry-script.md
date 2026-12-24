# Native Geometry Script API Map (UE 5.8.4)

Headers verified in the installed engine at `D:\UE_5.8\Engine\Plugins\Runtime\GeometryScripting\Source`. Do not copy engine source into the repository.

## Module setup

Add to the editor module `.Build.cs`:

```csharp
PublicDependencyModuleNames.AddRange(new[] {
    "Core", "CoreUObject", "Engine",
    "GeometryCore", "GeometryFramework", "DynamicMesh",
    "GeometryScriptingCore", "GeometryScriptingEditor"
});
```

Runtime-only generated meshes need `GeometryFramework`, `GeometryCore`, `DynamicMesh` and optionally `ProceduralMeshComponent`; asset creation (`...GeometryScriptingEditor`) is editor-only.

## Core types and functions

| API | Header under `GeometryScript/` | Notes |
| --- | --- | --- |
| `UDynamicMesh` | `Runtime/GeometryFramework/Public/UDynamicMesh.h` | Edit via `EditMesh`/`ProcessMesh` lambdas or script functions |
| `FGeometryScriptSimpleMeshBuffers` | `MeshBasicEditFunctions.h` | `Vertices : TArray<FVector>`, `Normals`, `UV0..UV7`, `VertexColors`, `Triangles : TArray<FIntVector>` |
| `AppendBuffersToMesh(UDynamicMesh*, const FGeometryScriptSimpleMeshBuffers&, FGeometryScriptIndexList&, int32 MaterialID, bool bDeferChangeNotifications, UGeometryScriptDebug*)` | `MeshBasicEditFunctions.h` | Import indexed buffers from Rust kernel or custom generator; vertices in cm |
| `FGeometryScriptPrimitiveOptions` | `GeometryScriptTypes.h` | Primitive options passed to append functions |
| `AppendBox`, `AppendSphereLatLong`, `AppendCapsule`, `AppendCylinder`, `AppendCone`, `AppendTorus` | `MeshPrimitiveFunctions.h` | Dimensions are in cm; primitives append to target mesh |
| `AppendRevolvePolygon`, `AppendSpiralRevolvePolygon` | `MeshPrimitiveFunctions.h` | Lathe 2D profile around axis |
| `AppendSweepPolyline` | `MeshPrimitiveFunctions.h` | Sweep a 2D profile along a 2D/3D path |
| `AppendSimpleExtrudePolygon` | `MeshPrimitiveFunctions.h` | Extrude a 2D polygon |
| `AppendDelaunayTriangulation2D` | `MeshPrimitiveFunctions.h` | Triangulate points for plates/panels |
| `ApplyMeshBoolean`, `ApplyMeshSelfUnion`, `ApplyMeshPlaneCut`, `ApplyMeshMirror` | `MeshBooleanFunctions.h` | Boolean and clip operations; repair inputs first |
| `RepairMeshDegenerateGeometry`, `ResolveMeshTJunctions`, `WeldMeshEdges`, `RemoveSmallComponents`, `FillAllMeshHoles` | `MeshRepairFunctions.h` | `WeldMeshEdges` takes `FGeometryScriptWeldEdgesOptions`; `FillAllMeshHoles` reports filled/failed counts |
| `ApplyMeshBevelSelection`, `ApplyMeshBevelEdgeSelection`, `ApplyMeshShell`, `ApplyMeshOffset` | `MeshModelingFunctions.h` | `ApplyMeshBevelSelection` takes `FGeometryScriptMeshBevelSelectionOptions`; shell creates thickness |
| `RecomputeNormals`, `ComputeSplitNormals`, `SetPerFaceNormals` | `MeshNormalsFunctions.h` | Recompute after booleans/append; choose per-face for faceted kits |
| `AutoGenerateXAtlasMeshUVs`, `SetMeshUVsFromBoxProjection` | `MeshUVFunctions.h` | XAtlas chart unwrap inside editor; box projection for blockouts |
| `ApplySimplifyToPlanar`, `ApplySimplifyToPolygroupTopology`, `ApplySimplifyToTriangleCount`, `ApplySimplifyToVertexCount`, `ApplySimplifyToTolerance`, `ApplySimplifyToEdgeLength` | `MeshSimplifyFunctions.h` | `ApplySimplifyToTolerance` is the feature-preserving LOD option |
| `ApplyUniformRemesh` | `MeshRemeshFunctions.h` | Uniform remesh; keep for sculpt/scan style cleanup |
| `FGeometryScriptCreateNewStaticMeshAssetOptions` | `GeometryScriptingEditor/.../GeometryScript/CreateNewAssetUtilityFunctions.h` | `bEnableRecomputeNormals`, `bEnableRecomputeTangents`, `bEnableCollision`, `bEnableNanite`, `NaniteSettings` |
| `CreateNewStaticMeshAssetFromMesh(UDynamicMesh*, FString AssetPathAndName, FGeometryScriptCreateNewStaticMeshAssetOptions, EGeometryScriptOutcomePins&, UGeometryScriptDebug*)` | same | Writes a new `.uasset`; fails if package exists or path invalid |
| `CreateNewStaticMeshAssetFromMeshLODs(TArray<UDynamicMesh*>, FString, FGeometryScriptCreateNewStaticMeshAssetOptions, EGeometryScriptOutcomePins&, ...)` | same | One `UDynamicMesh` per LOD |
| `CreateNewTexture2DAsset` | same | Optional generated texture assets |

## Runtime alternatives

| Option | When | Caveat |
| --- | --- | --- |
| `UDynamicMeshComponent` (`SetDynamicMesh`, `ProcessMesh`, `EditMesh`, `NotifyMeshUpdated`) | Runtime or editor procedural geometry driven by C++ | Not saved as a StaticMesh asset unless converted; manage collision and memory yourself |
| `UProceduralMeshComponent` | Simple runtime sections with `CreateMeshSection_LinearColor` style API | Legacy runtime path; no Geometry Script bevel/boolean pipeline |
| Blueprint Geometry Script nodes | Designer-facing graphs and quick fixtures | Slower for batch generation and harder to unit-test than C++ recipe |

## Related verified headers

- `Runtime/Engine/Classes/Engine/StaticMesh.h`: `BuildFromMeshDescriptions`, `BuildFromStaticMeshDescriptions`, `CreateStaticMeshDescription`, `GetNaniteSettings`.
- `Runtime/GeometryFramework/Public/Components/DynamicMeshComponent.h`: dynamic mesh component lifecycle.
- `Runtime/Engine/Public/MeshDescription.h` and `StaticMeshDescription.h` for low-level build-from-description paths when Geometry Script is not desired.

## Python editor alternative

Editor Python can call the same Geometry Script Blueprint-exposed functions through `unreal.GeometryScript_*` wrappers (generated from the UFUNCTIONs above). Prefer C++ commandlets/fixtures for deterministic repos; use Python only for operator-run editor tasks that need the open project context.
