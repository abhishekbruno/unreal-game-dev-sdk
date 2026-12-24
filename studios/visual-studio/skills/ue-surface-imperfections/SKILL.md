---
name: ue-surface-imperfections
description: "Add contextually plausible scratches, chipped paint, rust, oil stains, dust, and traffic wear to UE 5.8+ materials without uniform noise."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `surface-imperfection-system`
- **Supported Execution Route:** `RUST_NATIVE + BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk materials validate --spec <materials.json>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying surface imperfections tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Applies localized wear based on physical exposure: scuffed walkways, oil/grease beneath machinery, edge wear on door frames/handrails, dust in recessed corners, and rust on exterior exposed steel.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk materials validate --spec <materials.json>`).

## References

- See [references/wear-dirt-corrosion-rules.md](references/wear-dirt-corrosion-rules.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk materials validate --spec <materials.json>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.

## Advanced Geometry & Terrain Coordination (ARC 02)

- Weathering/imperfection masks can be guided by `terrain_derived_masks.py` (slope, cliff, alluvium, river) and erosion reports; see [`ue-geological-terrain-authoring`](../../../world-studio/skills/ue-geological-terrain-authoring/SKILL.md) and [`ue-terrain-erosion-simulation`](../../../world-studio/skills/ue-terrain-erosion-simulation/SKILL.md).
- Use strata/elevation/slope data to drive rock wear, seep streaks and sediment staining (banks, cliff bases, alluvial fans) rather than uniform tiling dirt.
- Keep material-layer/mask generation within 4 GB VRAM by combining masks in materials instead of stacking many unique high-resolution textures.
