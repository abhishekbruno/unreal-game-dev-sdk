---
name: ue-cinematic-lighting
description: "Author motivated cinematic lighting ratios (key, bounce fill, rim separation, practical fixtures, and contrast balance) calibrated with UE 5.8 Lumen and physical Lumens/Lux."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 implementation (`MIT License`)
- **Associated Capability IDs:** `cinematic-lighting-rig`
- **Supported Execution Route:** `BRIDGE_MCP_GUARDED_MUTATION + NATIVE_CPP`
- **Primary CLI / MCP Entry:** `uesdk visual inspect`, `validate_atmosphere_spec`

## Activation Conditions

Activate when composing key-to-fill contrast ratios, directional rim highlights on metallic machinery silhouettes, warm/cool color-temperature opposition (`3400K` task bays vs `5600K` daylight), or locking exposure for cinematic cameras.

## Technical Knowledge & Implementation Workflow

1. **Motivation Rule:** Every placed `RectLight` or `SpotLight` must terminate on a modeled luminaire housing (`BeveledPanel` fixture + restrained `MI_WarmFixtureLens` `EmissiveStrength <= 1.6`).
2. **Warm/Cool Opposition:** Pair `5600K` skylight/control room cool illumination against `3200K–4100K` warm sodium/halogen high-bay machinery key lights to sculpt steel chamfers and copper manifolds.
3. **Key-to-Fill Control:** Rely on Lumen Global Illumination (`IndirectLightingIntensity = 1.4–1.8`) for bounce fill instead of shadowless omnidirectional point lights that flatten geometry.
4. **Rotator Convention Guard:** In Unreal Python, always construct `unreal.Rotator(pitch=-90, yaw=..., roll=0)` with keyword arguments so overhead `RectLight`s aim straight downward rather than sideways.

## References

- See [references/cinematic-key-fill-rim.md](references/cinematic-key-fill-rim.md) for lighting ratio templates and Python `Rotator` checks.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Operator approval for level light placement/modification.
- **Validation Procedure:** Inspect captured screenshots for zero `#FFFFFF` clipped speculars, grounded contact shadows, and visible surface grain in shadow midtones.
- **Performance Considerations:** Favor `RectLight` / `SpotLight` without oversized attenuation overlaps (`<= 3` shadow-casting lights affecting a single room).
- **Known Limitations:** Over-saturating emissives (`> 3.5`) triggers rejection by `uesdk materials validate`.
- **Recovery Procedure:** Revert lighting preset via `ASDKEnvironmentController` or rollback map changes cleanly.
- **Acceptance Criteria:** Natural contrast, crisp metallic edge separation, and verified FPS `>= 40` at 1080p.
