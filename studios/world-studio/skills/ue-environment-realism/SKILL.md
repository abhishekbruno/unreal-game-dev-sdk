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

## Advanced Geometry & Terrain Coordination (ARC 02)

- Shape terrain realism with deterministic hydraulic/thermal erosion (`terrain_erosion_simulate`) and depression-fill/D8 hydrology (`terrain_hydrology_analyze`); follow [`ue-terrain-erosion-simulation`](../ue-terrain-erosion-simulation/SKILL.md) and [`ue-geological-terrain-authoring`](../ue-geological-terrain-authoring/SKILL.md).
- Use derived masks (`terrain_derived_masks.py`) for slope/cliff/alluvium/river/ridge zoning when painting Landscape material layers, placing Water actors and filtering PCG/Foliage scatter; keep active layers within the 4 GB VRAM target.
- Heightfields remain row-major metres in the kernel; export 16-bit grayscale PNG and import natively into Landscape. Kernel verification is L4 offline; L5 live Unreal certification is not claimed.
