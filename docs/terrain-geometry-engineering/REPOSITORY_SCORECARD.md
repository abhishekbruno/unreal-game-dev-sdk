# ARC 02 repository scorecard

Scoring method (offline, deterministic): each repository was scored 0–5 on **Relevance** (terrain/geometry/architecture skill need), **License clarity** for reference use (5 = API-declared MIT/Apache-2.0/ISC with license file in clone; 2 = no license or NOASSERTION), **Maintainability/activity** (stars, archived flag, recent push), **Native fit** (can the knowledge be adapted to UE 5.8.4 Geometry Script/Landscape without dragging a heavy foreign runtime), and **Clone value** (was cloning into the gitignored vault useful for offline inspection). Maximum 25.

| Repository | License | Stars | Relevance | License | Maintainability | Native fit | Clone value | Total | Decision |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| zeux/meshoptimizer | MIT | 9636 | 5 | 5 | 5 | 5 | 5 | 25 | Cloned reference; informed mesh optimization standards |
| jpcy/xatlas | MIT | 2668 | 5 | 5 | 4 | 5 | 5 | 24 | Cloned reference; UV atlas standards and native API mapping |
| EL4CTEO/blender-skills | MIT | 7295 | 5 | 5 | 5 | 4 | 5 | 24 | Cloned reference; 28 external skills reviewed, cited as DCC analogues |
| SebLague/Hydraulic-Erosion | MIT | 1049 | 5 | 5 | 4 | 4 | 5 | 23 | Cloned reference; droplet erosion model and parameters |
| dandrino/terrain-erosion-3-ways | MIT | 968 | 5 | 5 | 4 | 4 | 5 | 23 | Cloned reference; comparative erosion approaches |
| elalish/manifold | Apache-2.0 | 2546 | 5 | 5 | 5 | 4 | 4 | 23 | Cloned reference; robust boolean/manifold concepts |
| Stoeoef/spade | Apache-2.0 | 342 | 4 | 5 | 4 | 4 | 5 | 22 | Cloned reference; Delaunay/triangulation patterns |
| mapbox/earcut | ISC | 2647 | 5 | 5 | 5 | 4 | 3 | 22 | Cloned reference; ear-clipping/polygon triangulation |
| mapbox/delaunator | ISC | 2654 | 5 | 5 | 5 | 4 | 3 | 22 | Cloned reference; fast Delaunay reference |
| rj00a/heightmap-erosion | MIT | 7 | 5 | 5 | 2 | 5 | 5 | 22 | Cloned reference; compact Rust-compatible erosion reference |
| Auburn/FastNoiseLite | MIT | 3671 | 4 | 5 | 5 | 4 | 4 | 22 | Cloned reference; noise base for terrain/facade variation |
| fakersno/perihelion | MIT | 1 | 5 | 5 | 2 | 5 | 5 | 22 | Cloned reference; SDF/voxel modeling ideas |
| HumSaw/furngen | MIT | 1 | 5 | 5 | 2 | 5 | 4 | 21 | Cloned reference; parametric furniture |
| Nyxera0x/blueprint | MIT | 557 | 5 | 5 | 4 | 3 | 4 | 21 | Cloned reference; node-graph modeling skill |
| kevinpbuckley/Vibe3D | MIT | 70 | 4 | 5 | 3 | 3 | 4 | 19 | Cloned reference; modeling skill workflow |
| AcademySoftwareFoundation/openvdb | Apache-2.0 | 3609 | 5 | 5 | 5 | 3 | 1 | 19 | Metadata only; heavyweight C++ dependency, SDF concepts consulted |
| google/draco | Apache-2.0 | 7597 | 3 | 5 | 5 | 3 | 1 | 17 | Metadata only; compression outside skill scope |
| mikedh/trimesh | MIT | 3792 | 4 | 5 | 5 | 3 | 1 | 18 | Metadata only; Python reference |
| TriAxis-Games/RealtimeMeshComponent | MIT | 1773 | 3 | 5 | 4 | 3 | 1 | 16 | Metadata only |
| Auburn/FastNoise2 | MIT | 1704 | 3 | 5 | 5 | 3 | 1 | 17 | Metadata only |
| gamedev-skills/awesome-gamedev-agent-skills | Apache-2.0 | 17717 | 3 | 5 | 5 | 2 | 1 | 16 | Metadata only (index) |
| Razaekel/noise-rs | Apache-2.0 | 1096 | 3 | 5 | 4 | 4 | 1 | 17 | Metadata only |
| RaghavAgarwal08/heightmap-terrain-lab | MIT | 0 | 3 | 5 | 1 | 3 | 1 | 13 | Metadata only |
| chetchanzq-afk/procedural-scene-kit | MIT | 1 | 3 | 5 | 1 | 2 | 1 | 12 | Metadata only |
| majidmanzarpour/blender-game-skills | MIT | 322 | 3 | 5 | 3 | 2 | 1 | 14 | Metadata only |
| CGAL/cgal | NOASSERTION | 6169 | 5 | 2 | 5 | 2 | 1 | 15 | Consult only; mixed license |
| BrunoLevy/geogram | NOASSERTION | 2599 | 4 | 2 | 4 | 2 | 1 | 13 | Consult only |
| Kitware/VTK | NOASSERTION | 3243 | 3 | 2 | 5 | 2 | 1 | 13 | Consult only |
| isl-org/Open3D | NOASSERTION | 14377 | 3 | 2 | 5 | 2 | 1 | 13 | Consult only |
| assimp/assimp | NOASSERTION | 13403 | 2 | 2 | 5 | 2 | 1 | 12 | Consult only |
| PixarAnimationStudios/OpenSubdiv | NOASSERTION | 3101 | 3 | 2 | 4 | 2 | 1 | 12 | Consult only |
| openscad/openscad | NOASSERTION | 10987 | 3 | 2 | 4 | 2 | 1 | 12 | Consult only |
| blender/blender | NOASSERTION (GPL) | 24192 | 3 | 2 | 5 | 1 | 1 | 12 | Consult only |
| georust/geo | NOASSERTION | 1979 | 3 | 2 | 5 | 3 | 1 | 14 | Metadata only |
| NVIDIAGameWorks/kaolin | Apache-2.0 | 5204 | 3 | 5 | 4 | 2 | 1 | 15 | Metadata only |
| EpicGames/unreal-engine-skills-for-claude-code-plugin | MIT | 2239 | 3 | 5 | 5 | 4 | 0 | 17 | Already catalogued upstream |
| quodsoler/unreal-engine-skills | MIT | 532 | 3 | 5 | 4 | 4 | 0 | 16 | Already catalogued upstream |
| ehartye/agent-unreal | MIT | 2 | 3 | 5 | 2 | 3 | 0 | 13 | Already catalogued upstream |
| TayHD/game-agent-skills | MIT-0 | 4 | 2 | 5 | 2 | 2 | 0 | 11 | Already catalogued upstream |
| libigl/libigl | GPL-3.0 | 5150 | 4 | 1 | 5 | 2 | 0 | 12 | Rejected for adaptation |
| wildmeshing/fTetWild | MPL-2.0 | 623 | 4 | 2 | 4 | 3 | 0 | 13 | Rejected for adaptation |
| weigert/SimpleHydrology | none | 764 | 5 | 0 | 4 | 4 | 0 | 13 | Rejected (no license) |
| anthropics/skills | none | 211457 | 2 | 0 | 5 | 1 | 0 | 8 | Rejected (no license) |
| kevinpbuckley/unreal-engine-skills | none | 155 | 2 | 0 | 2 | 3 | 0 | 7 | Rejected (no license); previously known |
| GameTechDev/ISPCTextureCompressor | MIT | 476 | 2 | 5 | 2 | 2 | 0 | 11 | Archived metadata only |

## Totals

- Repositories scored: **45**.
- Cloned reference-only into the gitignored local vault: **15** (all permissively licensed: 10 MIT, 1 MIT group with 28 skills, 1 Apache-2.0, 2 ISC, 1 MIT etc.; see [RESOURCE_ACCEPTANCE_DECISIONS.md](RESOURCE_ACCEPTANCE_DECISIONS.md) for exact rows).
- `SKILL.md` files reviewed inside clones: **30** (28 EL4CTEO, 1 Vibe3D, 1 blueprint).
- Archives added to the tracked vault: **0**. No repository code was copied into tracked files.
- Rejected for licensing: **5** (libigl GPL-3.0, fTetWild MPL-2.0, SimpleHydrology none, anthropics/skills none, kevinpbuckley/unreal-engine-skills none); all NOASSERTION repos were consult-only and not cloned.
