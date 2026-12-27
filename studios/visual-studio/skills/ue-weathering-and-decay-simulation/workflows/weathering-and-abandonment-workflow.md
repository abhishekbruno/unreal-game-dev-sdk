# Weathering and abandonment workflow

1. **Narrative brief**: choose age timeline, climate (wet/temperate/arid/freeze-thaw), building type/materials, maintenance history and desired states (occupied -> neglected -> abandoned -> reclaimed by nature).
2. **Exposure analysis**: for each hero asset, identify ledges/sills, drip lines, fasteners/joints, splash/base zone, sun-facing vs shaded faces, roof leaks, gutters, ground contact. Encode as vertex colours/UV masks or small texture masks per asset.
3. **Mask pack**: generate or bake masks (stain/rust, moss/lichen, paint/dirt, crack/spall) using geometry masks + procedural/noise detail. Save as RGBA textures; validate channels.
4. **Master material**: build layered material functions reading MPC (`DecayAge`, `GlobalMoisture`, `FreezeThawCycles`, `RainDirection`) and masks; keep texture samples <= 6-8; clamp albedo/roughness physically.
5. **Large surfaces**: add an RVT for macro decay variation across walls/terrain; update only when state changes; use streaming-safe texture sizes for 4 GB VRAM.
6. **State and persistence**: store per-asset/zone `decay_age`, `exposure_class`, `maintenance_state`; drive MPC/material instances on load. Test deterministic appearance across LODs/save/load.
7. **Couple weather**: update `GlobalMoisture` from wetness/soil/weather snapshot; freeze-thaw cycle counter from `ue-snow-ice-cryosphere` temperature state; moss habitat from biome moisture.
8. **Capture sequence**: fixed camera time-lapse (0, 10, 50, 100 years or Decay 0->1) + detail crops (sill, base, roof, fastener, shaded wall). Compare with real references; check layer order, no noise dirt, correct streak direction.
9. **Optimise**: pack masks, share master material, cut samples, use quality-level switches; record material cost/VRAM and tier visuals.
