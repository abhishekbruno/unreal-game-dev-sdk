# Author Geology, Analyze Hydrology and Import into Landscape

## 1. Define the landform and strata plan

Write a `templates/landscape-layer-plan.json` file first:

- Landform type, predominant rock types, strata units (name, hardness, thickness, material).
- River/lake policy: whether closed basins are lakes/playas or should be filled and drained.
- Layer thresholds (slope, accumulation, elevation) and target biome/foliage rules.
- Landscape tile/patch size and component/subsection configuration.

Units in the plan and kernel: **metres**. Native Unreal uses cm.

## 2. Build base heights and run erosion

1. Generate or sculpt base heights (uplift ridge, plateau, valley, basin) on a grid within kernel limits (`2..=257` per side, `<= 66,049` cells).
2. Run `terrain_erosion_simulate` hydraulic and thermal passes per the `ue-terrain-erosion-simulation` workflow. Keep the final eroded heights as a row-major array.
3. Do not add tiny noise after erosion unless intentional; erosion should define channels and slopes.

## 3. Run hydrology analysis

Call `terrain_hydrology_analyze` with `include_accumulation: true` and explicit `top_k`/`river_threshold`. Example on a 5x5 bowl (`templates/hydrology-request.json`):

```json
{"width":5,"height":5,"heights":[5,5,5,5,5, 5,5,5,5,5, 5,5,0,5,5, 5,5,5,5,5, 5,5,5,5,5], "include_accumulation":true, "top_k":3, "river_threshold":2}
```

Expected behavior: the center depression fills once; `top_accumulation` includes the center and downstream cells with the largest accumulation at the boundary; `filled_heights` shows the filled plateau. Inspect `top_accumulation` coordinates to place rivers/bridges.

Parameter decisions:
- `river_threshold`: examine `max_accumulation` and `top_accumulation`; set threshold so only intended main channels and tributaries are marked, not every flow path.
- If you want lakes, keep unfilled basins or lower their outlet only where a lake is intended; priority-flood always fills to spill elevation.
- Grids >257 cells per side: tile with overlap, run hydrology on each tile with consistent global height mapping, or use native Landscape water tools for whole-world planning. Keep tile borders consistent to avoid a river terminating at a seam.

## 4. Derive layer and PCG masks

Save the hydrology report and run:

```text
python studios/world-studio/skills/ue-geological-terrain-authoring/templates/terrain_derived_masks.py hydrology-report.json --out terrain-masks.json --cell-size 1.0 --river-threshold 16 --cliff-min-deg 32 --cliff-max-deg 55
```

Review `summary`, adjust thresholds until:
- `cliff` covers steep slopes and mesa edges, not valley floors.
- `alluvium` follows low-slope valley floors near high accumulation.
- `river` follows connected high-accumulation paths.
- `ridge` covers crests with low-to-moderate slope.

The masks JSON is planning/driving data only; it is not a native Landscape weight asset.

## 5. Import into native Unreal Landscape

1. Export heightmap as 16-bit PNG (`heightmap_png.py`) with fixed elevation mapping for tiles.
2. Create/open an operator-approved SDK-owned map; create a Landscape via Import. Match section size/subsection settings, set scale and Z. Use the `ALandscapeProxy::Import` signature in the native API reference if automating.
3. Create `ULandscapeLayerInfoObject` assets for plan layer names; build the Landscape material with layer blend nodes; assign `LandscapeMaterial`.
4. Paint/import layer weights guided by masks; keep active layer count low for 4 GB VRAM.
5. Place Water plugin rivers/lakes along river masks and filled basins; check water does not sit above adjacent banks.
6. Add PCG/Foliage scatter using masks and slope/elevation/water-distance filters; place cliff/overhang meshes where heightfield is insufficient.
7. Save, reopen, read back landscape bounds, components, layers and save evidence JSON.

## 6. Evidence package

- Base heights source hash, erosion request/response fingerprints, hydrology fingerprint (`filled_sha256`), derived mask summary.
- PNG mapping sidecar and PNG SHA-256.
- Landscape map/asset paths, dimensions, scale/Z, layer list, PCG graphs, water actors.
- Readback bounds/components/height range and any screenshot/stat logs.
- Explicitly state if only offline history was verified and live Landscape import was not run.
