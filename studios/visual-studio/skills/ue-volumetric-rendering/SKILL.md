---
name: ue-volumetric-rendering
description: "Control Exponential Height Fog, Volumetric Fog, SkyAtmosphere, and local atmospheric haze in UE 5.8+ within GPU budgets."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `volumetric-atmosphere-control`
- **Supported Execution Route:** `RUST_NATIVE + BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk rendering profiles`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying volumetric rendering tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Tunes `FogDensity` (`0.002–0.010`), extinction scale, and `VolumetricFog` scattering without washing out contrast or obscuring gameplay readability, with automatic disablement in `Eco`/`Performance` profiles.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk rendering profiles`).

## References

- See [references/volumetric-fog-budgets.md](references/volumetric-fog-budgets.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk rendering profiles` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.

## ARC 04.2 specialist handoff

- Localized/regional fog, weather transitions and storm forcing are owned by `ue-dynamic-weather`; use `ALocalFogVolume`/`LocalFogVolumeComponent` for bounded localized pockets and keep volumetric extinction scaled per quality tier.
- Pair rendered fog/cloud validation with `ue-environmental-visual-assessment` (inspect volume bounds, banding, exposure pumping) and `ue-environmental-simulation-profiling` (GPU pass cost at 720p/1080p).
- Snow/rain/lightning visibility through volumes coordinates with `ue-snow-ice-cryosphere` and `ue-niagara-environmental-fx`.
