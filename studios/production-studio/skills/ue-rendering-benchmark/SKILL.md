---
name: ue-rendering-benchmark
description: "Execute deterministic multi-angle UE 5.8+ rendering and upscaling benchmarks measuring native FPS, 1% low, frame ms, and VRAM."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `production-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `upscaling-rendering-benchmark`
- **Supported Execution Route:** `RUST_NATIVE + UNREAL_CPP`
- **Primary CLI / MCP Entry:** `uesdk rendering benchmark --input <runs.json>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying rendering benchmark tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Pairs `SDKVisualCore` `ASDKBenchmarkRunner` with `uesdk rendering benchmark` and `uesdk performance analyze` to compare Native, TAA, TSR, FXAA, and Dynamic Resolution across identical camera paths.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk rendering benchmark --input <runs.json>`).

## References

- See [references/upscaling-benchmark-protocol.md](references/upscaling-benchmark-protocol.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk rendering benchmark --input <runs.json>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.
