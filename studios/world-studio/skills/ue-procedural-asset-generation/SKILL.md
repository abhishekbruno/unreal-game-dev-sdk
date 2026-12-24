---
name: ue-procedural-asset-generation
description: "Generate original beveled meshes, UVs, collision, and LOD-ready assets using UE 5.8 Modeling Tools, Geometry Script, ProceduralMesh, C++, Python, or Blender."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `procedural-mesh-authoring`
- **Supported Execution Route:** `UNREAL_CPP + RUST_NATIVE`
- **Primary CLI / MCP Entry:** `uesdk assets validate --path <asset>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying procedural asset generation tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Coordinates `SDKVisualCore` ProceduralMeshComponent builders, UE 5.8 `GeometryScripting`, `ModelingToolsEditorMode`, Python asset automation, and guarded external GLB/FBX import (`sdk-assets::inspect_glb_header`).

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk assets validate --path <asset>`).

## References

- See [references/modeling-and-geometry-script.md](references/modeling-and-geometry-script.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk assets validate --path <asset>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.

## Advanced Geometry & Terrain Coordination (ARC 02)

- Use `geometry_architecture_generate` for deterministic building blockouts and `geometry_sdf_mesh` for blended/carved props before running the native Geometry Script detail pass in [`ue-procedural-mesh-engineering`](../ue-procedural-mesh-engineering/SKILL.md) and [`ue-procedural-architecture-generation`](../ue-procedural-architecture-generation/SKILL.md).
- Validate generated meshes with `geometry_mesh_inspect`/`geometry_mesh_optimize` before native import; see [`ue-computational-geometry-core`](../ue-computational-geometry-core/SKILL.md).
- Kernel JSON in metres -> scale by 100 -> `AppendBuffersToMesh` -> native `.uasset`; offline component verification only (L5 live Unreal certification not implied).
