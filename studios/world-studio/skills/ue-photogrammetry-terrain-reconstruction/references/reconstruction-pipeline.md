# Reconstruction pipeline reference

## Decision guide

| Source | Ground model | Surface/objects | Tooling (external/local) |
| --- | --- | --- | --- |
| Overlapping drone photos + GPS/GCP | SfM/MVS dense cloud -> ground classification -> DTM | Mesh/point cloud, textured buildings, orthophoto | OpenDroneMap (AGPL-3.0) or local SfM; split-merge for large sets |
| Aerial/mobile LiDAR | Ground-classified points -> DTM | Non-ground clusters -> buildings/trees; HAG raster | PDAL (BSD-3-Clause) + GDAL (MIT-style) |
| Single satellite DEM + imagery | DEM tile -> heightmap; imagery orthophoto | Limited; no fine relief | GDAL/offline; check licences/attribution |
| Existing textured photogrammetry mesh | Re-topo/simplify; sample ground or use mesh | Use as-is or decimate; Nanite/HLOD | Blender/DCC offline |

## OpenDroneMap (ODM) notes

- ODM is AGPL-3.0; use as external command-line tool if local licence policy permits; do not copy source into SDK. Docker/Windows/Linux installs are user-managed; no paid cloud processing (no ODM cloud/WebODM hosted service).
- Typical pipeline: project images + optional GCP file (`gcp_list.txt` with pixel coords + lat/lon/alt) -> `--fast-orthophoto` for quick; full `--dsm --dtm --pc-classify --pc-las --orthophoto-resolution 2` for terrain; `--split 100 --split-overlap 10 --merge all` for big datasets; `--max-concurrency` bounded for 16 GB RAM.
- Check outputs: `odm_orthophoto/odm_orthophoto.tif`, `odm_dem/dsm.tif`, `odm_dem/dtm.tif`, `odm_georeferencing/odm_georeferenced_model.laz`, `odm_texturing/`, `cameras.json`, `shots.geojson`, processing log.
- Validate GCP residuals in report (`odm_report/`); deny cloud/upload options; disable GPU if unavailable (integrated/laptop GPU/CUDA setup uncertain).

## PDAL (BSD-3-Clause) pipeline notes

- Pipeline JSON array: `readers.las` -> optional `filters.range`/`filters.outlier`/`filters.assign` -> `filters.smrf` or `filters.pmf` (ground classification, sets Classification=2) -> optional `filters.hag_nn` (height above ground, requires ground) or `filters.litree` (tree segmentation cluster IDs + HAG via `filters.hag_delaunay`/`hag_nn`) -> `writers.gdal` (DTM from Classification=2 using `filter`/`where` expression) and/or `writers.las`.
- SMRF parameters: `cell` (grid cell size, e.g., 1-5 m), `slope`, `window` (e.g., 5-20 m), `threshold`, `scalar` (e.g., `Classification`/`Z`), `returns` (`last,only`). Tune for vegetation and terrain relief; inspect ground points on slopes/under canopy.
- `filters.litree`: `cluster_id`, `min_points`; provides tree clusters for canopy/individual tree analysis (see PDAL docs); use `filters.hag_nn` or `hag_delaunay` for HAG before/after.
- GDAL writers: output resolution, `data_type` (`float32`), `nodata`, `bounds`, `window_size`; then offline normalize to 16-bit PNG for Unreal Landscape with recorded scale/min-max. Water/no-data handling: `where`/filters; no-data holes should be interpolated carefully or masked.

## DTM vs DSM / HAG

- DTM (bare earth) for terrain/collision/hydrology; DSM (top surface) for structure/tree heights. `HAG = Z - DTM(x, y)` (interpolate DTM at point). Buildings and trees appear in DSM but not DTM.
- Trees: segment with `filters.litree` or simple raster maxima/region growing; estimate height/crown radius for PCG/instancing; do not bake tree geometry into terrain.
- Buildings: extract footprints (DSM threshold + region growing/vectorization), height = DSM - DTM; simplify to rectangles/polygons for Unreal meshes.

## Unreal Landscape import math

- `ALandscape` heightmap import expects 16-bit grayscale values mapped to Z scale; height range = max-min known from source; keep vertical scale documented. Landscape component size 63/127 quads; total verts must satisfy `component_quads * component_count + 1`; pick 505/1009/2017/4033 across tiles; avoid non-power-of-two vertex counts.
- Landscape location/scale: recommend XY scale 100 (1 m per quad at 1 m spacing), Z scale such that height range maps correctly. Verify actual height/slope against source; if re-origining, transform grid coordinates with `ue-geospatial-world-integration`.
