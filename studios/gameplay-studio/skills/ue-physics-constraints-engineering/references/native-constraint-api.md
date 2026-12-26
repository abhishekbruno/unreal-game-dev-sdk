# Native Constraint API Matrix (UE 5.8.4)

Verified against local engine headers (read-only). Paths relative to engine install; no engine source copied.

## Engine constraint classes (`Engine/Classes/PhysicsEngine/`)

| Header | Key types | Role |
| --- | --- | --- |
| `ConstraintInstance.h` | `UConstraintInstance`, `FConstraintInstance` | Constraint data container: type, bones/bodies, limits, drives, breaking |
| `ConstraintTypes.h` | `EConstraintType` family (Fixed, Point, Prism/Hinge, Slider, Ball/Spherical...), twist/swing limits | Constraint taxonomy |
| `ConstraintDrives.h` | `FConstraintDrive`-family, drive modes (position/velocity/force), stiffness/damping/target | Motors and springy drives |
| `ConstraintUtils.h` | helpers | Utility conversions |
| `PhysicsConstraintComponent.h` | `UConstraintComponent` | Component-form constraints on primitives |
| `PhysicsConstraintActor.h` / `PhysicsConstraintTemplate.h` | `UConstraintActor`, templates | Actor-form + reusable templates |
| `PhysicsSpringComponent.h` | `UPhysicsSpringComponent` | Native spring/damper between bodies |
| `PhysicsThrusterComponent.h` / `PhysicsThruster.h` | `UPhysicsThrusterComponent`, `FThrusterInstance` | Point force/torque (winch pull, thrust) |
| `PhysicsHandleComponent.h` | `UPhysicsHandleComponent` | Kinematic grab/drag/carry |
| `RadialForceComponent.h` / `RadialForceActor.h` | `URadialForceComponent` | Radial impulse field |
| `BodyInstance.h` | `FBodyInstance` | Per-body mass/damping/auto-expand (constraint partner tuning) |
| `PhysicsSettings.h` | `UPhysicsSettings` | Global solver defaults |
| `Components/VectorFieldComponent.h` | `UVectorFieldComponent` | Spatial force fields (currents/wind on constrained bodies) |

## Physics Control plugin (`Plugins/Animation/PhysicsControl/Source/PhysicsControl/Public/`)

| Header | Role |
| --- | --- |
| `PhysicsControlComponent.h` | `UPhysicsControlComponent` — operator-graph runtime on an actor |
| `PhysicsControlAsset.h`, `PhysicsControlData.h`, `RigidBodyControlData.h`, `RigidBodyPoseData.h`, `PhysicsControlPoseData.h` | Asset + data model (rigid bodies, operators, poses) |
| `OperatorTreeElements.h`, `OperatorViewer.h` | Operator graph elements (springs, motors, attachments, limits, gravity zones) |
| `AnimNode_RigidBodyWithControl.h`, `AnimGraphNode_RigidBodyWithControl.h` | Anim-graph integration node |
| `PhysicsControlBPLibrary.h` | Blueprint helpers |
| `PhysicsControlLimbData.h` | Limb/mesh coupling data |

## Chaos solver interaction

- `AChaosSolverActor::Properties` (`FChaosSolverConfiguration`): `PositionIterations`, `VelocityIterations`, `ProjectionIterations` govern constraint convergence globally/per-world.
- Constraint breaking thresholds live on constraint instances/drives; break events surface via solver event dispatch (`ue-chaos-engineering`).

## Ragdoll constraints

- `UPhysicsAsset` (`PhysicsAsset.h`) defines bodies/constraints for skeletal ragdolls; constraint types/limits per joint; see `ue-chaos-engineering` + character skills for the animation-side pipeline.

## Rope build comparison (5.8 reality)

| Approach | Cost | Feel | When |
| --- | --- | --- | --- |
| Constraint chain (N bodies + point/ball constraints) | High (N bodies) | Full sim, collides | Hero interactive ropes |
| Physics Control graph (chained rigid bodies + constraints) | Medium | Animatable, stable | Interactive ropes/cables/tow lines (default choice) |
| XPBD particle chain (custom C++) | Medium (particles) | Best stretch/taper feel | Core rope mechanics |
| Spline/kinematic | None | No physics | Set dressing |

No native single "rope component" exists in 5.8 — build from the above.

## Replication touchpoints

- Constraint config: static actor/asset properties (normal replication).
- Dynamic: motor targets, break events, handle attachment — replicate events + targets; never solver internals.
- Physics Control: asset reference + animated parameter replication (deterministic when parameters derive from replicated inputs/RNG).