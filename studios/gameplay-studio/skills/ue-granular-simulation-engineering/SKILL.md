---
name: ue-granular-simulation-engineering
description: "Simulate granular ground interaction in Unreal Engine 5.8: sand, soil, mud, gravel and snow behaviour, footprints, tire tracks, ruts, compaction and displacement, using MPM/DEM concepts offline and native surface-deformation techniques (material displacement, vertex animation, heightfield edits) with persistence."
---

# UE Granular and Surface Deformation Engineering

## Antigravity & SDK Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **Role:** Granular-materials specialist: make ground *respond* — footprints in mud, tire ruts in wet soil, snow compaction, sand displacement, gravel scatter — at gameplay frame rates, with persistent deformation state, using native surface-deformation techniques informed by offline MPM/DEM research.
- **Associated Capability IDs:** `granular-surface-deformation-native` (knowledge-only native recipe), coordination with ARC 02 terrain kernels (`terrain_erosion_simulate`, `terrain_hydrology_analyze`) and `ue-material-physics-engineering`
- **Execution Route:** `UNREAL_CPP`/Editor/Material for native deformation; offline research informs parameter choices; `ue-terrain-erosion-simulation` kernel for bulk terrain change (not per-footprint).
- **Primary MCP Tools:** none dedicated (granular MPM is not a shipped kernel capability — see justification below); uses `physics_material_validate` for wet/dry friction and `physics_budget_estimate` for particle/displacement budgets.
- **Offline Maturity:** L2 knowledge + native recipes L4 (header-verified). L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-geological-terrain-authoring` (soil/strata context, hydrology), `ue-terrain-erosion-simulation` (bulk heightfield change), `ue-material-layering` / `ue-surface-imperfections` (visual blending of deformation), `ue-vehicle-physics-engineering` (tire contact model feeding ruts), `ue-world-simulation-state` (deformation persistence), `ue-niagara-custom-modules` (GPU displacement fields), `ue-compute-shaders` (large-scale displacement).

## When To Activate

Activate for footprints, footstep deformation, tire tracks, ruts, mud, wet soil, sand, snow, gravel, compaction, ground displacement, granular simulation, MPM, DEM, powder/sand pile-up, or "the ground should react to walking/driving".

## Why no shipped MPM kernel (capability justification)

Full material-point-method or DEM simulation is a *simulation engine* concern, not an analysis gap: native Niagara (GPU, particle-driven, already in every shipping UE project) covers interactive surface effects, and bulk terrain change is ARC 02's erosion kernel territory. A CPU MPM kernel in this SDK would duplicate native GPU particles at a fraction of the scale with no testable gameplay contract. The justified offline capabilities here are therefore **parameter validation** (`physics_material_validate` for granular classes: `displace`/`compact`/`extrude`) and **budget estimation** (`physics_budget_estimate` fluid/particle terms), while the deformation itself is native. This decision is recorded in `docs/advanced-physics-destruction-engineering/CAPABILITY_INTEGRATION_MATRIX.md`.

## Granular material behaviour (offline concepts → native knobs)

| Material | Physics behaviour | Kernel class | Native expression |
| --- | --- | --- | --- |
| Dry sand | dilates under shear, angle of repose ~30–35°, flows | `displace` | displacement decals + WPO ripple; Niagara sand trickle |
| Wet mud | extrudes around pressure, retains footprint, high adhesion, low friction (0.2–0.35 wet) | `extrude` | footprint decals with rim + depth; slow recovery (persistence) |
| Wet soil | compacts (density rise), rut depth ∝ load/contact area, dries toward dry behaviour | `displace`→`compact` | rut decals + heightfield offset; friction shift via material switch |
| Snow | compacts then holds shape, weak bond, avalanche when overloaded | `compact` | snow layer heightfield + footprint depth; Niagara snow puff |
| Gravel | individual stones roll/settle, high friction, noisy contacts | `displace` | static scatter + impact-driven Niagara stone pops (not per-stone sim) |

**MPM/DEM in one paragraph each (for parameter intuition):** MPM (material point method, e.g. Taichi MPM, MLS-MPM) carries state on particles mapped to a background grid — ideal for sand/snow/mud unified models (ziran2019-style unified hardening/softening); DEM (discrete element) simulates individual grains — too expensive for games, useful offline for angle-of-repose and shear-parameter calibration. Use these concepts to *choose parameters*, not to simulate at runtime.

## Native deformation techniques (UE 5.8.4)

1. **Material displacement (WPO/World Position Offset) + decal blend:** footprint/rut decals driven by a deformation render target (R16/RGBA16f height/normal/age). Cheapest, scales to hundreds of instances; blending quality depends on `ue-material-layering`/`ue-surface-imperfections` patterns.
2. **Vertex animation / custom vertex factory:** per-vertex displacement from a displacement texture for hero ground patches; GPU-side, deterministic.
3. **Runtime heightfield edit (Landscape):** for persistent, large-scale deformation (craters, deep ruts): modify height data and rebuild collision — heavy; batch and cull; see ARC 02 erosion skill for heightmap tooling and `ue-geological-terrain-authoring` for import.
4. **Geometry Script / DynamicMesh:** procedural displacement meshes for contained volumes (sand piles in an urn, snow drifts against walls).
5. **Niagara:** particle-level granularity (spray, snow puff, gravel pop) + `NiagaraSimCaching` for deterministic replay; Niagara Fluids for wet mud splash bodies.
6. **Collision update:** deformed visuals must update collision or characters/vehicles float/sink — landscape heightfield rebuild, or physics-body height adjustment for simple cases.

## Footprint pipeline (reference pattern)

1. Contact event (character foot / vehicle wheel) → sample ground material class (`ue-material-physics-engineering`).
2. Compute deformation stamp: depth ∝ load / contact area (compaction for soil/snow), rim extrusion for wet mud, spread angle from angle of repose.
3. Write stamp into deformation render target (accumulate, clamp depth, age/fade per material recovery rate).
4. Material samples RT → WPO displacement + normal/ao/roughness blending; wet patches darken (absorption model).
5. Persistence: serialize RT (compressed) + stamp log per World Partition cell via `ue-world-simulation-state`; restore on load.
6. Budget: RT size (e.g. 2–4 km² at 1–2 cm/texel = 100–400 MB — tile it!), stamp rate, Niagara particle count → `physics_budget_estimate`.

**Memory warning:** full-world high-res deformation RTs explode memory on 16 GB systems. Tile by World Partition cell, use 16-bit formats, cap accumulation depth, and fade old stamps.

## Validation

- Visual: footprint depth matches load (heavy vehicle > boot; wet mud rims higher).
- Physical: vehicle friction changes on compacted vs loose surfaces (feed `ue-vehicle-physics-engineering`); character foot IK matches depression.
- Performance: `PhysicsScene` render thread + material cost within budget; RT memory tiled.
- Persistence: save/load round-trip restores deformation without drift.

## Failure Diagnosis

- Footprints float above ground: WPO direction/scale wrong or displacement applied in world vs tangent space mismatch.
- Tracks disappear at distance: RT resolution/tile bound wrong; check tile UV mapping.
- Mud looks like paint: no rim/extrusion term; add depth+rim decoupled channels.
- Vehicles bounce on ruts: collision not updated or rut depth exceeds suspension travel — clamp depth or adjust suspension.
- Memory growth: RT accumulation unbounded; clamp + age-out stamps.
- [ARC 03 specialist validation](references/arc03-external-skill-validation.md)
