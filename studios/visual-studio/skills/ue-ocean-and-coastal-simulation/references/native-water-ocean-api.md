# Native Unreal 5.8.4 Water plugin notes (source-verified)

Verified from `D:\UE_5.8\Engine\Plugins\Experimental\Water\Source\Runtime\Public`:

- `AWaterBodyOcean` (`WaterBodyOceanActor.h`) : `AWaterBody`; component `UWaterBodyOceanComponent` (`WaterBodyOceanComponent.h`) exposes `OceanExtents`, `CollisionExtents`, `HeightOffset`, `bCenterOnWaterZone`, `VisualExtents_DEPRECATED`.
- `AWaterZone` (`WaterZoneActor.h`) exposes `ZoneExtent`, `WaterInfoTextureArray`, `WaterInfoTextureArrayNumSlices`, `WaterMesh`, `CaptureZOffset`, `bHalfPrecisionTexture`, `VelocityBlurRadius`, `bEnableLocalOnlyTessellation`, `LocalTessellation...`; `bAutoIncludeLandscapesAsTerrain` exists on the zone (check full header when coding).
- `AWaterBodyLake` (`WaterBodyLakeActor.h`), `AWaterBodyRiver` (`WaterBodyRiverActor.h`, `UWaterSplineComponent`), `AWaterBodyCustom`.
- `UWaterBodyComponent` (`WaterBodyComponent.h`) provides material and spline accessors: `GetWaterMaterial()`/`SetWaterMaterial(...)`, `GetWaterMaterialInstance()`, `GetUnderwaterPostProcessMaterialInstance()`, `UnderwaterPostProcessSettings`, `GetWaterSpline()`.
- Wave assets (`WaterWaves.h`): `UWaterWavesBase`, `UWaterWaves`, `UWaterWavesAsset`, `UWaterWavesAssetReference`.
- Gerstner generator (`GerstnerWaterWaves.h`): `UGerstnerWaterWaveGeneratorSimple` fields include `NumWaves` (default 16), `AmplitudeScale`, `MainDirection`, `SpreadAngle`, `SmallWaveSteepness` (0.4), `LargeWaveSteepness` (0.2), steepness/wavelength falloffs, `Seed`; also `UGerstnerWaterWaveGeneratorSpectrum` and `UGerstnerWaterWaves`.
- `UBuoyancyComponent` (`BuoyancyComponent.h`) includes `bShouldIncludeWaves` and buoyancy data; attach to floating actors for native wave-aware buoyancy.

Issues to check in-editor: Water plugin must be enabled; water zone setup requires landscape in zone; WaterInfo texture resolution/slices affect VRAM. Experimental plugin APIs may change; verify against headers when writing C++.
