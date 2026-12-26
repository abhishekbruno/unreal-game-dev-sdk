# Provenance and Licenses — Constraints and Mechanisms Engineering

## Native knowledge

- UE 5.8.4 headers verified read-only (`ConstraintInstance.h`, `ConstraintTypes.h`, `ConstraintDrives.h`, `PhysicsConstraint*`, `PhysicsSpringComponent.h`, `PhysicsThruster*.h`, `PhysicsHandleComponent.h`, `RadialForceComponent.h`, `VectorFieldComponent.h`, PhysicsControl plugin headers). Unreal Engine EULA applies; **no engine source copied into this SDK**. API references are technical interoperability references; guidance is original.

## Research references (knowledge-informed, original adaptation)

| Repository | License | SHA (cloned) | Use |
| --- | --- | --- | --- |
| `InteractiveComputerGraphics/PositionBasedDynamics` | MIT | `f8bf0670f95d94cd3231fedc3777c193dc369e02` | XPBD distance-constraint rope patterns, constraint solver behaviour, bending/compliance semantics |
| `nikhilr612/xpbdrs` | MIT | `b1f15cd4b15569e789094ba23dcc2eecc8af93f2` | Rust XPBD constraint implementation cross-reference |
| `Q-Minh/position-based-dynamics` | BSL-1.0 | `4e2f5b47baba8915cff5aae35b37400f6339d377` | XPBD reference (permissive) |
| `juniorrojas/algovivo` | MIT | `2abfe21cc54696b3bab37a26c7dac67beff9862e` | Chain/rope simulation patterns |

Cloned into the gitignored local research vault; **no upstream source or text copied**. MIT/BSL attribution recorded here and in `registry/skill-provenance.json`.

## Capability justification (no dedicated kernel)

Constraint *analysis* reuses `physics_stability_check` (owned by `ue-soft-body-deformation-engineering`): the stability math (dt·ω, damping ratio, mass ratio, substeps) is identical for joints/ropes/springs. A separate constraint kernel would duplicate that capability; a full constraint *solver* would duplicate the native Chaos solver. Recorded in `docs/advanced-physics-destruction-engineering/CAPABILITY_INTEGRATION_MATRIX.md`.

## SDK-internal provenance

- Skill text: SDK-ORIGINAL, informed by the references above and verified local UE 5.8.4 headers.