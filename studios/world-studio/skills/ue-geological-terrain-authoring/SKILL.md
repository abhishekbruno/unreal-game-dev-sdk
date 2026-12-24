---
name: ue-geological-terrain-authoring
description: "Design plausible geological landforms, derive drainage and material-layer masks with deterministic hydrology analysis, and import the result into native Unreal Landscape, material layers, Water and PCG workflows."
---

# UE Geological Terrain Authoring

## Antigravity & SDK Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Owns the landform-to-Landscape pipeline: geological layering, depression filling, D8 drainage/accumulation, derived material-layer masks, native Landscape import, Landscape material layer blending, Water rivers/lakes, PCG scatter and streaming budgets.
- **Associated Capability IDs:** `terrain-hydrology-analyze` (executable Rust tool), `landscape-native-import` (knowledge-only native import recipe), `terrain-erosion-simulate` (upstream shaping, see `ue-terrain-erosion-simulation`)
- **Execution Route:** `RUST_NATIVE` for hydrology; `UNREAL_CPP` / Editor Landscape + PCG + Water for native asset creation and world building.
- **Primary MCP Tools:** `terrain_hydrology_analyze`; upstream `terrain_erosion_simulate`; mesh side `geometry_mesh_inspect`
- **Offline Maturity:** L2 actionable knowledge + L3 executable kernel + L4 offline verification. L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-terrain-erosion-simulation` (hydraulic/thermal shaping), `ue-procedural-generation` (native landscape/foliage and PCG), `ue-environment-realism` (biome realism), `ue-environment-storytelling` (landform intent), `ue-world-level-streaming` (World Partition/streaming), `ue-surface-imperfections` (materials/decals), `blender-geometry-nodes` (cliff/rock kit alternative), `ue-computational-geometry-core` (rock/cliff mesh validation).

## When To Activate

Activate for geology, strata, rock layers, watershed, drainage, river network, flow accumulation, depression filling, priority-flood, heightmap/heightfield import, Landscape material layers, terrain layer masks, cliffs/scree/alluvium, biome placement by slope/height/water, or building a native Unreal Landscape from a generated heightmap.

## Decision Guide: Rust Kernel vs Native Unreal

| Need | Use | Why |
| --- | --- | --- |
| Deterministic depression fill, flow direction, accumulation, river cells, ranking hotspots | `terrain_hydrology_analyze` | Repeatable offline base for water/mask planning; returns fingerprint and filled heights |
| Heightmap -> native Landscape asset with editable layers, collision, streaming | Unreal Landscape Import (`ALandscapeProxy::Import` or Landscape import UI) | Only native Landscape owns Landscape components, collision, materials, layers |
| Interactive paint/erosion/sculpt on an existing Landscape | Landscape Editor Mode tools | Undoable editor operations; see `ue-terrain-erosion-simulation` |
| Slope/height/water-driven material blending | Landscape material + `LandscapeLayerInfoObject` weight layers | Native shader-driven layer blending; masks guide painting/import |
| Scatter trees, rocks, grass by slope/biome | PCG graph on `UPCGComponent` or Foliage mode | Native placement, culling, partitioning; kernel only supplies masks |
| Rivers, lakes, water bodies and underwater post-process | Water plugin / spline water bodies | Native water rendering/physics; kernel only predicts flow accumulation and channels |
| Overhangs, arches, caves, stratified cliff faces | Static/dynamic meshes or Geometry Script cliff kits | Landscape heightfield cannot represent overhangs; use meshes for 3D geology |
| Whole-world multi-tile landscape | Tile the heightmap and use World Partition/Level Streaming | Kernel cap is 66,049 cells; tiles keep each pass bounded |

**Units and ownership:** heights in kernel are **metres**, grid row-major; Unreal Landscape uses cm and asset/map packages. The kernel never writes `Content/`, `.umap`, or `.uasset` files. All Landscape/PCG/Water edits happen in an operator-approved SDK-owned project map.

## Geology Authoring Principles

1. **Macro landform first.** Decide tectonic story: mountain ridge + valley, coastal plain + sea cliffs, plateau cut by river canyon, basin with alluvial fans. Shape with broad low-frequency math/noise, then add ridges/terraces.
2. **Strata as elevation bands with tilt/fold.** Define 3-7 strata units (e.g., basement, shale, sandstone, limestone, caprock) as functions of elevation plus a spatial gradient offset and low-frequency warp. Hard caprock creates cliffs; soft layers create slopes/benches. Do not simply stripe by absolute Z without slope/erosion breakup.
3. **Erosion exposes structure.** Run hydraulic erosion on uplifts, then thermal relaxation; strata should appear naturally along channels/cliffs rather than as uniform contour bands.
4. **Hydrology organizes the scene.** Fill closed depressions only where lakes/playas are not intended; route drainage to outlets; use high-accumulation cells for streams, alluvium, bridges/fords and settlements.
5. **Cliffs and overhangs are meshes.** Heightfield cliffs are steep slopes; real overhangs/caves need rock/cliff meshes placed and blended with Landscape, using validated meshes (e.g., `geometry_mesh_inspect` for closed shells) and material blending.
6. **Biome masks.** Combine elevation bands, slope classes, flow accumulation, distance-to-water, aspect and noise into layer/PCG weights; keep thresholds explicit in a plan JSON.

## Hydrology Tool (`terrain_hydrology_analyze`)

Input JSON fields:

| Field | Default | Valid range / notes |
| --- | --- | --- |
| `width`, `height` | required | `2..=257` each; `width*height <= 66,049` |
| `heights` | required | finite metres, row-major `y*width+x` |
| `include_accumulation` | `false` | when true returns full `accumulation` cell array |
| `top_k` | `8` | `0..=64`; number of top accumulation cells returned (0 gives empty list) |
| `river_threshold` | `16` | `>= 1`; cells with accumulation `>= threshold` count as `river_cells` |

Algorithm summary:

1. **Priority-flood depression fill** seeded from all boundary cells (`boundary_outlets` in report = count of boundary seed cells = `2*width + 2*height - 4`, not the number of sinks). Each interior cell is raised to at least its lowest spill elevation; filled cells and depths are reported. `filled_sha256` hashes filled heights.
2. **D8 steepest-descent routing** on filled heights with `sqrt(2)` diagonal distance; on flats, receiver falls back to the priority-flood parent tree, so every non-boundary cell drains eventually to a boundary.
3. **Accumulation** starts at 1 per cell and propagates in reverse priority-flood pop order. `max_accumulation` is the largest drainage area in cells; `river_cells` counts cells `>= river_threshold`.
4. **Hotspots:** `top_accumulation` sorted by accumulation descending, then filled elevation descending, then cell index; each entry `{index, x, y, elevation, accumulation}`. `elevation` is the filled height (metres).

Report fields: `width`, `height`, `depression_filled_cells`, `max_fill_depth`, `mean_fill_depth`, `drainage_cells`, `boundary_outlets`, `max_accumulation`, `river_cells`, `top_accumulation`, `filled_sha256`, `filled_heights`, optional `accumulation`.

Use `include_accumulation: true` when deriving stream masks, alluvium masks, PCG river-distance fields or placing water splines. Use the returned `filled_heights` as the corrected heightfield for lake/plain areas; keep original heights if you intentionally want closed basins without filling.

## Native Unreal Pipeline

1. **Import heightfield:** 16-bit grayscale PNG from `heightmap_png.py` (in `ue-terrain-erosion-simulation`) -> Landscape Import UI, or an editor C++ fixture calling `ALandscapeProxy::Import`. Set location, scale and component/subsection settings matching the project; keep shared min/max mapping for tiles.
2. **Landscape material layers:** create `ULandscapeLayerInfoObject` entries for each strata/biome layer (for example `Bedrock`, `Shale`, `Sandstone`, `Alluvium`, `Scree`, `Snow`); author a Landscape material using landscape layer blend nodes; assign `ALandscapeProxy::LandscapeMaterial` (and optional `EditorSetLandscapeMaterial`). Layer weights can be painted or imported via `FLandscapeImportLayerInfo` in `Import`.
3. **Derived masks:** use `templates/terrain_derived_masks.py` with the hydrology report to generate slope/cliff/ridge/alluvium/river weights as JSON to guide layer painting, Landscape weight-map creation, PCG filters or material parameter masks.
4. **Water:** place Water plugin rivers/lakes along high-accumulation channels and filled depressions; use spline water bodies for rivers, lake bodies for filled basins; keep water surface at/below filled plateau and verify flow direction matches accumulation. Do not put water on every high-accumulation cell; pick connected channels above threshold.
5. **Scatter and props:** PCG graphs (`UPCGComponent::SetGraphLocal`, `GenerateLocal`) or Foliage mode scatter rocks on slope classes/scree, trees on suitable slope/height/moisture, grass in lowlands; exclude river channels, roads and steep cliffs. Place validated cliff/rock meshes on slopes where heightfield alone lacks silhouette/overhang detail.
6. **Streaming:** split into tiles aligned to World Partition / Landscape streaming; keep material layer count and PCG density within memory budgets. On RTX 2050 4 GB, cap grass instances/foliage density, use cull distances, prefer 2-3 dominant layers per region.

Exact API names and headers: [native landscape/material/PCG/water APIs](references/native-landscape-layer-and-pcg-api.md).

## Quality Gates

| Gate | Pass condition |
| --- | --- |
| Hydrology determinism | Same request -> same `filled_sha256`, `top_accumulation`, `river_cells` |
| Depression sanity | `depression_filled_cells` plausible; `max_fill_depth` not swallowing intentional mountains; inspect filled output |
| Drainage sanity | Drainage reaches boundary; `max_accumulation <= width*height`; river cells form connected downhill paths (spot-check top cells) |
| Layer coherence | Strata bands follow elevation + tilt/erosion; no uniform contour stripes; alluvium near rivers/low slopes, scree near cliffs |
| Native Landscape | Imported landscape dimensions, scale, layers, collision and material match plan; saved map readback matches expected bounds |
| Performance | Tile/patch sizes, layer count, PCG density and texture budgets fit 16 GB RAM / 4 GB VRAM target with headroom |

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Huge flat water-filled plains | Priority-flood fills every closed basin to spill elevation | Raise basin outlets or intentionally keep unfilled depressions; use original heights where lakes are intended |
| `river_cells` very high/low | `river_threshold` relative to grid size/accumulation | Typical threshold scales with grid resolution; compare `max_accumulation` and `top_accumulation` before picking |
| River networks disjoint or on ridges | Flow computed on unfilled/noisy heights, or tile boundaries mismatched | Run hydrology on filled heights from same pass; overlap tiles; ensure shared elevation mapping |
| `accumulation` missing in report | `include_accumulation` false | Re-run with `true` |
| Landscape import height too extreme | 16-bit mapping and Z scale mismatch | Match fixed `min/max` mapping and actor Z scale; verify a small test patch first |
| Strata look like painted contour stripes | No slope/warp breakup | Modulate bands with erosion, noise, slope and material blending; expose layers on cliffs |
| Overhangs/caves impossible | Heightfield has one height per XY | Add cliff/cave meshes; use Landscape only for base terrain |
| PCG scatters in rivers/cliffs | Masks not excluded/thresholds wrong | Use derived masks and PCG filter predicates; exclude accumulation above threshold and slope over limit |
| GPU memory spikes in editor | Too many layers, high-res density, foliage/PCG not culled | Reduce active layers, use landscape material quality switches, lower foliage density/cull distance, test on 4 GB target |

## References

- [Native Landscape, layer, PCG and Water API map](references/native-landscape-layer-and-pcg-api.md)
- [Geology, hydrology and material layer standards](references/geology-and-hydrology-standards.md)
- [Provenance and licenses](references/provenance-and-licenses.md)
- [Author geology, analyze hydrology and import workflow](workflows/author-geology-and-import-landscape.md)
- [Hydrology request template](templates/hydrology-request.json)
- [Landscape layer/PCG plan template](templates/landscape-layer-plan.json)
- [Derived mask generator template](templates/terrain_derived_masks.py)
- [Hydrology request schema](schemas/hydrology-request.schema.json)
