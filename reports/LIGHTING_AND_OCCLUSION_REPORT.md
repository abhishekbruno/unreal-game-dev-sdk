# Lighting and Occlusion Report (SDK V2.2)

**Benchmark Level:** `/Game/IndustrialRealism/Maps/L_IndustrialRealism`  
**Engine Rendering Configuration:** DX12 SM6, Lumen GI & Reflections (`Software Ray Tracing` — HWRT disabled for 4 GB VRAM budget), Virtual Shadow Maps (`r.Shadow.Virtual.Enable=1`), Contact Shadows (`r.ContactShadows=1`), Ambient Occlusion (`r.AmbientOcclusionLevels=2`)

## 1. Atmosphere & Post-Process Calibration

Verified from [benchmarks/industrial-realism/Config/DefaultEngine.ini](../benchmarks/industrial-realism/Config/DefaultEngine.ini), [benchmarks/industrial-realism/scripts/build_industrial_realism.py](../benchmarks/industrial-realism/scripts/build_industrial_realism.py), and [Evidence/Lighting/lighting_actors.json](../Evidence/Lighting/lighting_actors.json) (`10` active lighting & atmosphere actors verified after reopen):

- **Exterior Key & Sky:** `Sun_Overcast5600K` (`DirectionalLight`, `intensity=8.0 lux`, `5600K`, `contact_shadow_length=0.08`) + `SkyAtmosphere_Industrial` + `SkyLight_Overcast` (`real_time_capture=true`, `intensity=2.2`).
- **Volumetric Atmosphere:** `Fog_RestrainedHaze` (`ExponentialHeightFog`, `fog_density=0.005`, `fog_height_falloff=0.35`, `volumetric_fog=true`, `scattering_distribution=0.35`, `extinction_scale=0.35`) — maintains clear gameplay sightlines across all zones without artificial haze washout.
- **Post-Processing:** `PPV_IndustrialRealistic` (`unbound=true`, clamped EV100 exposure `min=0.08`, `max=1.4`, `bias=0.55`, `indirect_lighting_intensity=1.75`, restrained `bloom_intensity=0.22`, `ambient_occlusion_intensity=0.45`, `ambient_occlusion_radius=110.0`).

## 2. Motivated Interior Luminaires

Every interior light is paired with a physical ceiling fixture housing (`*_Housing` `BeveledPanel` using `MI_DarkStructuralSteel` + `MI_WarmFixtureLens`):

| Light Actor | Type & Units | Intensity | Color Temp / Chromaticity | Aiming Fix Verified |
|---|---|---:|---|---|
| `Light_AirlockBay` | `RectLight` (Lumens) | `3200 lm` | Warm-neutral (`~4000K`) | `pitch=-90°` downward (`Rotator` keyword fix) |
| `Light_HallHighBay_1` | `RectLight` (Lumens) | `6500 lm` | Industrial high-bay (`~4100K`) | `pitch=-90°` downward |
| `Light_HallHighBay_2` | `RectLight` (Lumens) | `6500 lm` | Industrial high-bay (`~4100K`) | `pitch=-90°` downward |
| `Light_CorridorWarm` | `PointLight` (Lumens) | `2400 lm` | Warm sodium/task (`~3200K`) | Corridor fill (`radius=850 cm`) |
| `Light_PowerRoomTask` | `RectLight` (Lumens) | `4800 lm` | Warm maintenance (`~3400K`) | `pitch=-90°` downward |
| `Light_ControlRoomTask` | `RectLight` (Lumens) | `4200 lm` | Cool control-room (`~4800K`) | `pitch=-90°` downward |

## 3. Visual Refinement Defects Resolved

1. **Over-Exposure vs Shadow Crush:** Pass-1 intensity constants (`3200` unitless) caused severe highlight clipping (`turbine_pbr_closeup.png`) and crushed exterior shadows. Switching to `LightUnits.LUMENS` and clamping `AutoExposureMinBrightness`/`MaxBrightness` balanced wall/floor luminance and preserved concrete micro-detail.
2. **Unreal Python `Rotator` Axis Ordering:** `unreal.Rotator(-90, 0, 0)` positionally assigns `(roll, pitch, yaw)`, pointing ceiling `RectLight`s sideways in Pass-1. Converting to keyword `unreal.Rotator(pitch=..., yaw=..., roll=...)` oriented all downward luminaires properly onto the turbines and desks.
