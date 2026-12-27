# Environmental visual assessment rubric

## Scoring model

For each scenario and domain, rate checks as PASS / PASS_WITH_NOTES / FAIL / NOT_VERIFIED and log defects with severity. Do not collapse into a single arbitrary score without evidence. Optional 0-4 quality scale per criterion if a numeric summary is needed:
- 4 = convincing at gameplay and close-up distances; physical plausibility holds; no distracting artefacts.
- 3 = good with minor notes; shipped-quality with small fixes.
- 2 = noticeable issues that reduce credibility; needs work.
- 1 = major break in plausibility/immersion; not shippable.
- 0 = broken/missing/not verified (distinguish 0 from NOT_VERIFIED explicitly).

## Universal checks (all environmental domains)

1. **Physical causality**: gravity, wind, light direction, temperature/season and terrain shape explain what is shown.
2. **Placement/attachment**: objects root on ground, snow/water/foam appear on correct surfaces and not on impossible ones; no floating/intersecting assets.
3. **Scale and proportion**: waves, trees, raindrops, snowflakes, foam patterns and particles match camera scale and environment; human/vehicle references plausible.
4. **Motion/temporal continuity**: sequences show smooth coherent movement, no looping/popping/teleporting/flicker; transitions (rain onset/drying, accumulation/melt, day/night) are gradual and causally ordered.
5. **Material/lighting response**: wet/dry/snow/ice/aged transitions alter albedo/roughness/normals plausibly; lighting/fog/exposure do not wash out or crush detail; colours/materials read correctly under neutral and atmospheric conditions.
6. **Cross-view consistency**: near/mid/far and multiple angles agree; LOD transitions, tile seams, horizon, depth and fog endpoints hold; no camera-dependent simulation state mismatch.
7. **Technical rendering quality**: no obvious shader errors/magenta/black frames, severe aliasing/shimmering, texture streaming blur, banding, dither noise, raytracing/Lumen artefacts, or overdraw smears.
8. **Performance context**: visuals captured at known quality tier/resolution with measured frame time; note if only achievable offline or below target FPS.

## Domain-specific defect examples

### Rain & wet surfaces
- Good: rain aligns with wind; sheltered zones dry; puddles sit in low spots; surface darkening/roughness varies by material and wetness; window rivulets slide downward with trails/merging; drying starts at edges/shallow areas.
- Defects: puddles on steep walls/roof undersides; uniform black wet look; rain through roofs; droplets sliding sideways/up; puddles appear instantly full-sized; splash rings detached from impacts.

### Ocean & coast
- Good: coherent wave direction/spread, crest steepness varies without loops; foam on crests and shoreline wash; shallow water lighter/clearer with wave damping; reflections/Fresnel and horizon natural; underwater murk/fog.
- Defects: looped/self-intersecting crests ("sugar"); foam carpet everywhere or ring detached from waterline; water plane intersecting cliffs/beach; static glassy storm sea; broken horizon/grid edge; buoyant objects bobbing out of phase.

### Snow & ice
- Good: snow on up-facing surfaces/ledges/branches, clear undersides/shelter; soft bright fresh snow vs dirty/crusty old snow; tracks compress with rim/darkening; melt produces wet ground/puddles first sunlit/low areas; ice glossy/semi-translucent; cool shadow fill.
- Defects: snow on vertical walls/undersides; uniform white paint look; no melt response; tracks floating/not persisted; snow through roofs; pure white clipped albedo/blown exposure.

### Vegetation & botany
- Good: species-specific silhouette/branching/leaf placement, taper, rooted trunks, variation without clone army; canopy alpha reads softly; LODs hold silhouette; wind motion coherent by branch stiffness.
- Defects: lollipop/sphere canopies, identical mirrored trees, branches floating/detached, giant leaf cards with hard alpha halos, twig shimmer, trees on buildings/water, WPO popping, grass floating on slopes.

### Atmosphere & weather
- Good: cloud/fog layers with depth and light scattering; fog denser low/valleys, light shafts plausible; lightning/rain timing synced; wind direction consistent with rain/smoke/foliage/sea; transitions smooth; exposure adjusts without pumping.
- Defects: flat grey fog overlay, visible volume bounds, clouds lit from wrong side, rain without wetness, volumetric noise/banding, sky/reflection mismatch, exposure flicker.

### Weathering & decay
- Good: directional streaks under sills/ledges, splash/dirt near base, moss/lichen in shaded/damp zones, rust from fasteners/edges, peeling paint at edges, layered age progression; substrate/material identity retained.
- Defects: uniform noise dirt, moss on dry sunlit walls, streaks upward, rust on non-metal, full replacement with generic grunge, same pattern tiled visibly.

### Terrain, geospatial & reconstruction
- Good: believable landform/erosion, imagery aligned with geometry, 1:1 scale, water in valleys/coast at sea level, roads/rivers follow terrain, tile seams hidden, vertical scale documented.
- Defects: mirrored/rotated map, floating/sunk structures, stretched/upside-down imagery, visible tile cracks, slopes artificially terraced/blurred, scale mismatch (tiny doors/huge vehicles).

### Integrated living environment
- Good: all domains share weather/time/state (wet ground when raining, snow when cold, waves with wind, snow on shaded roofs, smoke/wind aligned); persistence/streaming returns consistent; multiple cameras coherent; frame time acceptable on RTX 2050 tier or truthful fallback documented.
- Defects: contradictory states (raining + bone-dry ground; storm wind + glassy sea), simulation/VFX desync, streamed cells popping/resetting, single-camera-only illusion.

## Evidence hygiene

- Each defect: ID, severity, scenario/state, camera ID, capture file/checksum, region/frame, expected vs observed, suspected cause, owner skill, proposed fix, status.
- Store heavy screenshots/sequences in `.local/` (untracked); tracked reports reference local evidence paths + checksums and may embed only lightweight descriptions/excerpts where allowed. Do not commit large media.
- Never claim a check passed without a corresponding real capture; mark unavailable checks NOT_VERIFIED and explain why.
