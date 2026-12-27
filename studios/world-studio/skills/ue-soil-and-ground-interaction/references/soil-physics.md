# Soil physics reference

## Water content definitions

- Volumetric water content `theta = V_water / V_soil` (m3/m3). Equivalent water depth in a soil layer of thickness `d`: `W = theta * d` (m or mm).
- Porosity `phi` (saturated theta): sand 0.35-0.45, loam 0.40-0.52, clay 0.45-0.60 (can swell), peat 0.70-0.90.
- Field capacity `theta_fc`: water retained against gravity after drainage; sand 0.10-0.18, loam 0.20-0.30, clay 0.30-0.40, peat 0.45-0.65.
- Wilting point `theta_wp`: below this plants can't extract water; roughly sand 0.05, loam 0.10-0.12, clay 0.18-0.24, peat 0.15.
- Available water capacity = `theta_fc - theta_wp`. Plant-available water drives vegetation/biome state.

## Infiltration and runoff

- Infiltration capacity `f_c` (mm/h): dry sand 50-200, loam 10-40, clay 1-10, compacted/crusted surfaces much lower. Wetting front/crust reduces capacity over time; frozen soil ~0.
- Actual infiltration = min(rain rate, capacity, remaining pore storage). Excess = runoff (plus surface depression storage).
- Green-Ampt (conceptual): `f = K_s (1 + (psi_f + h) * dtheta / F)` where `K_s` saturated conductivity, `psi_f` wetting front suction, `F` cumulative infiltration. Horton: `f(t) = f_c + (f_0 - f_c) e^{-kt}`. Use simplified capacity decay if needed.
- Drainage/percolation: gravity drainage of water above field capacity toward deeper layers/groundwater (rate depends on conductivity: sand fast, clay very slow). Cap per step.

## Strength and mud

- Saturated shear strength depends on effective stress; undrained strength of saturated clay/silt drops sharply with disturbance, peat is very weak, sand drains and densifies. For games define shear/bearing level per soil class vs saturation with hysteresis; map to friction modifiers and sinkage.
- Sinkage/rut depth roughly increases with load and water content, decreases with strength; repeated passes compact and deepen until a hard layer/cap. Saturate `S = clamp((theta - theta_fc)/(phi - theta_fc) - residual)` thresholds: damp below FC, mud near saturation.
- Freeze/thaw: ice strengthens frozen soil, blocks infiltration; thawing saturated soil weakens and may rut.

## ET and temperature

- Evapotranspiration depends on temperature, radiation, wind, humidity and soil moisture; potential ET ~1-8 mm/day temperate, higher hot/dry/sunny/windy; scale by moisture availability (e.g., `(theta - theta_wp)/(theta_fc - theta_wp)` clamped).
- Soil temperature lags air temperature with depth and freeze/thaw hysteresis.

## Simulation design

- Coarse per-cell bucket (soil depth e.g. 0.3-1 m), step at low frequency; mass ledger: `storage_new = storage_old + infiltration - drainage - ET - deep_uptake`; runoff routed separately. Track totals for tests.
- Only compute near gameplay cells for detailed trails; coarse grid for biome/economy elsewhere.
