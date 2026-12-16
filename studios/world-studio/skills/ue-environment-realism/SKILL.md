---
name: ue-environment-realism
description: "Establish 10-point environmental art direction, real-world scale, architectural language, and visual realism budgets for Unreal Engine 5.8+ worlds."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `environmental-art-direction`
- **Supported Execution Route:** `RUST_NATIVE + BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk visual inspect --dir <screenshots>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying environment realism tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Covers 12 environment styles (realistic, photorealistic, stylized, historical, urban, industrial, military, natural, fantasy, sci-fi, archviz, open-world) with explicit 10-point specifications: artistic direction, architectural language, context, real-world cm scale, geometry complexity, material palette, lighting direction, environmental storytelling, GPU FPS/VRAM budget, and visual acceptance criteria.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk visual inspect --dir <screenshots>`).

## References

- See [references/art-direction-matrix.md](references/art-direction-matrix.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk visual inspect --dir <screenshots>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.
