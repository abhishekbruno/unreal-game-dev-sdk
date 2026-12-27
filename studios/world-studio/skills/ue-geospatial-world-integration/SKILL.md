---
name: ue-geospatial-world-integration
description: "Integrate geospatial data into Unreal Engine 5.8: CRS/EPSG and vertical datum handling, WGS84 to local ENU conversion, georeferenced terrain/imagery import, OSM and 3D Tiles pipelines, and tiled world streaming at real-world scale."
---

# Geospatial World Integration

## Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Geospatial specialist: coordinate reference systems, datum/height transforms, local-origin placement, georeferenced raster/vector/terrain ingestion and real-world-scale world assembly.
- **Capability IDs:** `geospatial-world-authoring` (knowledge-only); coordinates with `landscape-native-import`, `biome-ecosystem-native-authoring`, `photogrammetry-reconstruction-authoring`.
- **Execution Route:** offline Python/GDAL/PDAL preprocessing (`UNREAL_PYTHON`/external tools) → native Landscape/World Partition/StaticMesh; optional Cesium for Unreal plugin (Apache-2.0).
- **Offline Maturity:** L2 knowledge + L3 coordinate script (`scripts/wgs84_enu.py`); L5 rendered georeferenced fixture only from recorded evidence.
- **Coordinates with:** `ue-photogrammetry-terrain-reconstruction` (drone/LiDAR → terrain), `ue-geological-terrain-authoring` (native Landscape import), `ue-multiscale-environmental-simulation` (tiling/streaming), `ue-environmental-data-assimilation` (gridded weather on the same CRS), `ue-biome-ecosystem-engineering` (land-cover masks), `ue-environmental-visual-assessment`.

## Activation Conditions

Activate for: importing geographic terrain, real-world map sites, georeferenced heightmaps/orthophotos, WGS84/UTM/EPSG transforms, OSM/3D Tiles/OSM2World, tiled landscapes, local origin placement, datum/geoid offsets, Cesium for Unreal setups, scale and north alignment. Do not activate for generic heightmap terrain sculpting (use `ue-geological-terrain-authoring`), drone photogrammetry reconstruction (use `ue-photogrammetry-terrain-reconstruction`), or weather grid assimilation (use `ue-environmental-data-assimilation`).

## Required Inputs

1. Source data: format (GeoTIFF, DEM, LAS/LAZ, GeoJSON/OSM, 3D Tiles, imagery tiles), resolution/GSD, CRS/EPSG, vertical datum, tile scheme and zoom levels, coverage/AOI.
2. Target: origin latitude/longitude (WGS84), desired local axes/north rotation, height clipping range, area size, engine scale (UE units = cm).
3. Licences/attribution for every dataset and service (local/offline data preferred; no paid cloud tiles during the zero-cost mission).
4. Budget: tiled landscape resolution, texture budget for 4 GB VRAM, streaming cell size, collision range.

## Principles

- **Never place actors at raw lat/lon values.** Choose a project origin `(lat0, lon0, h0)` and convert all data to a local tangent/ENU frame: convert WGS84 geodetic → ECEF, then ECEF → local ENU at origin. Unreal local coordinates = metres × 100 (cm), with East = +X, North = +Y (or an explicitly rotated heading), Up = +Z.
- **Precision requires recentring.** Large-world coordinates in `float` lose precision far from origin. Keep the playable area near local origin; for globe-scale/3D Tiles streaming use the Cesium plugin's own double-based coordinates rather than hand-rolled actor positions.
- **CRS transforms are not guesses.** WGS84 ↔ local ENU is a well-defined ECEF rotation (implemented in `scripts/wgs84_enu.py`). Projected CRS (UTM, Web Mercator, state plane) require proper projection formulas/libraries (GDAL/PROJ offline). Do not approximate UTM with a scale factor; reproject data offline and record the source EPSG in metadata.
- **Know your datum.** Geodetic heights (ellipsoid) differ from orthometric/mean-sea-level heights by the geoid undulation (e.g., EGM96/EGM2008, tens of metres in places). Mixing them floats or sinks terrain. Record `source_crs`, `vertical_datum`, and `height_offset_m` explicitly.
- **North and handedness.** Geospatial data is usually right-handed (X east, Y north, Z up); Unreal is left-handed with X/Y mapped per convention and 1 unit = 1 cm. Mirroring or axis swaps produce mirrored roads/text and wrong sun/shadow orientation. Fix with explicit mapping and verify a known landmark/distances.
- **Tiles need shared edges.** Terrain heightmap tiles must overlap/share boundary samples to avoid cracks; imagery must align pixel-centre-accurately with height samples. Use consistent origin grids and no per-tile re-origining.
- **Respect real-world scale and legal terms.** 1:1 scale matters for physics, bullets, vehicles and weather. Record licences/attributions per dataset; never use paid cloud tiles or services.

## Algorithm Selection

| Need | Method | Notes |
| --- | --- | --- |
| Local site from lat/lon and small DEM/imagery | Offline WGS84→ENU script + native Landscape import | Simple, precise, fully offline; best for bounded playable areas |
| Country/global streaming with 3D Tiles or terrain | Cesium for Unreal plugin (`CesiumGS/cesium-unreal`, Apache-2.0) with self-hosted/local or user-supplied data | Optional plugin; Cesium ion is a commercial service and is not required/used |
| Source projected data (UTM, etc.) | Reproject offline using GDAL/PROJ (if locally available) to WGS84 or local grid | Record EPSG codes; validate against control points |
| OSM buildings/roads | OSM2World (MIT) → glTF/3D Tiles or offline vector extraction | Check ODbL attribution for OSM data itself |
| LiDAR-derived terrain | PDAL (BSD-3) ground classification → DTM raster → Landscape | See photogrammetry skill |
| Tiled large terrain | Multiple Landscape tiles or World Partition + streaming | Overlap/edges, HLOD, streaming source |

## Native Unreal 5.8.4 Workflow

1. Inventory source datasets and licences; record CRS, vertical datum, resolution, tile scheme and attribution in a georeference manifest (`schemas/georeference.schema.json`).
2. Choose the origin `(lat0, lon0, h0)` near the playable centre. Use `scripts/wgs84_enu.py` to convert control points and dataset bounds into local metres; verify with a second geodesic/haversine distance check.
3. Offline preprocess: tile/crop to AOI, reproject/normalize to the local grid, export 16-bit PNG heightmaps (with min/max metadata) plus aligned orthophoto tiles (power-of-two 1024/2048), land-cover masks and building/road vectors. Store source metadata alongside outputs (not in tracked repo; keep in `.local/`).
4. Native import: create `ALandscape`/Landscape tiles from heightmaps using Landscape import (or C++ `ALandscapeProxy` import/flush APIs); assign landscape material with layers driven by masks; import imagery and set up RVT or distance-blended textures for 4 GB VRAM.
5. Place optional vector/buildings via `UStaticMeshComponent`/`UInstancedStaticMeshComponent` or PCG; align to terrain with raycasts/height sampling; set Nanite/HLOD/collision policies by distance.
6. World assembly: configure World Partition cells/streaming sources (`UWorldPartitionSubsystem`, streaming source component) for large areas; HLOD/LOD for distant terrain and cities; keep texture streaming pool within the 4 GB VRAM budget.
7. Lighting/atmosphere: if the site is real, sun azimuth/elevation should match latitude/date/time via `ue-atmospheric-scattering`/`ue-dynamic-weather`; terrain normals and scale determine erosion realism.
8. Verification captures: known landmark alignment, road/river continuity across tile seams, distance measurement vs geodesic, north/sun direction, aerial overview.

## Key Parameters and Starting Ranges

| Parameter | Typical value | Notes |
| --- | --- | --- |
| WGS84 ellipsoid | a = 6,378,137 m; f = 1/298.257223563 | e² ≈ 0.00669437999 |
| UE scale | 1 m = 100 uu | Set Landscape scale 100 (XY) and 100 (Z) unless intentionally exaggerated |
| Height clip range | −500 to +4000 m (site-dependent) | Clip to local min/max; document vertical datum offset |
| Landscape component quads | 63×63 or 127×127 | Tiles 1009/2017/4033 verts or 505/1009/2017/4033; pick for memory |
| Terrain resolution | 1–30 m per pixel (site dependent) | 1 m over 4 km = 4096 px; tile accordingly |
| Imagery | 1024/2048 px tiles, 0.25–4 m/px | Compress; stream; 4 GB budget |
| Local origin | Near playable centre | Re-origin if travelling > ~10–20 km |
| Streaming cell | 256–512 m (gameplay), 1–4 km (overview) | Use World Partition; HLODs |

## Realism Standards

- Terrain, imagery, water and structures share one georeference: roads sit on the ground, rivers in valleys, buildings on terrain; no shearing or drifting across tiles.
- Vertical offsets are documented and consistent: sea level in the scene uses the declared datum/geoid correction, snow line/elevation-based biomes follow real elevation.
- Scale is 1:1: a vehicle drives a measured kilometre in a kilometre, characters fit doors; sun direction matches latitude/time.
- Map boundaries are clipped cleanly (no stretched edge texels, holes hidden by fog/cliffs, Out-of-bounds handled).
- Attribution/licence metadata recorded for every dataset.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Terrain jitter far from origin | Float precision from large raw coordinates | Recenter local origin; use local ENU; double precision offline |
| Site floats/sinks by tens of metres | Ellipsoid vs geoid or wrong height offset | Use orthometric heights or apply documented geoid offset |
| Mirrored map / wrong sun direction | Axis swap/handedness error | Define East=+X, North=+Y, rotate explicitly; verify landmark & sun |
| Cracks between terrain tiles | Independent grids/compression | Share edge samples, match resolution/tile grid, overlap |
| Imagery misaligned with heights | Pixel-centre vs corner convention, DEM sample offset | Align half-pixel convention; check with visible road/river |
| 4 GB VRAM overflow | Too many 4K textures/unique materials | Downsample/tile; virtual textures/streaming; limit landscape layers |
| UTM coordinates look wrong | Hand-rolled projection | Reproject via GDAL/PROJ offline; record EPSG and validate control points |
| Legal takedown risk | Unlicensed tiles/imagery | Track attribution/licence per dataset; use open-licensed/local data |

## Performance and Hardware Notes

- Prefer tiled Landscape/World Partition over one huge Landscape; tile sizes that fit GPU/CPU memory and stream predictably.
- Compress imagery (BC1/BC3/BC7 as appropriate), avoid unique material instances per tile, limit landscape layer count per component; use RVT to composite layers.
- Cap landscape tessellation; keep HLODs for distant terrain; collision only near gameplay; cull small vector props by distance.
- Verify streaming hitches, VRAM headroom and frame time at 720p/1080p on the RTX 2050 via `ue-environmental-simulation-profiling`.

## Verification

1. Offline: run `scripts/wgs84_enu.py` self-test (round-trip, known reference point, haversine distance) and schema validation of the georeference manifest.
2. Coordinate check: convert 3+ known landmarks with independent means (e.g., geodesic distance) and compare to placed actors within tolerance (< 1 m local for small sites; document for large).
3. Native: landscape/imagery import readback of tile dimensions, bounds, layer weights; no import errors.
4. Rendered: aerial overview, horizon/landmark alignment, seam close-ups, sun/shadow vs expected azimuth; compare against source map.
5. Performance: streaming/VRAM measurement during travel across tile boundaries.

## Provenance and Licensing

Research references: CesiumGS/cesium-unreal (Apache-2.0; plugin option, Cesium ion optional commercial not used), tordanik/OSM2World (MIT; OSM data requires ODbL attribution), OSGeo/gdal (MIT-style licence from `LICENSE.TXT`; optional external tool, not bundled), PDAL/PDAL (BSD-3-Clause from `LICENSE.txt`; optional external tool), OpenDroneMap/ODM (AGPL-3.0; consult only). No third-party code copied. Original script `scripts/wgs84_enu.py` uses published WGS84 constants. See [references/geospatial-coordinate-systems.md](references/geospatial-coordinate-systems.md), [references/native-geospatial-unreal.md](references/native-geospatial-unreal.md), [references/provenance-and-licenses.md](references/provenance-and-licenses.md), and [workflows/import-georeferenced-terrain.md](workflows/import-georeferenced-terrain.md).
