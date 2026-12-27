---
name: ue-volumetric-clouds
description: "Configure UE 5.8 native VolumetricCloudComponent altitudinal layers, material coverage, and RTX 2050 VRAM/FPS budgets without paid sky plugins."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 implementation from official UE 5.8 `VolumetricCloudComponent.h` (`MIT License`)
- **Associated Capability IDs:** `volumetric-cloud-control`
- **Supported Execution Route:** `NATIVE_CPP + BRIDGE_MCP_GUARDED_MUTATION` (`ASDKEnvironmentController`)
- **Primary CLI / MCP Entry:** `uesdk rendering profiles`, `validate_atmosphere_spec`

## Activation Conditions

Activate when adding procedural sky cloud layers, horizon cloud silhouettes, or sky-to-cloud lighting in Unreal Engine 5.8+ without requiring third-party paid sky packages.

## Technical Knowledge & Implementation Workflow

1. Spawn `AVolumetricCloud` (`UVolumetricCloudComponent`) alongside `ASkyAtmosphere` and `ADirectionalLight`.
2. Configure layer bounds from `VolumetricCloudComponent.h`:
   - `LayerBottomAltitude`: `5.0` km (realistic cumulus deck base)
   - `LayerHeight`: `4.0` km–`8.0` km
   - `TracingStartMaxDistance`: `350.0` km; `TracingMaxDistance`: `50.0` km (`50` km preserves distant silhouettes without exhausting shader ALU on 4 GB GPUs).
   - `SkyLightCloudBottomOcclusion`: `0.5` for fast bottom-bounce shading without full raymarch GI.
3. Enforce scalability via `r.VolumetricCloud=1` in Balanced/Quality/Ultra and `0` in `Eco` / `Performance` profiles when GPU time approaches frame budget.

## References

- See [references/volumetric-cloud-native.md](references/volumetric-cloud-native.md) for UE 5.8 `VolumetricCloudComponent` CVars and optional UDS note.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Operator approval for level actor placement and INI CVar writes.
- **Validation Procedure:** Measure GPU frame time with and without `r.VolumetricCloud` via `uesdk performance analyze`.
- **Performance Considerations:** Keep `ViewSampleCountScale <= 1.0` on mid/entry DX12 GPUs (`RTX 2050`) to maintain `>= 40 FPS` at 1080p.
- **Known Limitations:** Ultra Dynamic Sky (UDS) is an optional paid marketplace asset; `VolumetricCloudComponent` + `ASDKEnvironmentController` provides zero-cost native functionality.
- **Recovery Procedure:** Set `r.VolumetricCloud=0` or roll back INI via `uesdk rendering rollback`.
- **Acceptance Criteria:** Clean cloud layer silhouette, zero horizon clipping, and measured GPU budget compliance.

## ARC 04 environmental handoff

Key cloud coverage and shadow quality to weather state. Measure sky, cloud and foliage costs separately before increasing sample counts.

## ARC 04.2 specialist handoff

- Weather state, transition timing and storm forcing come from `ue-dynamic-weather`; cloud coverage/density targets should read the shared weather snapshot rather than local random timelines.
- Snow/ice weather coupling: `ue-snow-ice-cryosphere`; visual verification (horizon, silhouette, noise/banding): `ue-environmental-visual-assessment`; budget measurement: `ue-environmental-simulation-profiling`.
