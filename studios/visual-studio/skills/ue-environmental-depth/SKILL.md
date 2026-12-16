---
name: ue-environmental-depth
description: "Compose foreground/midground/background depth separation using UE 5.8 CineCameraComponent DoF, Aerial Perspective, LocalFogVolume layering, and Contact Shadows."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 implementation using UE 5.8 `CineCameraComponent.h` & atmospheric depth cues (`MIT License`)
- **Associated Capability IDs:** `environmental-depth-composition`
- **Supported Execution Route:** `BRIDGE_MCP_GUARDED_MUTATION + NATIVE_CPP`
- **Primary CLI / MCP Entry:** `uesdk visual inspect`

## Activation Conditions

Activate when placing `ACineCameraActor` showcase cameras, tuning focal length and Depth of Field (`DepthOfFieldFocalDistance`), or breaking up flat rooms with foreground framing, midground machinery anchors, and background haze separation.

## Technical Knowledge & Implementation Workflow

1. Structure every showcase shot and traversal sightline across three readable depth planes:
   - **Foreground (`1–3 m`):** structural pillars, safety bollards, pipe flanges, or door frames framing the view.
   - **Midground (`4–15 m`):** primary hero machinery, glowing cyan objectives, staircases, and interactive bulkheads.
   - **Background (`15 m+`):** receding walls illuminated by cooler fill/fog separation (`AerialPerspective` / `LocalFogVolume`) and overhead catwalks.
2. When spawning `ACineCameraActor`, use natural cinema focal lengths (`28mm–50mm`) and restrained aperture (`f/5.6–f/8.0`) so interactive clarity isn't blurred out by heavy shallow DoF.
3. Combine ground-plane AO (`AmbientOcclusionLevels=2`) + `ContactShadowLength=0.08` so midground props never look pasted onto distant slabs.

## References

- See [references/depth-layering-and-dof.md](references/depth-layering-and-dof.md) for verified `UCineCameraComponent` UE 5.8 properties.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Operator approval for persistent camera/level spawns.
- **Validation Procedure:** Capture multi-angle shots (`CaptureViewport`) verifying clear foreground/midground/background separation without clipping walls.
- **Performance Considerations:** Subtle DoF (`f/5.6+`) keeps Circle-of-Confusion cost near zero on DX12 1080p targets.
- **Known Limitations:** Extreme shallow DoF (`< f/2.0`) breaks UI/TSR temporal stability.
- **Recovery Procedure:** Adjust `DepthOfFieldFstop` or remove showcase camera via `SceneTools`.
- **Acceptance Criteria:** Distinct 3-plane depth legibility across captured views with zero temporal ghosting.
