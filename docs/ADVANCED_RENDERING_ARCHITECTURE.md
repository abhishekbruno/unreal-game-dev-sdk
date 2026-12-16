# Advanced Rendering Architecture (SDK V2.2)

## Purpose
Coordinate physical lighting, ambient occlusion, contact shadows, volumetric atmosphere, global illumination, reflections, and post-processing inside **Visual Studio** without artificial color washes or conflicting occlusion passes.

## Coordinated Rendering Systems
1. **Physical Lighting:** All primary lights require an environmental/artistic motivation (fixture, skylight, daylight aperture, indicator beacon) and calibrated color temperatures (`2700K–6500K`), natural inverse-square falloff, and shadow softness (`SourceRadius` / `SourceAngle`).
2. **Ambient Occlusion & Contact Shadows:**
   - Combines Material AO (`R` channel in ORM) + Lumen short-range indirect occlusion + selective `ContactShadowLength` (`0.04–0.12`) on key directional/spot lights.
   - Avoids stacking aggressive SSAO + heavy DFAO + dark Material AO simultaneously to prevent crushed black outlines.
   - Validates actor grounding (`Z` contact tolerances) to eliminate floating props.
3. **Volumetric & Atmospheric Rendering:**
   - Calibrated `ExponentialHeightFog` (`FogDensity` `0.002–0.012`), controlled `VolumetricFog` extinction/scattering, `SkyAtmosphere`, and localized interior haze/dust motes without obscuring gameplay readability.
4. **GI & Reflections:**
   - Hardware-aware selection between Lumen Software Ray Tracing (`TraceMeshSDFs` / Detail Tracing), Lumen Hardware Ray Tracing (when RTX/DXR confirmed and within VRAM/FPS budget), and Reflection Captures / SSR fallbacks for `Eco` and `Performance` profiles.
5. **Post-Processing:**
   - Restrained ACES filmic tone mapping, locked/bounded auto-exposure (`MinBrightness` / `MaxBrightness`), subtle bloom (`<= 0.45` for realistic scenes), and disabled/minimal chromatic aberration and vignette by default.
