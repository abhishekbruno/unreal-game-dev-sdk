# Data normalization and assimilation reference

## Unit conversions (common traps)

| Quantity | Source units | Target | Conversion |
| --- | --- | --- | --- |
| Temperature | K | °C | `C = K - 273.15` |
| Pressure | Pa / kPa / hPa | hPa or Pa (document) | 1 hPa = 100 Pa; 1013.25 hPa = 101325 Pa |
| Wind | m/s vs km/h vs knots | m/s (then ×100 for UE cm/s) | km/h ÷ 3.6; kt × 0.514444 |
| Precipitation | mm accumulation per interval | mm/h rate | divide by interval hours; beware accumulations since model start |
| Snow | m snow depth vs kg/m² SWE vs mm w.e. | water equivalent mm/m | 1 mm w.e. = 1 kg/m²; depth = SWE/density (100-500 kg/m³) |
| Radiation | J/m² accumulation vs W/m² | W/m² | divide by interval seconds |
| Humidity | % vs fraction; dewpoint | fraction 0..1 | RH/100; RH from T/Td via Magnus formula if needed |
| Direction | meteorological from (deg from N) vs vector-to | vector u/v | u = -speed*sin(dir_from), v = -speed*cos(dir_from); interpolate u,v |

## Time handling

- Store all timestamps in UTC ISO-8601 plus source epoch; convert to game time via explicit mapping (game_time = (utc - epoch) * time_scale + game_epoch).
- Forecast/reanalysis steps are often accumulation intervals ending at timestamp; check metadata (e.g., "mean over previous 6 h") before converting to rate. Never treat accumulated precipitation as instantaneous rate.
- Linear interpolation for continuous state; step/hold for categorical (cloud class/land cover); for accumulated fluxes convert to rate before interpolating then integrate over target dt.
- Respect lead time/valid time: a forecast is tied to valid time, not publication/initialization time.

## Spatial handling

- Reproject to common CRS/local frame before regridding; use GDAL/PROJ external where available. Web Mercator distortion: metres in Mercator ≠ ground metres away from equator (scale = 1/cos(lat)); reproject to local metric grid.
- Grid registration: cell-centre vs corner, row order (north-to-south vs south-to-north), longitude -180..180 vs 0..360, pixel-is-point vs pixel-is-area. Record conventions in metadata and test with a known coordinate.
- Bilinear interpolation for smooth intensive fields; nearest for categorical; area-weighted conservative remap for fluxes/accumulations (preserve total). Watch coastlines/land-sea masks; don't interpolate across invalid/mask values as if valid.
- Vertical reference: 10 m wind vs surface wind; 2 m temperature; surface pressure vs sea-level pressure. Convert/interpret explicitly; do not assume all data is at same height.
- Orographic adjustment: temperature lapse rate approx -6.5 °C/km (moist adiabatic ~-5, dry ~-9.8); use with caution and note it as modelled adjustment, not observed.

## Quality control

- Range checks (temperature -80..60 °C; RH 0..100%; wind 0..100 m/s; precip >= 0; pressure 800..1100 hPa at surface).
- Missing sentinels (e.g., -9999, NaN, 1e20) must be masked before interpolation. Count gaps and report fill method.
- Outlier checks vs neighbours/time; cap only with documented reasons.
- Uncertainty: station IDW error depends on station spacing/terrain; report station count and cross-validation error if possible. Do not overstate precision.

## Caching & packaging

- Convert raw files offline into compact field packages: metadata JSON (source, licence, attribution, CRS, grid shape, time steps, units, checksums, QC stats) + binary/JSON arrays (quantized if appropriate).
- Keep raw files and derived packages containing restricted data out of tracked git (`.local/` or project content with licence review).
- Runtime loads packages at init/event, caches in memory, exposes `SampleEnvironment(Location, Time)` with bilinear space/time interpolation; fallback to procedural/last-valid with staleness flag.
