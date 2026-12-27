---
name: ue-multiscale-environmental-simulation
description: "Design multiscale environmental simulation in Unreal Engine 5.8: nested coarse/fine cell hierarchies, LOD-by-spatial-scale, interpolation, temporal cadence, budget allocation and deterministic coupling across climate, terrain, water, snow and ecology."
---

# Multiscale Environmental Simulation

## Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Architecture specialist: organize environmental solvers into nested scales so global/regional processes stay cheap while local detail is high near gameplay and bounded on RTX 2050 hardware.
- **Capability IDs:** `multiscale-environmental-simulation` (knowledge-only); coordinates with `biome-ecosystem-native-authoring`, `disturbance-recovery-authoring`, `geospatial-world-authoring`, `data-assimilation-authoring`.
- **Execution Route:** `UNREAL_CPP`/Blueprint simulation hierarchy + offline Python design validators; uses PCG/World Partition cells and native MPC/RVT.
- **Offline Maturity:** L2 knowledge + L3 deterministic scale-hierarchy template; L5 native/rendered certification only from recorded fixtures.
- **Coordinates with:** `ue-world-level-streaming` / World Partition, `ue-biome-ecosystem-engineering`, `ue-environmental-disturbance-recovery`, `ue-environmental-data-assimilation`, `ue-environmental-fluid-dynamics`, `ue-soil-and-ground-interaction`, `ue-snow-ice-cryosphere`, `ue-surface-water-and-capillarity`, `ue-environmental-simulation-profiling`, `ue-world-simulation-state`.

## Activation Conditions

Activate for: very large environmental worlds, regional vs local weather/biome, nested cells, simulation LOD, choosing update rates and resolutions, cross-scale consistency, streaming-aware environmental state, budgeting multiple coupled environmental systems, avoiding per-frame full-world updates. Do not activate for a single local effect (use the specific specialist), pure World Partition streaming setup (level streaming skill), or pure render scalability (`ue-profiling-and-optimization`).

## Required Inputs

1. Domain size and playable area: world extent (hundreds of metres to hundreds of km), travel speeds, camera modes (ground, vehicle, aerial, strategy).
2. Process scales: which phenomena operate at what characteristic length/time (weather hours–days, fire minutes–hours/cells, water runoff minutes, wetness seconds–minutes, snow days/season, vegetation years).
3. Target hardware: RTX 2050 4 GB VRAM, 16 GB RAM, CPU core count (6 cores/12 threads on i5-11400H), target frame times.
4. Persistence and determinism needs; acceptable approximation; source/data availability (DEM, climate grids, land cover).

## Principles

- **Scale separation is the primary optimisation.** Match cell size and update cadence to the process: global/climate fields coarse and slow; regional disturbances medium; local player-interaction physics fine and fast only near the camera/gameplay. Updating a 1 m field over a 10 km world every frame is impossible and unnecessary.
- **Nested powers-of-two hierarchy.** Use consistent cell nesting (e.g., L0 global/region ~1 km, L1 ~250 m, L2 ~64 m, L3 ~16 m, L4 ~4 m gameplay). Each level aggregates children and supplies boundary conditions down; children export fluxes/events up. Shared stable cell IDs and origin grid avoid seams.
- **Conservative aggregation and flux handoff.** Coarse cells store aggregates (mass, energy, fuel load, depth, population) and boundary fluxes; when refining, distribute by sub-cell weights (terrain, masks) and correct residuals. Mass/energy ledgers across levels must close within tolerance; never duplicate or lose water/snow.
- **Hysteresis and temporal decoupling.** Different processes tick at different rates (weather 1–10 s, fire 0.5–2 s, wetness 0.2–1 Hz, snow field 0.05–0.2 Hz, succession daily/weekly game time). Event-driven updates (rain, ignition, disturbance) supplement periodic ones. Fixed simulation dt independent of render frame/time-scale.
- **Detail is demand-driven.** Only cells within gameplay/near-camera radius (or selected camera focus) run high-resolution updates; distant cells use coarse mode or analytic/statistical representation; re-entry reconstructs fine state from coarse cache + sparse persisted deltas.
- **One source of truth per variable.** Each field has an owning level/system and a documented publication mechanism (MPC/RVT/PCG attributes/subsystem query). Coupled systems read snapshots, not parallel copies; when scales differ, interpolate with conservation (bilinear/bicubic for smooth fields, nearest/majority for classes, conservative remap for mass).
- **Determinism across streaming.** Seeded per-cell random streams, fixed update order or event queues independent of load order, integer/fixed-step time, and persisted sparse deltas keep reload/streaming deterministic.
- **Budget first.** Decide cell counts × update cost × frequency against frame/tick budget; cap active cells/fronts; profile real costs; degrade gracefully (lower rate/resolution, disable nonessential detail) on Low tier.

## Algorithm Selection

| Need | Approach | Notes |
| --- | --- | --- |
| Climate/weather over huge map | Coarse weather grid or procedural climate + local station interpolation | Assimilation skill for real data; local modifiers from terrain (orographic, coastal) |
| Ecological succession/populations | Coarse cell state + per-cell curves + sparse active front | PCG realizes visuals only for streamed cells |
| Disturbance spread (fire/flood) | Nested grid: coarse propagation + fine refinement near front/gameplay | Front tracking/events; cap active cells |
| Soil/wetness local response | Fine grid only near camera/gameplay; coarse elsewhere | Interpolate from coarse moisture |
| Snow fields | Regional coarse depth + local RVT detail near trails/interactions | Rebuild detail from persisted stamps |
| Large water bodies/ocean | Regional spectral/state model + local surface detail/particles | `ue-ocean-and-coastal-simulation` |
| Cross-scale coupling | Hierarchical grid manager + typed field registry + snapshots | Document owner/level; validate mass balance |

Templates: `templates/grid_hierarchy.py` (hierarchy, refinement ratios, cell mapping, mass-ledger check), `workflows/design-multiscale-simulation.md`.

## Native Unreal 5.8.4 Workflow

1. Write a scale budget table: process, owner system, cell size, resolution, update Hz, active cell cap, estimated cost. See `templates/scale-budget.json`.
2. Align cell grids with a single world origin and nested multiples (e.g., 4×4 refinement); map to PCG/World Partition/streaming cells with stable IDs (level + ix + iy). Use `UWorldPartitionSubsystem` streaming state to detect cell load/unload.
3. Implement a C++ `UEnvironmentalSimulationSubsystem` (or Blueprint equivalent) owning level arrays, an event queue, and snapshots. Update order: external forcing (weather/climate) → coarse parent → boundary flux to children → fine active cells → publish snapshots (MPC/RVT/attributes) → persistence dirty marks.
4. Active-cell management: keep fine cells within camera/gameplay focus + event fronts; when a cell leaves, persist sparse deltas and/or bake aggregate up to the parent; when it re-enters, reconstruct fine state deterministically from coarse parent + saved deltas.
5. Cross-scale operators: conservative aggregation child→parent (sum mass/energy, area-weighted averages), distribution parent→child with residual correction; bilinear interpolation for continuous fields; nearest/majority for categorical soil/fuel/biome; document each operator and test round-trip error.
6. Publish via MPC scalars/vectors/RVT channels for materials; PCG attributes for scatter; Niagara parameters for weather VFX; gameplay queries (C++/Blueprint library) for traction/soil/water. Never read GPU render targets back per frame.
7. Tick decoupling: schedule systems on independent accumulators/event triggers; avoid all systems in one frame spike (stagger phases); use fixed dt accumulation for determinism under variable frame rate and time scale.
8. Persistence: per-cell versioned state, schema with timestamps/simulation step, deterministic RNG seeds; use checkpoint/delta APIs from `ue-world-simulation-state`; validate reload reproduces state and mass ledger.
9. Profiling: instrument per-system and per-level tick/frame cost; measure at 720p/1080p across quality tiers; verify active caps hold during fast travel/storm/disturbance.

## Key Parameters and Starting Ranges

| Level | Example cell size | Typical update | Example processes |
| --- | --- | --- | --- |
| L0 Region/global | 512 m–2 km+ | minutes–season | Climate, regional weather, biome zones, fire regional spread |
| L1 Sub-region | 128–512 m | 10 s–minutes | Weather modifiers, watersheds, coarse snow, disturbance fronts |
| L2 Local | 32–128 m | 1–10 s | Snow depth field, soil moisture, ecology cells, PCG regeneration |
| L3 Near | 4–32 m | 0.5–2 s | Wetness/runoff, snow trails, stream flow, disturbance detail |
| L4 Gameplay | 0.5–4 m or contact | frame–contacts | Footprints, ruts, splash, local traction, particle interaction |

- Refinement ratio: 4×4 (or 2×2/8×8) consistent per pair; document cell ID scheme.
- Fine active radius: typically 50–300 m around camera/vehicle; aerial camera reduces resolution not increases cost (clamp active L3 cells).
- Active caps: 64–2048 coarse cells; 64–512 fine cells; 0–5 simultaneous disturbance fronts; tune after profiling.
- Tick budget: total environmental tick ≤ 3–5 ms on i5-11400H at High tier, ≤ 1–2 ms on Low (measured, not assumed).
- Mass closing tolerance: < 1% per hour for water/snow; exact for discrete populations where possible (document stochastic deviations).

## Realism Standards

- Regional patterns (climate bands, snowlines, fire directions, watersheds) remain visible; local detail agrees with them (no local snowfield in a hot dry lowland unless modelled event).
- Transitions across cell boundaries are seamless to the eye; no visible seams/popping when fine cells activate/deactivate.
- Environmental changes persist across streaming load/unload and reload; returning after in-game time passes shows evolved state consistent with elapsed time.
- Multi-camera views (ground, aerial, overview) remain coherent: same weather, wetness, snowline, fire scars and vegetation stages.
- Performance stays within frame budget while moving quickly or triggering storms/fires; no multi-second hitches from regeneration.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Ticking every cell every frame | No scale separation or active-cell cap | Stagger/time-slice; fine cells only near focus/front |
| State jumps when cell refines | Parent/child not mass-consistent | Conservative aggregation/remap with residual correction and tests |
| Duplicate water/snow after stream reload | Both snapshot and deltas applied | Single source of truth; rebuild then apply deltas once, keyed by version |
| Random differences after reload/fast travel | Unseeded randomness / load-order dependence | Per-cell deterministic seeds; fixed step; sorted processing |
| Frame spikes during storms | Several systems tick same frame or PCG sync regen | Phase-stagger ticks, event queues, async/time-sliced PCG |
| Local and regional weather conflict | Parallel unlinked fields | Parent→child boundary forcing; interpolate from owner field |
| Save files huge/slow | Full fine grids serialized | Persist coarse aggregates + sparse deltas/stamps; regenerate base deterministically |
| CPU bottleneck on RTX 2050 laptop | Too many active cells or naive loops | Reduce resolution/caps, flatten arrays, avoid per-cell allocations/locks |

## Performance and Hardware Notes

- i5-11400H (6P cores/12 threads) + 16 GB RAM: aim for flat typed arrays, no per-cell heap allocations; parallelise only independent coarse/fine updates if required; keep active cell counts small.
- RTX 2050 4 GB: publication via RVT/MPC is cheap; avoid per-cell material instances, heavy Niagara counts, or full-screen RT updates. Keep fine update resources near camera.
- Memory: coarse world arrays can be large; use sparse maps for inactive regions and byte/short types where possible; budget save/load memory.
- Profile actual per-system ticks and frame times (`stat unit`, Unreal Insights, in-subsystem timers) at 1280×720 and 1920×1080 across Low→Cinematic; record real numbers and adjust caps.
- Harvesting 30 FPS at 1080p on RTX 2050 is a target, not a guarantee; document measured values and profile changes.

## Verification

1. Offline: run `templates/grid_hierarchy.py` self-test: child→parent→child round-trip conserves mass within tolerance; cell IDs map uniquely; determinism check. Validate `templates/scale-budget.json` schema.
2. Native simulation: in disposable fixture, run hierarchy with scripted camera move and storm; log per-level cell counts, tick times, active caps; assert no NaN, bounded state, ledger closure.
3. Streaming/persistence: save mid-event, reload in fresh session, stream away/back; compare state/screenshot and sampled values to expected deterministic continuation.
4. Rendered/coupled: capture ground and aerial cameras during storm/disturbance; inspect seams/popping; verify material/PCG/VFX follow snapshots.
5. Profiling: record 720p/1080p frame/tick times per quality tier, VRAM/RAM; report actual results and limitations.

## Provenance and Licensing

Research references: taichi (Apache-2.0; multiscale/parallel data layout background), OpenVDB (MPL-2.0; sparse hierarchical grids concept), gvdb-voxels README (Apache-2.0; sparse voxel hierarchy), taichi_elements README (MIT; multi-material MPM/grid background), mantaflow README (Apache-2.0; grid/particle adaptive concepts), game-development-constitution PCG notes (CC BY 4.0). No code or prose copied. Native APIs: UE 5.8.4 `UWorldPartitionSubsystem`, `UPCGComponent`, `UMaterialParameterCollection`, `URuntimeVirtualTextureComponent` headers verified. See [references/multiscale-patterns.md](references/multiscale-patterns.md), [workflows/design-multiscale-simulation.md](workflows/design-multiscale-simulation.md).
