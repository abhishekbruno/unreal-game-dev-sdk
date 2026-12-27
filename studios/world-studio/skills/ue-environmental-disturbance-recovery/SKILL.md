---
name: ue-environmental-disturbance-recovery
description: "Model environmental disturbance and recovery in Unreal Engine 5.8: wildfire spread, floods, storm blowdown, drought, logging impacts, succession stages and persistent recovery state across World Partition cells."
---

# Environmental Disturbance and Recovery

## Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Disturbance dynamics specialist: ignition/spread/severity for fire, flood and storm events; post-disturbance succession and recovery state; persistence and handoff to PCG/material presentation.
- **Capability IDs:** `disturbance-recovery-authoring` (knowledge-only). Coordinates with `biome-ecosystem-native-authoring`, `persistent_world_simulation` and `terrain-erosion-simulate`.
- **Execution Route:** low-frequency cell simulation in C++/Blueprint or offline Python reference → PCG/material/foliage realization; `UNREAL_CPP` + offline templates.
- **Offline Maturity:** L2 knowledge + L3 deterministic cellular spread template; L5 native/rendered certification only from recorded fixtures.
- **Coordinates with:** `ue-biome-ecosystem-engineering` (baseline species/populations), `ue-computational-botany` (bare/pioneer/dead-wood variants), `ue-terrain-erosion-simulation` and `ue-soil-and-ground-interaction` (post-fire erosion, flood deposits), `ue-dynamic-weather` (wind/fuel moisture), `ue-world-simulation-state` (persistent deltas), `ue-multiscale-environmental-simulation` (cell hierarchy), `ue-environmental-visual-assessment`.

## Activation Conditions

Activate for: forest recovery, wildfire/fire spread/burn scars, flood disturbance, storm blowdown, drought, logging, dieback, invasive species, regrowth, ecological succession, abandoned-land reclamation, persistent environmental damage. Do not activate for pure VFX (use Niagara) or terrain erosion only (use erosion skill).

## Required Inputs

1. Spatial domain: cell partition (World Partition/PCG cells), terrain slope/aspect, fuel/vegetation classes and loads, water bodies/drainage, seed sources.
2. Event: type (wildfire, flood, windthrow, drought, logging, grazing), origin(s), intensity, duration, weather context (wind, humidity, rainfall), season.
3. Ecological parameters: species functional traits (resprout vs seed, fire tolerance, pioneer vs mature), recovery rates, succession phases, capacity limits, disturbance return interval.
4. Budget: active cell count, update cadence (game minutes/hours), persistence policy, visual realization method (PCG regeneration, material scars, instance hiding), target hardware.

## Principles

- **Coarse simulation, fine presentation.** Run spread/severity on coarse cells (typically 8–32 m, or region cells for huge maps) at low frequency; realize results through PCG regeneration, instance removal/swap, material masks/RVT scars, dead-trunk meshes and smoke/fire VFX. Never update every tree every frame.
- **Fire spread is an elliptical, fuel- and weather-driven process.** Use an empirical rate of spread (Rothermel-style: fuel load, fuel moisture, wind, slope) with direction (head, flank, back). Head spread accelerates with wind and upslope; wet/rocky/non-fuel cells stop it. Spotting can ignite distant cells with low probability. This is a game-scaled model, not an operational fire-management code.
- **Severity and residence time matter.** Fire severity = f(intensity, residence, fuel consumption, soil heating); low-severity burns leave surviving trees, high severity leaves bare soil and standing dead snags. Severity drives post-fire erosion, seed availability and recovery trajectory.
- **Flood disturbance is depth × velocity × duration.** Reuse hydrology/runoff outputs; damaging flood when depth/velocity exceeds thresholds; deposits silt and redistributes seeds/wood; recovery from flood is faster where fertile deposits remain.
- **Succession is a bounded state machine with curves.** Phases: bare/ash → herb/pioneer → shrub/sapling → mid-successional → mature. Track per-cell phase progress with logistic/exponential recovery rates modified by severity, seed source, climate/moisture and edge effects. Hard capacity limits; no exponential blow-up.
- **Seed source and connectivity.** Cells without surviving trees or nearby seed sources recover slowly; wind-dispersed pioneers colonize before late-successional species. Remnants and unburned islands are refugia.
- **Persistent, deterministic, sparse.** Store per-cell sparse deltas (stage, severity, progress, disturbance timestamp, active flag) keyed by stable cell IDs, not full vegetation snapshots. Recovery uses a deterministic function of time and stored event data so save/load and streaming reload reproduce state. Seeded randomness must be independent of load order.
- **Bound the work.** Limit active fire/flood fronts per tick, use queues/events, time-slice PCG updates, and cap simulation cells per frame.

## Algorithm Selection

| Disturbance | Model | Key inputs |
| --- | --- | --- |
| Wildfire | Cellular/level-set elliptical spread + severity + spotting | Fuel load, moisture, wind, slope, ignition |
| Flood | Hydrology/flow accumulation depth + velocity; damage thresholds | Rainfall/breach, terrain, soil infiltration |
| Storm blowdown | Directional wind field + tree vulnerability (species, height, soil saturation) | Gust speed/direction, species, wet soil |
| Drought | Slow cumulative stress through soil moisture/water balance | Precipitation deficit, temperature, soil water |
| Logging/clearing | Author/event driven cell state change + slash fuel | Management plan/seed, slash load |
| Recovery | Per-cell phase curves + seed-source modifier | Severity, species traits, climate, time |

Reference templates: `templates/cellular_spread.py` (deterministic 2D fire/flood spread with fuel, moisture, wind and severity ledger) and `templates/disturbance-event.json`.

## Native Unreal 5.8.4 Workflow

1. Define cell grid matching World Partition/PCG (or coarser nested grid for regional spread) and stable cell IDs; persist state via `ue-world-simulation-state` checkpoint/delta tools.
2. At event start, build dynamic arrays: fuel/vegetation class, moisture, slope, seed-source flag per cell; register the event with wind/moisture snapshot from `ue-dynamic-weather`.
3. Run a fixed-step cell update (event-driven or every few game minutes): compute spread probabilities/rates from neighbors, update burning/residence/severity, then convert burned cells to post-disturbance stage (e.g., high severity: bare/ash + snags; low severity: survivor + understory).
4. Realize visually:
   - PCG: pass per-cell parameters (stage, density, species mix, dead-wood ratio) and regenerate only affected cells; use deterministic seeds per cell.
   - Materials: paint RVT/landscape-layer burn scar and ash/charcoal masks; blend snow/weathering/moisture layers normally.
   - Foliage: remove or swap `UFoliageInstancedStaticMeshComponent` instances or ISM components (hide/transform per cell); add snag meshes.
   - VFX: Niagara flame/smoke/embers and flood spray driven by active front cells, culled by camera and budget.
5. Recovery tick (e.g., daily/weekly game time): advance phase progress using logistic curves; recompute species mix and density; when a cell reaches a phase threshold, request PCG regeneration/instance swap; update materials.
6. Persist sparse cell deltas (stage, severity, progress, timestamps, seeds) plus global event metadata. On load, reconstruct visuals for streaming cells from state.
7. Capture before/during/after/recovery time-lapse; inspect burn pattern (wind/slope alignment, unburned islands), flood deposits, dead wood and pioneer regrowth.

## Key Parameters and Starting Ranges

| Parameter | Range | Notes |
| --- | --- | --- |
| Cell size (spread) | 8–32 m local; 100 m–1 km regional | Smaller = more detail, more CPU; nested recommended |
| Fuel moisture | 5–35% (fine fuels) | Above ~30% spread slows sharply |
| Wind speed factor | 0–25 m/s | Head fire rate grows with wind; use game-scaled empirical curve |
| Slope factor | 0–45° | Upslope accelerates; cliffs/rock non-fuel |
| Head rate of spread | 0.05–2 m/s (scaled) | Game-scaled, not operational prediction; tune to desired pacing |
| Ignition probability (spotting) | 0–0.1 per cell/step | Keep low; seeded |
| Burn severity thresholds | Low/Med/High from intensity × residence | Affects snags, erosion, seed survival |
| Recovery phase times | Herbs 0.5–3 yr, shrub 3–10 yr, mature 20–150 yr | Game time can scale; use curves |
| Seed source radius | 10–100 m per species | Late-successional needs nearby refuge or long time |
| Active front cap | 50–500 cells / update | Budget-bound; update at 0.1–2 Hz or event-driven |

## Realism Standards

- Fire patterns show directional runs with wind and upslope, flanks, unburned islands and patchy severity; high-severity zones leave bare/ashy soil with snags, low severity keeps living canopy.
- Flood damage follows channels/low ground and leaves silt; blowdown is directional and clustered by species/soil saturation.
- Recovery shows pioneer vegetation first, dead wood persisting for years, gradual return of mature canopy; never instant regrowth or uniform grass reset.
- Landscape after disturbance responds to weather: burned slopes erode, snow accumulates differently, wetness/runoff changes.
- Disturbance state survives save/load and cell streaming; returning to a cell shows consistent ecology.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Fire spreads as a perfect circle/ignores wind | Missing directional rate or wind input | Use elliptical/head-flank-back logic with wind and slope vectors |
| Every cell burns uniformly | Fuel/moisture/severity ignored | Add fuel and moisture masks; vary severity; non-fuel barriers |
| Recovery resets after reload | State not persisted / time-based only | Store event and per-cell state; derive visuals deterministically |
| PCG pop / frame hitch when cells change | Regenerating large cells synchronously | Regenerate incrementally/time-sliced, cap updates per frame |
| Burn scar is a flat dark decal | No RVT/material integration | Use RVT/landscape layer with depth/age variation; combine ash/charcoal/dirt |
| Fire sim costs 10 ms/frame | Per-frame full-grid updates | Fixed low-frequency event-driven updates; sparse fronts; coarse cells |
| Unrealistic full recovery in weeks | Linear/unbounded growth | Logistic curves, species-specific times, seed-source limitation |

## Performance and Hardware Notes

- Simulation cost scales with active front cells × neighbors, not total world; keep the full grid as compact arrays (e.g., `uint8` fuel/stage) and update only dirty cells.
- PCG regeneration: batch per cell, avoid cross-cell dependencies, time-slice generation; use HLOD for distant burn scars.
- Use material masks/RVT instead of unique per-cell materials; cap Niagara VFX to camera-near fronts; disable fire VFX on Low tier with material-only substitution.
- Persist sparse deltas; memory budget on 16 GB RAM allows moderate cell arrays but keep per-cell state compact (< 16 bytes recommended plus event metadata).
- Measure with `ue-environmental-simulation-profiling` during active spread and recovery regeneration.

## Verification

1. Offline: run `templates/cellular_spread.py` with fixed seeds and controlled wind/slope/fuel; verify deterministic output hash, wind-direction elongation, non-fuel barriers, severity mass balance and recovery curves.
2. Native simulation: spawn cell subsystem/controller in a disposable fixture; trigger a fire/flood event; read back burned cell count, severity histogram and stage transitions; confirm no per-frame spikes.
3. Persistence: save during event and after recovery; reload in a fresh session; verify stage/severity/visual state restored and deterministic continuation.
4. Rendered: capture before/during/after/recovery and a streaming return; inspect scar realism, snags, pioneers and PCG consistency.
5. Report actual frame-time cost during active front and regeneration.

## Provenance and Licensing

Research references: mbedward/farsite README and public-domain licence notice (FARSITE fire-growth model background; upstream firelab/farsite was unavailable), BehavePlus/firelab references not downloaded; WRF/open-meteo (AGPL-3.0 format reference only) for weather drivers; landlab (MIT), mesa (Apache-2.0) and NetLogo/models (per-model terms, no models incorporated) for discrete/ecological simulation patterns; pysheds/whitebox-tools for flow concepts (GPL/MIT, consult only). No upstream code or text copied. See [references/disturbance-recovery-models.md](references/disturbance-recovery-models.md), [references/native-disturbance-api.md](references/native-disturbance-api.md), [references/provenance-and-licenses.md](references/provenance-and-licenses.md), and [workflows/wildfire-and-recovery-workflow.md](workflows/wildfire-and-recovery-workflow.md).
