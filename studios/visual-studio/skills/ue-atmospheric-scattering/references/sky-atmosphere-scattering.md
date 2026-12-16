# UE 5.8 SkyAtmosphere & Scattering Reference (Original)

Verified against `D:\UE_5.8\Engine\Source\Runtime\Engine\Classes\Components\SkyAtmosphereComponent.h` and `SkyLightComponent.h`:

- **Key Components:** `USkyAtmosphereComponent`, `UDirectionalLightComponent` (`AtmosphereSunLightIndex`), `USkyLightComponent` (`RealTimeCapture = true`).
- **Physical Controls:**
  - `RayleighScatteringScale`: Earth baseline `0.0331` (`1.0` scale); keep `0.8–1.4` for realistic skies.
  - `MieScatteringScale` & `MieAnisotropy`: Controls forward-scattered horizon haze and sun aureole (`0.003996` base scale, `Anisotropy 0.72–0.85`).
  - `MultiScatteringFactor`: `1.0` default for realistic multiple-bounce zenith fill.
  - `GroundAlbedo`: Matches dominant terrain reflectance (`(0.25, 0.25, 0.25)` industrial concrete apron).
- **₹0 Native Alternative Note:** Provides full spectral sky scatter without paid Ultra Dynamic Sky blueprints.
