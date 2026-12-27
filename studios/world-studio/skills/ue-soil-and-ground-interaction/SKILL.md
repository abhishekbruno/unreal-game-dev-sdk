---
name: ue-soil-and-ground-interaction
description: "Model soil moisture, infiltration, mud, deformation, bearing capacity and ground interaction in Unreal Engine 5.8 using bounded soil state cells, native material blending, Chaos physical materials and wetness/traction snapshots."
---

# Soil and Ground Interaction

## Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Soil specialist: moisture and saturation, infiltration, mud/soft ground behaviour, footprint/rut decals, traction coupling and geotechnical stability thresholds.
- **Capability IDs:** `soil-ground-interaction-authoring` (knowledge-only); reuses `precipitation-surface-native-authoring`, `fluid-solid-interaction-native`, `physics-material-validate`.
- **Execution Route:** `UNREAL_CPP` + physical materials/MPC/RVT/materials/Niagara; offline water-balance template and native terrain hydrology for flow context.
- **Offline Maturity:** L2 knowledge + L3 deterministic water-balance template; L5 native/rendered certification only with recorded fixtures.
- **Coordinates with:** `ue-surface-water-and-capillarity` (runoff/film), `ue-snow-ice-cryosphere` (frozen/thawing soil), `ue-terrain-erosion-simulation` (erosion/slope stability), `ue-vehicle-physics-engineering` and `ue-character-movement` (traction/ground response), `ue-material-physics-engineering` (physical materials), `ue-weathering-and-decay-simulation` (mud staining), `ue-biome-ecosystem-engineering` (soil-moisture habitat), `ue-world-simulation-state` (persistence).

## Activation Conditions

Activate for: mud, dirt roads, soft ground, soil moisture, infiltration, puddles soaking into ground, ruts, footprints, vehicle sinking/traction, slope failure/slump thresholds, frozen ground, soil temperature/moisture for ecology, construction dirt. Do not activate for concrete/asphalt wetness alone (`ue-surface-water-and-capillarity`), pure vehicle friction setup (vehicle physics), or terrain heightfield generation/erosion (erosion skill).

## Required Inputs

1. Soil map: soil classes (sand, loam, clay, peat, gravel, bedrock/rock), infiltration capacity, porosity, field capacity, plasticity/cohesion, drainage class, per-zone depth.
2. Terrain context: slope, depressions, flow accumulation, water bodies, vegetation cover, compaction/footprint frequency.
3. Forcing: rainfall/snowmelt, temperature (freeze/thaw), evaporation, vehicle/character loads and contact events.
4. Target: visual fidelity (mud material blend, ruts), gameplay traction/physics needs (Chaos physical materials, friction), persistence and budget (RTX 2050 4 GB, mobile/desktop).

## Principles

- **Soil water balance is the backbone.** Track bounded volumetric water content per cell/zone: infiltration from rainfall (limited by infiltration capacity), percolation/drainage, evapotranspiration, runoff to/from neighbours, and saturation. Units: mm water depth or volumetric fraction `θ` (m³/m³, 0..porosity).
- **Infiltration is rate-limited.** Dry crusty soil absorbs slowly at first (infiltration capacity ~2–20 mm/h) until wetted; sandy soil can exceed 100 mm/h. Once rainfall exceeds infiltration + drainage, ponding and runoff occur. Use Green–Ampt/Horton-like capacity or a simple capacity + decay model scaled to gameplay.
- **Saturation separates wet from mud.** Field capacity (water held against gravity, ~0.2–0.4 `θ`) keeps soil damp; saturation (near porosity, ~0.4–0.6) produces free water/ponding and loss of strength. Mud requires *saturation* near the surface, not just damp appearance.
- **Strength depends on water and texture.** Mud/shear strength drops sharply as saturation rises, especially for clay/silt; sand drains fast and firms quickly, clay stays greasy longer, peat is weak when wet. Use per-soil shear/bearing curves and hysteresis; frozen soil is strong until thaw.
- **Compaction and ruts are state changes.** Footprints/tire contacts compress soil (reduce porosity locally, push displaced material into rims), deepen with repeated passes and wetter soil, collect water, and dry/crust over time. Store sparse stamps keyed by cell ID rather than rewriting the whole field.
- **Slope matters for both water and stability.** Steep saturated slopes drain and fail more easily; use slope from heightfield and hydrology flow accumulation. Do not let mud form on steep rock faces.
- **Gameplay reads the same snapshot.** Physical materials/friction, character movement, vegetation habitat and materials must use the same bounded soil state (moisture/saturation/frozen/trail depth), converted to Unreal units correctly.

## Algorithm Selection

| Need | Method | Notes |
| --- | --- | --- |
| Macro soil moisture across terrain | Coarse cell grid (e.g., 2–16 m) water balance integrated at low frequency (0.2–2 Hz or larger dt) | Cheap; drives materials, biome, puddles, traction |
| Visual mud blend and wet-darkening | Landscape layer/RVT + MPC (moisture/saturation) + soil material functions | Reads field; no per-pixel simulation |
| Tracks and footprints | RVT/render-target stamp or deferred decal + persisted stamp list | Budget per frame; persists across save/load |
| Vehicle/character traction | Chaos physical material profiles switched by saturation/soil class or runtime material instance | Use wheel/contact queries; avoid per-tick asset swap |
| Soft-ground sinkage | Suspension/character movement penetration via query + damping; optional particle/vertex cues | Full deformable terrain is expensive; bounded zones only |
| Slope failure | Threshold on saturation + slope + cohesion; event triggers slump/scar mask | Coarse hazard map; not full geotech solver |
| Frozen soil | Temperature state + hysteresis; suppresses infiltration, raises strength | Couple to snow/ice skill |
| Soil water offline validation | Deterministic Python bucket model (`templates/soil_water_balance.py`) | Mass ledger + unit tests |

## Native Unreal 5.8.4 Workflow

1. Build a soil-class map (landscape layer/texture or PCG attributes) and a `UMaterialParameterCollection` (`SoilWater`, `DeepFrozen`, `MudAmount`, `SoilTemperatureC`). Keep fields per cell in a C++ subsystem or Blueprint-friendly array.
2. Initialize water content from climate/season (field capacity × factor) and define per-soil parameters table (porosity, field capacity, infiltration capacity, drainage rate, shear curve).
3. On each fixed soil step: add infiltration limited by capacity and available pore space; route excess to runoff/neighbour cells or water bodies; apply drainage/percolation and ET; clamp; update saturation state with small hysteresis.
4. Publish `MudAmount = smoothstep(field_capacity, porosity, theta)` and `Wetness` to MPC/RVT; blend landscape soil material with dark glossy film when saturated and mud tint/normal where churned; add puddles from `ue-surface-water-and-capillarity` at low spots.
5. Trails/deformation: on vehicle/character contacts, sample cell moisture, compute sinkage depth from load/strength, write a footprint/rut stamp to a bounded RVT or decal pool; displace rim in normal/height where material supports; record stamp in persistence list. Trails darken/wet and later dry; heavy rain fills them.
6. Physics coupling: map soil class + saturation + frozen to `UPhysicalMaterial` profiles or runtime friction/softness parameters used by wheel/character systems; expose a `QuerySoilAt(Location)` API. Test traction on dry/wet/saturated/frozen soil and with loads.
7. Slope stability: at low frequency mark cells where slope > friction angle and saturation high; trigger visual scar/slump mask or notify erosion skill; limit active hazard cells.
8. Persist per-cell water content + sparse trail stamps + frozen state via `ue-world-simulation-state`; on reload recompute visuals deterministically.
9. Render captures in dry, rain-soaked, saturated-mud and frozen states with a vehicle/character path; inspect traction, material blending, puddle locations, trail persistence.
10. Profile frame and tick costs; reduce grid update rate or cell resolution on Low tier.

## Key Parameters and Starting Ranges

| Parameter | Sand | Loam | Clay | Peat | Notes |
| --- | --- | --- | --- | --- | --- |
| Porosity (m³/m³) | 0.35–0.45 | 0.40–0.52 | 0.45–0.60 | 0.70–0.90 | Saturation ceiling |
| Field capacity | 0.10–0.18 | 0.20–0.30 | 0.30–0.40 | 0.45–0.65 | Held against gravity |
| Infiltration capacity (mm/h) | 50–200 | 10–40 | 1–10 | 5–30 (wet) | Rate limit; crust reduces |
| Drainage/percolation | fast | moderate | slow | very slow | To deeper layer/neighbours |
| Saturated shear strength (kPa) | 0–10 (friction) | 5–25 | 5–20 | 2–10 | Game-tuned relative to dry |
| Rut depth multiplier | 0.5–1.0 | 1.0–1.5 | 1.3–2.0 | 2.0–3.5 | Deeper in wet peat/clay |
| Step frequency | 0.5–4 Hz | — | — | — | Decouple from render frame |
| Cell size | 2–8 m gameplay; 16–64 m regional | — | — | — | Coarse for moisture, stamps near camera |
| Freeze threshold | 0 °C ± 1 | — | — | — | Hysteresis 1–2 °C |

## Realism Standards

- Damp ground darkens and loses dust; mud appears where water accumulates and where wheels/feet churn; dry ridges/rocks stay firm.
- Ruts/footprints show compression with raised rims, hold water briefly, soften with rain and fade/crack as they dry; they do not appear on asphalt/rock.
- Vehicles/characters slip, sink slightly or throw mud consistent with state; deep mud slows dramatically, wet clay is greasy, wet sand firms quickly when drained.
- Puddles sit in depressions/wheel ruts; water does not stand on steep saturated slopes without draining or slumping.
- Trails persist through save/load and gradually disappear/refill; visual state matches returned collision/friction values.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Mud everywhere after light drizzle | Threshold too low / saturation confused with dampness | Keep mud gated near high saturation; test with rain < infiltration capacity |
| Traction changes but visuals stay dry | Physics and material read different state | Publish one snapshot to both; verify `QuerySoilAt` matches MPC |
| Puddles on slopes/hills | No depression/slope mask | Route excess downhill / hydrology low cells; only pond where slope is low |
| Trail stamps explode memory | Per-frame full-res RVT or unbounded decals | Persist sparse stamps, pool decals, update local RVT regions |
| Save/load loses mud or ruts | Trail stamps not stored or re-applied | Persist sparse stamp list and moisture; rebuild RVT/decals on load |
| Soil never dries | No ET/drainage or dt scaling error | Clamp rates to real time; check time-scale conversion |
| Tick spike when many vehicles | Per-contact full grid updates | Queue contact stamps, budget per frame, decouple soil step from contacts |
| Frozen ground still absorbs rain | Not gating infiltration by temperature | Reduce infiltration to ~0 when frozen; track thaw lag |

## Performance and Hardware Notes

- Coarse grid + material readback is cheap; keep soil step at low frequency and update only active/dirty cells.
- Trails via RVT or pooled decals, never unique materials per track; budget stamp writes and resolution (512–2048).
- Physics: reuse a few physical material profiles rather than per-tile assets; query only contacting wheels/feet.
- RTX 2050 4 GB: avoid terrain tessellation/Virtual Heightfield for every trail; use normal/parallax detail near camera and material-only wetness at distance; measure with `ue-environmental-simulation-profiling`.
- On 16 GB RAM, keep per-cell arrays compact (moisture/frozen/class bytes); trail stamps stored in bounded ring buffer plus persisted key events.

## Verification

1. Offline: run `templates/soil_water_balance.py` test (dry/wet cycles, infiltration-limited rain, runoff, drainage, mass ledger) and verify determinism/JSON schema.
2. State checks: monotonic saturation thresholds, no NaN, bounded 0..porosity; frozen gating; persisted stamps reload identically.
3. Native: spawn fixture with soil subsystem; read back `QuerySoilAt` at dry/wet/mud/frozen points and compare with MPC/physical material; no errors.
4. Rendered/gameplay: drive a vehicle/character through dry road → wet → mud → frozen; capture traction telemetry and renders; inspect visual mud alignment and ruts; save/load and re-check.
5. Report measured tick/frame cost and hardware profile.

## Provenance and Licensing

Research references: SoilMachine README (MIT per README; soil/terrain synthesis background, no code copied), SimpleHydrology README (MIT per README), landlab (MIT; hydrology concepts), pysheds (GPL-3.0; consult only), taichi_elements (MIT; MPM granular/snow background), SafeLand/soil-mechanics standard physics knowledge. No third-party code or text copied. Native APIs: UE 5.8.4 `UPhysicalMaterial`, `UMaterialParameterCollection`, `ARuntimeVirtualTextureVolume`, `ALandscapeProxy`, Chaos physical material headers (see references). See [references/soil-physics.md](references/soil-physics.md), [references/provenance-and-licenses.md](references/provenance-and-licenses.md), and [workflows/soil-and-mud-workflow.md](workflows/soil-and-mud-workflow.md).
