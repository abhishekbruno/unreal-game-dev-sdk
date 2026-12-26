# Provenance and Licenses — Structural Failure Engineering

## Native knowledge

- UE 5.8.4 headers inspected read-only (`GeometryCollectionEngine`, `ChaosSolverEngine`, `Chaos`, `FieldSystemEngine`). Unreal Engine EULA applies to engine source; **no engine source text is copied into this SDK**. API references are technical interoperability references; guidance is original.

## Research references (knowledge-informed, original adaptation)

| Repository | License | SHA (cloned) | Use |
| --- | --- | --- | --- |
| `kchernev/breakable.js` | MIT | `75012e8917bbea0cf9ba4881da475934488afd2d` | Support-tracing collapse model, weight traced through resting contacts, dormant structure activation |
| `creative-computational-architecture/quakelab` | MIT | `f1cdc2c0508a6d55fe08dea28fd6cc6c35994aad` | Structural force-diagram thinking for architectural members (concept-level only) |
| `MelonWithGlasses/Melon3D` | MIT | `03e8198c42cbe52cf29951a8ceafc03d2a3a0f23` | Solver/contact educational reference for constraint intuition |

Cloned into the gitignored local research vault; **no upstream source or text copied**. MIT attribution recorded here and in `registry/skill-provenance.json`.

## Consult-only / rejected

- `projectchrono/chrono` (BSD-3): multiphysics engine with granular/structural modules — consulted for concept mapping only; too heavy to adapt, native Chaos preferred for runtime.
- `SOFA-framework/SOFA` (LGPL-2.1), ODE mirrors (LGPL-2.1): copyleft — consult-only.
- FEA toolkits (PolyFEM MIT, VegaFEM BSD-3): reviewed for statics terminology; no adaptation (out of scope for a gameplay planning kernel).

## SDK-internal provenance

- `crates/sdk-physics/src/structure.rs`: original Rust (union-find components, multi-source BFS support tracing, iterative Tarjan bridges/articulation points, Dinic unit-capacity max-flow redundancy). MIT (workspace). Tests: `crates/sdk-physics/tests/physics.rs` (tower load tracing, unsupported clusters, parallel-path redundancy, determinism).
- Skill text: SDK-ORIGINAL.