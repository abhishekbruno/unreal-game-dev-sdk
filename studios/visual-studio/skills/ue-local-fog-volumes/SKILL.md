---
name: ue-local-fog-volumes
description: "Place and calibrate UE 5.8 ALocalFogVolume / ULocalFogVolumeComponent pockets for localized steam, sump mist, and threshold atmosphere."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 implementation from official UE 5.8 `LocalFogVolumeComponent.h` (`MIT License`)
- **Associated Capability IDs:** `local-fog-volume-placement`
- **Supported Execution Route:** `NATIVE_CPP + BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `validate_atmosphere_spec`

## Activation Conditions

Activate when localized fog pockets (industrial steam vents, loading dock mist, damp sumps, exterior courtyard ground haze) are needed without fogging clean interior rooms or control galleries.

## Technical Knowledge & Implementation Workflow

1. Prefer `ALocalFogVolume` (`ULocalFogVolumeComponent`) for room-specific or hazard-zone haze while keeping global `ExponentialHeightFog` density light (`<= 0.008`).
2. Respect `ULocalFogVolumeComponent::GetBaseVolumeSize()` (`500.0 cm` immutable radius unit — scale the Actor transform to control world extent!).
3. Tune `SetRadialFogExtinction(0.05..0.60)`, `SetHeightFogExtinction(...)`, `SetHeightFogFalloff(...)`, `SetFogPhaseG(0.2..0.5)`, and warm/cool `SetFogAlbedo(...)` so silhouette edges remain clear (`<= 1.0` combined extinction for readable gameplay).
4. Set `FogSortPriority` cleanly when overlapping fog volumes.

## References

- See [references/local-fog-vs-height-fog.md](references/local-fog-vs-height-fog.md) for UE 5.8 `ULocalFogVolumeComponent` property semantics.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Operator approval for level spawns or runtime mutations.
- **Validation Procedure:** Confirm gameplay visibility across doors and HUD prompts from PIE + capture multi-angle screenshots.
- **Performance Considerations:** Fewer than 8 active `ALocalFogVolume` instances per zone keeps froxel binning minimal on RTX 2050.
- **Known Limitations:** `RadialFogExtinction > 2.0` obscures combat/navigation readability and is rejected by `validate_atmosphere_spec`.
- **Recovery Procedure:** Delete SDK-owned `ALocalFogVolume` actors or lower extinction via `ASDKEnvironmentController`.
- **Acceptance Criteria:** Localized depth separation visible with crisp foreground contrast and no UI washout.
