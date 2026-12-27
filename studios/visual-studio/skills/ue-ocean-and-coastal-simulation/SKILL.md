---
name: ue-ocean-and-coastal-simulation
description: "Author Unreal Engine 5.8 ocean and coastal water: Gerstner and spectral wave state, Water Body Ocean zones, shoreline foam, depth-attenuated breaking, buoyancy handoff and laptop-class cost controls."
---

# Ocean and Coastal Simulation

## Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Ocean and coastal presentation specialist: sea states, wave trains and spectra, Water plugin ocean zones, shoreline masks, foam, shallow-water attenuation and buoyancy handoff.
- **Capability IDs:** `ocean-coastal-simulation-authoring` (knowledge-only); coordinates with `ue-environmental-fluid-dynamics` (free-surface solvers), `ue-fluid-interaction-engineering` (buoyancy and gameplay interaction) and `ue-surface-water-and-capillarity` (shore/beach wet films).
- **Execution Route:** `UNREAL_CPP` / Water plugin + native materials/Niagara; Python templates for sea-state validation and shoreline masks.
- **Offline Maturity:** L2 knowledge + L3 offline wave validation; L5 rendered certification comes only from recorded fixtures.
- **Coordinates with:** `ue-dynamic-weather` (wind and storm state), `ue-environmental-wind` (shared wind snapshot), `ue-volumetric-clouds` / `ue-atmospheric-scattering` (sky and lighting reflection), `ue-snow-ice-cryosphere` (freezing coasts), `ue-profiling-and-optimization` and `ue-environmental-simulation-profiling` (cost).

## Activation Conditions

Activate for: stormy ocean, sea state, waves, swells, surf, shoreline foam, beach waterline, tide, coastal cliffs, buoys, floating debris, ocean horizon, water body ocean setup, underwater view. For closed-lake/river flow or dam breaks use `ue-environmental-fluid-dynamics`; for rain puddles and window flows use `ue-surface-water-and-capillarity`; for gameplay buoyancy integration alone use `ue-fluid-interaction-engineering`.

## Required Inputs

1. Sea state: significant wave height `Hs` (m), peak period `Tp` (s), dominant wind/wave direction, fetch, Beaufort equivalent.
2. Geography: water depth/bathymetry grid, shoreline/island mask, beach slope, zone extents and world origin.
3. Positioning: camera distances (shore close-up, mid, horizon), time of day/weather, underwater needs.
4. Budget: target platform (RTX 2050 4 GB VRAM baseline) and acceptable wave/reflection fidelity.

## Principles

- **Spectrum before sine waves.** A realistic ocean is a sum of wave components whose energy follows a wind-sea spectrum (Pierson–Moskowitz/JONSWAP shape). Significant wave height is `Hs ≈ 4√m0`, where `m0` is the variance (integral of the spectrum). For a single dominant component, `Hs ≈ 2A`.
- **Dispersion relates length and period.** Deep-water waves obey `ω² = g k` (`k = 2π/λ`); in shallow water `ω² = g k tanh(k d)` slows and shortens them. Wave trains with wrong speed relative to wavelength look artificial.
- **Steepness must stay physical.** Gerstner steepness `Q_i` with sum `Σ Q_i k_i A_i ≤ 1` prevents loops and self-intersection. Cap total steepness around 0.7–0.9; break/foam when it approaches 1.
- **Shallow water transforms waves.** Depth `d` attenuates orbital motion by `tanh(k d)`, slows phase speed, and shoals amplitude. Waves break when `H/d` exceeds roughly 0.6–0.8; breaking is where shore foam originates.
- **Foam is evidence of energy.** Use two foam sources: whitecaps where crest Jacobian/steepness exceeds a threshold (wind-driven), and persistent shoreline foam where shallow depth + wave run-up meet geometry. Foam should form streaks and dissipate, not a uniform white film.
- **Wind and wave alignment.** Dominant wave direction follows the local wind/weather snapshot, with spread 15–45° for short wind seas and narrower spread for long swells. Rapid wind changes produce a lag before wave height builds (fetch-limited growth), not instant teleporting seas.
- **One shared sea-state snapshot.** Water material, shoreline foam, buoyancy queries, wind spray Niagara and weather presentation read the same state (Hs, Tp, direction, tide, foam bias) with explicit unit conversion (m/s → cm/s).

## Algorithm Selection

| Need | Native / offline method | Notes |
| --- | --- | --- |
| Open world ocean with gameplay queries | `AWaterBodyOcean` + `AWaterZone` + `UGerstnerWaterWaves` asset | Native, interacts with landscape via water info textures, supports buoyancy |
| Stylized or bounded ocean | `UGerstnerWaterWaveGeneratorSimple` | Tune `NumWaves` 8–16, amplitude/wavelength falloff, steepness |
| Hero ocean close-up / FFT surf | Custom material vertex displacement from FFT/render-target height + normal maps | Costs GPU; limit to focal region or use with LOD |
| Shallow shore break | Depth-aware material + foam mask from bathymetry/terrain depth texture | Waves attenuate and foam near `depth < breaking depth` |
| Tide/flood change | Parameterize water height / zone offset with clamped range | Update at low frequency; avoid re-creating water bodies at runtime |
| Buoyancy/floating debris | `UBuoyancyComponent` reading water body or wave height query | Gameplay state stays in `ue-fluid-interaction-engineering` |

## Native Unreal 5.8.4 Workflow

1. Create a `AWaterZone` covering the playable/ocean area; verify `ZoneExtent`, `bAutoIncludeLandscapesAsTerrain`, and tone `WaterInfoTextureArrayNumSlices` (2–4) against memory.
2. Add `AWaterBodyOcean`; set `OceanExtents` (XY metres converted to cm), `CollisionExtents`, `HeightOffset` for mean sea level, and enable/disable collision as needed.
3. Author `UGerstnerWaterWaves` with `UGerstnerWaterWaveGeneratorSimple` or spectrum generator: `NumWaves`, `MinWavelength`/`MaxWavelength`, `MinAmplitude`/`MaxAmplitude`, `AmplitudeScale`, `MainDirection`, `SpreadAngle`, `SmallWaveSteepness`, `LargeWaveSteepness`, `Seed`. Keep `MaxWaveHeight` readback for buoyancy bounds.
4. Assign the water material through `UWaterBodyComponent::SetWaterMaterial` or `GetWaterMaterialInstance()`; expose `HsScale`, wave direction, foam bias, shallow tint and refraction strength through a `UMaterialParameterCollection` shared with the weather controller.
5. Build the shoreline mask offline (`templates/sea_state_validate.py` plus a bathymetry/shore mask) or derive depth from the water info texture. Drive foam with `saturate((breakDepth - depth)/breakDepth)` plus crest whitecap term and animated shoreline run-up phase.
6. Underwater: configure `UnderwaterPostProcessSettings` / `UnderwaterPostProcessMaterial`, verify near-plane fog, light shafts and audio hooks.
7. Hook weather: `ue-dynamic-weather` publishes wind + storm intensity to the shared snapshot; interpolate `Hs`, `Tp`, direction and foam bias with 10–60 s smoothing so storms build and decay.
8. Verify with fixed cameras at shore close-up, mid-distance and horizon; compare foam and wave silhouette across sea states.

## Key Parameters and Starting Ranges

| Sea state | Wind (m/s) | Beaufort | `Hs` (m) | `Tp` (s) | Wavelength range | Steepness |
| --- | --- | --- | --- | --- | --- | --- |
| Calm | 0–3 | 0–1 | 0.1–0.3 | 3–5 | 1–15 m | 0.05–0.15 |
| Moderate | 6–10 | 3–4 | 0.6–1.5 | 4–7 | 3–40 m | 0.2–0.4 |
| Rough | 11–16 | 5–6 | 2.0–3.5 | 6–9 | 5–80 m | 0.35–0.55 |
| Storm | 17–25 | 7–8 | 4.0–8.0 | 8–12 | 10–150 m | 0.45–0.7 |
| Extreme (reference only) | > 25 | 9+ | 8–14+ | 12–16 | 20–300 m | 0.6–0.85 |

Other parameters: `NumWaves` 8–32 (Gerstner) or 16–64 spectral components; `AmplitudeScale` 0.6–1.2; `SpreadAngle` 20–45°; foam whitecap threshold 0.65–0.85 normalized steepness; breaker ratio `Hs/d` 0.5–0.8; water roughness 0.02–0.18; refraction strength 0.02–0.08; tide range 0.3–4 m (game-specific); WaterInfo slices 2–4; tessellation/wave mesh budget per quality tier.

## Realism Standards

- Waves travel in a coherent direction with spread, crests sharpen as steepness rises, and whitecaps appear on the steepest crests first.
- Shoreline foam follows the actual waterline and shallow bathymetry, with a wash-in/wash-out cycle; it never floats over dry ground or appears in deep calm water.
- Wave scale matches weather state and context: a storm ocean needs larger amplitude, longer period, higher steepness and denser foam than a lake-style calm.
- Horizon reads as continuous water with Fresnel sky reflection; shallow water tints toward the bed and damps waves; underwater view has consistent absorption/fog.
- Reflections and specular highlights are stable (no shimmering from over-driven normals); foam breaks into streaks rather than covering the surface uniformly.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Waves loop/self-intersect and look like sugar | Summed Gerstner steepness > 1 | Reduce `SmallWaveSteepness`/`LargeWaveSteepness`, amplitude or wave count; validate with `sea_state_validate.py` |
| Water plane cuts through terrain or leaks under cliffs | Zone extents/info texture do not include landscape or water height wrong | Expand `AWaterZone`, enable `bAutoIncludeLandscapesAsTerrain`, verify sea level height |
| Foam everywhere or a hard white ring | Constant foam bias or mask threshold too low | Tie foam to depth + crest steepness; add noise breakup and time decay |
| Waves too small/large after weather change | m/s vs cm/s mismatch or no smoothing | Centralize conversion in shared snapshot; smooth Hs/Tp over 10–60 s |
| Horizon seam or tessellated edge visible | Water mesh / zone boundary ends before horizon/fog | Extend zone or blend far water into sky/fog; hide edge with distance fog |
| Huge frame cost on RTX 2050 | Full-screen planar reflections + high tessellation + 32 waves | Cap waves at 8–16, lower WaterInfo slices, use SSR/Lumen instead of planar reflections, trim zone extent |
| Buoyancy objects jitter | Sampling waves at inconsistent state/unit | Use same water query API and fixed tick; clamp `MaxWaveHeight` margin |

## Performance and Hardware Notes

- RTX 2050 4 GB: target 8–16 Gerstner waves for the dominant water body; avoid 32–64 wave FFT surfaces covering the full screen unless the fixture proves the frame budget.
- Prefer a single `AWaterZone` per streamed region; overlapping zones multiply water info texture renders. Slices 2–4, extent only as large as needed.
- Reflections: SSR is cheaper than planar reflections; restrict planar reflection surfaces; disable expensive underwater post on low tier; reduce foam/refraction texture samples on Low.
- Tune scalability: distance fade of high-frequency normal detail, mesh tessellation density around camera, Niagara spray particle caps.
- Measure with `ue-environmental-simulation-profiling` at 1280×720 and 1920×1080 across quality tiers; record real frame times rather than estimating.

## Verification

1. Offline: run `templates/sea_state_validate.py` on each sea-state preset; assert `Hs` consistency, steepness ≤ limit, positive periods/wavelengths, and depth-breaking predictions.
2. Native readback: `AWaterBodyOcean`/`AWaterZone` spawned with configured extents and waves; wave count/amplitude settings read back; no engine errors.
3. Rendered captures at fixed cameras for calm/moderate/storm/shore; inspect silhouette, foam placement and horizon; repeat with weather transitions to confirm smoothing.
4. Gameplay handoff: floating object readback bobs within `±Hs/2` of mean sea level; save/load restores sea state.
5. Record evidence references and measured costs; never claim certification without captures and benchmarks.

## Provenance and Licensing

Research references: Crest Water 4/5 wave documentation (MIT, Unity implementation; guidance only), jbouny/fft-ocean (MIT, Three.js demo), NOAA WAVEWATCH III (LGPL-3.0, documentation/spectral concepts only; no code or text copied), DualSPHysics (LGPL-2.1, consult only), SPlisHSPlasH (MIT, method background). UE 5.8.4 Water plugin headers verified: `WaterBodyOceanActor.h`, `WaterBodyOceanComponent.h`, `WaterZoneActor.h`, `GerstnerWaterWaves.h`, `WaterBodyComponent.h`, `BuoyancyComponent.h`. See [references/ocean-wave-physics.md](references/ocean-wave-physics.md), [references/native-water-ocean-api.md](references/native-water-ocean-api.md), [references/provenance-and-licenses.md](references/provenance-and-licenses.md), and [workflows/ocean-and-shoreline-workflow.md](workflows/ocean-and-shoreline-workflow.md).
