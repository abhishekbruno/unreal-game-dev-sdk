---
name: ue-physical-lighting
description: "Design motivated, physically plausible Unreal Engine 5.8+ lighting using physical units, Kelvin temperatures, soft shadows, and restrained emissives."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 specification (`MIT License`)
- **Associated Capability IDs:** `physical-lighting-design`
- **Supported Execution Route:** `BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk rendering status --uproject <path>`

## Activation Conditions

Activate this skill when planning, authoring, validating, benchmarking, or certifying physical lighting tasks in Unreal Engine 5.8+ workspaces.

## Technical Knowledge & Implementation Workflow

Requires every key/fill light to tie to a visible fixture or architectural aperture, calibrates Kelvin color temperatures (3200K sodium/tungsten, 4500K industrial LED, 6500K overcast skylight), and prevents neon/bloom washout.

1. Inspect hardware, project context, and visual specification before authoring (`uesdk gpu inspect`, `uesdk rendering status`).
2. Author geometry, materials, lighting, or C++ settings cleanly via authorized `SDKVisualCore` / `unreal-antigravity-bridge` routes.
3. Validate parameters and artifacts deterministically (`uesdk rendering status --uproject <path>`).

## References

- See [references/kelvin-and-ev100-guide.md](references/kelvin-and-ev100-guide.md) for detailed UE 5.8+ parameters and constraints.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Read-only inspection requires no elevation; project `.ini`, asset, and scene mutations require explicit operator approval and `SDK_MANAGED` ownership checks.
- **Validation Procedure:** Run `uesdk rendering status --uproject <path>` plus multi-angle visual inspection or live PIE telemetry readback.
- **Performance Considerations:** Respect detected GPU VRAM pools (e.g., 4 GB GPU streaming caps) and target >= 40 native FPS at 1080p where achievable.
- **Known Limitations:** Vendor upscalers (DLSS/FSR/XeSS) remain disabled unless both compatible GPU hardware and official Unreal Engine plugins are present.
- **Recovery Procedure:** Roll back configuration mutations via `uesdk rendering rollback --uproject <path>` and never replay uncertain writes.
- **Acceptance Criteria:** Verified zero runtime/shader errors, clean saved packages (`is_dirty == false`), and reproducible telemetry evidence.
