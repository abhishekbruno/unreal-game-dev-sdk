# ARC 02 resource acceptance decisions

Location of all downloads/clones: gitignored `.local/resource-vault/extracted/arc02-research/`. Raw metadata snapshot: `.local/resource-vault/manifests/arc02-terrain-research.json`. Tracked vault additions: **0** (`SDK RESOURCE VAULT/vault-manifest.json` → `resource_inventory.terrain_geometry_additions = 0`). Registry records: `registry/skill-provenance.json` (45 ARC 02 rows) and `registry/upstream-sources.json` (`terrain_geometry_reference` entries + summary).

## Accepted — cloned reference-only (15)

All 15 were shallow-cloned for offline inspection; each clone's `git rev-parse HEAD` matched the API `head_sha`, and a license file was read in the clone. They are used as **knowledge references only**; no source code or skill text was copied.

| Repository | HEAD SHA | License file in clone | Used for |
| --- | --- | --- | --- |
| SebLague/Hydraulic-Erosion | `f245576d204978e3186f41c8abbd75c326c6857e` | `LICENSE` (MIT) | Hydraulic droplet erosion tuning and map-droplet guidance |
| dandrino/terrain-erosion-3-ways | `58cdebf74bf9b0b08de61187fbd0ecebd4bb2386` | `LICENSE.txt` (MIT) | Comparative erosion models and parameters |
| rj00a/heightmap-erosion | `399637f4c60edc2c287ce21212914aa38cc18285` | `LICENSE` (MIT) | Compact deterministic heightfield erosion reference |
| elalish/manifold | `48cd5251f7b718e847e5adbf19a284b8f815d1c5` | `LICENSE` (Apache-2.0) | Manifold/boolean robustness and mesh validity concepts |
| zeux/meshoptimizer | `67a14bf4845963b35b67f857234ab3baf62260d9` | `LICENSE` (MIT) | Vertex-cache/ACMR, cluster simplification concepts |
| jpcy/xatlas | `f700c7790aaa030e794b52ba7791a05c085faf0c` | `LICENSE` (MIT) | UV atlas/lightmap charting context |
| mapbox/earcut | `90f0e763296627bc61213999a7595b5ee0492144` | `LICENSE` (ISC) | Ear-clipping polygon triangulation concept |
| mapbox/delaunator | `282a39ad4b10d863782c7bd072215c3d273b3873` | `LICENSE` (ISC) | Fast Delaunay triangulation concept |
| Stoeoef/spade | `c8befc96bbbc1898a89cb19f9f3104a848936374` | `LICENSE` (Apache-2.0) | Constrained Delaunay patterns |
| Auburn/FastNoiseLite | `785f37a9ad76e283586a379675085f2063ae03f7` | `LICENSE` (MIT) | Deterministic noise for terrain/facade variation |
| fakersno/perihelion | `669e945b7c34015050d31d442da9ef65a43b5228` | `LICENSE` (MIT) | SDF/voxel modeling concepts |
| HumSaw/furngen | `f3d36266aa692d913a18274cb9c0468b83c2b499` | `LICENSE` (MIT) | Parametric furniture dimensions and structure |
| EL4CTEO/blender-skills | `04fbfe6f4e93a9c9df623144e4ba64e43645a58b` | `LICENSE` (MIT) | 28 external skill structures; DCC analogue conventions |
| kevinpbuckley/Vibe3D | `dd13108a9ddee3834f07982812fd4bc09f82950a` | `LICENSE` (MIT) | Modeling skill workflow |
| Nyxera0x/blueprint | `2d3463e42de902bef64157fdfb0dc1d09790b740` | `LICENSE` (MIT) | Node-graph procedural geometry skill workflow |

## Researched metadata-only — permissive, not cloned (16)

These appeared in search queries and were scored from GitHub API metadata. They were not cloned because a cloned permissive reference already covered the needed concept, or the project is out of scope (compression, Python geometry ML, archive mirrors, previously catalogued Epic repos).

- `AcademySoftwareFoundation/openvdb` (Apache-2.0) — SDF/volume concepts consulted; C++/TBB runtime not adopted.
- `google/draco` (Apache-2.0) — mesh compression; out of scope.
- `mikedh/trimesh` (MIT) — Python geometry reference.
- `TriAxis-Games/RealtimeMeshComponent` (MIT) — UE runtime mesh concept.
- `Auburn/FastNoise2` (MIT) — noise library alternative.
- `Razaekel/noise-rs` (Apache-2.0) — Rust noise reference.
- `NVIDIAGameWorks/kaolin` (Apache-2.0) — Python geometry/ML toolkit.
- `GameTechDev/ISPCTextureCompressor` (MIT, archived) — texture compression; out of scope.
- `gamedev-skills/awesome-gamedev-agent-skills` (Apache-2.0) — skill index.
- `majidmanzarpour/blender-game-skills` (MIT) — Blender game skills index.
- `RaghavAgarwal08/heightmap-terrain-lab` (MIT) — small terrain lab.
- `chetchanzq-afk/procedural-scene-kit` (MIT) — Three.js procedural scenes.
- `EpicGames/unreal-engine-skills-for-claude-code-plugin` (MIT) — already catalogued upstream.
- `quodsoler/unreal-engine-skills` (MIT) — already catalogued upstream.
- `ehartye/agent-unreal` (MIT) — already catalogued upstream.
- `TayHD/game-agent-skills` (MIT-0) — already catalogued upstream.

## Consult-only — NOASSERTION / mixed or copyleft licensing (9)

Cloned: **no**. No code or text adapted. Consulted only to validate that our original algorithms are mainstream and to document boundaries.

- `CGAL/cgal` — NOASSERTION (Other); mixed GPL/LGPL components.
- `BrunoLevy/geogram` — NOASSERTION (Other).
- `Kitware/VTK` — NOASSERTION (Other).
- `isl-org/Open3D` — NOASSERTION (Other).
- `PixarAnimationStudios/OpenSubdiv` — NOASSERTION (Other).
- `assimp/assimp` — NOASSERTION (Other).
- `openscad/openscad` — NOASSERTION (Other).
- `blender/blender` — NOASSERTION (GPL application; no code copied).
- `georust/geo` — NOASSERTION (Other).

Counts reconcile: 15 cloned + 16 metadata-only permissive + 9 consult-only + 5 rejected = 45.

## Rejected (5)

| Repository | Reason | Recorded disposition |
| --- | --- | --- |
| weigert/SimpleHydrology | No license file or API license declared | `REJECTED_TERRAIN_RESEARCH_RESTRICTED` in `registry/skill-provenance.json`; not cloned |
| libigl/libigl | GPL-3.0 copyleft | `REJECTED_TERRAIN_RESEARCH_RESTRICTED` |
| wildmeshing/fTetWild | MPL-2.0 file-level copyleft | `REJECTED_TERRAIN_RESEARCH_RESTRICTED` |
| anthropics/skills | No license declared | `REJECTED_TERRAIN_RESEARCH_RESTRICTED` |
| kevinpbuckley/unreal-engine-skills | No license declared; previously known upstream | `REJECTED_TERRAIN_RESEARCH_RESTRICTED` |

## Existing SDK skills that overlapped

`ue-procedural-generation`, `ue-procedural-asset-generation`, `ue-architectural-intelligence`, `ue-asset-detailing`, `ue-hard-surface-modeling`, `ue-environment-realism`, `ue-surface-imperfections`, `ue-structural-detailing`, `ue-structural-engineering`, `ue-environment-storytelling`, `ue-world-level-streaming`, `blender-geometry-nodes`, `blender-retopology`, `blender-hard-surface`, `ue-asset-import-validation`, `ue-shader-engineering`, `ue-compute-shaders`, `ue-native-source-intelligence` were extended with ARC 02 coordination sections rather than duplicated. The stale upstream names `blender-hardsurface-modeling`, `blender-retopology-uv` and `blender-environment-kits` remain only in provenance/reference tables where they identify external sources; SDK routes use the real SDK skill names (`blender-hard-surface`, `blender-retopology`, `blender-geometry-nodes`).
