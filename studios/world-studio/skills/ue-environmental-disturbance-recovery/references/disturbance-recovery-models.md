# Disturbance and recovery models

## Wildfire (game-scaled)

- Rothermel-style surface fire spread uses fuel load/depth, fuel moisture, wind and slope to estimate rate of spread. A directional ellipse (head/flank/back) gives spread rates by direction. Not operational fire prediction; game-tuned rates.
- Inputs per cell: fuel class/load (fine dead fuel, litter, shrubs, canopy), fuel moisture (5-35%), terrain slope/aspect, wind speed/direction, ignition probability.
- Spread rate multiplied by wind factor (increases with wind aligned to spread) and slope factor (upslope accelerates). Head fire fastest; flank/back slower.
- Intensity relates to fuel consumed and rate of spread; severity thresholds (low/med/high) from intensity × residence time and soil heating. High severity consumes canopy/duff, leaves snags and bare soil; low severity leaves surviving trees and some duff.
- Spotting: ignited embers can start new cells downwind with low probability, bounded.
- Barriers: water, roads, rock, wide bare ground, recently burned cells (low fuel) stop spread.
- Recovery: surviving seed trees and edge seed sources accelerate regrowth; high-severity large patches recover slower.

## Flood disturbance

- Use depth × velocity thresholds for damage classes (pedestrian, vehicle, structures, vegetation); flow comes from terrain hydrology/runoff (existing `terrain_hydrology_analyze` and wetness systems).
- Deposition/erosion on floodplains; seed/fertility deposits raise recovery rate locally. Recovery faster than high-severity fire for grass/herbs.

## Storm blowdown

- Sustained wind + soil saturation + species height/vulnerability; directionally aligned fallen trees gust corridor; clusters on shallow/rooting-limited soils. Salvage/logging changes fuel load and recovery.

## Succession model

- States: bare/ash -> herb -> shrub/sapling -> young forest -> mature forest (functional types rather than exact species).
- Logistic progress: `dP/dt = r * P * (1 - P/K)` scaled by severity, moisture, seed availability; or simple phase transition times with climate scaling.
- Timescales (temperate, game-scaled): herbs 0.5-3 years, shrubs 3-10 years, young forest 10-30 years, mature 40-150+ years. Game time can accelerate but ratios should feel plausible.
- Severity, seed source distance, climate (drought slows), and subsequent disturbances reset/roll back phases.

## Persistence design

- Per-cell sparse state: disturbance type, severity (byte), stage (byte), phase progress (0..1), disturbance timestamp, seed (uint32), flags. ~12-16 bytes/cell active; store only non-baseline cells.
- Use stable cell IDs (level, ix, iy) aligned with World Partition/PCG; deterministic cell RNG seeded from global seed + cell ID + event ID.
- Re-apply visuals on streaming load: PCG params per cell, material RVT/landscape mask, ISM/foliage swap. Batch/time-slice regeneration.

## References

- mbedward/farsite (US public domain licence text; mirror of FARSITE model docs) - fire growth concepts; official firelab/farsite repository was unavailable (404).
- Mesa (Apache-2.0), NetLogo/models (per-model terms; no models copied), landlab (MIT), WRF (model/weather driver context): ecological/agent simulation patterns only.
- No upstream code or text copied.
