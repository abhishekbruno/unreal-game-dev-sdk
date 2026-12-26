# Provenance and Licenses — Fluid Interaction Engineering

## Native knowledge

- UE 5.8.4 plugin inventory + public headers verified read-only (`Water`, `Buoyancy`, `NiagaraFluids`, `NiagaraSimCaching`). Unreal Engine EULA applies; **no engine source copied into this SDK**. API references are technical interoperability references; guidance is original.

## Research references (knowledge-informed, original adaptation)

| Repository | License | SHA / status | Use |
| --- | --- | --- | --- |
| `InteractiveComputerGraphics/SPlisHSPlasH` | MIT | `043c373094728d599f4b3999a043fe6520bae662` (ls-remote HEAD verified) | SPH/PBF solver survey: viscosity, boundary handling, neighbour search (CompactNSearch) — concept-level |
| `mushe/NiagaraFluid` | MIT | `f36c55b0383418983ca1d46067669c2b477706df` | Niagara fluid demo patterns (UE-specific, cloned) |
| `jeantimex/fluid` | MIT | `9daf3ae2add7dedc3eadcc10da5e4a44ef1b771f` | Fluid playground reference (cloned) |
| `Xiangyu-Hu/SPHinXsys` | Apache-2.0 | (metadata only) | Meshless multiphysics concepts — consult-only |
| `DualSPHysics/DualSPHysics` | GPL-3.0 | (metadata only) | **Consult-only** (copyleft); no adaptation |
| Mantaflow | NOASSERTION (mirrors) | official repo not locatable via GitHub in ARC 03 | **Excluded** — unverifiable license/maintenance |
| `yuanming-hu/taichi_mpm` | MIT | `3a680ab0fd` | Liquid MPM behaviour (shared with granular skill) |

Cloned references live in the gitignored local research vault; **no upstream source or text copied**. MIT/Apache attribution recorded here and in `registry/skill-provenance.json`.

## SDK-internal provenance

- No dedicated fluid solver kernel is shipped. Justification (Stage 08 gap analysis): native Niagara Fluids + Water plugin cover runtime fluids on GPU; offline research codes are GPL/research-grade and not adaptable; a CPU SPH/PBF kernel would duplicate native capability without a testable gameplay contract. Parameter validation reuses `physics_material_validate` and `physics_budget_estimate` (fluid particle term).
- ARC 02 hydrology kernel (`terrain_hydrology_analyze`) is reused for flow placement — no new terrain code.
- Skill text: SDK-ORIGINAL.