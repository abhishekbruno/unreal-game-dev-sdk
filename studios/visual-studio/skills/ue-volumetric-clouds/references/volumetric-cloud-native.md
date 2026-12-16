# Native UE 5.8 Volumetric Cloud Reference (Original)

Verified against `D:\UE_5.8\Engine\Source\Runtime\Engine\Classes\Components\VolumetricCloudComponent.h`:

- **Properties:** `LayerBottomAltitude` (km), `LayerHeight` (km), `TracingStartMaxDistance` (km), `TracingStartDistanceFromCamera` (km), `TracingMaxDistanceMode`, `TracingMaxDistance`, `PlanetRadius`, `GroundAlbedo`, `Material` (`TSoftObjectPtr<UMaterialInterface>`, Volume domain), `bUsePerSampleAtmosphericLightTransmittance`, `SkyLightCloudBottomOcclusion`.
- **Performance Scaling on 4 GB VRAM GPUs (RTX 2050):**
  - Default `ViewSampleCountScale = 1.0` (`<= 1.0` for `Balanced`/`Quality`).
  - Disable automatically (`r.VolumetricCloud=0`) in `Eco` and `Performance` presets.
- **Ultra Dynamic Sky (Optional):** If the user's project explicitly owns UDS, treat its volumetric cloud blueprints as optional integrations; never require them as an SDK dependency.
