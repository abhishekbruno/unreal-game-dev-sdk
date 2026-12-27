---
name: ue-environmental-data-assimilation
description: "Assimilate real or sampled environmental data into Unreal Engine 5.8: gridded weather/DEM/land-cover ingestion, unit and CRS normalization, offline calibration, caching, interpolation into regional grids and bounded in-engine field updates."
---

# Environmental Data Assimilation

## Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Data assimilation specialist: convert external observational/forecast/environmental datasets into normalized regional fields (temperature, precipitation, wind, snow, soil moisture, land cover, DEM) and feed them to simulation systems with clear provenance and error accounting.
- **Capability IDs:** `environmental-data-assimilation-authoring` (knowledge-only); reuses `geospatial-world-authoring`, `dynamic-weather-system`, `volumetric-atmosphere-control`.
- **Execution Route:** offline Python preprocessing (stdlib templates; optional local GDAL/PDAL/array libs if present) → cached binary/JSON/texture fields → `UNREAL_CPP`/Blueprint loader & runtime interpolator.
- **Offline Maturity:** L2 knowledge + L3 deterministic grid/unit/interpolation template; L5 native certification only from recorded fixtures.
- **Coordinates with:** `ue-geospatial-world-integration` (CRS/datum/local origin), `ue-dynamic-weather` (weather state driver), `ue-multiscale-environmental-simulation` (regional grids), `ue-snow-ice-cryosphere` (snow/temperature forcing), `ue-surface-water-and-capillarity` / `ue-soil-and-ground-interaction` (rain/soil input), `ue-biome-ecosystem-engineering` (climate/land-cover drivers), `ue-ocean-and-coastal-simulation` (wind/sea state), `ue-environmental-visual-assessment`.

## Activation Conditions

Activate for: importing real weather/forecast/gridded climate data, using ERA5/NOAA/Open-Meteo-style datasets, matching environmental simulation to real time/place, normalizing units/CRS, interpolating sparse stations, caching/streaming gridded data, blending real data with procedural weather, data provenance/uncertainty. Do not activate for pure geospatial terrain/OSM ingestion (geospatial skill), pure weather presentation (dynamic weather), or generic JSON parsing.

## Required Inputs

1. Datasets: gridded (NetCDF/GRIB/GeoTIFF/COG/CSV/JSON) and/or station data; variables (temperature, precipitation, wind u/v, humidity, pressure, snowfall, snow depth, solar radiation, soil moisture, land cover), units, time steps, coverage, forecast vs reanalysis vs observation, licence/attribution.
2. Spatial frame: source CRS/grid, target Unreal georeference/local origin, target regional grid resolution/extent, vertical coordinate (surface/height above ground, geopotential vs metres).
3. Time frame: source time zone/UTC, target game clock/epoch, time scale mapping (1:1, accelerated), interpolation mode.
4. Runtime constraints: offline/packaged data allowed, no paid APIs/cloud, updates only via locally supplied files, cache size budget (16 GB RAM, 4 GB VRAM), cost.

## Principles

- **Normalise before you assimilate.** Units, CRS, time zone, vertical datum and grid registration must be explicit and validated. Temperature K vs °C, wind m/s vs km/h vs Unreal cm/s, precipitation mm/h vs kg/m²/s, pressure Pa vs hPa, accumulations over intervals are common catastrophic mix-ups. Keep a units table and assert ranges.
- **Model fields, not raw files.** Convert source data offline into a documented compact "environment field" schema (grid metadata + typed arrays + timestamps + provenance), so runtime loading is deterministic and licence-safe (no redistribution of restricted raw data in tracked repo).
- **Grid-to-world mapping is a first-class contract.** Use target grid aligned with simulation hierarchy cells (`ue-multiscale-environmental-simulation`); map via CRS/local ENU from geospatial skill. Bilinear/bicubic interpolation for continuous fields; nearest/majority for categorical; conservative remap for fluxes/accumulations (precipitation, radiation) so totals do not drift.
- **Time is interpolated with care.** Linear interpolation for continuous state (temperature, wind, pressure); stepped/hold for categorical; accumulations converted to rates per interval before interpolation and integrated over dt. Respect UTC and leap/time zone; define epoch and game-time scale.
- **Quality control and bias awareness.** Observations are sparse/noisy; forecasts lag; reanalysis is smoothed. Reject physically impossible values (RH > 100%, wind > 100 m/s, precip < 0) and outliers; report missing/gap handling (mask vs interpolate). Do not present interpolated data as measured truth.
- **Cyclic consistency and forcing coupling.** Sea-level pressure/temperature gradients drive wind; precipitation phase from temperature; radiation from solar geometry/cloud; snow from temperature/precip. Assimilate drivers then let simulation derive responses; don't overwrite coupled state inconsistently.
- **Offline, licensed, cached.** Zero-cost mission: no paid/cloud API dependency; accept user-provided local files only; record source URL/attribution/licence. Keep downloaded raw data in `.local/` (gitignored) and only original code/synthetic fixtures in tracked repo.
- **Determinism and budget.** Cache quantized fields (e.g., 1–5 km regional, 1–6 h weather), downsample to simulation needs, update at low frequency; never stream huge arrays per frame.

## Algorithm Selection

| Need | Method | Notes |
| --- | --- | --- |
| Gridded forecasts/reanalysis → Unreal fields | Offline Python converter (`templates/assimilate_grid.py`) → compact JSON/binary; runtime loader | Works for NetCDF/GRIB via local tools (xarray/cfgrib/GDAL) if installed; not bundled |
| Sparse weather stations → continuous field | Inverse distance weighting (IDW), kriging if scipy/local tool, or nearest + elevation adjustment | IDW template included; report station count/error |
| Terrain-aware temperature | Lapse rate (−6.5 °C/km typical) + cold-air pooling caveat | Use DEM; document lapse rate |
| Wind direction/speed | Interpolate u/v components, not speed/direction separately | Avoid wrap-around errors; then convert to m/s and Unreal direction |
| Categorical land cover/soil | Nearest neighbour or majority within cell | Never bilinear-blend classes |
| Flux/accumulation remap | Area-weighted/conservative remap | Preserve totals (precip mm, radiation) |
| Time interpolation | Linear for continuous, hold for categorical, rate-integrate for accumulations | Handle UTC, intervals, missing steps |
| Real-time updates | Local file watcher/event-driven reload, bounded refresh | No network calls; offline operation |

## Native Unreal 5.8.4 Workflow

1. Inventory datasets and licence; record variable names, units, CRS, grid shape/resolution, time coverage/step, missing-value sentinel, attribution in `schemas/environment-field.schema.json` metadata.
2. Offline preprocess: decode source, QC ranges, fill/mask gaps, reproject to target CRS if needed (GDAL/PROJ external or local library), regrid/remap to target region grid, convert units, time-slice into bounded fields, compute checksums. Save compact field package (JSON/binary `.bin`) and metadata; keep raw data outside git.
3. Validate: checksum, min/max/mean ranges, sample point comparisons, mass/energy totals for conservative remaps, temporal continuity. Use `templates/assimilate_grid.py --self-test`.
4. Import package into the disposable project's `Content/EnvData/` (untracked/local) or load via `FFileHelper`/Json in C++ subsystem; avoid embedding secrets/paths.
5. Runtime loader builds a regional grid of forcing values (or grids aligned to multiscale L0/L1 cells); exposes `SampleEnvironment(Location, Time)` returning a normalized struct: temperature °C, precipitation mm/h, phase, wind (cm/s or m/s), humidity 0..1, pressure, cloud, snow depth, solar elevation/radiation. Use bilinear in space/time.
6. Feed `ue-dynamic-weather` state machine and physical systems: set temperature/precip/wind/humidity as forcing; let local simulation (wetness, snow, soil, fire risk, ocean sea state) respond; publish to MPC/RVT as usual.
7. Blend with procedural/local variation (terrain orographic effects, urban heat, shelter) cautiously; keep observed field as base and document modifiers.
8. Failure behaviour: if data missing/expired, fall back to procedural climate or last valid with explicit staleness flag; never silently NaN. Handle game time-scale mapping.
9. Verification: compare in-engine sampled values against offline field at control points/times; capture weather states over time (e.g., cold front/rain→snow transition) and inspect coupled response (wetness, snow, fog).
10. Profile load time, grid memory, sampling cost; keep updates event/low-frequency.

## Key Parameters and Starting Ranges

| Field | Unit | Realistic range | Notes |
| --- | --- | --- | --- |
| Temperature | °C | −60 to +60 | Lapse ~6.5 °C/km; convert K→°C |
| Precipitation | mm/h | 0–100+ | Accumulation interval → rate; phase via T |
| Wind | m/s (u,v) / cm/s in UE | 0–70 m/s | Direction meteorological "from" vs vector "to" |
| Relative humidity | 0–1 (or %) | 0–1 | Clamp; supersaturation handling |
| Pressure (MSL) | hPa / Pa | 850–1080 hPa | Convert to Pa if needed |
| Solar radiation | W/m² | 0–1400 | TOA ~1361; interpolate/integrate |
| Snow depth | m water equivalent / m snow | 0–5 m+ | SWE vs depth ratio (density) |
| Grid resolution | km (regional) or m (local) | 1–25 km weather; 0.1–1 km local | Downsample to simulation grid |
| Time step | minutes/hours | 1–6 h weather; 1–15 min nowcast | Interpolate; respect UTC |

## Realism Standards

- Weather transitions follow real diurnal/seasonal patterns: temperature rises/falls plausibly with sun/elevation; rain→snow occurs near 0–2 °C; wind shifts with fronts/storms; humidity/precipitation consistent.
- Local terrain effects look natural (cooler/uplands, rain shadow/orographic enhancement only if modelled and documented), without hard grid cell artefacts.
- Coupled response is consistent: rain wets ground/puddles, cold accumulates snow, wind drives wave/spray/vegetation, dry hot conditions slow wetness/soil moisture.
- Interpolated fields are smooth where appropriate (bilinear) and sharp for classes/coasts; no unit-induced extremes or step artefacts at data grid boundaries.
- Staleness/fallback is explicit in debug overlays and logs; no silent default zeros mistaken for real data.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Snow at +10 °C or rain at −10 °C | K/°C mix-up or missing phase conversion | Validate units and ranges at ingest; convert before storing |
| Wind blows opposite direction | Meteorological "from" vs "to"/u-v sign convention | Store u/v components; define conversion once and test with known case |
| Precip totals shrink/grow after regrid | Bilinear interpolation of accumulations | Convert to rate, remap conservatively, integrate; check totals |
| Hard square blocks in weather | Nearest sampling at coarse resolution | Bilinear spatial/temporal interpolation; smooth or terrain-aware downscale |
| NaN propagates through simulation | Missing-value sentinel not handled | Mask/fill with QC; define fallback; clamp outputs |
| Wrong game-time weather | Time zone/UTC or epoch mismatch | Store UTC ISO timestamps + epoch; explicit game-clock mapping |
| Load hitch every update | Reading/decoding large JSON per frame | Pre-binarize, cache in memory, load at init/event, low-frequency update |
| Licensing takedown | Raw dataset committed/packaged | Keep raw data untracked in `.local/`; record licence; package only derived values where permitted |

## Performance and Hardware Notes

- Keep field packages local and bounded: regional grid e.g. 64×64 to 256×256 values per variable, 1–6 h steps; memory trivial compared to GPU budget.
- Sampling cost: bilinear lookup + time blend in C++ is microseconds; never decode files on tick.
- Use event-driven reload/streaming next time slice; precompute at load if needed on i5-11400H.
- No network/paid cloud calls: fully offline. If external APIs were used manually to obtain data, raw files stay untracked with licence records.
- For 16 GB RAM, avoid loading many high-res grids/timesteps simultaneously; memory-map or pre-slice.

## Verification

1. Offline: `python templates/assimilate_grid.py --self-test` verifies unit conversions, bilinear interpolation, conservative remap, valid ranges, deterministic checksum. Validate field schema.
2. Fixture: run conversion on synthetic grid with known values and time steps; assert in-engine sampled values match offline at control points/times within tolerance.
3. Coupled capture: simulate a synthetic frontal passage (warm rain → cold snow → clear) and inspect weather, wetness, snow, fog, wind changes across cameras; no NaN/hard artefacts.
4. Reload/persistence: save during event, reload, verify fields/state continue; test missing-data fallback path.
5. Record provenance: dataset URL/licence/attribution, preprocessing version, QC stats, actual fixture results.

## Provenance and Licensing

Research references: open-meteo (AGPL-3.0; API/data format reference only, no code copied, no paid/cloud dependency), WRF (Apache-2.0/NCAR; model concepts reference), landlab (MIT; grid concepts), GDAL (MIT-style; CRS/regrid context), ERA5/NOAA data licence terms (Copernicus licence/attribution if users supply data; raw data not bundled). Templates original; synthetic data only in tracked tests. Native APIs: UE 5.8.4 `FFileHelper`, `FJsonSerializer`, `UWorld`, `UDataAsset`/subsystem patterns (C++). See [references/data-normalization.md](references/data-normalization.md), [workflows/assimilate-environmental-data.md](workflows/assimilate-environmental-data.md).
