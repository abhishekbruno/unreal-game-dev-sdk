# Assimilate environmental data workflow

1. **Data inventory & licence**: list files/datasets, variables, units, CRS, grid shape, time zone/step, accumulation intervals, missing sentinels, source/attribution/licence. Keep raw files in `.local/` unless licensed and intentionally included (never commit restricted data).
2. **Offline conversion**: use local tools (GDAL/xarray/cfgrib if installed) to decode NetCDF/GRIB/GeoTIFF or parse CSV/JSON; normalize units and mask gaps; reproject/regrid to target regional grid aligned with multiscale cells; produce field package + metadata. Validate with `python templates/assimilate_grid.py --self-test`.
3. **QC**: range checks, min/max/mean, gap counts, temporal continuity, conservative-remap totals, sample points against source; record stats in metadata.
4. **Package layout**: e.g., `Content/EnvData/<dataset_id>/meta.json` + `fields.bin/json`; checksums. For tests, use synthetic fixtures only in tracked repo.
5. **Runtime loader**: C++ subsystem/DataAsset loads metadata and arrays; builds `SampleEnvironment(Location, Time)` with bilinear spatial + linear temporal interpolation; handles missing/stale fallback. No network calls, no per-frame file IO.
6. **Couple forcing**: feed normalized forcing (temperature, precip rate/phase, wind vector, humidity, pressure, cloud, snow depth) to `ue-dynamic-weather` and downstream systems (wetness, snow, soil, ocean/wind, fire risk). Let responses derive; do not override local state inconsistently.
7. **Validation**: compare sampled in-engine values with offline computation at control points/times; run a synthetic frontal passage (warm rain -> cold snow -> clear) and capture coupled visuals/states.
8. **Persistence/failure**: save/reload state; test stale/missing data fallback; log provenance/unit/QC version.
9. **Profile**: load time, memory, sampling cost; update at low frequency only.
