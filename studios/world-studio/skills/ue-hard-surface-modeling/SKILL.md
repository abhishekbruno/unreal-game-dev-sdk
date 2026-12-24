---
name: ue-hard-surface-modeling
description: "Construct beveled hard-surface Unreal 5.8+ machinery, panels, housings, and trim using Modeling Tools, Geometry Script, and ProceduralMesh."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `hard-surface-geometry`
- **Supported Execution Route:** `UNREAL_CPP + BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk assets inspect --path <mesh>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying hard surface modeling tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Replaces sharp unchamfered cubes and cylinders with beveled edges, chamfered flanges, recessed maintenance hatches, bolted brackets, and clean world-space UV parameterization.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk assets inspect --path <mesh>`).

## References

- See [references/bevel-and-joinery.md](references/bevel-and-joinery.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk assets inspect --path <mesh>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.

## Advanced Geometry & Terrain Coordination (ARC 02)

- For hard-surface blockouts, combine native bevels with `geometry_mesh_optimize` vertex-cache reordering and `geometry_sdf_mesh` CSG/morphology shapes where apt; see [`ue-computational-geometry-core`](../ue-computational-geometry-core/SKILL.md) and [`ue-sdf-volumetric-modeling`](../ue-sdf-volumetric-modeling/SKILL.md).
- SDF blockouts are closed triangle shells with sharp CSG creases; add native `ApplyMeshBevelSelection` and detail trim for edge highlights, then verify `geometry_mesh_inspect`.
- Native UE alternatives (Geometry Script primitives/booleans/bevels) or DCC high/low baking remain required for production silhouette quality; kernel output is an offline blockout, not a finished `.uasset`.
