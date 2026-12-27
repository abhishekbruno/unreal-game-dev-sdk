---
name: ue-weathering-and-decay-simulation
description: "Model environmental weathering and decay in Unreal Engine 5.8: moisture-driven staining, moss and lichen, rust, paint failure, freeze-thaw spalling and abandoned-building progression driven by exposure masks, MPC age and layered master materials."
---

# Environmental Weathering and Decay

## Execution Contract

- **Studio:** `visual-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Weathering/decay specialist: physically motivated surface degradation and biological colonization on architecture, props and terrain-adjacent assets over time.
- **Capability IDs:** `environmental-weathering-decay-authoring` (knowledge-only). Reuses material/physics boundaries; does not replace `pbr-patina-weathering` (offline Blender PBR retexture) or `ue-material-layering`.
- **Execution Route:** `UNREAL_CPP` + native material graphs/MPC/RVT/decals; offline mask authoring optional.
- **Offline Maturity:** L2 knowledge; L3 mask templates; L5 certification only via recorded native/rendered fixtures.
- **Coordinates with:** `ue-material-layering` and `ue-materials-rendering` (layered master materials), `ue-surface-water-and-capillarity` (moisture source), `ue-snow-ice-cryosphere` (freeze-thaw cycles), `ue-biome-ecosystem-engineering` (moss/lichen habitat), `ue-environment-storytelling` (abandonment narrative), `ue-environmental-visual-assessment` (defect review), `ue-profiling-and-optimization` (material cost).

## Activation Conditions

Activate for: weathered/abandoned buildings, moss by moisture, rust/corrosion, lichen, water stains, peeling paint, efflorescence, soot, freeze-thaw cracks, dirt accumulation, patina over time, age parameters, decay transitions. Do not activate for terrain erosion (use `ue-terrain-erosion-simulation`), ecosystem succession (use `ue-environmental-disturbance-recovery`), or pure offline the-scenario PBR texture generation (use `pbr-patina-weathering`).

## Required Inputs

1. Material families and assets to weather: concrete, plaster, brick, stone, wood, steel/iron, copper, painted metal, roof tiles, glass.
2. Geometry orientation and water paths: up-vector, ledges, sills, drip lines, fasteners, joints, rain shadow from overhangs, splash zones at base.
3. Environmental drivers: mean moisture/rain, sun exposure, prevailing wind/rain direction, freeze-thaw cycles, temperature range, humidity, nearby vegetation, pollution/soot.
4. Time model: age in years or game-time progression, target states (new → maintained → neglected → abandoned), budget and camera distances.

## Principles

- **Weathering is directional and geometric.** Rain streaks start at ledges, sills, cracks and fasteners and run downward; splash zones rise from the ground and roof drips; rust blooms at joints/fasteners and runs downstream; moss/lichen prefer shaded, humid, north/east faces and low-light cavities; sun-facing faces bleach and crack. A uniform noise overlay is wrong.
- **Exposure drives the rate.** Degradation = susceptibility(material) × exposure(rain, sun, freeze-thaw, moisture) × age. Use arrival/interception logic: surfaces under overhangs stay protected; horizontal surfaces accumulate dirt and moss; vertical faces get streaks, not puddles.
- **Progressive states, not a single blend.** Compose layers in a coherent order: substrate → staining → paint/coating failure → rust/corrosion → biological colonization (moss/lichen) → structural cracks/debris. Each layer has its own threshold and mask so early and late ages look different.
- **Moisture is the shared currency.** Moss, efflorescence, staining and freeze-thaw all read a moisture/exposure field that can come from weather, shelter masks or baked vertex/RVT data. Reuse the world wetness snapshot rather than inventing separate per-material moisture.
- **Freeze-thaw needs cycles.** Water intrusion + freezing expands cracks and spalls edges; model as cycle count × saturation, concentrated at weakened edges/joints, not random speckle.
- **Packed masks for cost.** Bake or compute 3–4 masks (R rust/stain, G moss/lichen, B paint/dirt, A crack/freeze-thaw) or derive from vertex colours/RVT; drive a single shader by an `AgeYears`/`Decay` parameter and material constants.
- **Age is presentation; narrative state is world state.** Store per-asset or per-zone `decay_state` (age, exposure class) in save data; materials derive appearance deterministically so reload and LOD switches are consistent.

## Algorithm Selection

| Need | Method | Notes |
| --- | --- | --- |
| Hero abandoned building | Layered master material with packed masks + MPC age/exposure, RVT for large surfaces | Best quality/control; author masks from geometry |
| Many modular assets | Shared material functions with world-aligned/local masks and vertex-colour flow paths | Keeps variants cheap; avoid unique materials per prop |
| Large terrain/cliffs | RVT-driven macro masks blended with landscape layers | Combine with erosion/slope data |
| Quick stains on existing props | Decals (`UDecalComponent`) with pooled materials | Use sparingly; overdraw and sorting cost |
| Offline PBR texture/patina set | `pbr-patina-weathering` (Blender/Scenario) or external bake | Keep native runtime response separate |
| Temporal progression (time-lapse) | MPC `Decay` scalar over game time + material functions | Smooth, no geometry swap; ensure state persists |

## Native Unreal 5.8.4 Workflow

1. Define a `UMaterialParameterCollection` (e.g., `EnvWeathering`) with scalar `DecayAge`, `GlobalMoisture`, `FreezeThawCycles` and vector `RainDirection`; assign to the decay master material so the world controller can drive all assets.
2. Build the master material `M_WeatheringMaster` as a blend of substrate material + 3–4 decay layers using packed masks (texture or vertex colour) and height/edge and orientation masks (`VertexNormalWS.z`, object-space height, RVT world position).
3. Encode directional runoff: use object-space vertical gradient masks below ledges (vertex colour channel or precomputed local mask), noise for breakup, and animated drip streaks only where needed. Keep texture samples low (≤ 6–8 per material).
4. Add moss/lichen function: threshold on `Moisture × (1 - SunExposure) × DecayAge`; colour/roughness vary; blend mostly albedo and roughness with subtle normal perturbation; inhibit on sun-facing steep faces and heavy rain-washed areas.
5. Add rust function for ferrous metal: edge/fastener/scratch masks + moisture; rust darkens albedo, raises roughness, reduces metallic to ~0; copper uses verdigris palette.
6. Add freeze-thaw/spall: edge mask + saturation + `FreezeThawCycles`; blend normal/AO darkening and edge albedo loss; keep displacement off for collidable meshes unless material supports it.
7. For very large surfaces use `ARuntimeVirtualTextureVolume` writing packed decay masks; update only when decay state changes.
8. Persist per-zone/per-actor decay state via world state save data; derive material params on load; test at LOD changes and streaming reloads.
9. Render a time-lapse (same camera, 0/10/50/100 years or decay scalar 0→1) to verify layering order and realism.

## Key Parameters and Starting Ranges

| Parameter | Range | Notes |
| --- | --- | --- |
| `AgeYears` / `Decay` | 0–200 years / 0–1 | Map nonlinearly so early staining appears before collapse-level decay |
| Moisture | 0–1 | Reuse wetness snapshot or baked exposure; moss threshold ~0.55–0.7 |
| Sun exposure | 0–1 | Derived from face normal vs sun path; moss prefers < 0.4 |
| Freeze-thaw cycles | 0–500 | Scale by climate; spall thresholds on edges |
| Rust threshold | 0.25–0.5 | Edge/fastener masks boost local threshold |
| Moss blend max | 0.6–0.85 | Preserve substrate readability; avoid full green coverage |
| Stain streak length | 0.3–3 m | Proportional to wall height; below ledges/sills |
| Dirt accumulation (horizontal) | 0.2–0.7 | Up-facing surfaces and crevices |
| Paint failure (flaking) | 0.3–0.6 of coating | Under moisture + sun; cracks lead edges |

## Realism Standards

- Read the building's history in water: streaks under sills/windows, moss on shaded damp faces, clean rain-washed zones, rust trails below iron fasteners, dark splash/dirt at wall bases.
- Materials keep distinct failure signatures: concrete cracks/spalls with aggregate, brick shows efflorescence and mortar loss, wood greys and splits along grain, steel rusts and flakes, copper greens, paint peels in sheets near edges.
- Moss/lichen colonizes crevices and shaded surfaces gradually with noise break-up; it does not glow saturated green or cover dry sunny walls uniformly.
- Decay responds to the weather system over time; transitions stay smooth, no popping between tiling masks; procedural noise does not swim when the camera moves.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Noise pigeon-dirt everywhere | Single uniform noise mask | Derive masks from geometry (ledges, base, edges, normal/sun) and directional runoff |
| Moss on bright sunny walls | Missing sun-exposure/height weighting | Gate moss by `Moisture × Shade × Age`; test north vs south faces |
| Water streaks run upward | Flow direction sign/axis error | Encode world/object down vector explicitly; verify UV/object axes per asset |
| Material too expensive on RTX 2050 | Many textures/instructions per layer | Pack masks, cut samples, limit blends, use material quality level switches |
| Rust not metallic-correct | Metallic left high while rust layer grows | Drop metallic toward 0 and raise roughness in rust layer; maintain base metal outside |
| Different look after reload/LOD | State stored only in material instance or per-LOD | Drive from persisted zone/actor decay state; identical parameters on all LODs |
| Decay washes out under lighting | Albedo/roughness mismatch with layer stack | Tune darkening/roughness per material; review under neutral and daylight |

## Performance and Hardware Notes

- Use one master material plus instances; pack decay masks into RGBA textures or vertex colours; cap samples; reuse texture atlases.
- Keep RVT count low (one shared macro RVT); avoid per-frame RVT updates for static decay; animate only drips near camera if any.
- Prefer alpha-blend decals sparingly; a single masked/opaque layered material is cheaper than stacked translucency.
- Measure material frame cost in the fixture (`ue-environmental-simulation-profiling`), especially full-screen walls under volumetric fog.

## Verification

1. Offline: validate parameter schemas and check mask channels; verify increasing `Decay` only monotonically increases coverage (no flicker/threshold oscillation).
2. Native readback: MPC scalar changes propagate to material instances; state persists across save/load; reload restores identical appearance.
3. Rendered sequence: fixed-camera time-lapse and side/back views; inspect water stains under ledges, moss on shaded sides, rust at fasteners, freeze-thaw spalling; compare against reference photos of real abandoned structures.
4. Performance: record material/shader cost and frame time with decay active vs baseline; ensure 4 GB VRAM compatibility.
5. Document findings with capture metadata; use `ue-environmental-visual-assessment` rubric.

## Provenance and Licensing

Original SDK guidance; research background includes filament material system documentation (Apache-2.0) for PBR layering principles, and existing SDK skill `pbr-patina-weathering` (Scenario Agent Skills, MIT) which owns offline PATINA PBR retexture. No third-party code or prose copied. Native APIs verified against UE 5.8.4 headers: `UMaterialParameterCollection`, `ARuntimeVirtualTextureVolume`, `UDecalComponent`, `UStaticMeshComponent` vertex colours. See [references/weathering-mechanisms.md](references/weathering-mechanisms.md), [references/native-weathering-api.md](references/native-weathering-api.md), and [workflows/weathering-and-abandonment-workflow.md](workflows/weathering-and-abandonment-workflow.md).
