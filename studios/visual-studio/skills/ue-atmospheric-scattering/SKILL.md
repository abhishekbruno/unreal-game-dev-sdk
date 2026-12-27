---
name: ue-atmospheric-scattering
description: "Configure UE 5.8 SkyAtmosphere Rayleigh/Mie scattering, Aerial Perspective, multi-scattering, and RealTimeCapture SkyLight with ₹0 native engine systems."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 implementation from official UE 5.8 `SkyAtmosphereComponent.h` & `SkyLightComponent.h` (`MIT License`)
- **Associated Capability IDs:** `atmospheric-scattering-control`
- **Supported Execution Route:** `BRIDGE_MCP_GUARDED_MUTATION + NATIVE_CPP` (`ASDKEnvironmentController` + `uesdk rendering atmosphere`)
- **Primary CLI / MCP Entry:** `uesdk rendering status`, `validate_atmosphere_spec`

## Activation Conditions

Activate when designing exterior/semi-exterior sky domes, distant aerial perspective haze, horizon scattering, or synchronizing `ASkyAtmosphere` with directional solar light and `ASkyLight`.

## Technical Knowledge & Implementation Workflow

1. Enable `bAtmosphereSunLight` (`AtmosphereSunLightIndex = 0`) on the primary `UDirectionalLightComponent` so `USkyAtmosphereComponent` derives solar spectral transmittance automatically.
2. Pair `ASkyAtmosphere` with `ASkyLight` (`bRealTimeCapture = true`) and call `RecaptureSky()` only after discrete time-of-day jumps (never every tick unless sky time changes continuously within budget).
3. Keep `AerialPespectiveViewDistanceScale` (`1.0` default; `0.5–1.5` indoor-to-outdoor thresholds) physically restrained so foreground architecture never turns milky.
4. Inspect GPU capabilities via `uesdk gpu inspect` before enabling volumetric cloud shadow casting onto atmosphere.

## References

- See [references/sky-atmosphere-scattering.md](references/sky-atmosphere-scattering.md) for verified UE 5.8 `USkyAtmosphereComponent` properties and performance budgets.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Operator approval for persistent level/INI mutations; read-only inspection unprivileged.
- **Validation Procedure:** Validate atmosphere config via `validate_atmosphere_spec`, confirm `SkyAtmosphere` + `SkyLight` actors in scene, and capture multi-angle screenshots.
- **Performance Considerations:** `RealTimeCapture` time-slices cubemap updates across frames cleanly on DX12 SM6 (`<= 4 GB` VRAM safe).
- **Known Limitations:** Third-party marketplace sky blueprints (e.g., Ultra Dynamic Sky) are optional external assets and never required.
- **Recovery Procedure:** Revert INI/CVar presets with `uesdk rendering rollback`.
- **Acceptance Criteria:** Natural horizon gradient, zero black zenith artifacts, and `>= 40 FPS` at 1080p.

## ARC 04.2 specialist handoff

- Day/night cycles, weather presets and exposure bias transitions are coordinated through `ue-dynamic-weather` and `ue-exposure-and-color-grading`.
- For georeferenced sites, derive sun azimuth/elevation from latitude, longitude, date and time; keep the georeference manifest (`ue-geospatial-world-integration`) consistent with `ue-geospatial-world-integration` axis mapping.
- Validate sky/ground lighting coherence across cameras with `ue-environmental-visual-assessment` and measure SkyAtmosphere/SkyLight cost with `ue-environmental-simulation-profiling`.
