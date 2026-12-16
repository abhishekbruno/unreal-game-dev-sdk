---
name: ue-color-grading
description: "Configure UE 5.8 ACES Filmic tone mapping, PostProcessVolume ColorSaturation/ColorContrast/ColorGain, WhiteTemp, and restrained bloom for realistic or stylized environments."
---

## Antigravity & SDK V2.2 Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Upstream Provenance:** Original SDK V2.2 implementation using UE 5.8 `PostProcessSettings` & `Engine/Classes/Engine/Scene.h` (`MIT License`)
- **Associated Capability IDs:** `color-grading-and-tonemapping`
- **Supported Execution Route:** `NATIVE_CPP + BRIDGE_MCP_GUARDED_MUTATION`
- **Primary CLI / MCP Entry:** `uesdk visual inspect`, `validate_atmosphere_spec`

## Activation Conditions

Activate when balancing filmic tone mapping, highlight roll-off, contrast separation, white balance (`WhiteTemp`/`WhiteTint`), or stylized vs photorealistic grading curves on `APostProcessVolume`.

## Technical Knowledge & Implementation Workflow

1. Keep ACES Filmic tone curve active (`FilmSlope = 0.88`, `FilmToe = 0.55`, `FilmShoulder = 0.26`) for natural specular highlight roll-off on metals and concrete.
2. Clamp `AutoExposureMinBrightness` and `AutoExposureMaxBrightness` BEFORE grading so shadows never crush black and bright surfaces never blow out white.
3. Tune `ColorGrading` subtly in linear space (`ColorSaturation` `0.90–1.05`, `ColorContrast` `1.00–1.08`, `ColorGain` near `1.0`) — use grading to unify lighting contrast, NOT to mask untextured primitives.
4. Keep `BloomIntensity <= 0.35`, `VignetteIntensity <= 0.28`, and `ChromaticAberration <= 0.15` for realistic projects.

## References

- See [references/aces-filmic-lut-calibration.md](references/aces-filmic-lut-calibration.md) for UE 5.8 `FPostProcessSettings` fields and realistic bounds.

## Permissions, Validation, Performance & Recovery

- **Required Permissions:** Operator approval for persistent `APostProcessVolume` edits.
- **Validation Procedure:** Capture screenshots across sunlit exterior and shadowed interior rooms (`uesdk visual inspect`) and inspect histogram balance.
- **Performance Considerations:** Built-in `FPostProcessSettings` grading and `LUT` lookup cost `< 0.2 ms` on DX12 SM6 GPUs.
- **Known Limitations:** Extreme contrast (`> 1.3`) or heavy saturation (`> 1.35`) triggers visual critique failure under realistic art direction.
- **Recovery Procedure:** Reset override flags on `PPV_*` volume or call `ASDKEnvironmentController::ApplyEnvironmentPreset`.
- **Acceptance Criteria:** Preserved midtone stone/steel legibility, clean highlight roll-off, and balanced shadows.
