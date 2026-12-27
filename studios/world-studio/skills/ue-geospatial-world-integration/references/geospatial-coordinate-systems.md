# Geospatial coordinate systems for Unreal

## WGS84 constants

- Semi-major axis `a = 6,378,137.0 m`; flattening `f = 1 / 298.257223563`; `e^2 = 2f - f^2 = 0.00669437999014`.
- Geodetic (`lat`, `lon`, `h`) -> ECEF:
  - `N = a / sqrt(1 - e^2 sin^2(lat))`
  - `X = (N + h) cos(lat) cos(lon)`, `Y = (N + h) cos(lat) sin(lon)`, `Z = (N (1 - e^2) + h) sin(lat)`.
- ECEF -> local ENU at origin (`lat0`, `lon0`, `h0`):
  - `d = P - P0`
  - `E = -sin(lon0) dX + cos(lon0) dY`
  - `N = -sin(lat0) cos(lon0) dX - sin(lat0) sin(lon0) dY + cos(lat0) dZ`
  - `U = cos(lat0) cos(lon0) dX + cos(lat0) sin(lon0) dY + sin(lat0) dZ`.
- Local ENU metres -> Unreal units cm: `Unreal = (E * 100, N * 100, U * 100)` for East=+X, North=+Y, Up=+Z. If a heading rotation is desired, rotate in XY consistently; document it.
- Curvature: local ENU is tangent-plane; over distances >10-30 km, terrain/site drifts from the true ellipsoid surface (height/position error grows). Re-origin per region or use double-precision globe/3D Tiles systems for country/planet scale.

## UTM and other projected CRS

- UTM is transverse Mercator with 6-degree zones, central meridian `lon0 = zone*6 - 183` (zone 1..60), scale factor 0.9996, false easting 500,000 m, false northing 0 (north) / 10,000,000 m (south). Hand-rolling full UTM is error-prone (series/ellipsoid); use GDAL/PROJ offline where available and record EPSG code and transform parameters. Never approximate UTM as simple lat/lon scaling.
- Web Mercator (EPSG:3857): x = R lon (rad), y = R ln(tan(pi/4 + lat/2)), R = 6,378,137 m; used by many tile services; distances/heights distorted away from equator. Reproject to local metric frame for simulation.
- Vertical datum: ellipsoid height vs orthometric (mean sea level) differs by geoid undulation N (varies by region, tens of metres). Maintain explicit `vertical_datum` and optional `geoid_offset_m` (orthometric = ellipsoid - N typically). EGM96/EGM2008 grids are external data if used.

## OSM / 3D Tiles

- OSM data (OpenStreetMap) is ODbL: attribution and share-alike for derived databases; record attribution. OSM2World can export glTF/OBJ/3D Tiles from OSM extracts (local, MIT tool) but OSM data licence still applies.
- Cesium for Unreal (Apache-2.0 plugin) provides WGS84 globe, 3D Tiles, terrain/imagery streaming; Cesium ion is an optional commercial service - not needed for zero-cost mission; use local/self-hosted or user-provided open data.
- Local origin/unreal coordinates should be stable per project/site; store georeference manifest so all imported layers share the transform.

## Validation checks

- Round-trip ENU->ECEF->geodetic; known reference point distances (e.g., 1 degree latitude ~110.57-111.69 km depending on latitude); landmark alignment; scale check (1 km = 100,000 unreal units).
- Verify Z sign (up positive) and North/East orientation (sun/shadow at known time helps).
