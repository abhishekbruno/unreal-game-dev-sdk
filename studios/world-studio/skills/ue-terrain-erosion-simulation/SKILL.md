---
name: ue-terrain-erosion-simulation
description: "Simulate deterministic hydraulic droplet erosion and thermal talus relaxation on bounded heightfields with Rust MCP tools, tune erosion parameters, and convert results into 16-bit heightmaps for native Unreal Landscape import and later asset creation."
---

# UE Terrain Erosion Simulation

## Antigravity & SDK Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Offline terrain erosion specialist for realistic heightfields: hydraulic carving/deposition, thermal slope relaxation, parameter tuning, deterministic fingerprints and 16-bit heightmap export for Unreal Landscape.
- **Associated Capability IDs:** `terrain-erosion-simulate` (executable Rust tool), `terrain-hydrology-analyze` (downstream, see `ue-geological-terrain-authoring`), `landscape-native-import` (knowledge-only native import/asset recipe)
- **Execution Route:** `RUST_NATIVE` for erosion; `UNREAL_CPP` / Editor Landscape tools (`ALandscapeProxy::Import`, Landscape Erosion/Hydro Erosion) for native `.uasset`/Landscape creation.
- **Primary MCP Tools:** `terrain_erosion_simulate`; downstream `terrain_hydrology_analyze`
- **Offline Maturity:** L2 knowledge + L3 executable kernel + L4 offline verification. L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-geological-terrain-authoring` (geology/hydrology context and heightmap import), `ue-procedural-generation` (native landscape/PCG placement and foliage), `ue-environment-realism` (biome and material detail), `ue-environment-storytelling` (landform intent), `ue-world-level-streaming` (world partition tile budgets), `blender-geometry-nodes` (DCC terrain/scatter alternative), `ue-surface-imperfections` (material response to erosion).

## When To Activate

Activate for erosion, erode, hydraulic erosion, thermal erosion, talus, sediment, droplet, heightfield/heightmap erosion, realistic terrain carving, slope relaxation, terrace/cliff refinement, or when preparing terrain for Unreal Landscape import.

## Native Unreal vs Rust Kernel

| Need | Use | Notes |
| --- | --- | --- |
| Reproducible erosion tests, batch heightfield processing, CI evidence, parameter sweeps | `terrain_erosion_simulate` | Deterministic seed, SHA-256 fingerprint, no editor/GPU |
| Interactive artistic erosion on an existing Landscape | Landscape Editor Mode `Erosion` and `Hydro Erosion` tools | Brushes modify landscape directly; operator-approved session, undoable |
| Whole large-world Landscape (1009-8129 quads) | Native Landscape tools or tiled external preprocessing | Kernel grid limit is 66,049 cells and side 257; use tiles/representative patches offline |
| Heightmap import into a new Landscape | Native Landscape import from 16-bit PNG/RAW or C++ `ALandscapeProxy::Import` | Kernel produces PNG metadata; asset creation happens natively |
| River/water surface placement | Native Water plugin / spline meshes after terrain | Erosion does not create water assets; see `ue-geological-terrain-authoring` |
| Heightmap source >257 side | Downsample/representative patch for offline pass, or native tools; or tile into 257-cell patches with overlap | Avoid visible seams; blend overlaps |

**Units:** kernel heights and cell spacing are **metres**; kernel coordinates are grid cells, origin at first cell. Landscape size is in Unreal cm after import. `geometry_*` and terrain tools never write `Content/`; convert exported heightfields to a native Landscape asset only in an operator-approved editor/tool.

## Tool 1: Hydraulic Erosion (`terrain_erosion_simulate`, `kind: "hydraulic"`)

Input fields (all in one JSON object, `kind` required):

| Field | Default | Valid range / notes |
| --- | --- | --- |
| `kind` | required | `"hydraulic"` |
| `width`, `height` | required | `2..=257` each; `width*height <= 66,049` |
| `heights` | required | length `width*height`; finite metres, row-major (`y*width + x`) |
| `seed` | `0` | u64; deterministic SplitMix64 stream |
| `droplets` | `10000` | `1..=100000`; `droplets * max_lifetime <= 2,000,000` |
| `erosion_radius` | `3` | `1..=8` cells; circular brush radius |
| `inertia` | `0.05` | `0..=0.99`; 0 = follow gradient, high = straighter flow |
| `sediment_capacity_factor` | `4.0` | `> 0` finite |
| `min_sediment_capacity` | `0.01` | `> 0` finite |
| `erode_speed` | `0.3` | `0..=1` |
| `deposit_speed` | `0.3` | `0..=1` |
| `evaporate_speed` | `0.01` | `0..=1`; each step `water *= 1 - evaporate_speed` |
| `gravity` | `4.0` | `> 0` finite |
| `max_lifetime` | `30` | `4..=128` steps per droplet |
| `initial_water_volume` | `1.0` | `> 0` finite |
| `initial_speed` | `1.0` | `> 0` finite |

Outputs (`TerrainSimulationReport`): `kind` (`"hydraulic"`), `width`, `height`, `iterations` (equals `droplets`), `initial_min/max`, `final_min/max`, `total_deposited`, `total_eroded`, `max_abs_change`, `mean_abs_change`, `fingerprint_sha256`, `heights` (row-major metres). Hydraulic erosion clamps final values to the initial min/max range so it does not overshoot original terrain extremes.

## Tool 2: Thermal Erosion (`terrain_erosion_simulate`, `kind: "thermal"`)

| Field | Default | Valid range / notes |
| --- | --- | --- |
| `kind` | required | `"thermal"` |
| `width`, `height`, `heights` | required | same grid limits and row-major order |
| `cell_size` | `1.0` | metres; positive finite; used in talus threshold `tan(angle) * cell_size * neighbor_distance_factor` |
| `talus_angle_deg` | `35.0` | `1..=89`; higher angle = steeper stable slopes |
| `iterations` | `20` | `1..=200`; `cells * iterations * 8 <= 20,000,000` |
| `rate` | `0.5` | `0..=1`; fraction of excess moved per neighbor contact |

Thermal pass relaxes steep slopes by moving material from high cells to 8 neighbors, in place each iteration. Diagonal neighbors use distance factor `sqrt(2)`; transferred volume is `min(0.5 * rate * (difference - threshold), difference * 0.5)`. Outputs similar to hydraulic with `kind: "thermal"` and `iterations` = requested iterations. `fingerprint_sha256` hashes dimensions plus final height bit patterns (LE f64).

## Recommended Pipeline Order

1. Start from a coherent base landform (uplift ridges, valleys, plateaus) — erosion amplifies existing form, it does not create geology from noise alone.
2. **Hydraulic pass** at moderate settings (`droplets` 2,000-20,000, `erosion_radius` 2-4, `max_lifetime` 24-48) to carve rills, gullies and alluvial fans. Increase droplets/lifetime for stronger channel incision.
3. **Thermal pass** (`talus_angle_deg` 30-40, `iterations` 10-40) to relax over-steep channel walls into scree slopes and remove hydraulic spikes.
4. Optionally run a light second hydraulic pass with fewer droplets for fresh rills, then final thermal smoothing.
5. Inspect results with `terrain_hydrology_analyze` (depressions, river cells, top accumulation) before import.
6. Export to 16-bit PNG with `templates/heightmap_png.py`, then import into Landscape (see `ue-geological-terrain-authoring` and its workflow).

## Parameter Tuning Quick Reference

| Goal | Change | Watch out |
| --- | --- | --- |
| Deeper valleys/gullies | More `droplets`, longer `max_lifetime`, higher `gravity` or `erode_speed` | Too much erodes entire hills and creates spikes; keep `deposit_speed` balanced |
| Straighter channels | Higher `inertia` (0.1-0.4) | Very high inertia ignores local slope and cuts straight lines across ridges |
| Wider, smoother channels | Larger `erosion_radius` (3-6) | Blurs fine detail; raises compute per droplet |
| More sediment deposition | Higher `deposit_speed`, lower `gravity`/`capacity_factor` | May fill channels and flatten relief |
| Softer, less spiky slopes | Higher thermal `iterations` or `rate`, lower `talus_angle_deg` | Over-smooths silhouettes and destroys cliffs |
| Preserve cliffs while cutting gullies | Hydraulic first, then low-rate thermal (rate 0.2-0.4, 5-15 iterations) | Thermal erodes cliffs above talus angle by design |

## Quality Gates

| Gate | Pass condition |
| --- | --- |
| Grid validity | `width*height == heights.len() <= 66,049`, all finite |
| Determinism | Same request produces identical `fingerprint_sha256`, `heights` |
| Change sanity | `max_abs_change` > 0 for intentional erosion; no non-finite values; final within initial range for hydraulic |
| Hydrology sanity | After erosion, `depression_filled_cells` and `max_fill_depth` are bounded/expected; no runaway pit filling |
| Export sanity | 16-bit PNG dimensions match grid, min/max mapping recorded, re-decoded values within 1/65535 of normalized heights |
| Native import | Landscape dimensions align to project component/subsection rules; height/weight data imported into SDK-owned map; readback bounds match expected scale |

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `droplet count and lifetime exceed the work budget` | `droplets * max_lifetime > 2,000,000` | Lower droplets, lifetime, or split into tiles/iterations |
| `terrain width and height must be in 2..=257` | Heightmap too large for kernel | Downsample or tile; use native tools for full-size Landscape |
| `heights length does not match width * height` | Row-major array length wrong | Ensure `len == width * height`, origin top-left or as documented consistently |
| Channels cut straight through ridges | `inertia` too high or sediment capacity huge | Lower inertia to 0.05-0.15; lower capacity factor |
| Barely visible change | Too few droplets, tiny radius, high min capacity, or flat input | Increase droplets/radius/lifetime; ensure base terrain has slopes |
| Spiky pits / noisy surface | Excessive erosion at low radius, high gravity, no deposition | Add thermal pass, raise deposit speed, reduce droplets/gravity |
| Thermal does nothing | Slope below `tan(talus_angle)` | Lower `talus_angle_deg` or steepen input; check cell_size units |
| Hydraulic result has cliffs larger than input | Not possible for hydraulic (clamped); check power/thermal pass | Thermal can move mass into peaks? Inspect input and use appropriate pass |
| 16-bit PNG imports too shallow/tall | Mapping min/max or Landscape Z scale mismatch | Record mapping; set Landscape Z scale/offset consistently; verify by readback |

## References

- [Native Unreal Landscape erosion/import API](references/native-unreal-landscape-erosion-api.md)
- [Erosion parameters, tuning and 16-bit export](references/erosion-standards-and-export.md)
- [Provenance and licenses](references/provenance-and-licenses.md)
- [Erode a heightfield and export workflow](workflows/erode-heightfield-and-export.md)
- [Hydraulic request template](templates/erosion-request.json)
- [16-bit PNG heightmap exporter template](templates/heightmap_png.py)
- [Erosion request schema](schemas/erosion-request.schema.json)

## ARC 04 environmental handoff

Use terrain_hydrology_analyze to draft flow outlets and ponding masks, then validate the runtime water ledger independently. Keep imported raster units, no-data treatment and cell seams explicit.

## ARC 04.2 specialist handoff

- Geological/hydrology authoring details: `ue-geological-terrain-authoring`; imported real terrain and CRS conversion: `ue-geospatial-world-integration` and `ue-photogrammetry-terrain-reconstruction`.
- Couple erosion outputs (flow accumulation, sediment, slope) with `ue-soil-and-ground-interaction` (infiltration/mud), `ue-surface-water-and-capillarity` (runoff/wetness) and `ue-environmental-disturbance-recovery` (post-fire erosion risk).
- For large worlds, run the kernel offline per tile/cell via the hierarchy in `ue-multiscale-environmental-simulation` and record inputs/outputs hashes.
