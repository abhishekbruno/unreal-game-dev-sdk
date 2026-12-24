# Native Architecture and Detail APIs (UE 5.8.4)

Headers verified under `D:\UE_5.8\Engine`. API names/signatures only; no engine source copied.

## Geometry Script blocks, booleans, detail and save

Headers under `Engine/Plugins/Runtime/GeometryScripting/Source`:

| API | Header | Use in architecture pass |
| --- | --- | --- |
| `FGeometryScriptSimpleMeshBuffers` (`Vertices`, `Normals`, `UV0..UV7`, `VertexColors`, `Triangles : TArray<FIntVector>`) | `GeometryScript/MeshBasicEditFunctions.h` | Import `geometry_architecture_generate` mesh (scale metres -> cm by 100) |
| `AppendBuffersToMesh(UDynamicMesh*, const FGeometryScriptSimpleMeshBuffers&, FGeometryScriptIndexList&, int32 MaterialID, bool bDeferChangeNotifications, UGeometryScriptDebug*)` | same | Append whole building or per-material subsets |
| `AppendBox(UDynamicMesh*, FGeometryScriptPrimitiveOptions, FTransform, float DimensionX=100, DimensionY=100, DimensionZ=100, int32 StepsX=0, StepsY=0, StepsZ=0, EGeometryScriptPrimitiveOriginMode Origin=Base, UGeometryScriptDebug*)` | `MeshPrimitiveFunctions.h` | Sills, frames, mullions, cornices, plinths, beams, furniture blocks, ornament relief |
| `AppendSimpleExtrudePolygon(UDynamicMesh*, FGeometryScriptPrimitiveOptions, FTransform, const TArray<FVector2D>& PolygonVertices, float Height=100, int32 HeightSteps=0, bool bCapped=true, EGeometryScriptPrimitiveOriginMode Origin=Base, UGeometryScriptDebug*)` | same | Extruded wall panels, profile brackets, ornament silhouettes |
| `AppendSweepPolyline(UDynamicMesh*, FGeometryScriptPrimitiveOptions, FTransform, const TArray<FVector2D>& PolylineVertices, const TArray<FTransform>& SweepPath, const TArray<float>& PolylineTexParamU, const TArray<float>& SweepPathTexParamV, bool bLoop=false, float StartScale=1.0f, float EndScale=1.0f, float RotationAngleDeg=0.0f, float MiterLimit=1.0f, UGeometryScriptDebug*)` | same | Open-profile trim along rails/fascia/eaves; closed profiles need strip construction |
| `AppendRevolvePolygon` | same | Turned columns, balusters, finials, table legs |
| `ApplyMeshBoolean(UDynamicMesh*, FTransform, UDynamicMesh*, FTransform, EGeometryScriptBooleanOperation, FGeometryScriptMeshBooleanOptions, UGeometryScriptDebug*)` | `MeshBooleanFunctions.h` | Door/storefront openings and joinery cutouts |
| `ApplyMeshSelfUnion`, `ApplyMeshPlaneCut`, `ApplyMeshMirror` | same | Clean overlaps, cut roofs/planes, mirror symmetric bays |
| `RepairMeshDegenerateGeometry`, `ResolveMeshTJunctions`, `WeldMeshEdges`, `RemoveSmallComponents`, `FillAllMeshHoles` | `MeshRepairFunctions.h` | Repair after booleans/append |
| `ApplyMeshBevelSelection(UDynamicMesh*, FGeometryScriptMeshSelection, EGeometryScriptMeshBevelSelectionMode, FGeometryScriptMeshBevelSelectionOptions, UGeometryScriptDebug*)` | `MeshModelingFunctions.h` | Bevel window frames, cornices, sills, columns, furniture edges |
| `RecomputeNormals`, `SetPerFaceNormals` | `MeshNormalsFunctions.h` | Recompute after geometry edits; per-face for flat panels |
| `AutoGenerateXAtlasMeshUVs`, `SetMeshUVsFromBoxProjection` | `MeshUVFunctions.h` | UV unwrap/box projection; trim-sheet layouts still via UV tools |
| `ApplySimplifyToTolerance` | `MeshSimplifyFunctions.h` | Feature-preserving LOD1/LOD2 |
| `CreateNewStaticMeshAssetFromMesh(UDynamicMesh*, FString, FGeometryScriptCreateNewStaticMeshAssetOptions, EGeometryScriptOutcomePins&, UGeometryScriptDebug*)` | `GeometryScriptingEditor/.../CreateNewAssetUtilityFunctions.h` | Single mesh asset; options: `bEnableRecomputeNormals`, `bEnableRecomputeTangents`, `bEnableCollision`, `bEnableNanite`, `NaniteSettings` |
| `CreateNewStaticMeshAssetFromMeshLODs(TArray<UDynamicMesh*>, FString, FGeometryScriptCreateNewStaticMeshAssetOptions, EGeometryScriptOutcomePins&, UGeometryScriptDebug*)` | same | LOD chain asset |

Related low-level headers: `Runtime/Engine/Classes/Engine/StaticMesh.h` (`BuildFromMeshDescriptions`, `BuildFromStaticMeshDescriptions`, `CreateStaticMeshDescription`, `GetNaniteSettings`), `Runtime/Engine/Public/StaticMeshDescription.h`.

## Instancing and placement

- `Engine/Source/Runtime/Engine/Classes/Components/InstancedStaticMeshComponent.h` (`UInstancedStaticMeshComponent`) for repeated modules/ornaments.
- `Engine/Source/Runtime/Engine/Classes/Components/HierarchicalInstancedStaticMeshComponent.h` (`UHierarchicalInstancedStaticMeshComponent`) for clustered repeated props/window frames/balusters with culling.
- `Engine/Plugins/PCG/Source/PCG/Public/PCGComponent.h`: `SetGraphLocal`, `GenerateLocal`, `CleanupLocal` for district/facade module scatter via PCG graphs.
- `Runtime/Engine/Classes/Engine/LevelInstance.h` and `LevelInstanceComponent` for repeating building blocks/floor kits where appropriate (check API in installed headers).

## Materials and UVs for architecture kits

- Material slots are assigned via `AppendBuffersToMesh` per call or per-triangle MaterialID; keep separate batches per material when appending.
- Trim sheets: author UV0 for wall panels, cornices, frames, doors, shutters and ornaments on shared atlases/trim sheets; tighten texel density across modules.
- Lightmaps: UV1 must be non-overlapping with padding for static-lit buildings; Geometry Script's XAtlas or DCC UVs can help, then validate.
- Decals/vertex paint/detail normal maps carry fine wear, dirt and ornament detail after geometry budget is set.

## Structural/architectural cross-check

Kernel massing spec already enforces wall thickness >=0.05 m (typical 0.2-0.6 m), plinth, storey heights and bay margins. It does not enforce doors, stairs, roof structure, load paths or egress. Run `ue-architectural-intelligence` checks before treating the blockout as a finished building.
