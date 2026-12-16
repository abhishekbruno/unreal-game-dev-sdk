---
name: ue-visual-certification
description: "Certify environment visual quality using the 100-point rubric while separating automated checks, agent critique, performance, and human acceptance."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `production-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `visual-quality-certification`
- **Supported Execution Route:** `RUST_NATIVE`
- **Primary CLI / MCP Entry:** `uesdk visual certify --input <cert.json>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying visual certification tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Computes the 9-category 100-point rubric (`Geometry 20`, `Materials 20`, `Lighting 15`, `Architecture 10`, `Atmosphere 10`, `Storytelling 5`, `Composition 10`, `Reconstruction 5`, `Performance 5`) and refuses to claim human acceptance before operator inspection.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk visual certify --input <cert.json>`).

## References

- See [references/rubric-8-of-10.md](references/rubric-8-of-10.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk visual certify --input <cert.json>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.
