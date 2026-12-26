# Granular Physics Principles (for parameter intuition)

## What granular materials do

Granular media (sand, soil, snow, gravel, mud, powder) are collections of discrete particles that behave solid-like under small stress and flow-like under large stress. Game-relevant properties:

- **Angle of repose:** steepest stable slope (dry sand ~30–35°, wet sand higher via capillary cohesion, snow ~45–60° depending on temperature/bonding). Controls pile shapes and rim height around footprints.
- **Dilation:** dense granular material expands under shear (Reynolds dilation) — why a footprint in dry sand has a raised rim and why packed snow crunches.
- **Compaction:** repeated loading raises density and strength (soil, snow) — ruts get harder and shallower with traffic; model as a compaction state channel that reduces subsequent depth and raises friction.
- **Capillarity/water content:** water changes everything — dry sand collapses near-saturated ("wet sand castle" effect); mud is a suspension with yield stress (extrudes around pressure, holds shape after).
- **Yield stress:** mud/snow behave as solids below a stress threshold and flow above it — footprints stay sharp below yield, slump above it.

## MPM (material point method) — concept level

MPM (staggered grid: particles carry mass/velocity/deformation, grid solves momentum) is the standard unified approach for sand+snow+water+mud (e.g. Taichi MPM implementations, MLS-MPM; unified hardening/softening models like ziran2019). Key parameters that map to game tuning:

- particle spacing vs grid resolution → visual granularity vs cost;
- Drucker-Prager / cap plasticity → angle of repose + cohesion (mud vs dry sand);
- time step ← CFL condition on grid + particle velocity (why MPM is expensive: small dt).

Use MPM intuition to answer "how deep does this stamp, how do rims form, how fast does it slump" — then implement natively with stamps/RTs, not a runtime MPM.

## DEM (discrete element method) — concept level

DEM simulates every grain contact (Hertz-Mindlin contact, friction sliders). Ground truth for:

- angle of repose calibration;
- shear strength / internal friction angle (feeds `physics_material_validate` granular friction values);
- segregation/size distribution behaviour.

Offline only (Chrono-DEM, LIGGGHTS-class tools, research MPM/DEM repos). Never runtime in games at scale.

## Compaction and recovery models (game-friendly)

State per ground cell: `depth`, `compaction`, `moisture`, `age`.

- Stamp: `depth += load_pressure / (resistance * (1 + compaction))`, clamped to material max.
- Compaction: `compaction += k * load_events`, decays slowly (weather) — raises friction, lowers depth response.
- Moisture: rain raises moisture (dry→wet class switch: friction drop, extrusion rim appears); sun/drainage dries it back.
- Recovery: snow refills (blowing snow), mud slowly slumps toward repose, dry sand ripples erase with wind.

These four channels cover 90% of believable ground response and fit in 1–2 render targets.

## Mapping to native UE

- Stamp accumulation → deformation render target (R16 depth + G rim/compaction + B moisture/age).
- Material sampling → WPO displacement + normal blend + wet darkening (absorption).
- Friction feedback → physics interface/material switch fed by the same moisture/compaction channels (`ue-vehicle-physics-engineering`, character movement).
- Persistence → tiled RT snapshots + event log per cell (`ue-world-simulation-state`).

## Budget rules of thumb

- Deformation RT: 1–2 cm/texel for hero areas, 4–8 cm/texel for background; tile by cell; 16-bit channels.
- Stamp rate: cap writes/frame (queue contacts, flush N/frame).
- Niagara: granular effects (puff/spray/pop) ≤ a few thousand live particles per event at Medium tier.
- Landscape heightfield rebuilds: batch (queue craters, rebuild on cell boundary cross), never per-frame.