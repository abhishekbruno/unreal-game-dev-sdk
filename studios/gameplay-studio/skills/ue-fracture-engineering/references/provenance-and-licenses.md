# Provenance and Licenses — Fracture Engineering

## Native knowledge

- UE 5.8.4 plugin/module inventory and headers inspected read-only at the local engine install (`GeometryCollectionPlugin`, `GeometryDataflow`, `Voronoi`, `PlanarCutPlugin`, `MeshModelingToolsetExp`, `TetMeshing`). Unreal Engine EULA applies; **no engine source copied into this SDK**. API references are technical interoperability references; guidance is original.

## Research references (knowledge-informed, original adaptation)

| Repository | License | SHA (cloned) | Use |
| --- | --- | --- | --- |
| `kchernev/breakable.js` | MIT | `75012e8917bbea0cf9ba4881da475934488afd2d` | Distance-graded Voronoi cells, grain-directed wood splits, glass shatter vs metal bend behaviour, dormant structure activation, rubble shrink-first policy |
| `LaMitaOne/Yutani-Voronoi-Destruction-Engine` | MIT | `2d2342e7a9329c06126112c5391ada9704164855` | Voronoi destruction pipeline structure |
| `robertvaradan/voronoishatter` | MIT | `cfce8cfbd4` | Voronoi shatter technique reference |
| `nayrrod/voronoi-fracture` | MIT | `96f04875fba012b23257ac3885013378230c679d` | Voronoi fracture reference |
| `sinanata/unity-mesh-fracture` | MIT | (search metadata only) | Mesh fracture pattern survey (Unity context, concept-level) |

Cloned into the gitignored local research vault; **no upstream source or text copied**. MIT attribution recorded here and in `registry/skill-provenance.json`.

## Consult-only / rejected

- `chr1shr/voro` (Voro++ mirror, NOASSERTION license): excluded — license not verifiable.
- NVIDIA Blast: no public repository located; superseded natively by Chaos Destruction + Voronoi module in 5.8.
- ARC 02 geometry kernel (`crates/sdk-geometry`): SDF/CSG and mesh tools inform implicit-source fracture volumes (cross-reference `ue-sdf-volumetric-modeling`).

## SDK-internal provenance

- `crates/sdk-physics/src/fracture.rs`: original Rust (strain field from impacts, bond failure, support-connectivity cascade, debris statistics). MIT (workspace). Tests: `crates/sdk-physics/tests/physics.rs` (impact cascade, surviving wall, determinism).
- Skill text: SDK-ORIGINAL.