# Provenance and Licenses — Physics Performance and Validation

## Native knowledge

- UE 5.8.4 tooling/plugin inventory verified read-only (`ChaosInsights`, `ChaosVD`/`ChaosVDEngine`, `ChaosRigidPhysicsAsync`, `ChaosDebugDraw*`, `ChaosSolverEngine` settings, `UPhysicsSettings`). Unreal Engine EULA applies; **no engine source copied into this SDK**.

## Research references (knowledge-informed, original adaptation)

| Repository | License | SHA / status | Use |
| --- | --- | --- | --- |
| `kchernev/breakable.js` | MIT | `75012e8917bbea0cf9ba4881da475934488afd2d` | Rubble budget shrink-first policy, dormant structures, destruction cost discipline |
| `quodsoler/unreal-engine-skills` | MIT | vendored `upstream/unreal-skills/` | Existing physics-collision skill provenance (pre-ARC 03) |
| `kevinpbuckley/unreal-engine-skills` (`ue-physics-and-chaos`) | MIT (vendored upstream) | `upstream/unreal-skills/kevinpbuckley__unreal-engine-skills/` | Cross-check of community physics-chaos skill coverage (surveyed, not copied) |

**No upstream source or skill text copied.** Attribution recorded in `registry/skill-provenance.json`.

## SDK-internal provenance

- `crates/sdk-physics/src/budget.rs`: original Rust workload/tier estimator (documented conservative coefficients, estimates-not-measurements policy). MIT (workspace). Tests: budget fits/over, tier ordering, determinism.
- `crates/sdk-physics/src/consistency.rs`: original Rust document-level physical consistency verifier. MIT (workspace). Tests: mismatch/error/warning reporting, verdicts.
- Skill text: SDK-ORIGINAL.