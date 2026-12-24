---
name: ue-profiling-and-optimization
description: "Investigate frame-time, thread, GPU, and VRAM bottlenecks across UE 5.8+ editor, PIE, and standalone sessions."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `production-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `visual-quality-certification`
- **Supported Execution Route:** `RUST_NATIVE + BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk rendering status --uproject <path>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying profiling and optimization tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Investigate frame-time, thread, GPU, and VRAM bottlenecks across UE 5.8+ editor, PIE, and standalone sessions.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk rendering status --uproject <path>`).

## References

- See [references/reference-checklist.md](references/reference-checklist.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk rendering status --uproject <path>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.

## Simulation workload limits

Use simulation_workload_budget to inspect ECO, BALANCED, HIGH and CINEMATIC limits and compare a measured workload. Budgets are admission policies. Profile native CPU, GPU and memory separately with Unreal Insights. See the [simulation kernel implementation report](../../../../docs/spatial-simulation-engineering/KERNEL_IMPLEMENTATION_REPORT.md) for provenance, measured constraints and offline validation.

## Advanced engineering fixtures

- hardware_pressure_plan — Choose bounded workload controls using measured CPU, GPU and memory pressure. Recommendations only; does not write settings.
- compute_noise_fixture — Evaluate the bounded integer heightfield on the CPU fallback. The standalone GPU benchmark is separate.
- performance_capture_compare — Compare matched performance captures and propose review, retention or rollback. Uses supplied frame evidence; never applies optimizations.

Use the existing operator-reviewed bridge for engine-owned operations. See the [architecture and evidence](../../../../docs/advanced-engineering/ARCHITECTURE_DECISION_RECORDS.md).
