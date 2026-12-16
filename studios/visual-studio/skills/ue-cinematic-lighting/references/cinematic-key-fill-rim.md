# UE 5.8 Cinematic Lighting & Contrast Reference (Original)

- **Interior Key-to-Fill Guidelines:**
  - High-bay work zone: `RectLight` (`4500–6500 lm`, `3800K–4100K`, `AttenuationRadius 1300–1500 cm`, `ContactShadowLength 0.08`).
  - Secondary accent / rim: low-intensity warm fill (`900–2400 lm`, `3200K`) grazing metallic pipes/trusses at oblique angles.
  - Skylight / GI Fill: `SkyLight` (`RealTimeCapture = true`, `1.8–2.2`) + `PPV` `IndirectLightingIntensity = 1.6–1.8`.
- **Avoid:** Unitless light intensities `> 500` mixed with `ExtendDefaultLuminanceRange=True` (always call `comp.set_intensity_units(unreal.LightUnits.LUMENS)` explicitly).
