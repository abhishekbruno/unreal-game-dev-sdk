---
name: ue-adaptive-rendering
description: "Run the hysteresis-guarded adaptive rendering loop to meet target native FPS and VRAM budgets without visual oscillation."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `production-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `adaptive-rendering-engine`
- **Supported Execution Route:** `RUST_NATIVE`
- **Primary CLI / MCP Entry:** `uesdk rendering optimize --uproject <p> --samples <s.json> --target-fps 40`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying adaptive rendering tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Identifies `GPU_BOUND`, `VRAM_BOUND`, `CPU_GAME_BOUND`, or `CPU_RENDER_BOUND` bottlenecks via `uesdk rendering optimize`, applies one reversible change at a time within a `+/-3 FPS` deadband, and rolls back regressions.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk rendering optimize --uproject <p> --samples <s.json> --target-fps 40`).

## References

- See [references/hysteresis-tuning-loop.md](references/hysteresis-tuning-loop.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk rendering optimize --uproject <p> --samples <s.json> --target-fps 40` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.
