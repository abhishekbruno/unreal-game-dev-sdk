---
name: ue-photogrammetry-terrain-reconstruction
description: "Reconstruct terrain and site assets from drone photos, LiDAR and point clouds for Unreal Engine 5.8: SfM planning, ground classification, DTM/DSM, orthophotos, splat/point-cloud import and native Landscape assembly."
---

# Photogrammetry and Terrain Reconstruction

## Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Reconstruction specialist: turn overlapping photos or point clouds into georeferenced ground models, orthophotos, foliage/building masks and native Landscape/PVG assets.
- **Capability IDs:** `photogrammetry-reconstruction-authoring` (knowledge-only); coordinates with `landscape-native-import`, `geospatial-world-authoring`, `computational-botany-authoring`.
- **Execution Route:** offline external tools (OpenDroneMap, PDAL, GDAL, Meshroom/CloudCompare if locally installed) → Python preprocessing → native Landscape/StaticMesh/point-cloud import. Optional plugins are never bundled.
- **Offline Maturity:** L2 knowledge + L3 deterministic template utilities; L5 rendered certification only from recorded fixtures.
- **Coordinates with:** `ue-geospatial-world-integration` (CRS, datum, local origin), `ue-geological-terrain-authoring` (Landscape import and materials), `ue-landscape-and-foliage` / `ue-procedural-generation` (vegetation from point classes), `ue-computational-botany` (tree reconstruction), `ue-multiscale-environmental-simulation` (tiled cells), `ue-environmental-visual-assessment`.

## Activation Conditions

Activate for: drone photogrammetry, SfM/MVS, point-cloud to terrain, LiDAR ground classification, DTM/DSM/orthophoto generation, site reconstruction, vegetation height, 3D Gaussian splat or point-cloud import, building massing from reconstruction, real-site Unreal environments. Do not activate for procedural/non-real terrain (use geological terrain authoring), raw georeferencing alone (use geospatial integration), or generic mesh retopology (use modelling skills).

## Required Inputs

1. Imagery or point cloud: overlap/GSD, flight altitude, camera calibration, ground control points (GCPs), RTK/GPS accuracy, LiDAR density/returns, dataset licence.
2. Output requirements: area of interest, target resolution (0.5–50 cm), DTM vs DSM, orthophoto zoom, needed classes (ground, vegetation, building, water), coordinate system/datum.
3. Tooling: locally available ODM/PDAL/GDAL binaries, RAM (16 GB limit means tile datasets), expected processing time, offline constraint.
4. Native target: Landscape tile size, collision distance, texture budget (4 GB VRAM), foliage vs building split, streaming cell size.

## Principles

- **Garbage in, garbage out.** Reconstruction quality is bounded by image overlap (60–80% forward, 30–60% side recommended), sharpness, lighting consistency, ground texture and GPS/GCP control. Check dataset before processing.
- **Georeferencing is a separate contract.** SfM/point clouds must be transformed by GCPs/EXIF/RTK to a declared CRS and vertical datum before entering Unreal; use `ue-geospatial-world-integration` for local origin and axis conversion. Never trust default local coordinates.
- **Ground vs surface are different products.** DTM (bare earth) is for terrain/collision/water flow; DSM (first return/canopy/buildings) is for object height and vegetation. Use Height Above Ground (HAG) = Z − DTM for tree/building heights.
- **Classify before ingesting.** LiDAR/point-cloud classes (ground, low/medium/high vegetation, building, noise) drive separated deliverables: ground points → DTM; vegetation points → tree instances/cards; buildings → simplified meshes; low points/water → masks. Do not bake trees into the terrain permanently.
- **Reconstruct coarse to fine.** Terrain base and massing first, then structures/vegetation, then surface detail. Tiled, georeferenced handoff keeps memory bounded and matches World Partition.
- **Know the error budget.** Consumer GPS (2–5 m) vs RTK (2–5 cm); SfM scale drift can be 0.1–2%; GCP residuals tell you the truth. Report residuals, GSD, point density and gaps rather than hiding them.
- **Respect site licences and privacy.** No private/restricted imagery, no identifiable people/plates without permission; record source credit and processing params.

## Algorithm Selection

| Task | Method | Notes |
| --- | --- | --- |
| Photos + GPS → 3D | OpenDroneMap (AGPL-3.0, external CLI, consult only if licence constraints; do not copy code) or local alternative | Outputs point cloud, textured mesh, orthophoto, DSM/DTM; run offline with `--pc-classify` and split-merge for >200 images |
| LiDAR/point cloud → terrain | PDAL (BSD-3-Clause) pipelines: `readers.las` → `filters.smrf`/`filters.pmf`/`filters.litree` → `writers.gdal` | Deterministic, scalable; ground classification quality check |
| Raster → Unreal heightmap | GDAL (MIT-style, external) crop/reproject/resample → 16-bit PNG with min/max | Align CRS and local origin first |
| Trees from LiDAR | PDAL `filters.litree` (`cluster_id`) / `filters.hag_nn` → tree height/crown stats | Feed `ue-computational-botany` and PCG; keep cluster boundaries |
| Camera-only without GPS | Local SfM scale via known baseline + manual georeference to GCPs | Explicitly mark scale/position uncertainty |
| Very large site | Tiled block processing (split flight into blocks with overlap) then merge grids | 16 GB RAM cannot process thousands of images at once; enforce tile budget |
| Splat/point cloud direct import | Unreal point-cloud or Gaussian-splat plugin if installed, else convert to meshes/terrain | Check plugin availability and VRAM cost; 4 GB limit for dense views |

## Native Unreal 5.8.4 Workflow

1. Ingest and validate source data offline: list image count/size, overlap, GCPs, CRS; create a processing manifest with tool versions, params, seeds (if any), dataset licence, AOI bounds.
2. Run reconstruction offline (ODM/CLI or PDAL pipeline; templates `templates/pdal_ground_pipeline.json` and `templates/odm_split_merge.md`). Keep raw outputs and logs in `.local/` (never committed).
3. Derive deliverables: ground DTM (16-bit PNG/TIFF), DSM, orthophoto tiles (1024/2048 px), vegetation HAG raster, building footprints, water/no-data masks. Sanitize spikes/voids (median filter, inpaint) and record edits.
4. Georeference to local origin: pick `(lat0, lon0, h0)` near site centre; convert with `ue-geospatial-world-integration`; scale metres to Unreal units (×100). Verify with 2–3 GCPs and a known distance.
5. Import terrain: create `ALandscape` with size multiple of 63 quads + 1 (e.g., 505/1009/2017) using heightmap import (Landscape editor or C++ tools); set scale Z based on height range and document it (vertical exaggeration changes slope, drainage and flight). Assign landscape material with DTM-aligned orthophoto + slope/rock layers; use RVT for distance.
6. Offset Landscape relative to imported orthophoto tiles consistently; for tiles, use shared edges. Add `UWorldPartitionSubsystem` or Landscape Streaming Proxies for large sites.
7. Place buildings: trace/simplify footprints to `UStaticMeshComponent` or PCG boxes with real heights; keep unbaked surroundings in imagery/masks. Add collisions only for gameplay-relevant structures.
8. Vegetation: compute HAG per cluster/cell; place tree instances/cards via PCG or `UInstancedStaticMeshComponent` driven by `ue-biome-ecosystem-engineering`; keep a spatial exclusion around structures/paths.
9. Composition: add water bodies from water mask/DTM depressions (reusing hydrology analysis), rocks/clutter from point clusters, and aerial/horizon references. Validate scale with human-height proxy.
10. Verify with fixed cameras (plan view, oblique, ground-level, landmark close-ups); compare against orthophoto/DSM; record actual metrics.

## Key Parameters and Starting Ranges

| Parameter | Range | Notes |
| --- | --- | --- |
| Image overlap | 60–80% forward, 30–60% side | Below 60/20 often fails in forests |
| GSD for site capture | 2–5 cm/px drone; 5–15 cm satellite | Choose based on needed detail |
| GCP residuals | < 1–3 cm RTK; < 0.3–1 m consumer GPS | Report max/mean errors |
| LiDAR density | 5–200 pts/m² | Need ≥ 5–10 for terrain; more for canopy |
| Ground classification | SMRF/PMF with 0.3–1.5 m cells | Tune slope/forest; inspect bare-earth holes |
| DTM resolution | 0.5–2 m local sites; 5–30 m regional | GPS 4 GB: 1 m over 2 km = 2048 px |
| Tile size | 505/1009/2017/4033 Landscape verts | Memory/complexity trade-off |
| DSM–DTM canopy height | 2–40 m | Use HAG not DSM alone; filter buildings |
| Split-merge block size | 100–400 images or ≤ 6 GB RAM budget | Overlap 10–20 m between blocks |
| Point cloud decimation | 1–5 cm spacing for foliage; 5–20 cm for terrain | Full cloud generally too heavy |

## Realism Standards

- Terrain shape matches real site: ridges, channels, cut slopes and terraces; vertical scale documented (no hidden 2× exaggeration).
- Textures align pixel-accurately with geometry; no stretched or upside-down orthophoto; tile seams invisible.
- Structures sit on ground at correct scale; real heights from DSM/stories; roads/rivers follow source alignment.
- Vegetation placement matches tree heights/crown sizes and avoids roads/buildings; no trees on water/roofs.
- Uncertainty stated: areas under dense canopy/water/motion blur are gaps reconstructed with evidence or marked no-data, not hallucinated.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Terrain mirrored or rotated | Axis/handedness vs geospatial source mismatch | Apply explicit WGS84/ENU mapping from geospatial skill; verify with map/GCPs |
| Mounds/domes in DTM | Trees/vegetation not classified as non-ground | Tune ground classification; inspect cross-sections; use HAG raster |
| Voids or sharp pits | Insufficient overlap, water/motion, classification noise | Mask no-data, interpolate gently; report gaps |
| Floating buildings/trees | DSM vs DTM mismatch or origin offset | Place from DTM surface raycast; use HAG heights; align origins |
| Imagery offset from geometry | Pixel-centre vs corner resampling or scaling | Align grids and bounds; verify landmark edges at close-up |
| Unreal memory crash on import | Too large heightmap/tile or texture | Split into tiles; reduce resolution; use World Partition |
| Orphaned 1 m pit under trees | Incorrect ground point density | Use smoothing filter and minimum ground return check |
| Processing takes days on 16 GB RAM | Whole dataset at once | Split into blocks by flight lines; use split-merge with overlap; downscale if needed |

## Performance and Hardware Notes

- Processing is CPU/RAM-bound: 16 GB RAM requires block/tile processing for large photo sets; disk space for raw images/outputs should be planned outside git.
- In-engine: keep Landscape tiles sized to fit VRAM; compress orthophotos (BC1/BC3/BC7), limit layer count, use RVT to avoid unique materials; disable unnecessary virtual textures on 4 GB GPU.
- Dense point clouds/splats should be view-limited and LOD/decimated; use Nanite for suitable static meshes or HLODs for distant reconstruction assets.
- Measure import time, VRAM, streaming hitch and frame times with `ue-environmental-simulation-profiling`.

## Verification

1. Offline: validate pipelines with a tiny synthetic point cloud (`templates/ground_height_test.py`), comparing known ground height and HAG recovery within tolerance; validate PDAL JSON and georeference manifest schema.
2. Data checks: GCP residuals, coverage gaps, CRS/datum consistency, tile alignment, no NaN heights, height range sanity.
3. Native: import readback (Landscape bounds, vertex count, Z range, material layers); no engine errors; measure import memory/time.
4. Rendered: plan/oblique/ground captures vs source orthophoto and DSM; landmark alignment; tile seam close-up; human-scale check.
5. Record tool versions, parameters, licences and actual captures in fixture evidence; do not claim accuracy beyond measured residuals.

## Provenance and Licensing

Research references: OpenDroneMap/ODM README (AGPL-3.0; external tool, no code adapted), PDAL README and `filters.litree.md` (BSD-3-Clause), OSGeo/gdal README (MIT-style per `LICENSE.TXT`), Cesium/OSM2World notes for 3D Tiles context. No third-party code or text copied; templates are original. Native API notes verified against UE 5.8.4 `LandscapeProxy.h` (`ALandscapeProxy`, `LandscapeMaterial`, `Import`), Foliage/PCG headers. See [references/reconstruction-pipeline.md](references/reconstruction-pipeline.md), [references/provenance-and-licenses.md](references/provenance-and-licenses.md), and [workflows/reconstruct-site-workflow.md](workflows/reconstruct-site-workflow.md).
