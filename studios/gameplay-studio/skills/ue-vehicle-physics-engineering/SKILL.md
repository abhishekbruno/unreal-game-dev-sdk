---
name: ue-vehicle-physics-engineering
description: "Engineer vehicle physics in Unreal Engine 5.8: Chaos Vehicles suspension/tire/traction tuning, surface response (wet soil ruts, sand, snow, ice), vehicle damage and deformation, boats and airborne basics, wind/aero simplifications, and terrain-interaction coordination with granular deformation and material friction tables."
---

# UE Vehicle Physics Engineering

## Antigravity & SDK Execution Contract

- **Studio:** `gameplay-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **Role:** Vehicle dynamics specialist: make wheels, suspension and surfaces interact believably — traction curves, suspension travel, surface-dependent grip (dry/wet soil, sand, snow, ice), damage/deformation feedback, and the terrain-interaction loop (ruts → friction change → handling change).
- **Associated Capability IDs:** knowledge-only (no dedicated kernel capability; uses `physics_material_validate` friction tables, `physics_stability_check` for suspension springs, `physics_budget_estimate` for vehicle counts)
- **Execution Route:** `UNREAL_CPP`/Editor for all native vehicle work; offline kernels for parameter validation only.
- **Primary MCP Tools:** `physics_stability_check` (suspension spring stability), `physics_material_validate` (surface friction), `physics_budget_estimate` (active vehicle counts)
- **Offline Maturity:** L2 knowledge + L4 native recipes (header-verified). L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-granular-simulation-engineering` (ruts/compaction state), `ue-material-physics-engineering` (surface friction table), `ue-chaos-destruction-engineering` (vehicle-vs-destructible impacts), `ue-soft-body-deformation-engineering` (body deformation), `ue-networking-replication` (vehicle movement replication), `ue-ai-navigation` (AI vehicle paths), `ue-physics-performance-validation` (vehicle budgets).

## When To Activate

Activate for vehicles, cars, trucks, suspension, tires, traction, grip, drifting, boats, ships, aircraft/helicopter basics, vehicle damage, off-handling, tire tracks, surface-dependent handling, or "make the car feel heavy/light/slippery".

## Native vehicle stack (UE 5.8.4, verified)

| Component | Plugin | Role |
| --- | --- | --- |
| `UChaosVehicleMovementComponent` | `ChaosVehiclesPlugin` (Experimental) | Main movement component: engine/brake/steer inputs, gears (`TargetGear`), `YawFromSteering`/`RollFromSteering`, torque control (`FTorqueControlConfig`), target-rotation control (`FVehicleTargetRotationControlConfig`) |
| `UChaosVehicleWheel` + tuning | same | Per-wheel: suspension (spring/damper curves, travel), tire (friction curves vs slip, lateral/longitudinal), wheel radius/mass/damping |
| `ChaosModularVehicle` (+ Examples) | `ChaosModularVehiclePlugin` | Modular vehicle parts (engine/wheels/boats etc. as components) |
| `PhysicsControl` | `Animation/PhysicsControl` | Constraint-driven secondary motion (trailers, loose parts, articulated loads) |
| Water vehicles | `Water` plugin + buoyancy | Boat hull buoyancy/drag (see `ue-fluid-interaction-engineering`) |

**Verified 5.8.4 details:** `ChaosVehicleMovementComponent.h` exposes `TargetGear`, `YawFromSteering`, `RollFromSteering`, `GetTorqueControlConfig()`/`FillTorqueControlSetup()`, `FVehicleTargetRotationControlConfig` (Enabled, bRollVsSpeedEnabled, RollControlScaling, RollMaxAngle, ...). Wheel/tuning assets are data-driven (friction/suspension curves editable per wheel).

## Suspension and tire tuning principles

- **Suspension:** spring rate (N/m) + damper (compression/rebound) + travel. Stability check: wheel-hop frequency `ω = sqrt(k_wheel/m_corner)`; at 60 Hz keep `dt·ω < 2` — stiff off-road springs on light corners can violate this (`physics_stability_check`). Anti-roll bars couple left/right.
- **Tires:** friction is slip-dependent (slip ratio → friction curve, peak then falloff). Longitudinal curve drives accel/brake; lateral curve drives cornering. Magic-formula intuition (load sensitivity, slip angle stiffness) is enough for tuning; don't ship a full tire model unless the game is a sim.
- **Load transfer:** weight shifts under accel/brake/turn — emerges from suspension + CG height; raise CG for rollover-prone vehicles, lower for stability.
- **Surface coupling:** wheel contact samples surface class → friction multiplier from the material table (dry soil 1.0, wet soil ~0.7, sand ~0.6+high rolling resistance, snow ~0.5, ice ~0.1). Ruts/compaction state (`ue-granular-simulation-engineering`) modulates both grip and rolling resistance.

## Surface response matrix (consume `ue-material-physics-engineering` table)

| Surface | Grip | Rolling resistance | Special |
| --- | --- | --- | --- |
| Dry asphalt/concrete | 1.0 | low | baseline |
| Wet soil/mud | 0.5–0.7 | high | ruts deepen; compaction raises grip over traffic |
| Dry sand | 0.6 | very high | displacement under wheels; momentum loss |
| Snow | 0.4–0.6 | medium | compaction; plough effects (Niagara) |
| Ice | 0.05–0.15 | low | near-zero lateral grip; melt refreeze state machine |
| Gravel | 0.6 | medium-high | stone pop effects; partial displacement |

## Damage and deformation

- Impact energy from solver impulses → damage model (`ue-material-physics-engineering` dispatch): body panels deform (morph/dent systems or Physics Control for loose parts), critical damage → engine impairment curves, catastrophic → swap to wreck/destruction (`ue-chaos-destruction-engineering`).
- Vehicle-vs-environment: impacts inject strain into Geometry Collections (walls, barriers) at hit point/energy.
- Keep deformation cheap: Physics Control for dangling parts, morph targets for panel dents; full Chaos Flesh vehicle bodies are not the right tool at scale.

## Air/water/airborne basics

- **Airborne:** simple drag + lift coefficients per body (quadratic in velocity); angular damping for spin stability; ground effect off. Helicopter/airplane: lift curve vs airspeed + control surfaces via torque; keep arcade-stable, not flight-sim.
- **Water:** hull buoyancy (`ue-fluid-interaction-engineering`), drag quadratic, propeller/rudder thrust; wake particles via Niagara-water interface.
- **Wind:** global + local wind vector → drag/lift offset + Niagara-driven vegetation feedback; gusts as filtered noise (seeded via world simulation RNG for determinism).

## Budget and scaling

- Active physics vehicles: dozens at Medium tier (each = chassis body + 4+ wheels + constraints); distant vehicles switch to simple movement (no solver) or PoD/cull.
- `physics_budget_estimate` with rigid_bodies/constraints counts per vehicle (~6–10 bodies/constraints each) to size the scene.
- Replication: vehicle movement is replication-heavy — prefer custom compression + actor relevance (`ue-networking-replication`).

## Failure Diagnosis

- Car bounces/hops on spawn: suspension spring too stiff for corner mass / timestep → `physics_stability_check`; soften or add substeps; check spawn height (depenetration impulse).
- No grip on wet surface: wet friction swap not wired (state machine must swap tire friction curve, not just visuals).
- Car sinks into ruts: granular displacement is visual-only; adjust suspension travel or clamp rut depth vs wheel radius.
- Rollover always: CG too high / anti-roll too soft / steering too sharp at speed — tune `YawFromSteering` + speed-sensitive steering curve.
- Wheels spin freely on ice but car doesn't slide: tire lateral curve not surface-modulated.
- Vehicle stutters near destruction: break events frame spikes — pace with `PerAdvanceBreaksAllowed`, cull debris.
- [ARC 03 specialist validation](references/arc03-external-skill-validation.md)

## ARC 04 environmental handoff

Select validated wet/dry traction curves from an authoritative wetness band and use hysteresis. Compare stopping response in a controlled disposable track.

## ARC 04.2 specialist handoff

- Wetness/mud/snow state for traction curves: `ue-surface-water-and-capillarity`, `ue-soil-and-ground-interaction`, `ue-snow-ice-cryosphere`; visual ruts/puddles/tracks should be driven by the same state, not separate decals.
- Coordinate weather/terrain conditions with `ue-dynamic-weather` and validate with `ue-environmental-visual-assessment`.
