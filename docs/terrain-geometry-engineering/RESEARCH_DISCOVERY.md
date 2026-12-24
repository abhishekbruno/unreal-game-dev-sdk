# ARC 02 research discovery

Date: 2026-12-24. Scope: terrain, procedural geometry, architecture/furniture/ornament detail, topology/UVs and optimization for the existing Antigravity Unreal Game Development SDK skill library. No product application or new runtime architecture was created; the deliverable is the specialist skill library plus consistent capability wiring.

## Method and access limits

- `websearch` was unavailable during this ARC (HTTP 402 payment required). Discovery therefore used GitHub REST search via `api.github.com`, `raw.githubusercontent.com`, `git ls-remote`, and shallow `git clone` into the gitignored local vault at `.local/resource-vault/extracted/arc02-research/`.
- 17 search queries were executed; 45 unique repositories were scored. The raw GitHub metadata snapshot, licenses and HEAD SHAs are kept in the gitignored manifest `.local/resource-vault/manifests/arc02-terrain-research.json`. No raw archive was added to the tracked vault (`terrain_geometry_additions = 0`).
- Local engine headers for Unreal Engine 5.8.4 were inspected read-only to verify native API signatures before they were cited in skills. No engine source was copied into the repository.
- Existing skills were before touching: 173 skills / 276 capabilities. The discovery specifically searched for knowledge absent from the existing library, not replacements for existing skills.

## Search queries (17) and result counts

| Query | Rows |
| --- | ---: |
| unreal engine terrain erosion procedural | 1 |
| procedural terrain generation erosion heightmap | 5 |
| procedural architecture generator building grammar | 0 |
| claude skills blender 3d | 8 |
| agent skills procedural modeling | 8 |
| unreal engine agent skills SKILL.md | 2 |
| dual contouring voxel terrain meshing | 1 |
| procedural furniture generator | 5 |
| OpenMesh in:name | 5 |
| procedural building generation architecture | 8 |
| shape grammar procedural modeling | 3 |
| terrain erosion rust | 8 |
| signed distance field meshing | 8 |
| procedural hard surface blender skill | 2 |
| unreal engine pcg procedural | 8 |
| mesh repair manifold library | 2 |
| procedural architecture generator python | 8 |

## Repositories discovered (45)

| Repository | License (GitHub API) | HEAD SHA | Stars | Decision |
| --- | --- | --- | ---: | --- |
| CGAL/cgal | NOASSERTION (Other) | `6884afb24ac5` | 6169 | consult only; mixed license |
| libigl/libigl | GPL-3.0 | `6ef11ac680bb` | 5150 | rejected for adaptation (copyleft) |
| AcademySoftwareFoundation/openvdb | Apache-2.0 | `d59cb0cbb4cc` | 3609 | scored; not cloned (large C++/TBB dependency) |
| zeux/meshoptimizer | MIT | `67a14bf48459` | 9636 | cloned reference |
| elalish/manifold | Apache-2.0 | `48cd5251f7b7` | 2546 | cloned reference |
| mapbox/earcut | ISC | `90f0e7632966` | 2647 | cloned reference |
| mapbox/delaunator | ISC | `282a39ad4b10` | 2654 | cloned reference |
| google/draco | Apache-2.0 | `d6c1acf366a9` | 7597 | metadata only (compression out of scope) |
| BrunoLevy/geogram | NOASSERTION (Other) | `1be32a4f0421` | 2599 | consult only |
| mikedh/trimesh | MIT | `87548dfe8c31` | 3792 | metadata only (Python reference) |
| Kitware/VTK | NOASSERTION (Other) | `59725294dcd6` | 3243 | consult only |
| isl-org/Open3D | NOASSERTION (Other) | `d40a92d1f063` | 14377 | consult only |
| Auburn/FastNoiseLite | MIT | `785f37a9ad76` | 3671 | cloned reference |
| Auburn/FastNoise2 | MIT | `c35d6041ce7e` | 1704 | metadata only |
| jpcy/xatlas | MIT | `f700c7790aaa` | 2668 | cloned reference |
| PixarAnimationStudios/OpenSubdiv | NOASSERTION (Other) | `86b1a462e50e` | 3101 | consult only |
| wildmeshing/fTetWild | MPL-2.0 | `8118f810478e` | 623 | rejected for adaptation (file copyleft) |
| assimp/assimp | NOASSERTION (Other) | `b4af70c194cb` | 13403 | consult only |
| openscad/openscad | NOASSERTION (Other) | `b668247d849a` | 10987 | consult only |
| blender/blender | NOASSERTION (GPL) | `fd544825489a` | 24192 | consult only; GPL application |
| SebLague/Hydraulic-Erosion | MIT | `f245576d2049` | 1049 | cloned reference |
| dandrino/terrain-erosion-3-ways | MIT | `58cdebf74bf9` | 968 | cloned reference |
| weigert/SimpleHydrology | none declared | `2709726934f0` | 764 | rejected (no license) |
| EpicGames/unreal-engine-skills-for-claude-code-plugin | MIT | `0e27bde2b55c` | 2239 | already catalogued upstream |
| quodsoler/unreal-engine-skills | MIT | `f3742d7b6886` | 532 | already catalogued upstream |
| kevinpbuckley/unreal-engine-skills | none declared | `acb94992f1a1` | 155 | rejected (no license); already known |
| ehartye/agent-unreal | MIT | `f6c72f868a40` | 2 | already catalogued upstream |
| TayHD/game-agent-skills | MIT-0 | `646bdca02bb5` | 4 | already catalogued upstream |
| gamedev-skills/awesome-gamedev-agent-skills | Apache-2.0 | `2edd54a2af72` | 17717 | metadata only (index) |
| majidmanzarpour/blender-game-skills | MIT | `f5a1a73aad4a` | 322 | metadata only |
| anthropics/skills | none declared | `719bc4d77075` | 211457 | rejected (no license) |
| EL4CTEO/blender-skills | MIT | `04fbfe6f4e93` | 7295 | cloned reference (28 `SKILL.md`) |
| kevinpbuckley/Vibe3D | MIT | `dd13108a9dde` | 70 | cloned reference (1 `SKILL.md`) |
| Nyxera0x/blueprint | MIT | `2d3463e42de9` | 557 | cloned reference (1 `SKILL.md`) |
| rj00a/heightmap-erosion | MIT | `399637f4c60e` | 7 | cloned reference |
| fakersno/perihelion | MIT | `669e945b7c34` | 1 | cloned reference |
| HumSaw/furngen | MIT | `f3d36266aa69` | 1 | cloned reference |
| RaghavAgarwal08/heightmap-terrain-lab | MIT | `6b41f279d6fd` | 0 | metadata only |
| chetchanzq-afk/procedural-scene-kit | MIT | `c01a8fe39c09` | 1 | metadata only |
| Stoeoef/spade | Apache-2.0 | `c8befc96bbbc` | 342 | cloned reference |
| georust/geo | NOASSERTION (Other) | `7ef0932b858a` | 1979 | metadata only |
| Razaekel/noise-rs | Apache-2.0 | `77de33887620` | 1096 | metadata only |
| TriAxis-Games/RealtimeMeshComponent | MIT | `0ff4ff18f66a` | 1773 | metadata only |
| GameTechDev/ISPCTextureCompressor | MIT (archived) | `79ddbc90334f` | 476 | metadata only (texture compression) |
| NVIDIAGameWorks/kaolin | Apache-2.0 | `b33860637c89` | 5204 | metadata only (Python geometry ML) |

## External agent skills discovered inside cloned repositories

- `EL4CTEO/blender-skills` (MIT, 28 `SKILL.md`): `blender-geometry-nodes`, `blender-hardsurface-modeling`, `blender-retopology-uv`, `blender-environment-kits`, `blender-sculpting`, `blender-game-optimization`, `blender-material-baking` concepts (`blender-texture-baking`), `blender-procedural-materials` context (`blender-pbr-materials`), plus unrelated animation, rigging, compositing, splat, weather, video and rendering skills.
- `kevinpbuckley/Vibe3D` (MIT, 1 `SKILL.md` under `Content/Skills/modeling`): drive-based modeling workflow.
- `Nyxera0x/blueprint` (MIT, 1 `SKILL.md`): node-graph procedural modeling and geometry exploration.
- Total discovered in clones: **30 `SKILL.md` files**, of which only the modeling/geometry/retopology subset was relevant.

## Algorithms and knowledge extracted (high level)

| Domain | What was learned | Where adapted |
| --- | --- | --- |
| Deterministic mesh inspection | Connected components, directed-edge manifold checks, orientation consistency, Euler characteristic, degenerate and duplicate triangle detection, signed volume | `ue-computational-geometry-core` and `crates/sdk-geometry/src/mesh.rs` |
| Mesh optimization | Epsilon welding, vertex-cache FIFO simulation / ACMR reasoning, cluster-LOD simplification for blockout and pre-pass use | `ue-computational-geometry-core` |
| UV/topology | Shelf packing, 90-degree island rotation, padding, power-of-two atlases, lightmap UV channel and texel-density guidance, native XAtlas/box-projection APIs | `ue-mesh-topology-and-uv-engineering` |
| Procedural hard-surface detail | Modifier/modifier-stack ordering, bevel width/smooth-angle discipline, normals, non-destructive detail passes, furniture/ornament scale conventions | `ue-procedural-mesh-engineering` |
| SDF modeling | Signed-distance primitives, min/max CSG, Surface Nets extraction on a voxel grid, contour ambiguity boundary | `ue-sdf-volumetric-modeling` |
| Erosion simulation | Droplet-based hydraulic erosion (inertia, capacity, deposition/erosion), thermal talus relaxation with angle of repose, parameter tuning, deterministic fingerprints | `ue-terrain-erosion-simulation` |
| Geology and hydrology | Priority-flood depression filling, D8 steepest-descent flow accumulation, drainage basins and river thresholds, strata and slope-based material masks | `ue-geological-terrain-authoring` |
| Procedural architecture | Parametric building massing, storeys/bays, window opening rows, mullions, gable/hip roofs, facade kits and detail handoff | `ue-procedural-architecture-generation` |
| Native Unreal boundary | Geometry Script buffer/primitives/booleans/bevels/UV/simplify/asset-save APIs; Landscape import/layer/spline APIs; PCG component APIs; Water plugin location; Landscape erosion editor tools | The 7 new skills and 18 existing skills |

## Explicit non-goals

- No upstream source code, raw skill text or restricted engine source was copied into the SDK. All new specialist skills are original SDK-ORIGINAL guidance with verified native API signatures and deterministic Rust algorithms.
- No paid API, paid asset service or cloud dependency was used (`₹0`).
- No live Unreal Editor certification is claimed (see [LIMITATIONS.md](LIMITATIONS.md)).
