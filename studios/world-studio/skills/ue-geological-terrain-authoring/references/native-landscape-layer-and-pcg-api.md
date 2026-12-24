# Native Landscape, Layer, PCG and Water API Map (UE 5.8.4)

Headers/plugins verified in the installed engine at `D:\UE_5.8\Engine`. Public names and signatures only; no engine source is copied.

## Landscape assets and import

Headers under `Engine/Source/Runtime/Landscape/Classes/`:

| API | Header | Use |
| --- | --- | --- |
| `ALandscape` | `Landscape.h` | Main Landscape actor; component setup, edit layers, bounds, `SplitHeightmap`, overlap helpers |
| `ALandscapeProxy` | `LandscapeProxy.h` | Base actor with `Import(...)`, `LandscapeImportHeightmapFromRenderTarget(...)`, `EditorApplySpline(...)`, `LandscapeMaterial`, material parameter setters, `UpdateAllComponentMaterialInstances` |
| `ALandscapeProxy::LandscapeMaterial` | `LandscapeProxy.h` | Assign landscape material; `EditorSetLandscapeMaterial` sets it in editor |
| `ULandscapeLayerInfoObject` | `LandscapeLayerInfoObject.h` | Layer metadata referenced by material and import layer info |
| `FLandscapeImportLayerInfo` | `LandscapeProxy.h` | Layer name/layer-info mapping supplied to `Import` |
| `FLandscapeTargetLayerSettings`, `FLandscapeEditorLayerSettings` | `LandscapeProxy.h` | Editor layer settings/targets for edit layers |
| `ALandscapeStreamingProxy` | `LandscapeStreamingProxy.h` | Streaming proxy actors for tiled/world-partition landscapes |
| `ULandscapeComponent`, `ULandscapeHeightfieldCollisionComponent` | component headers | Rendering and collision pieces; collision built by native landscape |
| `ALandscapeBlueprintBrushBase` | `LandscapeBlueprintBrushBase.h` | Custom landscape brush render hooks during edit-layer merge; verify project enablement |

### Import calls

- Editor UI: Landscape mode -> New/Import (16-bit PNG/RAW) or Import from existing landscape; choose section/component settings and material.
- C++: `ALandscapeProxy::Import(const FGuid& InGuid, int32 InMinX, int32 InMinY, int32 InMaxX, int32 InMaxY, int32 InNumSubsections, int32 InSubsectionSizeQuads, const TMap<FGuid, TArray<uint16>>& InImportHeightData, const TCHAR* const InHeightmapFileName, const TMap<FGuid, TArray<FLandscapeImportLayerInfo>>& InImportMaterialLayerInfos, ELandscapeImportAlphamapType InImportMaterialLayerType, const TArrayView<const struct FLandscapeLayer>& InImportLayers)`.
- Height from render target: `bool LandscapeImportHeightmapFromRenderTarget(UTextureRenderTarget2D* InRenderTarget, bool InImportHeightFromRGChannel = false, int32 InEditLayerIndex = 0)`.
- Spline shaping for roads/paths: `EditorApplySpline(USplineComponent*, float StartWidth, float EndWidth, float StartSideFalloff, float EndSideFalloff, float StartRoll, float EndRoll, int32 NumSubdivisions, bool bRaiseHeights, bool bLowerHeights, ULandscapeLayerInfoObject* PaintLayer, FName EditLayerName)`.

All import/mutation operations are editor-only/operator-approved; use SDK-owned maps under `/Game/SDK/...`.

## PCG (Procedural Content Generation)

Header: `Engine/Plugins/PCG/Source/PCG/Public/PCGComponent.h` (plugin under `Engine/Plugins/PCG`).

- `UPCGComponent` is the actor component that executes a `UPCGGraph` / `UPCGGraphInstance`.
- `SetGraphLocal(UPCGGraphInterface*)`, `SetGraph(UPCGGraphInterface*)`, `GetGraph()`, `GetGraphInstance()`.
- `Generate()`, `GenerateLocal(bool bForce)`, `GenerateLocal(EPCGComponentGenerationTrigger, bool bForce, uint32 Grid, const TArray<FPCGTaskId>& Dependencies)` — local generation on the component.
- `CleanupLocal(bool bRemoveComponents)`, `CleanupLocalImmediate(...)`, `Refresh(EPCGChangeType, bool)`.
- `SetIsPartitioned(bool)` for partitioned PCG in world partition flows; `bActivated` toggles component.
- `PCGGraph` assets are native `.uasset` assets created in editor; our kernel never writes them. Use masks/biome thresholds from `terrain_derived_masks.py` to guide PCG filter nodes or Landscape layer inputs.

## Water plugin

Plugin source under `Engine/Plugins/Experimental/Water/Source/{Runtime,Editor}`. Water bodies and rivers are native actors/assets (e.g., Water plugin spline/body actors exposed in the editor); water surface placement should follow hydrology accumulation/filled depressions. Check the installed plugin version's class list in the editor before scripting; do not assume specific class API names beyond what the project exposes. Water does not replace Landscape height data or collision.

## Geometry for cliffs, rocks and overhangs

- `Engine/Plugins/Runtime/GeometryScripting` supports validated rock/cliff mesh creation (`CreateNewStaticMeshAssetFromMesh`) and diagnostics via `geometry_mesh_inspect`.
- Use `ue-procedural-mesh-engineering` for cliff kit construction/booleans/bevels and `ue-computational-geometry-core` for watertight checks.
- Static Mesh actors/HISM/PCG instances place cliff meshes into the Landscape; material blending via vertex colors, Landscape layer samples or decals.

## Related plugins verified present

- `Engine/Plugins/Experimental/Landmass` — landscape/terrain shaping helpers and brush content.
- `Engine/Plugins/Experimental/PCG*` components (`PCG`, `PCGBiomeCore`, `PCGPrimitives`, etc. under `Engine/Plugins/PCG`).
- `Engine/Plugins/Runtime/GeometryScripting` — mesh creation/diagnostics.
- `Engine/Plugins/Runtime/ProceduralMeshComponent` — runtime simple meshes if needed.

## Material layer approach

1. Create `ULandscapeLayerInfoObject` assets for each layer name (`Bedrock`, `Shale`, `Sandstone`, `Alluvium`, `Scree`, `Snow`, etc.).
2. Build a Landscape material with `LandscapeLayerBlend`/layer sample nodes and weight inputs; assign to `ALandscapeProxy::LandscapeMaterial`.
3. Populate weight layers via import (`FLandscapeImportLayerInfo`) or paint in Landscape mode; verify layer names match between material, layer info assets and import data.
4. Use height/slope/accumulation masks from `terrain_derived_masks.py` as inputs to layer painting guides, PCG filters and material parameter logic; avoid runtime virtual texture or layer counts that exceed the 4 GB VRAM budget.
