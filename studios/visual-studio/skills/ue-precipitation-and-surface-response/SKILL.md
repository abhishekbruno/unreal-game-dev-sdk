---
name: ue-precipitation-and-surface-response
description: "Author rain and snow presentation, runoff and wetness coupling, window rivulets, puddles, drying and traction in Unreal Engine 5.8 with a single shared wetness snapshot."
---

# Precipitation and Surface Response

## Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Umbrella specialist for precipitation forcing, contact response and coupling: turns weather precipitation into surface wetness, runoff, snow state, splash/VFX and gameplay traction hints.
- **Capability IDs:** `precipitation-surface-native-authoring` (knowledge-only). For deep implementations use `ue-surface-water-and-capillarity` (films/puddles/rivulets/capillary), `ue-snow-ice-cryosphere` (snow/ice/melt), `ue-soil-and-ground-interaction` (infiltration/mud) and `ue-environmental-wind` (wind-driven rain).
- **Execution Route:** `UNREAL_CPP` + MPC/RVT/materials/Niagara; offline masks via Python templates and `terrain_hydrology_analyze`.
- **Maturity:** L2 knowledge; L3 offline templates in the specialist packages; L5 only from recorded fixtures.

## Activation Conditions

Activate for: rain on surfaces, wet roads/terrain, puddles, window droplets/rivulets, drying, rain/snow phase transitions, splash and drip response, wet traction coupling, rainfall-runoff at gameplay scale, or when several environmental specialists must share wetness state. For open ocean use `ue-ocean-and-coastal-simulation`; for bulk fluid flow/dam break use `ue-environmental-fluid-dynamics`; for snowpack/trails use `ue-snow-ice-cryosphere`.

## Required Inputs

1. Forcing: precipitation intensity (mm/h), phase (rain/snow/sleet), temperature, humidity, wind vector, duration/time scale.
2. Surfaces: material/zone classes with absorption/porosity, slope/up-normal, roof/shelter occlusion, drainage/depression masks.
3. Gameplay coupling: traction/vehicle needs, footprints/splashes, puddle queries, persistence policy, target budget (RTX 2050 4 GB).

## Workflow and State Ownership

1. **Shared snapshot first:** weather controller owns forcing; a bounded wetness snapshot holds `film_mm`, `puddle_mm`, `shelter`, `temperature_c`, `frozen` per zone/cell. Copy to `UMaterialParameterCollection`/RVT for materials and expose `GetWetnessAt(Location)` for gameplay/vehicle/splash systems.
2. **Rain contact:** add rain × (1 - shelter) to exposed surfaces; wet non-porous surfaces quickly (seconds), porous walls/wood slowly; porous capillary bands rise above wet lines (see `ue-surface-water-and-capillarity`).
3. **Puddles and runoff:** place puddles from depression/drainage masks (offline `terrain_hydrology_analyze` or `templates/surface_runoff_mask.py`), not world-aligned noise; route excess downhill/into soil.
4. **Snow phase:** near 0-2 °C split/switch precipitation phase with hysteresis; accumulate/melt snow through `ue-snow-ice-cryosphere`; send meltwater back to wetness/soil.
5. **Drying/evaporation:** slow relaxation with temperature/wind/RH modifiers; porous walls slowest; drying starts at edges/shallow films.
6. **Presentation:** layered wet darkening/roughness reduction, puddles/ripples, UV-local gravity-aligned window rivulets, roof-edge drips, splash/drip Niagara budgeted by distance/tier; avoid full-screen refraction/planar reflections on RTX 2050.
7. **Traction/gameplay:** map shared wetness/snow/mud to friction/softness profiles via `ue-vehicle-physics-engineering`/`ue-material-physics-engineering`; test dry/wet/snow/mud transitions.
8. **Persistence:** save zone/cell wetness/puddle/snow summaries and sparse stamps; rebuild presentation deterministically on reload/streaming.
9. **Verification:** offline mask/template tests; native readback of snapshot/MPC values; fixed-camera dry→rain→peak→dry sequence with sheltered/exposed comparison and window close-up; inspect puddle placement/rivulets; save/load consistency; record measured performance and any unverified gates.

## Key Parameters

| Parameter | Range | Notes |
| --- | --- | --- |
| Rain rate | 0.5-30 mm/h light-storm | 30 mm/h ≈ 0.0083 mm/s; accumulate in mm |
| Wetting time | 2-20 s non-porous; minutes porous | Separate wet/dry constants |
| Drying time | 2-30 min gameplay; longer porous | Scale with T, wind, RH |
| Puddle onset | ~1-5 mm depth | Use hysteresis |
| Phase transition | -1 to +2 °C | Hysteresis, wet-bulb caveat |
| Snow melt DDF | 2-6 mm/°C/day | Rain-on-snow higher |
| Splash particles | 100-1000 near camera | GPU, distance/tier scaled |

## Cross-Skill Handoff

- Surface films/puddles/rivulets/capillary: `ue-surface-water-and-capillarity` (references, templates).
- Snow/ice/trails/melt: `ue-snow-ice-cryosphere`.
- Soil infiltration/mud/traction: `ue-soil-and-ground-interaction`.
- Wind-driven rain/foliage: `ue-environmental-wind`.
- Weather states/forcing: `ue-dynamic-weather`; VFX: `ue-niagara-environmental-fx`.
- Visual review/perf: `ue-environmental-visual-assessment`, `ue-environmental-simulation-profiling`.

## Provenance

Original SDK; conceptual references only: open-meteo (AGPL-3.0 format reference), SimpleHydrology/landlab (MIT concepts), pysheds (GPL-3.0 consult only), UE 5.8.4 MPC/RVT/Water/Niagara headers. No third-party code copied. See [references/environmental-workflow.md](references/environmental-workflow.md) and specialist references.
