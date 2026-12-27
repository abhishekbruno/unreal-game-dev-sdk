---
name: ue-snow-ice-cryosphere
description: "Author snow accumulation, degree-day melting, wind redistribution, snow footprints, ice, frost and cryosphere states in Unreal Engine 5.8 using bounded snow fields, RVT/landscape layers, materials, Niagara and native lighting."
---

# Snow, Ice and Cryosphere

## Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Cryosphere specialist: snow coverage and depth, drifting, melting/refreezing, footprints/slush, ice/frost surfaces, winter lighting and seasonal transitions.
- **Capability IDs:** `snow-ice-cryosphere-authoring` (knowledge-only); coordinates with `ue-precipitation-and-surface-response` (snowfall/contact), `ue-soil-and-ground-interaction` (melt infiltration/frozen soil), `ue-vehicle-physics-engineering` (snow traction).
- **Execution Route:** `UNREAL_CPP` + MPC/RVT/landscape layers/materials/Niagara; offline Python degree-day model template.
- **Offline Maturity:** L2 knowledge + L3 offline model; L5 only with recorded rendered/capture evidence.
- **Coordinates with:** `ue-precipitation-and-surface-response`, `ue-surface-water-and-capillarity` (meltwater), `ue-dynamic-weather` (temperature/precipitation state), `ue-environmental-wind` (drifting), `ue-weathering-and-decay-simulation` (freeze-thaw damage), `ue-vehicle-physics-engineering` / `ue-material-physics-engineering` (traction), `ue-world-simulation-state` (persistence), `ue-environmental-visual-assessment`.

## Activation Conditions

Activate for: snow accumulation/melting, snow footprints or tracks, blizzard deposition, frost/ice on surfaces, frozen lakes, permafrost, avalanche-prone slopes, seasonal winter look, icicles, snow drift. Do not activate for snow particle-only effects alone (use `ue-precipitation-and-surface-response`/`ue-niagara-environmental-fx`) or traction physics alone (use vehicle/material physics).

## Required Inputs

1. Surfaces: terrain heightfield/slope/aspect, up-facing normals, roofs/ledges/shelter, road/urban heat masks, water bodies for ice.
2. Climate forcing: air temperature (°C), precipitation rate and phase, wind speed/direction, humidity, solar exposure, time step and season/time scale.
3. Material/asset state: surfaces to be snowed (landscape, static meshes, foliage) and their material IDs; snow vs ice appearance targets.
4. Interactions: footprints/tire tracks, snowball/character interaction, melting runoff and puddles, gameplay traction query; budget and target hardware (RTX 2050 4 GB).

## Principles

- **Accumulation is gated by temperature, slope and shelter.** Snow accumulates where precipitation falls as snow (`T < ~1–2 °C`), surfaces face up (`normal.z` above threshold), slope is below avalanche/retention limits (~45–55°), and surfaces are not sheltered by roofs/eaves. Wind moves snow from windward to leeward slopes and lee of obstacles.
- **Depth is a bounded field.** Maintain snow depth (metres, 0..max ≈ 0.5–1.5 m) as a low-resolution field (landscape/RVT/vertex data) with spatial variation, not a uniform white overlay. Wind redistribution and slumping smooth slopes. Cap depth per region; excess compacts or slides.
- **Melt uses degree-day physics.** Snowmelt `M = DDF × max(0, T - T_melt) × dt` with degree-day factor ≈ 2–6 mm/°C/day for seasonal snow (much higher in rain-on-snow events). Meltwater becomes surface runoff/wetness and infiltrates soil. Refreezing at night forms ice crusts.
- **Albedo and light respond.** Fresh snow albedo ~0.8–0.9 with strong multiple scattering and blue-shadow fill; aged/dirty snow 0.5–0.7; compacted/wet snow darker and glossier. Snow is not pure `(1,1,1)` diffuse; use subsurface/backscatter and sparkle only at close range.
- **Compression leaves readable trails.** Footprints/tire tracks subtract depth and compact a rim; the trail compresses snow into a smooth, darker, glossier surface with raised edges. Trails persist until snowfall buries them or melt removes them.
- **Ice is a distinct state.** Frozen water surfaces, frost on glass/roofs, and icicles have low roughness, transmission/refraction or clear-coat response, and thresholded freezing based on temperature and duration. Ice melts before snow on sunlit surfaces.
- **Persist sparse change.** Store snow depth fields per cell or a sparse set of splat/height modifications plus global weather state; regenerate baseline from climate when reloading; key trails by stable cell IDs and timestamps.

## Algorithm Selection

| Need | Method | Notes |
| --- | --- | --- |
| Macro snow coverage across landscape | Landscape layer weight + RVT snow mask driven by depth field | Cheap, blends with terrain materials |
| 3D depth appearance on roads/props | WPO/tessellation or material parallax from RVT depth; vertex colours on props | Tessellation budget; parallax cheaper at distance |
| Footprints/trails | RVT height/depth splat or render-target accumulation stamping | Persist trail layer; bound update area; avoid per-frame full RVT writes |
| Snowfall flakes/spindrift | Niagara (GPU) with depth/wind alignment | Visual only; budget particles |
| Seasonal/daily melt prediction | Offline Python degree-day model (`templates/degree_day_model.py`) or runtime low-frequency integrator | Deterministic; test drift with mass ledger |
| Frozen water/ice overlay | Material state on water/road surfaces + temperature threshold | Ice transition with hysteresis, not instant toggling |
| Foliage snow | Per-instance material snow mask by up-facing vertex normal | Do not vertex-edit every foliage instance on CPU |

## Native Unreal 5.8.4 Workflow

1. Set up shared state in a `UMaterialParameterCollection` (`SnowAge`, `SnowDepthScale`, `TemperatureC`, `MeltRate`, `WindDir`) and a weather controller that owns temperature/precipitation state.
2. Create a landscape material layer for snow driven by macro RVT/depth texture; blend albedo, roughness, normal and sparkle by depth (0–2 cm transition, depth-based smoothness), keeping dirt/road melt masks.
3. For meshes/props: add a snow material function using world normal Z, depth field sample (RVT), and object height; keep snow off vertical/down-facing faces; add sheltered exclusion via occlusion masks where needed.
4. For trails: render stamps (footprint/tire shape with depth + rim normals) into an RVT/render target at interaction points, limited per frame; decay/blend trails into the macro field with distance/age; on reload, restore from persisted trail records.
5. Update the snow field at low frequency (e.g., 0.2–2 Hz or event-driven): accumulation from precipitation × (1 - shelter) × slope factor; wind drift; melt from temperature (degree-day); refreeze; route melt to the wetness/runoff system.
6. Add Niagara for falling snow and wind spindrift; align flake velocity with shared wind vector; scale particle count with intensity and quality tier.
7. Drive winter lighting/sky tone with `ue-dynamic-weather` and `ue-atmospheric-scattering` (higher low-sun softness, cooler shadows); keep exposure consistent when snow coverage changes albedo.
8. Verify seasonal loop: autumn rain → first snow → accumulation → freeze/thaw → melt and wet ground; inspect footprints persisting across save/load.

## Key Parameters and Starting Ranges

| Parameter | Range | Notes |
| --- | --- | --- |
| Snow threshold temperature | -1 to +2 °C | Rain/snow mix band; use hysteresis |
| Max snow depth | 0.2–1.5 m | Gameplay/climate dependent; clamp and compact overflow |
| Slope retention limit | 40–55° | Above this, slumping/avalanche risk |
| Degree-day factor (DDF) | 2–6 mm/°C/day | Rain-on-snow can raise effective melt several-fold |
| Albedo fresh → aged | 0.80–0.90 → 0.50–0.70 | Never pure 1.0; dirty snow lower |
| Roughness fresh → wet/ice | 0.7–0.9 → 0.1–0.3 | Ice adds clear-coat-like gloss |
| Footprint depth | 3–15 cm | Deeper in fresh deep snow; compact trail |
| Snowfall visual (Niagara) | 0 at clear, 200–2000 near-camera flakes | Scale with intensity & quality tier; GPU simulation |
| Trail persistence | Buried by 1–3 cm new snow / melt | Store timestamps and depth stamps |
| RVT resolution | 512–2048 for playable patch | Higher only near interaction zone |

## Realism Standards

- Snow sits on up-facing surfaces, ledges, branches and roofs; undersides and sheltered zones remain clear; windward ridges are scoured, leeward slopes deepened.
- Surface transitions show depth and softness: fresh snow soft and bright, old snow dimmer and crustier, wet snow translucent/darker with puddles, ice glossy.
- Trails reveal compressed snow with rim shadows, filling gradually with new snow and slumping when melting.
- Melting produces dark, wet ground and puddles first in sunlit/road areas; icicles and frost appear on edges and shaded surfaces; shadows are cool/blue due to snow bounce.
- Snow particles move with wind and do not hover or fall through roofs visibly.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Snow on walls/undersides | Only depth scalar, no normal/shelter gating | Multiply by `saturate((normal.z - threshold)/range)` and occlusion mask |
| Uniform white blanket look | Global overlay without depth/melt variation | Use depth field, slope, aspect, dirt and melt masks; vary albedo/roughness |
| Trails vanish on cell reload | Trail stamps not persisted | Key stamps by cell ID/timestamp; persist & rebuild RVT splat |
| Snow pops when weather changes | Binary switch or big time step | Hysteresis on rain/snow threshold; fixed-step field integration |
| Melting leaves no wet ground | Melt not routed to wetness/runoff | Feed meltwater to `ue-surface-water-and-capillarity` and soil |
| Huge GPU cost in blizzard | High particle count + high RVT updates + tessellation | Cap particles, update RVT only near camera/low rate, reduce tessellation |
| Snow overly bright/blown out | Albedo 1.0 + auto exposure | Use physical albedo and tune exposure/EV; test in daylight |

## Performance and Hardware Notes

- Prefer RVT/landscape layers and vertex colours over per-instance geometry edits; keep snow field resolution bounded (e.g., 256²–1024² per active region).
- Trail RVT updates limited to local area and budgeted per frame; avoid full-region clears every frame.
- Niagara snow is GPU-only with fixed bounds and distance culling; particle counts scale with scale tier; no CPU collision for every flake.
- Avoid high tessellation for snow displacement on full-screen terrain on the RTX 2050; use parallax/normal detail at distance and reserve tessellation for near ground.
- Track RVT memory and material instructions within the 4 GB VRAM budget during `ue-environmental-simulation-profiling` runs.

## Verification

1. Offline: run `templates/degree_day_model.py` with accumulation/melt cycles; assert mass ledger consistency (snow + melt + runoff) within tolerance and deterministic outputs; check schema of snow-state templates.
2. Native: spawn/configure snow controller; verify readback of temperature, snow depth and trail state; confirm engine logs show no errors.
3. Rendered: accumulation → peak → melt sequence at a fixed camera; footprint/trail close-up before/after save/load; night/day and sun/shadow captures; inspect snow placement on vertical walls and sheltered areas.
4. Coupling: traction profile switches with snow depth; meltwater wets surfaces; freeze-thaw cycles feed weathering.
5. Record measured frame costs at 720p/1080p across quality tiers; report limitations honestly and mark unverified gates NOT_VERIFIED rather than claiming certification.

## Provenance and Licensing

Original SDK guidance; research background includes taichi_elements (MIT; MPM snow as a reference only), open-meteo (AGPL-3.0; data format reference only), FARSITE/weather references (no code adapted), and UE 5.8.4 native headers for `ULocalFogVolumeComponent`, `UVolumetricCloudComponent`, `URuntimeVirtualTextureComponent`, `UMaterialParameterCollection`, `UInstancedStaticMeshComponent`. See [references/snow-ice-physics.md](references/snow-ice-physics.md), [references/native-snow-ice-api.md](references/native-snow-ice-api.md), and [workflows/snow-accumulation-and-melt-workflow.md](workflows/snow-accumulation-and-melt-workflow.md).
