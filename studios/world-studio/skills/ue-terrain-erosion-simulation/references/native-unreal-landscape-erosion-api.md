# Native Unreal Landscape Erosion / Import API (UE 5.8.4)

Headers verified in the installed engine at `D:\UE_5.8\Engine`. Paths are relative to `Engine/Source/`.

## Landscape editor tools (interactive)

- Editor mode source: `Editor/LandscapeEditor/Private/LandscapeEdMode.h` and `LandscapeEditorCommands.h` define `InitializeTool_Erosion()`, `InitializeTool_HydraErosion()` and commands `ErosionTool`, `HydroErosionTool`. In the editor UI these are the Landscape mode **Erosion** and **Hydro Erosion** tools.
- Use these for artistic passes on an existing Landscape in an operator-approved level session. They are interactive, undoable, and bound to the loaded Landscape; they are not offline deterministic APIs.
- Landscape mode also exposes Sculpt/Smooth/Flatten/Ramp/Noise/Retopology style tools; check the installed editor for exact tool names before scripting.

## Native C++ import and heightmap APIs

Header: `Runtime/Landscape/Classes/LandscapeProxy.h`

```cpp
LANDSCAPE_API void Import(
    const FGuid& InGuid,
    int32 InMinX, int32 InMinY, int32 InMaxX, int32 InMaxY,
    int32 InNumSubsections, int32 InSubsectionSizeQuads,
    const TMap<FGuid, TArray<uint16>>& InImportHeightData,
    const TCHAR* const InHeightmapFileName,
    const TMap<FGuid, TArray<FLandscapeImportLayerInfo>>& InImportMaterialLayerInfos,
    ELandscapeImportAlphamapType InImportMaterialLayerType,
    const TArrayView<const struct FLandscapeLayer>& InImportLayers);
```

Also in `LandscapeProxy.h`:

- `bool LandscapeImportHeightmapFromRenderTarget(UTextureRenderTarget2D* InRenderTarget, bool InImportHeightFromRGChannel = false, int32 InEditLayerIndex = 0);` — import height from a render target (useful for runtime/editor procedural updates).
- `LANDSCAPE_API void EditorApplySpline(USplineComponent* InSplineComponent, float StartWidth, float EndWidth, float StartSideFalloff, float EndSideFalloff, float StartRoll, float EndRoll, int32 NumSubdivisions, bool bRaiseHeights, bool bLowerHeights, ULandscapeLayerInfoObject* PaintLayer, FName EditLayerName);` — flatten/raise terrain along a spline for roads/paths.
- `SetLandscapeMaterialTextureParameterValue`, `SetLandscapeMaterialScalarParameterValue`, `SetLandscapeMaterialVectorParameterValue` for landscape material parameters.
- `UpdateAllComponentMaterialInstances(...)` after material changes.
- Related types in the same header: `FLandscapeImportLayerInfo` (construction from `FLandscapeInfoLayerSettings`), `ELandscapeImportAlphamapType`.

## Landscape asset and components

- `Runtime/Landscape/Classes/Landscape.h`: `ALandscape` actor, edit layers and component helper methods (`SplitHeightmap`, `CalcComponentIndicesOverlap`, `CalcComponentIndicesNoOverlap`).
- `Runtime/Landscape/Classes/LandscapeComponent.h`, `LandscapeHeightfieldCollisionComponent.h`, `LandscapeStreamingProxy.h`, `LandscapeInfo.h`: component/collision/streaming data.
- `Runtime/Landscape/Classes/LandscapeLayerInfoObject.h`: layer metadata for material blending.
- `Runtime/Landscape/Classes/LandscapeBlueprintBrushBase.h` (landscape blueprint brushes): custom brushes can render height/weight layers during landscape edit-layer merges; verify availability in your project's engine configuration.

## Practical native import path

1. **Preferred editor path:** Landscape mode -> New/Import -> select 16-bit grayscale PNG heightmap; set location, rotation, scale, material and component/subsection settings (must match project Landscape settings). Save the map/landscape package.
2. **Automated C++ fixture path:** create/find an SDK-owned `ALandscapeProxy` in an isolated test map and call `Import` with height data quantized to `uint16` using the same mapping recorded by `heightmap_png.py`; supply subsection count/size consistent with the landscape's component setup. This is an editor-only mutation and requires operator approval.
3. **Live brush/update path:** use `LandscapeImportHeightmapFromRenderTarget` or Blueprint brushes to update an existing Landscape when the source is a render target or procedural layer. Always work on an SDK-owned duplicate/test landscape, never a user map.

## Scale and mapping

- Kernel heights are metres on a grid with `width x height` samples. Landscape vertices are quads with a configured section size and Z scale (cm). The 16-bit file stores normalized values `[0, 65535]`; record `min_height_m`, `max_height_m`, `mode` (`"fixed"` or `"normalize"`), and `pixel_values_per_meter`.
- `heightmap_png.py` defaults to `--normalize` (min/max of current heights map to 0/65535). Use `--min-height`/`--max-height` to lock elevation range across tiles so adjacent tiles keep a common scale. For Landscape Z scale, the effective height in cm at a 16-bit value `v` is `(v / 65535) * (max_height_m - min_height_m) * 100` plus the landscape actor's Z offset.
- To preserve real-world elevations across tiles, use a shared fixed min/max and matching Landscape Z scale; verify by reopening the landscape and sampling readback heights.

## What the kernel cannot do

- It cannot create, edit or save `ALandscape`, `.umap`, `.uasset`, Landscape weight layers, grass/foliage, water bodies or collision directly.
- It does not perform hydraulic flow routing during erosion (that is `terrain_hydrology_analyze`), nor texture/material blending (see `ue-geological-terrain-authoring` and `ue-environment-realism`).
