# Snow accumulation and melt workflow

1. **Climate brief**: winter climate (temperature range, snowfall intensity, wind, sun), seasonal timeline, surfaces (terrain, roads, roofs, foliage, water bodies), interaction needs (footprints, vehicles, melt runoff).
2. **Offline model check**: run `templates/degree_day_model.py --self-test` and a synthetic seasonal cycle; confirm units (mm SWE vs m depth), density conversion and mass ledger (accumulation = snow + melt + retained).
3. **State contract**: define per-cell/zone snow depth (m), SWE/density, temperature, frozen state, melt rate; define MPC (`SnowAge`, `SnowDepthScale`, `TemperatureC`, `MeltRate`, `WindDir`) and RVT channels for depth/trails.
4. **Landscape material**: blend snow layer on up-facing surfaces above snowline/depth; modulate by aspect/sun/shelter and road/urban heat; add micro normal/sparkle near camera only.
5. **Props/foliage**: add snow material function using world normal Z, depth sample, object height, shelter masks; ensure sides/undersides stay clear; foliage bends/loads visually only if needed.
6. **Runtime snow field**: low-frequency update: accumulation from precipitation * phase(T) * slope/shelter factor + wind redistribution; melt from degree-day + rain-on-snow + sun aspect; clamp depth; route meltwater to wetness/soil.
7. **Trails**: interaction writes stamps (footprint/tire shape, depth, orientation, timestamp) into RVT/decal pool; compaction reduces depth/raises density; persist stamps; decay/refill with new snow/melt.
8. **Ice/frost**: threshold water/road surfaces by temperature duration; add gloss/reflection, adjust traction physical material; sunny areas clear first; lake ice margins.
9. **Atmosphere/weather**: couple with `ue-dynamic-weather` (sky/exposure, snowfall) and `ue-atmospheric-scattering`; ensure snow bounce/exposure not blown out.
10. **Capture & verify**: fixed cameras for autumn rain -> first snow -> accumulation -> wind drift -> tracks -> melt/freeze-thaw; inspect vertical surfaces, shelter, puddles, tracks persistence across save/load.
11. **Benchmark**: measure Niagara particles, RVT memory/updates, material cost at 720p/1080p; record mid/SnowCapture real results.
