# Lighting and Occlusion Report (SDK V2.2)

**Benchmark Level:** `/Game/IndustrialRealism/Maps/L_IndustrialRealism`  
**Engine Rendering Configuration:** DX12 SM6, Lumen GI & Reflections (`Software Ray Tracing` — HWRT disabled for 4 GB VRAM budget), Virtual Shadow Maps (`r.Shadow.Virtual.Enable=1`), Contact Shadows (`r.ContactShadows=1`), Ambient Occlusion (`r.AmbientOcclusionLevels=2`)

## 1. Atmosphere & Post-Process Calibration

Verified from [benchmarks/industrial-realism/Config/DefaultEngine.ini](../benchmarks/industrial-realism/Config/DefaultEngine.ini), [benchmarks/industrial-realism/scripts/build_industrial_realism.py](../benchmarks/industrial-realism/scripts/build_industrial_realism.py), [SDKEnvironmentController.cpp](../unreal/Plugins/SDKVisualCore/Source/SDKVisualCore/Private/SDKEnvironmentController.cpp), and [Evidence/Lighting/lighting_actors.json](../evidence/Lighting/lighting_actors.json) (`15` active atmosphere, lighting, and showcase camera actors verified after reopen; `uesdk.exe visual atmosphere-check` passed `3/3` presets):

- **Exterior Key, Sky & Clouds (₹0 Native Alternative to UDS):** `Sun_Overcast5600K` (`DirectionalLight`, `intensity=8.0 lux`, `5600K`, `contact_shadow_length=0.08`) + `SkyAtmosphere_Industrial` + `SkyLight_Overcast` (`real_time_capture=true`, `intensity=2.2`) + `VolumetricCloud_IndustrialDeck` (`LayerBottomAltitude=5.0 km`, `LayerHeight=5.5 km`).
- **Global & Localized Fog Volumes (₹0 Native Alternative to UDW):** `Fog_RestrainedHaze` (`ExponentialHeightFog`, `fog_density=0.005`, `volumetric_fog=true`, `extinction_scale=0.35`) paired with `LocalFog_TurbineSump` (`RadialFogExtinction=0.20`) and `LocalFog_YardMist` (`RadialFogExtinction=0.12`).
- **Dynamic Day/Night & Weather Runtime (`ASDKEnvironmentController`):** Verified live in PIE/Standalone (`AUTOTEST_ENV_CONTROLLER rain=true dusk=true reset=true`), exercising `RainStorm` (`15.0h`, `6200K`, `fog=0.011`), `Clear` Golden Hour (`17.8h`, `3650K`, `-18.0°` pitch), and `OvercastHaze` (`15.5h`, `5600K`).
- **Post-Processing & Color Grading:** `PPV_IndustrialRealistic` (`unbound=true`, clamped EV100 exposure `min=0.08`, `max=1.4`, `bias=0.55`, `indirect_lighting_intensity=1.75`, restrained `bloom_intensity=0.22`, `ambient_occlusion_intensity=0.45`, `ambient_occlusion_radius=110.0`, ACES Filmic `ColorSaturation` / `ColorContrast` driven cleanly by `ASDKEnvironmentController`).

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
