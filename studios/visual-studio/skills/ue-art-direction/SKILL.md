---
name: ue-art-direction
description: "Coordinate cohesive art direction, color palettes, roughness separation, and lighting mood across realistic and stylized UE 5.8+ projects."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `art-direction-governance`
- **Supported Execution Route:** `RUST_NATIVE`
- **Primary CLI / MCP Entry:** `uesdk visual certify --input <spec.json>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying art direction tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Prevents conflicting visual styles (e.g., forcing photoreal grime onto stylized games or neon sci-fi glow onto grounded industrial facilities) via style-aware material and post-process constraints.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk visual certify --input <spec.json>`).

## References

- See [references/style-profiles.md](references/style-profiles.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk visual certify --input <spec.json>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.
