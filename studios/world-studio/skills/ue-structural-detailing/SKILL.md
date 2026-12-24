---
name: ue-structural-detailing
description: "Apply the four-tier Primary/Secondary/Tertiary/Micro visual detail hierarchy cleanly across Unreal 5.8+ scenes."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `structural-detail-hierarchy`
- **Supported Execution Route:** `UNREAL_CPP + BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk visual inspect --dir <screenshots>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying structural detailing tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Distributes visual complexity purposefully: Primary (macro silhouettes/rooms), Secondary (I-beams, pipes, doors, catwalks, stairs), Tertiary (bolts, flanges, vents, brackets, decals, cables), and Micro (normal grain, scratches, dust, corrosion).

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk visual inspect --dir <screenshots>`).

## References

- See [references/four-tier-detail-hierarchy.md](references/four-tier-detail-hierarchy.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk visual inspect --dir <screenshots>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.

## Advanced Geometry & Terrain Coordination (ARC 02)

- Generate building massing/facade blockouts with `geometry_architecture_generate`, then add structural trim/roofscape natively; see [`ue-procedural-architecture-generation`](../ue-procedural-architecture-generation/SKILL.md).
- Use [`native-architecture-and-detail-api.md`](../ue-procedural-architecture-generation/references/native-architecture-and-detail-api.md) for eave/soffit/fascia, brackets, cornices, balconies, gutters and roofscape Geometry Script recipes.
- Verify thicknesses/clearances and load paths via `ue-architectural-intelligence` and `ue-structural-engineering`; the kernel generator does not certify structural safety or code compliance.
