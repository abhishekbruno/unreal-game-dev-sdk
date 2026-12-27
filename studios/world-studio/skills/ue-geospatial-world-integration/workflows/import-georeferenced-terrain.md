# Import georeferenced terrain workflow

1. **Data inventory**: list all datasets (DEM, orthophoto, vector/OSM, LiDAR, 3D Tiles) with CRS/EPSG, vertical datum, resolution, extent, licence/attribution, file paths. Record in `schemas/georeference.schema.json`.
2. **Choose origin**: pick `(lat0, lon0, h0)` near the playable centre; decide north/rotation and axis mapping (default East=+X, North=+Y, Up=+Z, 1 m = 100 uu). Test with `python scripts/wgs84_enu.py --self-test`.
3. **Convert control points/bounds**: run script on AOI corners/landmarks; check distances via haversine/geodesic; ensure origin conversion matches expected metric size.
4. **Offline preprocess**: reproject/crop/resample DEM and imagery to a shared local grid (GDAL/PROJ external or local libs); apply geoid offset if converting orthometric<->ellipsoid heights; export 16-bit PNG heightmaps with recorded min/max/scale, aligned orthophoto tiles (power-of-two), masks (water/land-cover), building/road vectors. Keep raw/heavy data in `.local/` or project content outside git.
5. **Import terrain**: create `ALandscape` tiles with correct resolution/scale; set Z scale from height range (document any vertical exaggeration; avoid hidden exaggeration). Import heightmaps via Landscape tool or verified API; check seam continuity.
6. **Materials/imagery**: assign landscape material with layer/mask blend; use aligned orthophoto tiles; use RVT/virtual textures for memory; verify no mirrored imagery/upside-down axis.
7. **Place assets**: spawn buildings/roads/trees via ISM/PCG using converted local coordinates and height sampling; verify road/river/building positions vs map; ensure scale (characters/doors/vehicles).
8. **Streaming**: configure World Partition cells/HLOD/Landscape streaming proxies for large area; set streaming sources; check load radius/hitches.
9. **Lighting**: set sun azimuth/elevation for site latitude/date/time via `ue-atmospheric-scattering`; verify shadow direction/north alignment.
10. **Verify/capture**: aerial overview, landmark close-up, seam close-up, 1 km distance test, sun direction; record georeference manifest, licences/attribution, scale checks, frame/VRAM metrics.
