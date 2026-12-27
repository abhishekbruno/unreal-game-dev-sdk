# Surface water and capillary physics

## Film and puddle state

- Rain intensity `R` in mm/h converts to film growth rate `R / 3_600_000` m/s (1 mm/h = 2.78e-7 m/s = 2.78e-4 mm/s).
- A 10 mm/h rain adds ~1 mm of water in 6 minutes if nothing drains, infiltrates or evaporates; in reality most runs off or soaks in. Always separate infiltration/drainage from film storage.
- Two stores: `film` (0..~0.5 mm effective optical thickness) and `puddle` (mm to cm standing water). Map film to darkening/roughness; map puddle depth to normals/ripples/refraction.
- Wetting/drying relaxation: `dF/dt = (rain_deposit + capillary_feed - drain - evap) / cap`; use first-order relaxation with different time constants for wetting vs drying.

## Infiltration and runoff (shared context)

- Horton/Green-Ampt approximations: infiltration capacity starts high for dry permeable surfaces and decays toward a steady rate; crusted/compacted soil infiltrates slower.
- Runoff begins when rain rate exceeds infiltration + depression storage. Route excess to downslope neighbours (D8/D-infinity) or local sinks; puddles are filled depressions, not random noise.
- Depression filling / priority-flood concepts are described in terrain hydrology literature; the SDK's `terrain_hydrology_analyze` and open-source references (landlab MIT, pysheds GPL-3.0 consult only) cover this.

## Capillarity

- Capillary rise in a cylindrical pore: `h = 2 * gamma * cos(theta) / (rho * g * r)`.
  - gamma (water) ~0.072 N/m, rho ~1000 kg/m3, g = 9.81 m/s2.
  - r = 0.5 mm, theta = 0 deg -> h ~ 2.94 cm. r = 0.05 mm -> h ~ 0.29 m. Smaller pores wick higher but slower.
- Real masonry/wood have pore-size distributions and evaporation, so equilibrium band heights are lower and lag strongly; game values 5-40 cm for brick/plaster and up to 1 m for fine porous stone are plausible.
- Washburn/Lucas capillary uptake scales roughly with `sqrt(t * gamma * r / (2 * eta))` for horizontal wicking; use as time-lag intuition, not per-pixel simulation.
- Contact angle: hydrophobic/treated surfaces (theta > 90 deg) resist wicking; oiled wood/plastic film differs.

## Window droplets and rivulets

- Droplets stick until contact angle hysteresis is exceeded; coalescing drops grow and slide. On vertical glass, a sliding drop leaves a thin trail that slowly thins/dries. At small scales viscosity and surface tension dominate (low Reynolds number); at large sheets gravity wins.
- Shader approach: static droplet normal map with animated vertical advection + trail mask from previous drops; combine two layers at different speeds. Real water on glass uses refraction and condensation; do not render opaque white drops.

## Hysteresis

- Puddle appearance/disappearance threshold hysteresis avoids flicker: e.g., appear at 1.2 mm, disappear at 0.6 mm; wetness film darkening saturates before puddles form.
- Drying: evaporation increases with temperature, wind and lower relative humidity; sunlit shallow puddles vanish before shaded deep ones. Porous walls dry from outside in.

## Evidence base

Original synthesis from standard hydrology/soil physics; conceptual inputs from SimpleHydrology (MIT per README), landlab (MIT), pysheds (GPL-3.0, consult only) and UE 5.8.4 material/water APIs. No third-party code or text copied.
