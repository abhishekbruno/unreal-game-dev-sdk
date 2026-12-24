# Geology, Hydrology and Material Layer Standards

## Geological plausibility checklist

- **Story first:** write one sentence for the landform (for example "folded sandstone plateau incised by a south-draining river, with cliff caprock and alluvial valley floor").
- **Strata thickness and competence:** alternate hard caprock/limestone with softer shale/sandstone; hard layers form cliffs/ledges, soft layers form slopes and benches.
- **Tilt/fold:** add a gentle spatial gradient to layer elevation (dipping beds) plus low-frequency warp; avoid perfectly horizontal contour stripes.
- **Erosion reveals structure:** run hydraulic erosion after defining relief, then thermal relaxation; strata should outcrop on steep slopes and channels.
- **Scale:** cliffs 5-80 m depending on biome; river valleys width 20-500+ m; don't mix alpine cliff heights with miniature hills unless stylized.
- **Biome zones:** tie vegetation to elevation lapse, slope, moisture/accumulation, aspect and distance to water.

## Hydrology interpretation and thresholds

- Units: cell index row-major; accumulation is number of cells draining through a cell (including itself). `max_accumulation` can approach `width*height` for a basin draining through one outlet.
- `river_threshold` depends on grid resolution and desired river density. For a 257x257 patch, thresholds around 50-500 cells often give main channels; for small 9x9 test grids use 2-10. Always inspect `top_accumulation` and adjust.
- `depression_filled_cells` counts interior cells raised by priority-flood; `mean_fill_depth` averages only over filled cells. A large `max_fill_depth` may mean an unintended deep pit or a closed basin being turned into a lake/plain.
- `boundary_outlets` is always the boundary cell count (`2w + 2h - 4`); it is not a count of separate rivers. Use `top_accumulation` and thresholded accumulation to design water bodies.
- Re-run hydrology after any erosion pass or height edit; always save `filled_sha256` to correlate heightfield and masks.

## Derived mask recipe (starting thresholds)

`templates/terrain_derived_masks.py` computes weights in `0..1` (or raw values) from a hydrology report:

| Mask | Heuristic | Typical use |
| --- | --- | --- |
| `slope_deg` | `atan(max(|dz/dx|, |dz/dy|))` with central differences and `cell_size` | Layer/PCG filtering, cliff/erosion shading |
| `cliff` | smoothstep from 28-45 degrees | Rock/cliff layer, no vegetation, cliff mesh placement |
| `alluvium` | low slope (0-10 deg) + accumulation >= threshold + moderate-to-low elevation | Valley floor soil, farmland, settlement suitability |
| `river` | accumulation >= `river_threshold` | Water spline/lake, riverbed material, no trees/roads |
| `ridge` | top 15% elevation + slope below cliff threshold + local curvature crest proxy | Rock outcrops, wind/snow, viewpoints |
| `sediment_fan` | moderate slope at valley mouth where accumulation rises sharply | Fan deposits, gravel bars |

These are starting masks, not physical simulations. Tune threshold values per biome and inspect overlay in engine before importing/painting. Keep the JSON plan in source control so layer decisions are reproducible.

## Landscape layer plan guidance

- Limit simultaneous active blend layers per landscape material; combine strata units via material functions and expose 3-5 weighted layers to Landscape.
- Layer names must match `ULandscapeLayerInfoObject` asset names, material layer names and import metadata.
- Layer weight maps at landscape resolution are additional texture memory; on RTX 2050 4 GB prefer 2-3 dominant biome layers plus material blend contrasts over 8+ full-res layers.
- World-space strata can be driven in material by elevation/slope/curvature mixed with landscape layer weights; this reduces weight-map memory and keeps bands crisp on cliffs.
- Cliff meshes use the same material palette or vertex-color driven layers; blend bases with decals/alpha or burial.

## Native Landscape import checklist

1. Heightfield PNG is 16-bit grayscale, dimensions valid for project component size; mapping sidecar records metres range.
2. Landscape actor scale/location set so 1 unit of height corresponds to expected cm; import a small test patch and read back bounds.
3. Material + layers assigned before mass weight painting; names consistent.
4. Collision: Landscape collision generated natively; verify simple collision complexity settings for performance.
5. Water placement matches filled depressions and high accumulation paths; no water floating above terrain.
6. PCG/Foliage density and culling tuned; test on 4 GB VRAM target with editor closed or stats baseline.

## Realism pitfalls

- Uniform noise terrain reads artificial; combine structured landform shapes with erosion and hydrological routing.
- Perfectly parallel strata or contour stripes look painted; add dip, warp, erosion breakup and material variation.
- Rivers should flow downhill along filled heights and connect toward outlets; don't paint rivers across ridges from accumulation alone at low thresholds.
- Add transition zones (scree/talus aprons, alluvial fans, bank vegetation, wet rocks) instead of hard biome boundaries.
- Overhangs, arches and caves require meshes, not heightfield tricks.
