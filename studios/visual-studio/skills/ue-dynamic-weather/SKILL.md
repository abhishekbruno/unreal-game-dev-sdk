---
name: ue-dynamic-weather
description: "Implement zero-cost native Unreal Engine 5.8 dynamic weather states (Clear, OvercastHaze, RainStorm, NightShift and gradual transitions) driving fog, clouds, sky, wind, wetness, snow and VFX from one shared weather snapshot."
---

# Dynamic Weather

## Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Weather state and forcing owner: state machine/timeline, target parameters, smooth transitions, shared snapshot for all environmental consumers.
- **Capability IDs:** `dynamic-weather-system` (knowledge-only; existing native controller in `SDKVisualCore`/`ASDKEnvironmentController`).
- **Primary CLI / MCP Entry:** `validate_atmosphere_spec`, `uesdk rendering profiles`.
- **Execution Route:** `NATIVE_CPP + BRIDGE_MCP_GUARDED_MUTATION`.
- **Maturity:** L2 knowledge; existing controller source + tests in SDK; L5 requires recorded native/rendered fixture evidence.
- **Coordinates with:** `ue-precipitation-and-surface-response`, `ue-surface-water-and-capillarity`, `ue-snow-ice-cryosphere`, `ue-environmental-wind`, `ue-volumetric-clouds`, `ue-volumetric-rendering`, `ue-atmospheric-scattering`, `ue-exposure-and-color-grading`, `ue-niagara-environmental-fx`, `ue-ocean-and-coastal-simulation`, `ue-environmental-data-assimilation`, `ue-multiscale-environmental-simulation`, `ue-environmental-visual-assessment`.

## Activation Conditions

Activate for: transitions between clear/overcast mist/rainstorm/night, weather state machines, syncing fog/clouds/light/wind/wetness/precipitation, storm intensity, time-of-day shifts, importing weather forcing, multi-system weather coordination. Do not activate for pure lighting/post-process (use lighting/exposure skills), imported data unit conversion alone (use data assimilation), or specific surface response (use precipitation/surface specialists).

## Required Inputs

1. Climate/weather context: region/season/time-of-day, desired states/intensities, transition durations, gameplay needs (visibility/readability, hazards).
2. Level setup: existing `DirectionalLight`, `SkyAtmosphere`, `SkyLight`, `ExponentialHeightFog`, `VolumetricCloud`, `LocalFogVolume`, `PostProcessVolume`, wind sources, particles, MPCs, sky/cloud materials.
3. Consumers: wetness/snow/soil/ocean/biome/VFX systems that need shared forcing; target hardware/tier budgets.
4. Optional real data: normalized forcing fields from `ue-environmental-data-assimilation` (never paid/cloud calls at runtime).

## Principles

- **Weather is a state of forcing, not a bag of visuals.** Own a `WeatherSnapshot` with normalized fields: `state`, `cloud_cover`, `fog_density`, `precipitation_rate_mm_h`, `precip_phase`, `temperature_c`, `humidity`, `wind_speed_m_s`, `wind_dir_to_deg`, `storm_intensity`, `snow_cover_bias`, `wetness_hint`, `time_of_day`, `time_scale`. Visual actors/materials and simulation systems read derived targets from this snapshot.
- **One controller, many consumers.** Do not let fog, clouds, materials and Niagara each run separate random timelines. Interpolate state targets over transition time (e.g., 5-120 s game time; storms can be faster/slower) and publish to MPCs/native components/particle params each tick or at low frequency.
- **Smooth, causal transitions.** Use eased interpolation for continuous fields (fog density, cloud cover, light intensity, wind, precipitation ramp); keep weather phenomena ordered (clouds build -> wind rises -> rain starts -> surfaces wet -> runoff/puddles -> clearing/drying) via delays/rate limits rather than instant switches. Temperature/precip phase changes use hysteresis (avoid rain/snow flicker).
- **State table is a baseline, not a straitjacket.** Existing `ASDKEnvironmentController` presets (Clear/OvercastHaze/RainStorm/NightShift) provide deterministic anchors; weather profiles can layer storm intensity, time-of-day, wind and precipitation on top. Keep transitions deterministic and recoverable (reset preset).
- **Physics/weather coherence.** Cold + precipitation -> snow (via snow specialist); wind aligns rain/snow/foliage/waves/fire; high humidity/low temp -> fog/condensation; storm pressure/wind/temperature trends follow plausible patterns; clouds/lighting darken in storms and warm at golden hour; not all at once/independently.
- **Exposure handling.** Automatically exposing scenes can pump when clouds/lightning/snow change brightness. Provide target exposure bias/EV per state and lock/limit adaptation (see exposure skill) so transitions remain readable and consistent.
- **Performance by design.** Weather touches many expensive effects (volumetrics, clouds, particles, wet materials, foliage WPO, ocean). Every consumer needs quality-tier scaling (toggle/quality level/distance) and measured budget; provide safe Low fallback. On RTX 2050 4 GB, cloud/fog raymarch and storm particles can dominate quickly.
- **No paid dependency.** Native UE systems only; Ultra Dynamic Weather/Sky are optional external paid assets and never required. Third-party plugins only if user explicitly provides and licenses them.

## Algorithm Selection

| Need | Method | Notes |
| --- | --- | --- |
| Discrete weather states | Enum + target parameter table + time-based eased transition | Existing `ASDKEnvironmentController` pattern; deterministic |
| Continuous/intensity weather | State machine + normalized continuous profile (storm intensity, cloud cover, wind) | Better for open-world/freeform; same snapshot |
| Scripted/timeline events | Sequencer/weather timeline events driving controller targets | Good for authored sequences/captures |
| Real/forecast-driven weather | Forcing fields from data assimilation, procedural local variation, staleness fallback | Offline data only; no paid API |
| Time-of-day cycle | Shared clock -> sun/moon, sky, exposure, temperature, human/creature activity | Couple with atmospheric scattering/exposure |
| Multi-biome/regional weather | Coarse weather cells + blending near camera or multiscale hierarchy | Avoid global uniform weather on huge maps |
| Immediate reset/recovery | Reapply baseline preset (e.g., OvercastHaze) and reset MPCs/particles | Required for tests and error recovery |

## Native Unreal 5.8.4 Workflow

1. Set up the level with `ADirectionalLight` (atmosphere sun light), `ASkyAtmosphere`, `ASkyLight`, `AExponentialHeightFog`, optional `AVolumetricCloud` and `ALocalFogVolume`, `APostProcessVolume`, and a weather controller actor/subsystem. Ensure clouds/sky/fog use valid native materials (project/engine content).
2. Instantiate/configure `ASDKEnvironmentController` (`SDKVisualCore`, existing SDK C++ pattern) with `ESDKWeatherState` targets and `ApplyEnvironmentPreset(...)` / transitions. If not using the SDK plugin, create an equivalent C++/Blueprint controller with the same snapshot contract; do not invent APIs not present.
3. Define `FWeatherSnapshot` and publish to a `UMaterialParameterCollection` (`Weather`): scalars `StormIntensity`, `FogDensity`, `CloudCover`, `Precipitation`, `TemperatureC`, `WetnessHint`, `SnowCover`, `WindSpeed`, `WindTime`, `ExposureBias`; vectors `WindDirWS`, `CloudTint`, `SkyTint`. All environmental materials read these.
4. Drive native components from targets: fog `FogDensity`/`FogHeightFalloff`/volumetric settings (keep extinction scale <= ~0.85), directional lux/intensity and colour, sky atmosphere/lights, volumetric cloud coverage/material params (setters or MPC-driven material), post-process exposure/contrast; update clouds/lighting via properties verified in UE 5.8.4 headers.
5. Wind: update shared wind state (`speed`, `direction_to`, gust strength/phase) from weather targets; publish to `EnvWind` MPC and native wind source if used. Ensure direction conventions are explicit (meteorological from vs vector toward).
6. Precipitation: compute precipitation rate/phase with temperature hysteresis; set Niagara rain/snow emitter parameters + spawn rate + wind; for snow ramp, hand off to snow accumulation system; for rain, hand off forcing to wetness/surface systems. Don't trigger puddle/snow visuals directly here; they respond to shared state.
7. Consumers: `ue-precipitation-and-surface-response`/`ue-surface-water-and-capillarity` wetting, `ue-snow-ice-cryosphere` accumulation/melt, `ue-soil-and-ground-interaction` infiltration, `ue-ocean-and-coastal-simulation` sea state smoothing, `ue-biome-ecosystem-engineering` seasonal stress, `ue-environmental-disturbance-recovery` fire weather, `ue-niagara-environmental-fx` lightning/rain/snow/mist.
8. Time and data: advance weather state on fixed/large tick with transition easing and rate limits; if using assimilated fields, sample normalized forcing and treat it as targets/overrides with staleness fallback. Keep game-time scale explicit.
9. State persistence: save current weather state/targets, time, transition progress and seeds; reload should resume smoothly (no jump to default preset). Camera/save events shouldn't reset weather.
10. Verification: validate atmosphere spec; capture fixed-camera sequences for Clear -> OvercastHaze -> RainStorm -> NightShift and a storm build/clear; check fog/cloud/light/exposure coherence, wetness/snow/wind/particles follow snapshot, no popping/flicker/black skies; measure performance at 720p/1080p across tiers.

## Key Parameters and Starting Ranges (controller reference table)

| State | Fog density | Directional lux scale | Local fog extinction | Exposure bias | Wetness hint |
| --- | --- | --- | --- | --- | --- |
| Clear | 0.003 | 1.15x | 0.10 | +0.35 | 0.0 |
| OvercastHaze | 0.005 | 0.85x | 0.22 | +0.55 | 0.25 |
| RainStorm | 0.011 | 0.45x | 0.45 | +0.25 | 0.85 |
| NightShift | 0.006 | 0.18x (moon/worklight) | 0.30 | +0.15 | 0.15 |

- Transition time: 5-120 s typical (night cycle much longer); storm build rates ramped over 10-60 s.
- Volumetric fog extinction scale cap <= 0.85 on RTX 2050; cloud ray-march distance/tracing budgets per tier.
- Rain particle counts: scale 200-2000 near-camera sprites/streaks depending on intensity/tier; snow similar; lightning intermittent.
- Temperature/precip phase hysteresis band ~1-2 °C; wetness hint is only a forcing hint, actual surface film/puddles computed by surface specialist.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Rain/snow flips every frame near 0 °C | No hysteresis/noise in phase threshold | Hysteresis band + coherent spatial temperature variation |
| Fog/clouds pop at state change | Instant parameter assignment | Ease continuous fields over transition; rate limits |
| Scene darkens then exposure pumps | Auto exposure adapting to changing lighting/snow | State exposure bias + lock/limit adaptation; verify in captures |
| Storm rain but bone-dry ground | Surface system not reading shared precipitation/wetness forcing | Wire MPC/snapshot; let wetness accumulator drive materials |
| Wind and rain/foliage disagree | Separate random wind per system | Single wind snapshot/MPC; check direction sign/unit conversion |
| Ocean storm but glassy water | Ocean not coupled or no smoothing/sea-state ramp | Smoothly drive Hs/Tp/direction/foam from storm/wind; verify |
| GPU frame time explodes in storm | Volumetric fog + clouds + heavy rain + WPO + reflections all at max | Quality-tier scaling/toggles/distance, reduce particle/volumetric cost, profile per feature |
| Weather resets on reload/stream | State not persisted or controller recreated with defaults | Persist state/targets/progress/time; restore smoothly |
| Crashes/missing visuals on another machine | Paid plugin dependency or missing content | Use native systems only; validate on clean engine/project; document content requirements |
| Controller method missing | SDK C++ plugin not enabled/built or API drift | Enable `SDKVisualCore` plugin/build; verify header signatures; fallback to equivalent actor logic |

## Performance and Hardware Notes

- RTX 2050 4 GB: volumetric fog/cloud tracing and overdraw from rain/snow sprites are primary; keep sample counts/distance modest, scale particles with distance/intensity, disable expensive volumetric/storm effects on Low while preserving gameplay readability (fog/light/wetness hint).
- `SkyLight` real-time capture time-slices on SM6; avoid forcing frequent recaptures every tick unless budget allows.
- Lightning dynamic lights/shadows should be brief and budgeted; static lightning bolts can be sprites/decals.
- Measure each consumer (fog, clouds, particles, wet materials, foliage WPO, ocean) separately with `ue-environmental-simulation-profiling`; 30 FPS @1080p is a target, not guaranteed.

## Permissions, Validation, Performance & Recovery

- **Permissions:** operator approval for level actor spawns/persistent mutations; runtime PIE transitions need no disk writes.
- **Validation:** `validate_atmosphere_spec`, native readback of controller state/targets/MPC, transition sequence captures, consumer snapshot coherence, measured costs.
- **Recovery:** `ApplyEnvironmentPreset(15.5f, ESDKWeatherState::OvercastHaze, ...)` or equivalent reset baseline; clear/reset MPCs and particle params; reload persisted state if available.
- **Known limits:** paid weather/sky plugins optional only; native cloud/fog look/style constrained by engine materials; real data assimilation depends on user-supplied licensed datasets; performance must be measured on target hardware.

## References

- [Native weather controller reference](references/native-weather-controller.md) (state table, existing controller, optional plugin boundary).
- Specialist workflows: `ue-surface-water-and-capillarity`, `ue-snow-ice-cryosphere`, `ue-ocean-and-coastal-simulation`, `ue-environmental-data-assimilation`, `ue-multiscale-environmental-simulation`, `ue-environmental-simulation-profiling`.

## Provenance and Licensing

Original SDK V2.2 implementation and native state table (`ASDKEnvironmentController`, MIT SDK-original). Research context: UE 5.8.4 native fog/cloud/sky/light headers and NiagarafX; no paid/third-party weather assets or code copied. See `ue-volumetric-clouds`/`ue-atmospheric-scattering` for API specifics.
