---
name: ue-fluid-interaction-engineering
description: "Engineer fluid interaction in Unreal Engine 5.8: Niagara Fluids particles, Water plugin bodies (ocean/lake/river), buoyancy and floating objects, fluid-solid coupling, splashes/foam/wakes, viscosity and wet-surface response, with offline SPH/PBF/FLIP concepts for parameter intuition and erosion/hydrology coordination."
---

# UE Fluid Interaction Engineering

## Antigravity & SDK Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **Role:** Fluids specialist: make water and other fluids *exist and interact* — Water plugin bodies for oceans/lakes/rivers, Niagara Fluids for dynamic splash/pour volumes, buoyancy for floating/swimming, fluid-solid coupling for wakes/erosion/wet surfaces — at shipping budgets on laptop-class hardware.
- **Associated Capability IDs:** `fluid-solid-interaction-native` (knowledge-only native recipe), coordination with ARC 02 hydrology (`terrain_hydrology_analyze`), `ue-material-physics-engineering` (wet friction/absorption), `ue-granular-simulation-engineering` (mud/wet ground)
- **Execution Route:** `UNREAL_CPP`/Editor for all native fluid work; offline SPH/PBF/FLIP concepts inform parameters only — no shipped fluid solver kernel (justification below).
- **Primary MCP Tools:** none dedicated; uses `physics_material_validate` (water/wet classes), `physics_budget_estimate` (fluid particle term), `terrain_hydrology_analyze` (river/lake placement).
- **Offline Maturity:** L2 knowledge + native recipes L4 (header-verified). L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-geological-terrain-authoring` (hydrology/watershed placement), `ue-terrain-erosion-simulation` (river carving), `ue-material-physics-engineering` (wet friction, absorption), `ue-granular-simulation-engineering` (wet mud/sand response), `ue-vehicle-physics-engineering` (boat/hovercraft physics), `ue-shader-engineering`/`ue-materials-rendering` (water shading), `ue-world-simulation-state` (fluid state persistence), `ue-networking-replication` (fluid-affecting state sync).

## When To Activate

Activate for water simulation, fluids, Niagara Fluids, buoyancy, floating objects, swimming, boats/ships, waves, splashes, foam, wakes, water bodies, rivers/lakes/oceans, fluid-solid interaction, viscosity, wet surfaces, flood, or "objects interacting with moving water".

## Capability justification (no shipped fluid kernel)

A runtime SPH/PBF/FLIP solver in this SDK would duplicate native Niagara Fluids (GPU, content-driven, shipping-proven) at research scale with no testable gameplay contract; offline research codes (SPlisHSPlasH, DualSPHysics) are reference/consult material (GPL research codes excluded from adaptation). The justified offline capabilities are parameter validation and budget estimation; the fluid itself is native. Recorded in `docs/advanced-physics-destruction-engineering/CAPABILITY_INTEGRATION_MATRIX.md`.

## Native fluid stack (UE 5.8.4, verified plugin inventory)

| Layer | Plugin/module | Role |
| --- | --- | --- |
| Water bodies | `Water` (Experimental) + `WaterAdvanced`/`WaterExtras` | `AWaterBodyOcean/Lake/River/Custom` actors, `UWaterBodyComponent`, spline-based rivers, ocean waves, collision components (`LakeCollisionComponent`, `OceanCollisionComponent`), exclusion volumes, HLOD |
| Shallow water | `Water` (`BakedShallowWaterSimulationComponent.h`) | Baked shallow-water flow for flooding/rivers — precomputed, deterministic |
| Buoyancy | `Buoyancy` (Experimental) + Water's `BuoyancyComponent`/`BuoyancyManager`/`BuoyancyTypes` | Floating objects, buoyancy volumes, drag |
| Dynamic fluids | `NiagaraFluids` (FX, content-driven: DataChannels, EffectTypes, Modules) | GPU particle fluids: pours, splashes, floods, interactive volumes |
| Fluid caching | `NiagaraSimCaching` | Deterministic cached fluid playback |
| Niagara-water bridge | `Water` (`NiagaraDataInterfaceWater.h`, `NiagaraWaterFunctionLibrary.h`) | Sample water velocity/depth from Niagara |
| Waves | `Water` (`GerstnerWaterWaveSubsystem.h`, `GerstnerWaterWaves.h`) | Gerstner wave evaluation for ocean |
| Rendering | `Water` materials + `ue-materials-rendering`/`ue-shader-engineering` | Refraction, foam, caustics, screen-space effects |

## Choosing the fluid mechanism

| Need | Mechanism | Notes |
| --- | --- | --- |
| Ocean/lake/river as world feature | Water plugin body + Gerstner waves | Streaming via World Partition; collision components for physics |
| Floating/drifting objects, swimming | Buoyancy plugin / `UBuoyancyComponent` + Water | Buoyancy volumes per object; drag; wave-following |
| Pouring water, breaking dam, flood, splash | Niagara Fluids | Particle budget is the cost knob; data channels couple velocity/temperature |
| Deterministic hero fluid moment | Niagara Fluids + NiagaraSimCaching, or baked shallow water | Replay-safe |
| River flow direction/erosion over time | `terrain_hydrology_analyze` (ARC 02) + BakedShallowWaterSimulationComponent | Offline flow analysis → native placement/baking |
| Wet-surface response (friction, darkening, puddles) | `ue-material-physics-engineering` + `ue-granular-simulation-engineering` moisture channels | Fluid skill feeds moisture state, granular skill deforms ground |

## Physics coupling patterns

- **Buoyancy:** per-object buoyancy component/volume; submerge fraction → upward force ∝ displaced volume × fluid density; add angular drag for stable floating; couple wave orbital velocity for drift. Validate stability with `physics_stability_check` (buoyancy springs: stiff waterline springs need substeps — see kernel).
- **Fluid → solid:** drag/lift from Niagara data channels or water velocity sampling; wake forces on hulls (`ue-vehicle-physics-engineering` boat handling); impact splash strain on destructibles (`ue-chaos-destruction-engineering`).
- **Solid → fluid:** obstacle injection (objects displace/attract particles), rigid-body coupling via data interface; keep obstacle counts bounded (particle-obstacle queries are the cost).
- **Fluid → terrain:** flow accumulation (hydrology kernel) decides *where* water goes; erosion carving is ARC 02; wetness/moisture state feeds granular + material skills.

## Budget rules (reference hardware: laptop CPU, 4 GB VRAM GPU, 16 GB RAM)

- Niagara Fluids: 50k–150k live particles at Medium tier on a 4 GB laptop GPU is the planning envelope (kernel `fluid_particles` term; validate with GPU profiling). Cinematic/Offline tiers can raise; Low tier should prefer baked/cached or particle-free (shading-only) water.
- Water bodies: streaming + HLOD; limit simultaneous complex water bodies; exclusion volumes to trim simulation regions.
- Buoyancy objects: dozens, not thousands; simple hull shapes.
- Always distinguish kernel *estimates* from measured GPU/CPU telemetry (Unreal Insights, `stat GPU`).

## Failure Diagnosis

- Floating objects jitter at waterline: buoyancy spring too stiff for timestep → `physics_stability_check`; add substeps or soften; increase angular drag.
- Objects sink through water: buoyancy volume missing/misplaced or collision disabled; check submerge fraction calc.
- Splash particles pass through ground: particle collision thickness/velocity; increase substeps or collision radius.
- Water looks flat/dead: missing Gerstner wave params or wind input; check wave subsystem settings.
- Flood never recedes: shallow-water bake lacks drainage/outflow; re-bake with outflow boundary.
- Memory blowup: Niagara particle buffers + RTs; cap spawn rates, enable particle culling by distance, tile water bodies.
- [ARC 03 specialist validation](references/arc03-external-skill-validation.md)

## ARC 04 environmental handoff

Drive Water body presentation from environmental state. Preserve upstream/downstream storage changes in world checkpoints and coordinate splash cues with Niagara.

## ARC 04.2 specialist handoff

- For environmental fluid scenarios (floods, dam breaks, rivers, splashes, buoyancy coupling), use `ue-environmental-fluid-dynamics` for solver selection, CFL/budget templates and verification workflows. Native depth-based water bodies plus flow maps remain the default for wide rivers; shadow-water/particle solutions are for hero scenes within measured budgets.
- Surface films, puddles, runoff and wetness are owned by `ue-surface-water-and-capillarity`; ocean/shoreline state by `ue-ocean-and-coastal-simulation`; infiltration/mud traction by `ue-soil-and-ground-interaction`; fluid-left impacts on terrain by `ue-environmental-disturbance-recovery`.
- Visual and performance gates: `ue-environmental-visual-assessment`, `ue-environmental-simulation-profiling`.
