---
name: ue-surface-water-and-capillarity
description: "Author surface water films, puddles, gravity rivulets, porous-material capillary rise and drying cycles in Unreal Engine 5.8 using bounded wetness snapshots, Material Parameter Collections, Runtime Virtual Textures and native materials."
---

# Surface Water and Capillarity

## Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Surface hydrology presentation specialist: water films, puddles, rivulets, capillary wicking on masonry/wood, wet-darkening and drying.
- **Capability IDs:** `surface-water-capillarity-authoring` (knowledge-only), coordinates with `precipitation-surface-native-authoring`, `precipitation-surface-native-authoring`-owned precipitation timing and `soil-ground-interaction-authoring` for infiltration.
- **Execution Route:** `UNREAL_CPP` / native materials + MPC/RVT; offline masks via `terrain_hydrology_analyze` and Python templates.
- **Offline Maturity:** L2 knowledge + L3 offline masks/templates; L5 live rendered certification is recorded by fixtures, never assumed.
- **Coordinates with:** `ue-precipitation-and-surface-response` (rain/snow presentation and contact), `ue-soil-and-ground-interaction` (infiltration, soil saturation), `ue-ocean-and-coastal-simulation` (open water), `ue-weathering-and-decay-simulation` (long-term staining), `ue-materials-rendering` / `ue-material-layering` (shader response), `ue-vehicle-physics-engineering` (wet traction), `ue-world-simulation-state` (persisting wetness).

## Activation Conditions

Activate for: rain on glass, window rivulets, puddles, runoff across surfaces, damp or wetted walls, capillary rise in brick/stone/wood, wet-darkening, drying/film evaporation, drainage masks, splash decals, water sheeting on roofs/roads. Do not activate for open-ocean waves (use `ue-ocean-and-coastal-simulation`), bulk fluid simulation (use `ue-environmental-fluid-dynamics`), or snowfall accumulation (use `ue-snow-ice-cryosphere`).

## Required Inputs

1. Surface class per zone/material (concrete, asphalt, glass, brick, wood, metal, foliage) with porosity, roughness, absorption and initial wetness.
2. Drainage/geometry context: up-facing normal, slope, local depressions, roof/shelter occlusion, ledges/overhangs.
3. Forcing: rain intensity (mm/h), duration, temperature (°C), relative humidity, wind speed (m/s), game-time scale.
4. Budget: camera distances, screen coverage, target hardware tier (baseline RTX 2050 4 GB VRAM), persistence needs.

## Principles

- **Two coupled layers, never one scalar.** Separate a thin *film/saturation* store (0..1, drives albedo/roughness) from a *standing-water depth* store (metres, drives puddle normals, refraction and ripples). A surface can be damp without ponding, and ponded without being saturated everywhere.
- **Puddles are topology, not noise.** Water ponds at depressions and hydraulic sinks identified from heightfields/hydrology accumulation, limited by slope and depression storage. Random world-aligned noise produces floating puddles on walls and ridges; use it only for micro-detail at sub-centimetre scale.
- **Drainage is directional.** On vertical surfaces and steep faces, water runs down with a speed set by film thickness and surface energy; on glass, rivulets form where droplets coalesce and leave clean trails. Encode gravity direction in tangent space for window/UV-local shaders.
- **Capillarity is a porous-media effect.** In porous materials, water wicks upward against gravity to the capillary height `h ≈ 2 γ cos θ / (ρ g r_pore)` (≈ 2.7 mm for 1 mm water-filled pores; much higher for small pores and low contact angle). For brick/plaster/wood, drive a *capillary band* mask above the wet line: height rises with saturation and time, lags behind rain, and retreats slowly during drying.
- **Hysteresis and time constants.** Wetting is fast (seconds to minutes for non-porous surfaces), drying is slow (minutes to hours), and porous walls dry slowest. Use exponential relaxation with clamped rates and separate wetting/drying time constants, never a linear ramp tied to frame rate.
- **Shelter and occlusion.** Roof overhangs, eaves, tunnels and tree canopies block direct rainfall. Use analytic occlusion volumes/masks or a baked shelter weight so rain does not wet sheltered ground; wind-driven rain can wet exposed vertical faces (up to ~45° tilt) while up-facing roofs saturate first.
- **One shared snapshot.** PBR materials, Niagara splashes, vehicle traction, footprints and gameplay queries must read the same bounded wetness snapshot (CPU fields + MPC/RVT mirror), not independent ad-hoc values.

## Algorithm Selection

| Need | Method | Why / limits |
| --- | --- | --- |
| Dampness on many surfaces, no standing water | Per-zone scalar + MPC film/saturation, RVT for macro variation | Cheapest; no per-pixel simulation; use surface masks |
| Puddles over terrain/roads | Offline depression/flow accumulation from heightfield (`terrain_hydrology_analyze`, `templates/surface_runoff_mask.py`) → RVT/puddle mask | Deterministic, physically placed; refresh only when terrain changes |
| Focal puddles with live ripples/refraction | Thin translucent/refractive plane or Water Body Custom only at camera focal area | Budget-limited; do not cover the whole world |
| Rain on glass rivulets | UV-local material with droplet normal + gravity advection + merge trails | No per-drop CPU; shader-only; respect window UV island orientation |
| Capillary rise on walls | Porous-band material function driven by film + saturation + material porosity | Use vertex/height gradient masks; avoid per-pixel iterative sim |
| Running film/sheet on roofs | Directional flow map derived from slope/normal + MPC film depth | Analytic; combine with drip Niagara at edges |
| Splash rings and drip impacts | Niagara CPU/GPU sprite or material ripple decals near camera only | Cull by distance; budget particles |

## Native Unreal 5.8.4 Workflow

1. Export/cache offline masks: heightfield → `terrain_hydrology_analyze` (or engine `surface_runoff_mask.py`) → per-cell depression depth, flow direction and slope; store as textures or JSON.
2. Create `UMaterialParameterCollection` with scalar parameters `RainIntensity`, `WetnessBias`, `TemperatureC`, `TimeSeconds` and vector parameters `WindDirection`, `WetnessRegion`; add to all relevant materials.
3. Build a Material Function `MF_SurfaceWetness`: combines surface mask (slope/up-vector/shelter), film scalar and puddle depth → darkens base colour (multiply toward 0.35–0.6), lowers roughness toward 0.02–0.12 as film grows, reduces normal-map strength and adds ripple normals only where puddle depth > threshold.
4. Use `ARuntimeVirtualTextureVolume` + landscape/static-mesh RVT for macro wetness/puddle coverage at 512–1024 resolution; bias to avoid z-fighting; stream puddle depth as R or RG8.
5. For window glass: author a tiled material with droplet normal texture, a flow-map trail layer and a "merge" threshold; drive with `TimeSeconds` scaled by film thickness; add condensation/fog at high humidity and low temperature; keep refraction/opacity to one pass.
6. Wire a world controller (C++ subsystem or Blueprint) that integrates bounded per-cell state: `film += rain*(1-shelter)*dt - drain - evap`, `puddle += runoff_in - infiltration - overflow_out`; clamp and mirror to MPC/RVT each tick group. Use fixed-timestep accumulation so time-scale changes do not change totals.
7. Hand off: `GetWetnessAt(Location)` for `ue-vehicle-physics-engineering` and material physics; splash selection for Niagara; stain seeds for `ue-weathering-and-decay-simulation`.

## Key Parameters and Starting Ranges

| Parameter | Typical range | Notes |
| --- | --- | --- |
| Rain intensity | 0.5–30 mm/h (light–storm) | 30 mm/h ≈ 0.0083 mm/s; accumulate in mm then convert to film thickness |
| Film thickness threshold | 0.05–0.3 mm | Visible specular change begins around 0.05–0.1 mm |
| Puddle minimum depth | 1–5 mm | Below ~1 mm treat as film; depth decides ripple amplitude |
| Wetting time constant | 2–20 s (non-porous) | Longer for porous materials |
| Drying time constant | 120–1800 s | Scale with temperature, wind and RH; porous walls slowest |
| Puddle drainage rate | 0.2–3 mm/min | Slope-dependent; steep roads drain quickly |
| Capillary band height | 0.05–0.4 m (masonry), 0.2–1.0 m (fine pores) | Driven by pore radius/contact angle; never exceed 1.5 m for game readability |
| Albedo darkening factor | 0.45–0.75 of dry value | Wet asphalt/sand darkens strongly; metal/glass much less |
| Roughness dry → wet | 0.7→0.15, 0.4→0.06 | Keep material-specific, never a global constant |

## Realism Standards

- Wet materials darken, become glossier and lose fine normal detail until a continuous film forms; puddles show Fresnel reflection, refraction, and rain-ring ripples.
- Puddles sit in low ground, gutters and depressions; steep slopes stay damp-drained rather than pooled.
- Windows show droplets that stick, slide, merge and leave trails; the pattern is gravity-aligned and changes over time.
- Porous masonry shows a damp band above the wet line with darkening and salt/efflorescence hints on drying; wooden surfaces darken and swell at exposed edges.
- Drying starts at edges, shallow films and sun/wind-exposed zones before puddle cores disappear.

## Common Mistakes and Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Floating puddles on walls or ridges | World-noise mask used instead of slope/depression mask | Restrict puddle coverage to `up.z > 0.85` and hydrologically routed low cells |
| Uniform wetness everywhere including under roofs | No shelter/occlusion input | Subtract shelter mask per-cell; verify sheltered zone in fixture |
| Window rivulets slide in a fixed direction | UV-local shader ignores tangent orientation | Pass gravity in tangent space or bake world-down into the material |
| Wet surfaces look black or metallic | Darkening factor too aggressive, roughness below physical floor | Clamp albedo ratio to 0.4–0.75 and roughness ≥ 0.02; inspect under neutral lighting |
| Puddles pop in/out across frames | Binary threshold with no hysteresis | Add hysteresis band (e.g., on 0.4, off 0.25 mm) and temporal smoothing |
| Runoff overwhelms performance | Simulating per-drop or per-texel CPU fluid | Use masks + analytic relaxation; confine real fluid to focal areas |
| Seams between streamed cells | Independent cell summaries | Exchange boundary flux, share fixed edge samples |

## Performance and Hardware Notes (RTX 2050 4 GB / 16 GB RAM)

- Keep wetness logic in MPC/RVT and shader math: no per-pixel simulation, no CPU reads of render targets.
- Use one 512–1024 RVT for macro wetness; pack film, puddle and shelter into channels. Refresh the RVT only when state changes meaningfully (not every frame for static light rain).
- Limit refractive/translucent puddle geometry to the camera neighbourhood; full-screen refraction and planar reflections are expensive at 4 GB VRAM.
- Particle splashes: cap counts with distance-based scalability; prefer sprites/deferred decals over particle meshes; disable reflections on low tier.
- Use fixed-step state updates at 1–10 Hz for macro wetness; interpolate presentation in the shader.

## Verification

1. Offline: run `templates/surface_runoff_mask.py` on a synthetic slope/depression heightfield; confirm puddles only in basins, mass balance of the ledger, and deterministic SHA-256.
2. Material readback: confirm `UFUNCTION`/reflection check or PIE readback that MPC scalars change with rain rate and shelter.
3. Rendered sequence: dry → rain onset → peak → drying at the same camera; capture sheltered vs exposed zones and a window close-up; inspect at 100% crop.
4. Coupling: confirm traction/wetness query and splashes follow the same snapshot; save/load restores wetness; verify zero shader compile errors and no streaming spikes.
5. Record evidence with map, commit, cvars and capture metadata (`ue-environmental-visual-assessment`).

## Provenance and Licensing

Original SDK guidance synthesized from pinned research: pysheds (GPL-3.0, consult only), landlab (MIT), SimpleHydrology (MIT per README), SoilMachine (MIT per README) and open-meteo (AGPL-3.0, format reference only). Native API checks: UE 5.8.4 `MaterialParameterCollection`, `RuntimeVirtualTextureVolume`, `WaterBodyCustom`, `WaterZone`. See [references/provenance-and-licenses.md](references/provenance-and-licenses.md), [references/surface-water-physics.md](references/surface-water-physics.md), and the [integrated workflow](workflows/wet-surface-and-capillary-workflow.md).
