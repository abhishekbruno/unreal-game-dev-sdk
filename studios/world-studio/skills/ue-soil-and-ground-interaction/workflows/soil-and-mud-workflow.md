# Soil and mud workflow

1. **Soil map & params**: classify terrain into soil classes (sand/loam/clay/peat/rock); record per-class porosity, field capacity, wilting point, infiltration capacity, drainage rate, strength curves, trail susceptibility. Store in data table/JSON.
2. **Offline model check**: run `python templates/soil_water_balance.py --self-test`; validate mass ledger and saturation thresholds; tune step/cell size.
3. **State contract**: define per-cell state (theta or water depth, frozen flag, trail stamps), shared snapshot API `QuerySoilAt(Location)` and MPC (`SoilSaturation`, `MudAmount`, `SoilTemperatureC`).
4. **Weather coupling**: read rain/snowmelt/temperature/ET drivers from `ue-dynamic-weather` and `ue-snow-ice-cryosphere`; route excess runoff/puddles to surface water system; keep units consistent (mm/h, m, m3).
5. **Runtime soil step**: low-frequency integral (0.5-4 Hz or slower) with infiltration capacity, drainage, ET, neighbour flow optional; clamp; publish MPC/RVT values. Frozen soil blocks infiltration.
6. **Visual mud**: blend dark wet albedo/low roughness below/above FC; mud tint/normal and puddle fill near saturation/depressions; soil mask on terrain/material; limit samples for 4 GB VRAM.
7. **Trails & physics**: on contacts sample soil/moisture, compute stamp depth/sinkage; write RVT/decal stamp (budgeted) and persist sparse events; map saturation/frozen/soil class to `UPhysicalMaterial` friction/softness for vehicles/characters; test traction telemetry.
8. **Slope stability (optional)**: mark saturated steep cells for slump/scar mask; couple with erosion; no full geotech solver needed.
9. **Persistence**: save cell moisture + sparse stamps + frozen state; reload and verify visuals/traction match.
10. **Capture/benchmark**: dry/wet/mud/frozen sequence with vehicle/character path; inspect mud placement/ruts/puddles; record tick/frame cost and tier trade-offs.
