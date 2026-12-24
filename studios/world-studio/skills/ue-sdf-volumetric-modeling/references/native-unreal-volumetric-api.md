# Native Unreal Volumetric API Map (UE 5.8.4)

Headers inspected in `D:\UE_5.8\Engine`. Public names/signatures only; no engine source is copied into the repo.

## Geometry Script voxel and SDF operations

Header: `Engine/Plugins/Runtime/GeometryScripting/Source/GeometryScriptingCore/Public/GeometryScript/MeshVoxelFunctions.h`

| API | Signature / key options | Use |
| --- | --- | --- |
| `UGeometryScriptLibrary_MeshVoxelFunctions::ApplyMeshSolidify(UDynamicMesh*, const FGeometryScriptSolidifyOptions&, UGeometryScriptDebug*)` | `FGeometryScriptSolidifyOptions`: `GridParameters`, `CustomBounds`, `WindingThreshold` (default `0.5`), `bSolidAtBoundaries` (default true), `ExtendBounds`, `SurfaceSearchSteps`, `bThickenShells` | Voxel-wrap an open/thin mesh into a solid ("Vox Wrap"); marching-cubes-style surface extraction from winding numbers |
| `UGeometryScriptLibrary_MeshVoxelFunctions::ApplyMeshMorphology(UDynamicMesh*, const FGeometryScriptMorphologyOptions&, UGeometryScriptDebug*)` | `FGeometryScriptMorphologyOptions`: `SDFGridParameters`, `bUseSeparateMeshGrid`, `MeshGridParameters`, `CustomBounds`, `Operation` (`Dilate`/`Contract` etc.), `Distance` | SDF-based offset/dilate/contract of an existing mesh |
| `FGeometryScript3DGridParameters` | `FGeometryScriptMorphologyOptions::SDFGridParameters` / `FGeometryScriptSolidifyOptions::GridParameters` | Controls voxel grid resolution/bounds; choose voxel size to resolve thinnest feature |

## Modeling Mode volume tools (editor)

Headers:
- `Engine/Plugins/Experimental/MeshModelingToolsetExp/Source/MeshModelingToolsExp/Public/VolumeToMeshTool.h`
- `Engine/Plugins/Experimental/MeshModelingToolsetExp/Source/MeshModelingToolsEditorOnlyExp/Public/MeshToVolumeTool.h`

| API / tool | Notes |
| --- | --- |
| `UVolumeToMeshTool` (`AVolume` -> mesh) | Properties: `bWeldEdges`, `bAutoRepair`, `bOptimizeMesh`, `bShowWireframe`. Use Modeling Mode Volume To Mesh on a selected `AVolume` brush |
| `UMeshToVolumeTool` (mesh -> `AVolume`) | `EMeshToVolumeMode` (`TriangulatePolygons`, `MinimalPolygons`), `bAutoSimplify`, `SimplifyMaxTriangles`; outputs blocking/trigger volumes, not render meshes |
| `AVolume` / brushes | `Engine/Source/Runtime/Engine/Classes/GameFramework/Volume.h`; level volumes are editor actors, not StaticMesh assets |

## Distance-field volume texture bake

Header: `GeometryScript/VolumeTextureBakeFunctions.h`

- `UGeometryScriptLibrary_VolumeTextureBakeFunctions::BakeSignedDistanceToVolumeTexture(const UDynamicMesh* TargetMesh, UVolumeTexture* VolumeTexture, FComputeDistanceFieldSettings DistanceSettings, FDistanceFieldToTextureSettings TextureSettings) -> bool`.
- `FComputeDistanceFieldSettings` includes `ComputeMode` (`NarrowBand` etc.) and `EDistanceFieldUnits`.
- Use for material tricks (soft intersections/dissolve/erosion masks), not as a replacement for geometry collision.

## Mesh-to-asset handoff

After kernel extraction or native voxel operations, save through the standard Geometry Script asset path:

1. `UDynamicMesh` + `AppendBuffersToMesh` (cm units) if starting from kernel JSON.
2. Optional `ApplyMeshSolidify` / `ApplyMeshMorphology`.
3. `RecomputeNormals`, `AutoGenerateXAtlasMeshUVs`.
4. `UGeometryScriptLibrary_CreateNewAssetFunctions::CreateNewStaticMeshAssetFromMesh`.

## What native Unreal does not expose as a simple Blueprint CSG graph

UE has voxel/SDF grid operations and volume tools, but not a built-in arbitrary signed-distance expression graph node matching our JSON `SdfNode` schema. Use the Rust evaluator for deterministic offline CSG; use native tools for interactive editing, polish and asset finalization.
