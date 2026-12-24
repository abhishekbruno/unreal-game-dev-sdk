# Native Unreal Geometry Boundary (UE 5.8.4)

Header locations verified in the installed engine at `D:\UE_5.8\Engine`:

| Function / type | Header |
| --- | --- |
| `FGeometryScriptSimpleMeshBuffers` (`Vertices`, `Normals`, `UV0..UV7`, `VertexColors`, `Triangles : TArray<FIntVector>`) | `Plugins/Runtime/GeometryScripting/Source/GeometryScriptingCore/Public/GeometryScript/MeshBasicEditFunctions.h` |
| `AppendBuffersToMesh(UDynamicMesh*, const FGeometryScriptSimpleMeshBuffers&, FGeometryScriptIndexList&, int32 MaterialID, bool bDeferChangeNotifications, UGeometryScriptDebug*)` | same |
| `WeldMeshEdges`, `FillAllMeshHoles`, `RemoveSmallComponents`, `RepairMeshDegenerateGeometry`, `ResolveMeshTJunctions` | `.../GeometryScript/MeshRepairFunctions.h` |
| `ApplyMeshBoolean`, `ApplyMeshSelfUnion`, `ApplyMeshPlaneCut`, `ApplyMeshMirror` | `.../GeometryScript/MeshBooleanFunctions.h` |
| `RecomputeNormals`, `ComputeSplitNormals`, `SetPerFaceNormals` | `.../GeometryScript/MeshNormalsFunctions.h` |
| `ApplySimplifyToTriangleCount`, `ApplySimplifyToVertexCount`, `ApplySimplifyToTolerance`, `ApplySimplifyToEdgeLength`, `ApplySimplifyToPlanar` | `.../GeometryScript/MeshSimplifyFunctions.h` |
| `ApplyUniformRemesh` | `.../GeometryScript/MeshRemeshFunctions.h` |
| `AutoGenerateXAtlasMeshUVs`, `SetMeshUVsFromBoxProjection` | `.../GeometryScript/MeshUVFunctions.h` |
| `FGeometryScriptCreateNewStaticMeshAssetOptions` (`bEnableRecomputeNormals`, `bEnableRecomputeTangents`, `bEnableCollision`, `bEnableNanite`, `NaniteSettings`) | `Plugins/Runtime/GeometryScripting/Source/GeometryScriptingEditor/Public/GeometryScript/CreateNewAssetUtilityFunctions.h` |
| `CreateNewStaticMeshAssetFromMesh(UDynamicMesh*, FString AssetPathAndName, FGeometryScriptCreateNewStaticMeshAssetOptions, EGeometryScriptOutcomePins&, UGeometryScriptDebug*)` | same |
| `CreateNewStaticMeshAssetFromMeshLODs`, `CreateNewTexture2DAsset` | same |
| `UDynamicMesh` | `Source/Runtime/GeometryFramework/Public/UDynamicMesh.h` |
| `UDynamicMeshComponent` (`SetDynamicMesh`, `ProcessMesh`, `EditMesh`, `NotifyMeshUpdated`) | `Source/Runtime/GeometryFramework/Public/Components/DynamicMeshComponent.h` |
| `UStaticMesh::BuildFromMeshDescriptions`, `BuildFromStaticMeshDescriptions`, `CreateStaticMeshDescription` | `Source/Runtime/Engine/Classes/Engine/StaticMesh.h` |

## Handoff Rules

1. **Units:** kernel output is metres; multiply by `100.0` for Unreal centimetres.
2. **Winding:** keep the counter-clockwise winding reported by the kernel; after scaling, verify `RecomputeNormals` produces outward normals.
3. **Attributes:** kernel meshes carry positions and triangles only. Supply `UV0` when you have a UV layout; otherwise generate with `AutoGenerateXAtlasMeshUVs` after append.
4. **Material slots:** pass the slot index to `AppendBuffersToMesh` or assign per-triangle material IDs on the `UDynamicMesh`.
5. **LODs:** build lower-detail meshes with `geometry_mesh_optimize` or native simplification, convert each to a `UDynamicMesh`, then call `CreateNewStaticMeshAssetFromMeshLODs`.
6. **Display name:** the editor header marks the Blueprint script name as `CreateNewStaticMeshAssetFromMeshLODs;CreateNewStaticMeshAssetFromMeshLODs`; in C++ call the class function directly.
7. **Module dependencies:** add `GeometryFramework`, `GeometryCore`, `GeometryScriptingCore`, `GeometryScriptingEditor`, `DynamicMesh` to the game/editor module `.Build.cs` when using these APIs.
8. **Ownership/approval:** asset creation is a mutation. It must be operator-approved and land in an SDK-owned project path (`/Game/SDK/...`); never overwrite user packages.

## What the Kernel Cannot Do

- It does not compute tangents, vertex colors, normals, lightmap UVs or material assignments.
- It does not run Nanite builds, distance-field baking or collision cooking; those occur in `UStaticMesh` creation/editor.
- It does not write `.uasset`, `.umap` or `.fbx` files, and it does not talk to a live editor.
