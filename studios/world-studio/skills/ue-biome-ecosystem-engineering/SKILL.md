---
name: ue-biome-ecosystem-engineering
description: "Engineer persistent Unreal Engine 5.8 biomes and ecosystems with scored masks, PCG scatter, bounded population/succession models, disturbance and recovery stages, sparse save state and performance-aware native instances."
---

# Biome and Ecosystem Engineering

## Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Biome/ecosystem specialist: spatial biome rules, species composition, PCG scatter, bounded ecological dynamics (season, growth, disturbance/recovery) and persistence.
- **Capability IDs:** `biome-ecosystem-native-authoring` (knowledge-only); coordinates with `computational-botany-authoring`, `disturbance-recovery-authoring`, `soil-ground-interaction-authoring`, `multiscale-environmental-simulation`.
- **Execution Route:** `UNREAL_CPP` + PCG/foliage/instances/MPC/RVT + offline Python templates; no paid biome plugins or assets.
- **Maturity:** L2 knowledge; L3 templates in botany/disturbance; L5 only from recorded native/rendered fixtures.
- **Coordinates with:** `ue-procedural-generation`, `ue-computational-botany`, `ue-environmental-disturbance-recovery`, `ue-soil-and-ground-interaction`, `ue-snow-ice-cryosphere`, `ue-surface-water-and-capillarity`, `ue-dynamic-weather`, `ue-world-simulation-state`, `ue-world-level-streaming`, `ue-landscape-and-foliage`, `ue-environmental-visual-assessment`, `ue-environmental-simulation-profiling`.

## Activation Conditions

Activate for: biome masks/regions, forest/grassland/wetland plant distribution, species mixes, seasonal vegetation, PCG scatter rules, ecological populations, growth/succession, forest recovery, habitat suitability, moss/lichen placement, biome changes across terrain/moisture/altitude, save/load of ecosystems. For pure tree mesh generation use `ue-computational-botany`; for fire/flood spread and post-disturbance succession use `ue-environmental-disturbance-recovery`; for basic foliage placement alone use `ue-landscape-and-foliage`/PCG basics.

## Required Inputs

1. Abiotic masks: elevation, slope, aspect, moisture/wetness, soil class/depth, temperature, snow cover/duration, light exposure, salinity/flood zones, noise for natural patchiness.
2. Species/functional types: growth form, height/crown, shade/sun tolerance, moisture/soil preference, flood/fire/drought tolerance, seed dispersal, successional role, asset variants/LODs, density limits.
3. Spatial frame: cell hierarchy/PCG/World Partition alignment, stable cell/point IDs, seed policy, streaming extent.
4. Simulation scope: static scatter vs seasonal/dynamic populations vs disturbance/recovery; update cadence, persistence, target hardware (RTX 2050 4 GB, 16 GB RAM).

## Principles

- **Abiotic filters + biotic interactions + stochasticity.** A biome is not one noise mask: combine elevation/temperature/moisture/soil/slope/flood/disturbance suitability per species, exclude incompatible zones, then add competition/edge/seed-source effects and seeded variation. Different species respond to different mask weights.
- **Patchiness across scales.** Mix low-frequency climate/terrain variation with mid-frequency moisture/soil/edge patches and high-frequency gap/rock/clump patterns; use deterministic world-space noise so re-entry is stable. Avoid visible tiling or uniform noise speckle.
- **Ecotones overlap, they don't cut with a ruler.** Blend adjacent biomes/communities with transition widths and overlap of species; use moisture gradients (e.g., riparian corridors, wetland edges) and elevation bands; sharp boundaries only for real cliffs/water/roads/land-use.
- **Separation of layers.** Simulate population/biomass state at coarse cells (density, stage, health per functional type) at low frequency; realize individual plants deterministically via PCG/ISM from cell state + masks + seed. Never store every plant as simulation state unless gameplay requires it.
- **Bounded ecology.** Carrying capacity, hard density caps, logistic growth, resource limits (water/light/space) and disturbance reset rules. Population growth must not blow up; seasonal changes should follow temperature/moisture/snow forcing with lag.
- **Disturbance and legacy.** Reuse `ue-environmental-disturbance-recovery` for fire/flood/blowdown/clearing and succession phases; maintain coarse woody debris, dead snags, pioneer species, seed sources. Recovery is slow and spatially uneven (refugia/unburned islands).
- **Stable deterministic IDs and seeds.** Derive per-cell/per-instance seeds from `(world_seed, cell_id, layer_id, index)`; same state must produce same plants across reload/streaming. Order of loading cells must not affect populations.
- **Persistence is sparse.** Store per-cell stage/density/health/deltas + event metadata + seeds, not full plant transforms (rebuild from PCG). Save/load and streaming return must reproduce species mix/silhouette and interaction state.
- **Native assets and budget.** Instancing/PCG/HLOD/Nanite where appropriate; foliage overdraw, shadow casting, WPO and translucent layers are the main costs on RTX 2050 4 GB. Limit species/variants, density, card overlap and material instructions per tier.

## Algorithm Selection

| Need | Method | Notes |
| --- | --- | --- |
| Static biome map and species scatter | Score species suitability from masks; PCG graph per biome with density/exclusion rules | Stable point IDs; deterministic seeds; per-cell generation |
| Hero/variant plant geometry | Offline L-system/space-colonization skeletons (`ue-computational-botany`) → Static Mesh/LODs | Never runtime mesh generation in shipping |
| Seasonal appearance | Material/MPC seasonal blend (leaf colour/cover, snow) + sparse instance swaps | Cheap; avoid rebuilding all instances on season change |
| Population dynamics | Per-cell density/biomass arrays per functional type; logistic growth + mortality + dispersal | Low-frequency; bounded; deterministic |
| Disturbance/recovery | Cellular spread + succession state from `ue-environmental-disturbance-recovery` | Reuse templates; PCG params per cell |
| Habitat/placement queries | C++/Blueprint `GetBiomeAt`/suitability query reading masks/state | Keep consistent with scatter rules |
| Save/load | Sparse per-cell state + event/seed metadata via world state checkpoint | Verify streaming return determinism |

## Native Unreal 5.8.4 Workflow

1. Define functional species/types and LOD asset variants (8-20 unique variants across key species; avoid dozens of unique hero trees everywhere). Record suitability table (elevation/slope/moisture/soil/temp/snow/flood/fire).
2. Build abiotic masks (raster textures or PCG attributes): elevation/slope/aspect from terrain; moisture from climate/soil/wetness; temperature from elevation/latitude/weather; snow from snow system; flood/riparian from hydrology; disturbance from events. Keep resolution matched to scatter scale and budget.
3. Align cells with World Partition/PCG/multiscale hierarchy; define stable cell IDs and deterministic seed derivation (`splitmix`/LCG per cell/layer) and per-instance variation.
4. Static scatter: create PCG graphs or C++/editor placement using `UPCGComponent`/PCG nodes and `UFoliageInstancedStaticMeshComponent`/`UInstancedStaticMeshComponent`; separate canopy, understory, ground cover and debris layers with exclusion zones (roads, buildings, water, cliffs, gameplay clearings). Export/verify stable point IDs.
5. Dynamics: at low frequency, update per-cell state (seasonal growth, drought stress, snow damage, disturbance/recovery) using bounded logistic/phase models; deterministic and event-driven where possible. When changes cross thresholds, queue PCG regeneration/instance swaps for affected cells, time-sliced and capped per frame.
6. Material integration: drive leaf colour/cover, snow load, wetness, moss/lichen and dead/decay appearance via MPC/RVT and vertex colours; no per-instance material instances for most plants.
7. Persistence: store sparse cell state (stage, density/functional mix, health/severity, timestamps, seeds), active events and baseline climate. On load/stream-in, re-run deterministic scatter from cell state + masks; verify identical point counts/layout for unchanged state.
8. Coupling: receive weather (temperature/precip/wind), soil moisture, snow, hydrology, disturbance events; feed habitat/moisture/density to ambient life/weathering; hand off tree skeletons for wind/decay.
9. Verification captures: same seed/adjacent partition seams; seasons; before/after disturbance and recovery; streaming return; multi-camera close/mid/wide; check density, species mix, rooting, LOD/HLOD and performance.
10. Profile: record foliage triangle/draw/overdraw costs, PCG regen hitch, VRAM at 720p/1080p across tiers; report actual numbers and trade-offs.

## Key Parameters and Starting Ranges

| Parameter | Range | Notes |
| --- | --- | --- |
| Canopy density | 50-400 trees/ha forest; game/Optimized | Scale with species/site; limit total visible |
| Understory/ground cover | Separate density; 10-50% cover cards | Often larger overdraw cost than trunks |
| Species suitability thresholds | Per species from mask tables | Smooth transitions over 0.1-0.3 suitability |
| Ecotone width | 5-100 m | Climate/soil/edge dependent |
| Cell size (dynamics) | 16-64 m local; 100-500 m regional | Coarse; PCG realizes visuals |
| Update rate | Seasonal low rate; disturbance 0.5-2 Hz on fronts | Not every frame per cell |
| Regeneration budget | 1-4 PCG cells/frame, time-sliced | Prevents hitches |
| Unique variants per species | 5-15 (including LOD/impostor) | Nanite only for static hero; mass uses LODs/HLOD |
| Seasons | 4 seasonal targets/transition 5-20 game days | Lag behind temperature/snow |

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Trees on cliffs/water/buildings | Missing exclusion/slope rules | Add slope/water/building/gameplay masks; check normal/height |
| Uniform speckled scatter | Single noise mask with high frequency | Separate climate/soil/patch layers; use clusters/edge effects, less high-freq randomness |
| Visible squares/cell seams | Per-cell noise/seed or grid-aligned generation without overlap | World-space noise, stable cell IDs, seam-free PCG point sampling; test adjacent cells |
| Same layout changes after reload | Unseeded/Order-dependent randomness | Deterministic per-cell/point seeds; sort by stable ID; persist state seeds |
| FPS tanks in dense forest on RTX 2050 | Overdraw/shadows/WPO/too many unique meshes | Reduce density/overdraw/card size, shadow casting, use LOD/HLOD/impostors, limit variants, profile |
| Pop/hitch when crossing cells | Synchronous large PCG regen | Time-slice, smaller cells, async generation, pre-warm near path |
| Regrowth instant/flat | Linear/unbounded growth or no seed limitation | Use logistic/phase curves, seed sources, severity, species-specific times |
| Seasons only recolour leaves | No seasonal state/phenology | Drive leaf-on/off, snow load, flowering/fruiting, ground cover via state/MPC; swap bare variants |
| Save bloat | Serializing all plant transforms | Persist sparse cell state/deltas/seeds; rebuild scatter on load |

## Performance and Hardware Notes

- RTX 2050 4 GB: keep visible triangle count and overdraw low; use HLOD/impostors for distant forest, distance culling of small cards, two-sided foliage shading only where needed, shadow casting off for small/distant foliage, limited WPO.
- Avoid per-frame PCG regeneration; regenerate only when cell state changes and time-slice. Reduce unique materials/textures (shared atlases/instances).
- Use World Partition streaming and PCG runtime generation aligned to cells; cap active cells/nodes and verify streaming hitches.
- Profile actual costs at 1280×720/1920×1080 and tiers; record measured FPS/frame times/VRAM; document Low-tier fallbacks.

## Verification

1. Offline: suitability scoring/determinism tests for scatter (same seed/state → same layout); population logistic bounds; disturbance template tests; stable ID/seed checks.
2. Native: PCG generation readback (point counts/attributes, no errors); adjacent-cell seam comparison; save/load and streaming return point/state comparison.
3. Rendered: same seed/state seasons and disturbance sequence at fixed cameras; near/mid/wide views; inspect rooting, canopy, ecotones, LOD/HLOD transitions, snow/wetness/decay coupling.
4. Performance: measure dense forest/dynamic regen costs at 720p/1080p across tiers; record actual results; note unverified gates.
5. Document seeds, masks, species tables, assets and captures; report limitations.

## Provenance and Licensing

Original SDK; prior knowledge adaptation sources recorded in `registry/skill-provenance.json` (Scenario Unreal World Building MIT; Blender Vegetation Artist MIT). Additional conceptual references: openalea/lpy/mtg/plantgl (concepts, CeCILL/GPL-compatible/CeCILL-C; no code copied), tree-gen GPL-3.0 consult only, 2d-space-colonization CC BY-NC-SA 4.0 concept only, PDAL litree docs BSD-3-Clause, Game Development Constitution PCG notes CC BY 4.0, UE 5.8.4 PCG/Foliage/InstancedStaticMesh headers. See [references/environmental-workflow.md](references/environmental-workflow.md).
