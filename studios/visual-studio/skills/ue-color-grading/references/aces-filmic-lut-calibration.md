# UE 5.8 ACES Filmic & Color Grading Reference (Original)

Key `FPostProcessSettings` fields verified in Unreal Engine 5.8 (`Engine/Classes/Engine/Scene.h`):

- `bOverride_AutoExposureMinBrightness`, `AutoExposureMinBrightness` (`0.08` recommended indoor-to-outdoor floor)
- `bOverride_AutoExposureMaxBrightness`, `AutoExposureMaxBrightness` (`1.4–2.0` cap)
- `bOverride_AutoExposureBias`, `AutoExposureBias` (`0.0–0.55`)
- `bOverride_WhiteTemp` (`5800–6500` daylight balance), `bOverride_WhiteTint` (`0.0`)
- `bOverride_ColorSaturation` (`FVector4(0.95, 0.96, 0.98, 1.0)` restrained cool industrial saturation)
- `bOverride_ColorContrast` (`FVector4(1.04, 1.04, 1.05, 1.0)` crisp tonal separation)
- `bOverride_BloomIntensity` (`0.18–0.32`) and `bOverride_VignetteIntensity` (`0.18–0.25`).
