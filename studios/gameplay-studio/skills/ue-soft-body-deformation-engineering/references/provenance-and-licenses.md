# Provenance and Licenses — Soft-Body and Deformation Engineering

## Native knowledge

- UE 5.8.4 headers inspected read-only: `ChaosClothConfig.h`, `ChaosFlesh` (FleshComponent/FleshAsset/Dataflow nodes), `PhysicsControl` plugin, `MeshModelingToolsetExp`, `TetMeshing`. Unreal Engine EULA applies; **no engine source copied into this SDK**. API references are technical interoperability references; guidance is original.

## Research references (knowledge-informed, original adaptation)

| Repository | License | SHA (cloned) | Use |
| --- | --- | --- | --- |
| `InteractiveComputerGraphics/PositionBasedDynamics` | MIT | `f8bf0670f95d94cd3231fedc3777c193dc369e02` | Canonical PBD/XPBD survey: constraint projections, bending, collision handling, shape matching, anisotropic friction |
| `nikhilr612/xpbdrs` | MIT | `b1f15cd4b15569e789094ba23dcc2eecc8af93f2` | Rust XPBD implementation: tetrahedral/surface meshes, compliance semantics — cross-check for kernel stability rules |
| `Q-Minh/position-based-dynamics` | BSL-1.0 | `4e2f5b47baba8915cff5aae35b37400f6339d377` | XPBD reference implementation (permissive Boost license) |
| `juniorrojas/algovivo` | MIT | `2abfe21cc54696b3bab37a26c7dac67beff9862e` | Cloth/PBD C++ library patterns |
| `Habrador/Ten-Minute-Physics-Unity` | MIT | `da888302b962765019d6820ed19c9f1d56aeaa53` | Educational soft-body/rigid-body tutorials (concept-level) |
| `yuki-koyama/elasty` | MIT | (search metadata only) | Educational elastic body library (concept-level) |
| `penn-graphics-research/HOT` | MIT | (search metadata only) | Hyper-elasticity reference (concept-level) |
| `seheemax/SoftCon` | Apache-2.0 | `7856692e6c` | Differentiable contact/soft-body research (concept-level) |

Cloned into the gitignored local research vault; **no upstream source or text copied**. MIT/BSL/Apache attribution recorded here and in `registry/skill-provenance.json`.

## Consult-only / rejected

- `SOFA-framework/SOFA` (LGPL-2.1): real-time deformable framework — consult-only (copyleft).
- `ipc-sim/IPC-toolkit` (MIT), `PolyFEM/polyfem` (MIT), `FabienPean/VegaFEM` (BSD-3): research FEM/contact toolkits — reviewed for terminology and parameter semantics; no adaptation (out of gameplay runtime scope).
- `YilingQiao/diff_fem` (Apache-2.0): differentiable FEM — consult-only.

## SDK-internal provenance

- `crates/sdk-physics/src/stability.rs`: original Rust (explicit stability margin, XPBD compliance sizing, damping ratio, mass-ratio checks, substep recommendation). MIT (workspace). Tests: `crates/sdk-physics/tests/physics.rs` (unstable spring + substep recommendation, mass-ratio warning, determinism).
- Skill text: SDK-ORIGINAL.