# Native UE 5.8 Dynamic Weather Controller Reference (Original)

Implemented cleanly in `unreal/Plugins/SDKVisualCore/Source/SDKVisualCore/Public/SDKEnvironmentController.h`:

| `ESDKWeatherState` | Fog Density | Directional Lux Scale | Local Fog Extinction | Exposure Bias | Surface Wetness Hint |
|---|---:|---:|---:|---:|---:|
| `Clear` | `0.003` | `1.15x` | `0.10` | `+0.35` | `0.0` (dry concrete/metal) |
| `OvercastHaze` | `0.005` | `0.85x` | `0.22` | `+0.55` | `0.25` (damp exterior) |
| `RainStorm` | `0.011` | `0.45x` | `0.45` | `+0.25` | `0.85` (wet specular darkening) |
| `NightShift` | `0.006` | `0.18x` (moon/worklight) | `0.30` | `+0.15` | `0.15` |

- **Zero Paid Dependency Guarantee:** Uses pure UE 5.8 built-in `DirectionalLight`, `SkyAtmosphere`, `SkyLight`, `ExponentialHeightFog`, `LocalFogVolume`, and `PostProcessVolume`. Ultra Dynamic Weather is optional and never required.
