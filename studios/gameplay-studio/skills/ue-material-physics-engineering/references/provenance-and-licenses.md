# Provenance and Licenses — Material Physics Engineering

## Native knowledge

- UE 5.8.4 headers verified read-only (`UPhysicalMaterial`/`UChaosPhysicalMaterial` areas, `BodyInstance.h`, `PhysicsSettings.h`, Geometry Collection damage hooks). Unreal Engine EULA applies; **no engine source copied into this SDK**. API references are technical interoperability references; guidance is original.

## Research references (knowledge-informed, original adaptation)

Material property ranges (density, E, strengths, K_IC, friction, restitution, Mohs) are standard engineering handbook knowledge (order-of-magnitude values for gameplay tuning), informed by:

| Repository | License | SHA (cloned) | Use |
| --- | --- | --- | --- |
| `kchernev/breakable.js` | MIT | `75012e8917bbea0cf9ba4881da475934488afd2d` | Material-dependent destruction behaviour (wood grain splits, glass shatter, metal bend), material-class dispatch patterns |
| `MelonWithGlasses/Melon3D` | MIT | `03e8198c42cbe52cf29951a8ceafc03d2a3a0f23` | Solver/material contact educational reference |

Cloned into the gitignored local research vault; **no upstream source or text copied**. MIT attribution recorded here and in `registry/skill-provenance.json`.

## SDK-internal provenance

- `crates/sdk-physics/src/material.rs`: original Rust — built-in 13-profile reference table (gameplay-tuning approximations documented as such), range/consistency validation, derived fracture modes, specific fracture energy K_IC²/(2E), wave-speed plausibility. MIT (workspace). Tests: `crates/sdk-physics/tests/physics.rs` (table/class derivation, error/warning reporting, determinism).
- The table is **not** structural design data: no code or value in this SDK may be used for real-world construction calculations.
- Skill text: SDK-ORIGINAL.