---
name: ue-architectural-intelligence
description: "Design structurally convincing Unreal Engine 5.8+ buildings and interiors with load-bearing frames, wall thicknesses, plinths, beams, and circulation."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `architectural-layout-design`
- **Supported Execution Route:** `BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk assets validate --path <uasset>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying architectural intelligence tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Enforces physically plausible architectural construction: non-zero wall thicknesses (>=20 cm), load-bearing portal frames, roof trusses, doorway lintels and jambs, floor skirting/plinths, ceiling penetrations for piping/ducting, and human-scale doorway clearances (220-320 cm height, 140-320 cm width).

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk assets validate --path <uasset>`).

## References

- See [references/structural-proportions.md](references/structural-proportions.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk assets validate --path <uasset>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.

## Advanced Geometry & Terrain Coordination (ARC 02)

- Use `geometry_architecture_generate` (`templates/building-spec.json` in [`ue-procedural-architecture-generation`](../ue-procedural-architecture-generation/SKILL.md)) to produce reproducible massing/facade blockouts with walls, plinths, bays, openings and simple roofs.
- The kernel enforces dimensions and counts only; it does not check egress, stairs, load paths, structural members, interior layouts or accessibility. Apply this skill's structural rules before and after generation.
- Add door/storefront openings, frames, balconies, stairs and trim with native Geometry Script booleans/details; see [`native-architecture-and-detail-api.md`](../ue-procedural-architecture-generation/references/native-architecture-and-detail-api.md).
