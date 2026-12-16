# UE 5.8 Local Fog Volume Reference (Original)

Verified against `D:\UE_5.8\Engine\Source\Runtime\Engine\Classes\Components\LocalFogVolumeComponent.h`:

- **Base Geometry:** `GetBaseVolumeSize()` is `500.0f` cm. World size = `ActorScale * 500.0 cm`.
- **Runtime Setters:** `SetRadialFogExtinction(float)`, `SetHeightFogExtinction(float)`, `SetHeightFogFalloff(float)`, `SetHeightFogOffset(float)`, `SetFogPhaseG(float)`, `SetFogStartDistance(float)`, `SetFogAlbedo(FLinearColor)`, `SetFogEmissive(FLinearColor)`.
- **Guidelines vs ExponentialHeightFog:**
  - Global `ExponentialHeightFog`: macro aerial haze (`density 0.003–0.008`).
  - `LocalFogVolume`: bounded localized mist/steam around pipes, turbines, exterior loading bays, and sumps (`RadialFogExtinction 0.08–0.45`).
