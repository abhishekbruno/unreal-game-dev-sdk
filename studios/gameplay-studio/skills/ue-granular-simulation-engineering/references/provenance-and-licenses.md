# Provenance and Licenses — Granular and Surface Deformation Engineering

## Native knowledge

- UE 5.8.4 plugin/module inventory verified read-only (`NiagaraFluids` content-driven structure, `NiagaraSimCaching`, `MeshModelingToolsetExp`, Landscape height APIs from ARC 02 verification, Water plugin). Unreal Engine EULA applies; **no engine source copied into this SDK**.

## Research references (knowledge-informed, original adaptation)

| Repository | License | SHA (cloned) | Use |
| --- | --- | --- | --- |
| `yuanming-hu/taichi_mpm` | MIT | `3a680ab0fd` (MIT-style permissive license file verified) | MLS-MPM sand/snow/liquid parameter intuition, stamp/rim/slump behaviour |
| `penn-graphics-research/ziran2019` | MIT | `35742ac3ab1ae42cf2bbe8761fd7c8e630a638c4` | Unified sand/snow/water/mud MPM with hardening/softening — compaction/yield-stress concepts |
| `cb-geo/mpm` | NOASSERTION | (not cloned) | **Excluded** — license not verifiable |
| `geomechanics/mpm` | NOASSERTION | (not cloned) | **Excluded** — license not verifiable |
| `projectchrono/chrono` | BSD-3 | (metadata only) | Chrono granular/DEM concepts (angle of repose, contact models) — consult-only, too heavy to adapt |

Cloned references live in the gitignored local research vault; **no upstream source or text copied**. MIT attribution recorded here and in `registry/skill-provenance.json`.

## Consult-only / rejected

- `DualSPHysics` (GPL-3.0): copyleft — consult-only.
- `Mantaflow`: mirrors found with NOASSERTION license; official repo not locatable via GitHub during ARC 03 — excluded (unverifiable license/maintenance).
- MuJoCo/Genesis/Newton: robotics/multiphysics platforms — concept consultation only; no adaptation.

## SDK-internal provenance

- No dedicated granular kernel capability is shipped. Justification (Stage 08 gap analysis): native Niagara + material displacement covers interactive runtime; ARC 02 erosion kernel (`crates/sdk-geometry/src/terrain.rs`) covers bulk heightfield change; a CPU MPM/DEM kernel would duplicate native GPU particles without a testable gameplay contract. Parameter validation reuses `physics_material_validate` (granular classes) and `physics_budget_estimate`.
- Skill text: SDK-ORIGINAL.