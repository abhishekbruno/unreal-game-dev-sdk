---
name: ue-dynamic-weather
description: "Implement ₹0 native UE 5.8 dynamic weather states (Clear, OvercastHaze, RainStorm, NightShift) driving fog, clouds, MaterialParameterCollection wetness, and Niagara particles without paid assets."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 implementation using native UE 5.8 C++ & `ASDKEnvironmentController` (`MIT License`)
- **Associated Capability IDs:** `dynamic-weather-system`
- **Supported Execution Route:** `NATIVE_CPP + BRIDGE_MCP_GUARDED_MUTATION` (`ASDKEnvironmentController`)
- **Primary CLI / MCP Entry:** `validate_atmosphere_spec`, `uesdk rendering profiles`

## Activation Conditions

Activate when building transitions between clear weather, coastal/industrial overcast mist, rainstorms, or surface wetness response without requiring commercial third-party weather plugins (Ultra Dynamic Weather).

## Technical Knowledge & Implementation Workflow

1. Instantiate `ASDKEnvironmentController` (`SDKVisualCore`) and configure its weather state targets (`ESDKWeatherState::Clear`, `OvercastHaze`, `RainStorm`, `NightShift`).
2. Drive fog density (`0.004 -> 0.014`), local fog extinction (`0.12 -> 0.55`), directional intensity (`10.0 -> 3.5 lux`), and post-process contrast cohesively during weather transitions.
3. Modulate optional `UMaterialParameterCollection` (`Wetness`, `PuddleBlend`) to darken diffuse albedo and lower roughness on exterior masonry/concrete during `RainStorm`.
4. Pair with optional GPU-sorted `UNiagaraComponent` rain/mist emitters guarded by GPU memory/budget checks.

## References

- See [references/native-weather-controller.md](references/native-weather-controller.md) for the native state table and optional UDW boundary.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Operator approval for level actor spawns; runtime `SetWeatherState` transitions in PIE require no disk mutation.
- **Validation Procedure:** Exercise state transitions via `ASDKEnvironmentController::ApplyEnvironmentPreset` in PIE and verify zero frame spikes or unreadable haze.
- **Performance Considerations:** Cap storm volumetric fog extinction scale (`<= 0.85`) and Niagara GPU spawn counts for RTX 2050 `>= 40 FPS` at 1080p.
- **Known Limitations:** Ultra Dynamic Weather (UDW) is optional only; never depend on paid marketplace plugins.
- **Recovery Procedure:** Call `ApplyEnvironmentPreset(15.5f, ESDKWeatherState::OvercastHaze, ...)` to reset baseline state.
- **Acceptance Criteria:** Smooth lighting/fog cohesion across weather states with `0` script/Niagara errors.

## ARC 04 environmental handoff

Publish a fixed-tick regional snapshot containing precipitation, temperature and wind. Drive clouds, light, fog and Niagara through interpolation. Route surface storage to ue-precipitation-and-surface-response and biome lifecycle to ue-biome-ecosystem-engineering.
