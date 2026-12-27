---
name: ue-environmental-wind
description: "Drive coherent Unreal Engine 5.8 wind across foliage, particles, cloth, wind-driven rain, snow and ocean state using a shared directional/gust snapshot, shelter masks and budgeted shader deformation."
---

# Environmental Wind

## Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Shared wind specialist: wind vector/gust state, direction conversion, shelter, foliage WPO, particle advection, cloth/water coupling and wind-driven precipitation.
- **Capability IDs:** `environmental-wind-native-authoring` (knowledge-only).
- **Execution Route:** `UNREAL_CPP` + Material Parameter Collection + native materials/Niagara; engine `UWindDirectionalSourceComponent` where appropriate; no paid wind plugins.
- **Maturity:** L2 knowledge; L5 only from recorded captures/measurements.
- **Coordinates with:** `ue-computational-botany` (branch hierarchy/vertex data), `ue-dynamic-weather`, `ue-precipitation-and-surface-response`, `ue-snow-ice-cryosphere` (drifting snow), `ue-ocean-and-coastal-simulation` (sea state), `ue-environmental-disturbance-recovery` (windthrow/fire spread), `ue-niagara-environmental-fx`, `ue-materials-rendering`, `ue-environmental-simulation-profiling`.

## Activation Conditions

Activate for: foliage sway, wind through forest/grass, branch/leaf motion, wind gusts, shelter around buildings/terrain, wind-driven rain/snow, cloth wind coupling, particle advection, storm wind speed/direction, ocean/wave wind alignment. Do not activate for cloth simulation itself (use cloth/unreal physics skills) or VFX asset authoring alone (use Niagara skills).

## Required Inputs

1. Weather snapshot: base wind speed (m/s), direction (meteorological from vs vector to), gust amplitude/period, time, world origin/time scale.
2. Scene exposure: tree/grass species, branch stiffness/hierarchy data, shelter volumes (buildings, terrain, forest edges), particle/cloth consumers, ocean surface link.
3. Budget: target hardware (RTX 2050 4 GB), foliage density/distance, acceptable shader instruction/WPO cost, quality tiers.

## Principles

- **One wind snapshot, many consumers.** Publish wind vector, gust phase/strength, shelter and time via a single `UMaterialParameterCollection` and C++/Blueprint service; foliage, rain/snow particles, cloth, wind audio, fire spread and ocean foam read the same state. Never give each system its own random wind.
- **Units and direction are explicit.** Store wind in m/s with a vector (where it blows toward) in world space; convert to Unreal cm/s (×100) at native boundaries. Meteorological "from" direction is opposite the vector; document conversion. Unreal's `UWindDirectionalSourceComponent` and material wind nodes have their own conventions; verify sign against motion in a test capture.
- **Layered motion by frequency and element.** Trunk motion is low-frequency, small amplitude; branches medium; leaves/wind cards high-frequency fluttering. Use vertex colour/UV channels to encode stiffness, phase, branch level, and height so one material handles all trees with per-tree phase offset (stable world-position/cell hash, not per-frame random).
- **Gusts are coherent in space and time.** Combine steady wind + travelling gust fronts/waves (e.g., 1D/2D noise advected downwind or sum of sines with spatial phase) + local turbulence; amplitude scales with wind strength and shelter. Gust peaks should bend many trees together across a region, not each tree independently.
- **Shelter blocks/attenuates wind.** Buildings, walls, dense forest edges, valleys leeward zones reduce speed and turbulence; wind accelerates around corners and over ridges (qualitative). Use artist shelter volumes, terrain exposure sampling, or simple traces/height masks; avoid full per-frame physics wind solving.
- **Wind drives weather coupling.** Wind-driven rain/snow changes particle angle/speed and can wet exposed vertical faces; wind aligns wave direction/spread and whitecaps; gusts increase fire spread/spotting and blowdown risk; wind affects drying/ET. These systems should react to shared speed/direction without duplicating gust math.
- **WPO is a GPU cost and bounds risk.** World Position Offset disables some optimizations, moves bounds (culling/shadows pop), and multiplies overdraw cost. Keep instructions low, fade WPO with distance/LOD, keep tree WPO disabled beyond useful range, and rely on material scalability for Low tier.

## Algorithm Selection

| Need | Method | Notes |
| --- | --- | --- |
| Hero/static tree variants + mass foliage | Vertex-colour/UV phase/stiffness, WPO material driven by MPC | Stable phase; fade WPO at distance; budget shader instructions |
| Wind field with spatial variation | Low-res wind field texture/MPC + advected noise/gust wave | Cheap; unify with weather grid if available |
| Shelter | Baked/procedural shelter mask/volume, raycast on load, terrain exposure | Avoid per-frame traces per instance |
| Particle advection (rain/snow/spray/smoke) | Niagara forces/user parameters reading wind snapshot | Align spawn velocity + wind; scale particle counts |
| Cloth/flags | Native cloth wind or MPC-driven material WPO for lightweight cloth | Real cloth sim expensive; attachments/stiffness tuning |
| Physically motivated wind for offline planning | Log-law/terrain exposure approximation scripts | For design/validation; not runtime physics |
| Ocean/sea state | Shared wind direction/speed drives wave generation and foam bias | Smooth sea-state changes (10-60 s) |

## Native Unreal 5.8.4 Workflow

1. Define `WindState` struct/C++ subsystem or Blueprint library: `speed_m_s`, `direction_to_deg`, `gust_strength`, `time_s`, `shelter_bias`, `storm_intensity`; fixed/large tick update independent of render frame; deterministic noise for shared gusts.
2. Create `UMaterialParameterCollection` `EnvWind` with vector `WindDirectionWS` (unit vector toward), scalar `WindSpeed`, `GustStrength`, `WindTime`, `ShelterBias`, `SeaStateBlend`; assign to foliage/particle/water/wetness materials.
3. Author tree/grass meshes with vertex colours: R branch level/stiffness, G phase offset, B height/weights, A AO/leaf mask (or documented equivalent); use `ue-computational-botany` output for hierarchy.
4. Build `MF_WindWPO`: two/three sine/noise octaves with spatial phase (dot(position.xy, dir) * frequency - time * speed) + gust term; amplitude per stiffness/height; convert to world offset along wind + perpendicular flutter, with vertical droop small. Keep instructions minimal; quality tier macro selects octaves/amplitude.
5. Add native `UWindDirectionalSourceComponent` only if using engine foliage/wind-aware systems; ensure its direction/strength match shared snapshot; otherwise rely on MPC material/particles.
6. Particles: Niagara user parameters (`WindVector`, `WindSpeed`, `GustStrength`) advect rain/snow/spray/debris; align spawn cone/velocity (rain streaks follow wind; snow drifts/tumbles lightly); set fixed bounds and distance/LOD scaling; no CPU per-particle Blueprint.
7. Cloth/flags/WPO props: use native cloth wind if configured or MPC/WPO lightweight flags; keep simulation cost budgeted.
8. Weather coupling: `ue-dynamic-weather` sets wind target over time; ocean/sea state consumes wind direction/speed with smoothing; fire/disturbance reads snapshot; precipitation reads wind for rain angle and snow drift; shelter handoff to wetness (exposed vs sheltered).
9. Verification: fixed-camera captures for calm/steady/gust/shelter; check all foliage bends in coherent direction, phase doesn't pop, branches don't detach, rain/snow streaks align, cloth/particles follow, sea waves/foam align; inspect shadows/WPO bounds at distance; profile GPU/CPU at 720p/1080p across tiers.

## Key Parameters and Starting Ranges

| Parameter | Range | Notes |
| --- | --- | --- |
| Calm/light breeze | 0.5-3 m/s | Subtle leaf flutter |
| Moderate/strong | 4-10 m/s | Clear canopy motion, gusts |
| Gale/storm | 11-25 m/s | Strong bend, debris, wind-driven rain/snow |
| Extreme (reference) | >25 m/s | Blowdown/fire extreme; game-tuned |
| Gust amplitude | 20-60% of base | Peaks 1.5-2× base, 2-10 s period |
| Gust spatial wavelength | 20-200 m | Sets coherent wave across forest |
| Trunk bend | 0.5-3° typical (up to 5° gale) | Vertex WPO or bone/vertex animation |
| Branch/leaf flutter | 2-10 cm leaves/twigs; scale with level | Keep sub-pixel/shimmer bounded |
| WPO distance fade | 30-120 m (foliage type/tier) | Disable beyond, use impostor silhouettes |
| Rain streak tilt | up to ~15-35° from vertical | Derived from fall speed (6-9 m/s) + wind |

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Trees move in different directions | Independent phase/random wind or direction sign confusion | Single snapshot; convert meteorological from->vector; verify in capture |
| Whole forest pulses identically | No spatial phase variation | Add world-position phase wrapped by wavelength/gust wave; per-tree stable offset |
| Leaves shimmer or detach at distance | WPO too strong/high frequency, no fade, LOD mismatch | Attenuate by distance/LOD, lower octaves, fade WPO, match LOD vertex data |
| Shadow or culling pops | WPO bounds not accounted | Use bounds scale/conservative bounds, fade WPO before distance; test shadows |
| 4 GB GPU frame drop in dense forest | High instruction count WPO + overdraw + too many instances | Lower shader instructions/octaves, reduce density/shadow casting, LOD/HLOD, tier scalability |
| Rain falls straight in storm | Particle advection ignores wind or spawn velocity override | Drive spawn velocity/streak alignment from shared wind; test with gale |
| Cloth/boom flags ignore wind | Separate cloth wind not synced or wrong axis | Sync cloth wind actor/params to snapshot; verify axis/local space |
| Sheltered courtyard still blasted | No shelter input | Add shelter masks/volumes/traces; reduce speed/turbulence leeward |
| Ocean waves disagree with wind | Ocean uses static/old direction or no smoothing | Read weather wind, smooth Hs/period/direction over 10-60 s |

## Performance and Hardware Notes

- RTX 2050 4 GB: foliage overdraw + WPO + shadows dominate. Prefer 1-2 sine/noise octaves in WPO, minimal vertex instructions, WPO off past ~50-100 m, billboards/impostors for distant forests, lower foliage density/HLOD on Low/Medium.
- No per-frame CPU wind simulation per instance; compute gusts from shared math/MPC.
- Niagara: GPU particles, distance scaling, fixed bounds; wind-driven rain/snow particles should spawn near camera and disappear fast.
- Profile with `ue-environmental-simulation-profiling` at 1280×720 and 1920×1080 across Low/Medium/High/Cinematic; record actual costs and visual trade-offs.

## Verification

1. Offline: wind state unit tests (direction conversion, unit scaling, determinism), species skeleton/vertex data checks, gust coherence samples.
2. Native readback: spawn fixture with trees/particles/flags; verify MPC values propagate and wind direction sign matches expected motion; toggle shelter.
3. Captured sequences: calm vs gust vs gale, sheltered vs exposed, near/far forest; inspect coherent motion, no popping/detached branches, rain/snow alignment, WPO shadow artifacts.
4. Coupling: storm test verifies ocean/wetness/fire/vegetation respond consistently to same wind; save/load preserves weather/wind state.
5. Profile and record actual GPU/CPU timings and tier differences; report failures honestly.

## Provenance and Licensing

Original SDK; conceptual background only: UE 5.8.4 `WindDirectionalSourceComponent`, `MaterialParameterCollection`, `NiagaraComponent`, `InstancedStaticMeshComponent` headers; game-development-constitution PCG/Niagara notes (CC BY 4.0). No third-party code or assets copied. See [references/environmental-workflow.md](references/environmental-workflow.md) and `ue-computational-botany` for tree data conventions.
