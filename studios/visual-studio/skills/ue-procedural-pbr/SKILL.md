---
name: ue-procedural-pbr
description: "Generate physically calibrated UE 5.8+ PBR master materials and material instances for metals, concrete, masonry, wood, glass, and synthetics."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `procedural-pbr-materials`
- **Supported Execution Route:** `RUST_NATIVE + BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk materials validate --spec <materials.json>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying procedural pbr tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Enforces physical PBR ranges across 18 surface classes (painted metal, brushed metal, rusted steel, aluminum, concrete, asphalt, brick, wood, glass, plastic, rubber, fabric, stone, soil, mud, water, vegetation, ceramic) using ORM texture packing and `uesdk materials validate`.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk materials validate --spec <materials.json>`).

## References

- See [references/pbr-material-library.md](references/pbr-material-library.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk materials validate --spec <materials.json>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.
