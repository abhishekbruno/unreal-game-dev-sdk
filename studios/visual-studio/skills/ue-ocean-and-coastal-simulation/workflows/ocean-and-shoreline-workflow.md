# Ocean and shoreline workflow

1. **Sea-state contract**: choose sea states (calm/moderate/rough/storm) with Hs, Tp, direction, spread and foam bias. Validate each preset with `templates/sea_state_validate.py --self-test` and on `templates/sea-state-presets.json`.
2. **World setup**: place `AWaterZone` over the playable ocean/coast, add `AWaterBodyOcean`, set `OceanExtents`, `HeightOffset` (mean sea level), collision extents, materials. Verify water zone includes landscape (`bAutoIncludeLandscapesAsTerrain`) and WaterInfo slices fit VRAM.
3. **Waves**: create `UGerstnerWaterWaves` with simple/spectrum generator; start 8-12 waves on RTX 2050, `NumWaves` <=16, total steepness <= 0.85. Bind to water body; verify `GetWaterMaterial`/`SetWaterMaterial` and wave asset references.
4. **Bathymetry & shoreline**: provide depth/shore mask (DEM/bathymetry) or rely on water info/landscape depth; drive foam via depth threshold + wave phase + noise; add wet shoreline band through `ue-surface-water-and-capillarity`.
5. **Weather coupling**: read shared wind/storm state from `ue-dynamic-weather`; smooth Hs/Tp/direction changes over 10-60 s; expose via MPC (`OceanHs`, `OceanFoam`, `WindDir`). Keep units consistent.
6. **Buoyancy/gameplay**: use native `UBuoyancyComponent` or shared water query; ensure floating props/wake/foam follow same state; gameplay integration owned by `ue-fluid-interaction-engineering`.
7. **Underwater**: configure underwater post-process settings; check near-plane, fog, light attenuation, audio; limit post-process cost on Low.
8. **Capture & verify**: fixed cameras at shore close-up, mid, horizon; calm/moderate/storm; inspect wave coherence, steepness loops, foam placement, horizon, reflections. Capture sequence to check motion.
9. **Profile**: record 720p/1080p frame times across tiers; tune wave count, WaterInfo slices, reflections, tessellation, foam detail; report measured costs.
