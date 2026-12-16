---
name: ue-day-night-simulation
description: "Drive native UE 5.8 astronomical solar elevation, azimuth, physical Kelvin color temperatures, and Auto-Exposure across Dawn, Noon, Golden Hour, Dusk, and Night cycles."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 implementation using UE 5.8 `DirectionalLight` + `SkyAtmosphere` + optional `SunPosition` plugin (`MIT License`)
- **Associated Capability IDs:** `day-night-cycle-simulation`
- **Supported Execution Route:** `NATIVE_CPP + RUST_NATIVE` (`ASDKEnvironmentController`, `validate_atmosphere_spec`)
- **Primary CLI / MCP Entry:** `validate_atmosphere_spec`

## Activation Conditions

Activate when authoring natural time-of-day progressions (`0.0..24.0` hours), golden-hour rim lighting, dusk-to-night transitions, or enabling Epic's built-in `SunPosition` calculator plugin without paid marketplace packs.

## Technical Knowledge & Implementation Workflow

1. Map `TimeOfDayHours` (`[0.0, 24.0)`) to solar elevation angle (`-90°` midnight -> `0°` horizon `6h/18h` -> `+65°` solar noon `12h`) and azimuthal sweep.
2. Interpolate physical blackbody color temperature by solar altitude:
   - Golden Hour / Low sun (`0°–12°` elevation): `3300K–4200K`
   - Daytime (`> 20°` elevation): `5500K–6200K`
   - Twilight / Moonlight (`< 0°` elevation): cool `6600K–7200K` with reduced lux (`0.4–1.5 lux`) so interior practical fixtures dominate.
3. Sync `ASkyLight::RecaptureSky()` and clamp EV100 auto-exposure (`AutoExposureMinBrightness`, `MaxBrightness`) so night scenes stay atmospheric rather than auto-exposed to daylight gray.

## References

- See [references/solar-elevation-kelvin-cycle.md](references/solar-elevation-kelvin-cycle.md) for the exact UE 5.8 solar pitch/Kelvin schedule and `SunPosition.uplugin` check.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Operator approval for level/plugin mutations.
- **Validation Procedure:** Validate presets via `validate_atmosphere_spec` (`daylight`, `golden_hour`, `dusk`, `night`) and verify non-clamped shadows during PIE transitions.
- **Performance Considerations:** Recapture SkyLight only on discrete time jumps or throttled (`>= 2s`) intervals during live sweeps.
- **Known Limitations:** `SunPosition.uplugin` is verified present in UE `5.8.4` (`D:\UE_5.8\Engine\Plugins\Runtime\SunPosition\SunPosition.uplugin`); Ultra Dynamic Sky remains strictly optional.
- **Recovery Procedure:** Call `ApplyEnvironmentPreset(15.5f, ESDKWeatherState::OvercastHaze, ...)` to restore calibrated industrial afternoon.
- **Acceptance Criteria:** Physically coherent solar angles, Kelvin continuity, and zero negative shadow clipping.
