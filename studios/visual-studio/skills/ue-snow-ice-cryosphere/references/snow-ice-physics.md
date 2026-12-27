# Snow, ice and cryosphere physics reference

## Snow accumulation

- Snow forms when precipitation falls through a sub-freezing layer; surface rain/snow transition commonly around 1-2 C (wet bulb matters more than dry bulb). Use hysteresis to avoid flicker.
- Catch efficiency depends on wind and surface: up-facing surfaces accumulate; steep slopes (>~45-55 deg) shed; sheltered zones under roofs/eaves stay dry; wind scours ridges and deposits in lee slopes/gullies.
- Density: fresh snow 50-150 kg/m3; settled 200-300; old/wet 300-500; firn 550-800; ice ~917 kg/m3. Snow water equivalent `SWE = depth * density / 1000` (mm/m). 1 mm water ~ 0.7-2 cm fresh snow (10:1 typical, 5:1 wet to 20:1 cold dry).
- Compaction: fresh snow settles under its own weight and wind; model depth-cap and densification; don't let snow depth grow unbounded.

## Melt

- Degree-day method: `M = DDF * max(0, T_mean - T_base) * dt`, with DDF typically 2-6 mm water equivalent per degree-day for seasonal snow (varies widely, rain-on-snow and radiation can dominate).
- Energy balance (reference): melt from net radiation + sensible + latent heat; rain-on-snow adds condensation/latent heat and can melt rapidly. For games degree-day + rain factor + sun aspect (south-facing melts first) is enough.
- Melt refreezes at night/cold fronts forming crust/ice; liquid water percolates and can pond/refreeze in layers; snowpack ripening delays runoff.
- Meltwater goes to surface wetness/runoff and soil infiltration (`ue-surface-water-and-capillarity`, `ue-soil-and-ground-interaction`). Cold soil may be frozen, reducing infiltration.

## Ice and frost

- Lake/water freezing needs cold air + time; ice forms first near shores/shallow areas; thickness grows slowly and melts from edges/underneath. A simple degree-day freezing index with threshold is reasonable.
- Frost/black ice: surface temperature below freezing with moisture/condensation; bridges/roads cool faster; sun-exposed surfaces clear first. Friction drops sharply.
- Traction: coefficient roughly dry asphalt 0.7-0.9, wet 0.4-0.6, packed snow 0.2-0.3, ice 0.05-0.15 (tire/state dependent). Supply profiles, not single constants.

## Trails and deformation

- Foot/tire impacts compress depth (reduce height), densify (raise density), push rims up; repeated passes deepen. Fresh snow 20-60 cm gives deep tracks; wet old snow shows shallow wet tracks.
- Trails later fill by new snow, slumping, wind drift; melt erodes edges; refreeze turns tracks into icy ruts.
- Persist trail stamps (position/orientation/depth/shape/age) plus macro snow depth field; rebuild RVT/decal geometry deterministically on load.

## Rendering notes

- Fresh snow albedo 0.80-0.90, aged/dirty 0.50-0.70; strong multiple scattering -> cool blue shadows, not grey only. Use Subsurface/Two-sided Foliage shading where affordable.
- Snow is granular; close-up sparkle depends on grain/ice crystals, view/light direction. Show sparkle only close, subtle, not full-screen noise.
- Wet snow is darker and slushy; ice is glossy and semi-transmissive with cracks/bubbles.
- Snowflakes are visible near camera; distant snowfall reads as fog/haze. Align drift with wind; avoid particles through roofs.
