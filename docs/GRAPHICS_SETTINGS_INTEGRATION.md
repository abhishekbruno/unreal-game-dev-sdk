# Graphics Settings Integration (SDK V2.2)

## Purpose
Provide a reusable, engine-verified C++/UMG graphics settings subsystem (`SDKVisualCore`) that maps user-facing quality controls directly to Unreal Engine `UGameUserSettings` and supported Console Variables.

## Supported Controls
- Resolution, Display Mode (`Fullscreen`, `WindowedFullscreen`, `Windowed`), VSync, Frame Rate Limit
- 8 Hardware-Aware Presets (`Eco`, `Performance`, `Balanced`, `Quality`, `Ultra`, `Cinematic`, `Adaptive`, `Custom`)
- Anti-Aliasing & Upscaling (`Native`, `FXAA`, `TAA`, `TSR`, plus plugin-gated `DLSS`, `DLAA`, `FSR`, `XeSS`)
- Quality Scalability (`Texture`, `Shadow`, `GlobalIllumination`/Lumen, `Reflections`, `VolumetricFog`, `AmbientOcclusion`, `Effects`, `PostProcess`)
- Dynamic Resolution & Frame Generation toggles (disabled with clear hardware/plugin explanation when unsupported)
- **Apply / Revert / Reset to Defaults / Persistent Save (`GameUserSettings.ini`)** verified via runtime CVar/settings readback.
