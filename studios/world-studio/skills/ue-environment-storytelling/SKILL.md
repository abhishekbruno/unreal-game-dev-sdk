---
name: ue-environment-storytelling
description: "Populate Unreal 5.8+ environments with plausible functional storytelling props, wear paths, drainage, cable runs, and operational context."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `environmental-storytelling`
- **Supported Execution Route:** `BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk visual inspect --dir <screenshots>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying environment storytelling tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Connects machinery logically with overhead cable trays, valved piping, pressure gauges, safety barriers, drainage trenches, tool benches, and floor traffic wear rather than scattered random crates.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk visual inspect --dir <screenshots>`).

## References

- See [references/storytelling-wear-and-props.md](references/storytelling-wear-and-props.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk visual inspect --dir <screenshots>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.

## Advanced Geometry & Terrain Coordination (ARC 02)

- Ground environmental stories in geology: define strata, dip, faults/escarpments, drainage story and settlement logic with [`ue-geological-terrain-authoring`](../ue-geological-terrain-authoring/SKILL.md) and shape relief with [`ue-terrain-erosion-simulation`](../ue-terrain-erosion-simulation/SKILL.md).
- Place water, alluvial fans, fords/bridges, quarries and trails using `terrain_hydrology_analyze` accumulation/filled heights (`top_accumulation`) and `terrain_derived_masks.py`, not arbitrary river painting.
- Use `geometry_architecture_generate` and `geometry_sdf_mesh` for district/building/landmark blockouts; keep historical narrative in the plans so generated forms remain coherent.
