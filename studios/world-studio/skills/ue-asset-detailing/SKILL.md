---
name: ue-asset-detailing
description: "Validate mesh bevels, UVs, collision hulls, LODs, material slots, and asset persistence for Unreal 5.8+ modular props."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `asset-detail-validation`
- **Supported Execution Route:** `RUST_NATIVE`
- **Primary CLI / MCP Entry:** `uesdk assets inspect --path <uasset>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying asset detailing tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Ensures every generated or placed prop has accurate collision, consistent texel density, non-stretched UVs, named material slots, and clean on-disk SHA-256 verification.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk assets inspect --path <uasset>`).

## References

- See [references/uv-collision-lod-checklist.md](references/uv-collision-lod-checklist.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk assets inspect --path <uasset>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.

## Advanced Geometry & Terrain Coordination (ARC 02)

- Detail procedural blockouts (buildings, furniture, ornaments) natively with Geometry Script primitives, booleans, extrusions, sweeps, revolves and bevels; recipes live in [`ue-procedural-mesh-engineering`](../ue-procedural-mesh-engineering/SKILL.md) and [`ue-procedural-architecture-generation`](../ue-procedural-architecture-generation/SKILL.md).
- Run `geometry_mesh_inspect` after kernel-generated or edited meshes to catch boundary edges, non-manifold/open shells and degenerate triangles before packaging details.
- Pair detail work with UV/lightmap and LOD rules in [`ue-mesh-topology-and-uv-engineering`](../ue-mesh-topology-and-uv-engineering/SKILL.md); trim sheets/normal maps carry fine ornament better than unbudgeted triangles.
