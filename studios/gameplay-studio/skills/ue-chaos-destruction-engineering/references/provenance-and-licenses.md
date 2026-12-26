# Provenance and Licenses — Chaos Destruction Engineering

## Native knowledge

- Unreal Engine 5.8.4 headers inspected read-only at the local engine install (`GeometryCollectionEngine`, `ChaosSolverEngine`, `Chaos`, `FieldSystemEngine`, `Voronoi`, plugin descriptors). Engine source is governed by the Unreal Engine EULA; **no engine source text is copied into this SDK**. API names/signatures are technical references for interoperability, which the EULA and Epic's documentation practices permit; implementation guidance is original.

## Research references (knowledge-informed, original adaptation)

| Repository | License | SHA (cloned) | Use |
| --- | --- | --- | --- |
| `kchernev/breakable.js` | MIT | `75012e8917bbea0cf9ba4881da475934488afd2d` | Support-tracing collapse, distance-graded Voronoi cells, dormant structures, rubble budget shrink-first policy |
| `LaMitaOne/Yutani-Voronoi-Destruction-Engine` | MIT | `2d2342e7a9329c06126112c5391ada9704164855` | Voronoi destruction pipeline patterns |
| `robertvaradan/voronoishatter` | MIT | `cfce8cfbd4` | Voronoi shatter reference |
| `nayrrod/voronoi-fracture` | MIT | `96f04875fba012b23257ac3885013378230c679d` | Voronoi fracture reference |
| `quodsoler/unreal-engine-skills` | MIT | vendored in `upstream/unreal-skills/` | Existing `ue-physics-collision` provenance (pre-ARC 03) |

All referenced repositories were cloned into the gitignored local research vault; **no upstream source or skill text was copied** into this SDK. Adapted knowledge is restated as original engineering guidance. MIT licenses permit derivative use with attribution; attribution is recorded here and in `registry/skill-provenance.json`.

## Rejected / consult-only sources

- `chr1shr/voro` (Voro++ mirror), `cb-geo/mpm`, `geomechanics/mpm`: license not asserted (NOASSERTION) — excluded from adaptation.
- `DualSPHysics` (GPL-3.0), `SOFA` (LGPL-2.1), ODE mirrors (LGPL-2.1): copyleft — consult-only, no code/text adaptation.
- `NVIDIA Blast`: no public GitHub repository located during ARC 03 discovery; superseded by native Chaos Destruction in UE 5.8 regardless.

## SDK-internal provenance

- `crates/sdk-physics` (fracture cascade, structure analysis, budgets): original Rust, MIT (workspace license), tested in `crates/sdk-physics/tests/physics.rs`.
- Skill text: SDK-ORIGINAL, informed by the references above and by verified local UE 5.8.4 headers.