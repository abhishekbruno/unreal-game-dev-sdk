# Native Vehicle API (UE 5.8.4)

Verified against the local engine install (read-only header inspection). No engine source copied.

## ChaosVehiclesPlugin (Experimental)

Path: `Plugins/Experimental/ChaosVehiclesPlugin/Source/ChaosVehicles/Public/`

| Item | Header | Verified details |
| --- | --- | --- |
| `UChaosVehicleMovementComponent` | `ChaosVehicleMovementComponent.h` | `TargetGear` (int32), `YawFromSteering`, `RollFromSteering` (float, Setup category), `GetTorqueControlConfig()` → `FillTorqueControlSetup()` (`Chaos::FTorqueControlConfig`), `FVehicleTargetRotationControlConfig` (Enabled, bRollVsSpeedEnabled, RollControlScaling, RollMaxAngle, ...), `GetTargetRotationControlConfig()` |
| `UChaosVehicleWheel` | `ChaosVehicleWheel.h` | Wheel data: radius, mass, damping, suspension + tire references |
| Wheel/tuning assets | data assets (editor) | Suspension curves (spring/damper vs travel), tire friction curves (slip vs friction, longitudinal/lateral), wheel damping |
| `ChaosVehicles` module | `Source/Runtime/Experimental/ChaosVehicles` (engine source) | Solver-side vehicle dynamics (`Chaos::` vehicle types) |

## ChaosModularVehicle

Path: `Plugins/Experimental/ChaosModularVehicle(+Examples)` — modular vehicle part components (engine, wheels, rudders, booms) assembled into vehicles; pairs with ChaosVehicles movement.

## Physics Control for vehicle secondary motion

Path: `Plugins/Animation/PhysicsControl` — operator graphs for trailers, articulated loads, dangling parts (`UPhysicsControlComponent`, `AnimNode_RigidBodyWithControl`).

## Water vehicles

- `Water` plugin bodies + `BuoyancyComponent`/`BuoyancyManager` for hull buoyancy (see `ue-fluid-interaction-engineering`).
- `NiagaraDataInterfaceWater` for wake/spray particles from water velocity.

## Surface/state coupling touchpoints

- Wheel contact → `FHitResult`/contact callback → surface class (physics material) → friction multiplier from the project material table (`ue-material-physics-engineering`).
- Rut/compaction state read/write via granular deformation system (`ue-granular-simulation-engineering`): wheel slip × load → stamp; state → grip/rolling-resistance multipliers.
- Destruction impacts: vehicle impulse at collision → `ApplyExternalStrain` on hit Geometry Collections (`ue-chaos-destruction-engineering`).

## Replication notes

- Vehicle movement component replication is heavy; common pattern: replicate quantized state + input intents, predict locally, correct on authority (see `ue-networking-replication`).
- Damage: replicate enum/floats only.
- AI vehicles: `ue-ai-navigation` paths + simple avoidance; physics vehicles for AI need extra stability tuning (AI inputs are not human-smooth).

## Plugin enablement (5.8)

`ChaosVehiclesPlugin`, `ChaosModularVehicle` (+ Examples for reference), `PhysicsControl` (Animation, non-Experimental), `Water`/`Buoyancy` for water vehicles. Experimental plugins explicit per project; pin signatures to 5.8.4.