# ARC 02 routing verification

Router code: `crates/sdk-capabilities/src/lib.rs` (`route_native_engineering_prompt`, used by MCP `native_route_skills` and CLI `uesdk native route`). It routes natural-language prompts only to skills installed in `registry/skills-v2.json`.

## Departments wired

| Department | Example trigger terms (case-insensitive) | Selected installed skills | Capabilities surfaced |
| --- | --- | --- | --- |
| `computational_geometry` | computational geometry, mesh topology, mesh inspection/repair/cleanup, non-manifold, watertight, Euler characteristic, vertex cache, ACMR, cluster LOD, weld, decimate, simplify, mesh optimize, boolean, Delaunay, ear clipping, constrained triangulation | `ue-computational-geometry-core`, plus `ue-mesh-topology-and-uv-engineering` when topology/optimize/weld/cache/UV terms also appear, always `ue-procedural-mesh-engineering` | `geometry-mesh-inspect`, `geometry-mesh-optimize`, `geometry-uv-pack`, `native-geometry-script-authoring` |
| `procedural_mesh_construction` | procedural mesh, dynamic mesh, geometry script, procedural/parametric geometry, mesh primitive, mesh boolean, sweep/loft profile, buffer mesh, append box | `ue-procedural-mesh-engineering`, `ue-procedural-generation`, `ue-procedural-asset-generation` | `procedural-mesh-authoring`, `native-geometry-script-authoring` |
| `sdf_volumetric_modeling` | sdf, signed distance field/function, surface nets, isosurface, implicit surface, marching cubes, volumetric modeling/mesh, voxel sculpt/model/terrain, smooth union, smin, csg | `ue-sdf-volumetric-modeling`, `ue-procedural-mesh-engineering` | `geometry-sdf-mesh`, `native-geometry-script-authoring` |
| `terrain_erosion_simulation` | erosion, erode, talus, droplet, sediment, hydraulic droplet/erosion, thermal erosion, heightfield/heightmap erosion | `ue-terrain-erosion-simulation`, `ue-geological-terrain-authoring` | `terrain-erosion-simulate`, `terrain-hydrology-analyze`, `landscape-native-import` |
| `terrain_and_geology_authoring` | geolog*, strata, stratigraphy, hydrology, watershed, drainage, flow accumulation, depression filling, priority-flood, river network/basin, heightfield/heightmap, terrain, landscape sculpt/import, terrace, barrier island, cliff, geomorphic | `ue-geological-terrain-authoring`, `ue-procedural-generation` | `terrain-hydrology-analyze`, `landscape-native-import` |
| `procedural_architecture` | procedural architecture/building, building facade, facade generation/kit, building kit, parametric building, building massing, massing, modular building, storey(s), mullion, window opening, gable/hip roof, parapet, architecture generation, architectural kit, modular facade | `ue-procedural-architecture-generation`, `ue-architectural-intelligence` | `architectural-layout-design`, `geometry-architecture-generate` |
| `uv_and_topology_engineering` | uv atlas, uv pack, uv layout, uv unwrap, uv island/channel/seam/mapping/coordinate, lightmap uv, texel density, texture atlas pack | `ue-mesh-topology-and-uv-engineering`, `ue-computational-geometry-core` | `geometry-mesh-inspect`, `geometry-mesh-optimize`, `geometry-uv-pack` |

Each geometry/UV/SDF department adds an execution note explaining the kernel → native Unreal handoff (e.g. pack UVs offline, then bake final UVs with Geometry Script before creating the asset).

## Defect found and fixed during verification

The existing shader/GPU department triggered on `lower.contains("water")`. ARC 02 prompts containing **"watertight"** or **"watershed"** therefore wrongly routed to `shader_and_gpu_compute` (and injected shader/GPU skills into mesh/terrain routes). The check was replaced with a token-boundary match (`water`, `underwater`, `waterfall` as whole words), preserving genuine water/shader prompts while eliminating the substring false positives. Covered by `watertight_and_watershed_do_not_trigger_shader_department` in `crates/sdk-capabilities/src/lib.rs`.

## Verified routing results (offline CLI, `uesdk native route`)

| Prompt | Matched departments | Selected skills | Matching capabilities |
| --- | --- | --- | --- |
| "Inspect this watertight mesh for non-manifold edges and optimize vertex cache order" | `computational_geometry` | `ue-computational-geometry-core`, `ue-mesh-topology-and-uv-engineering`, `ue-procedural-mesh-engineering` | `geometry-mesh-inspect`, `geometry-mesh-optimize`, `geometry-uv-pack`, `native-geometry-script-authoring` |
| "Pack lightmap UV islands into a UV atlas with texel density padding" | `uv_and_topology_engineering` | `ue-computational-geometry-core`, `ue-mesh-topology-and-uv-engineering` | `geometry-mesh-inspect`, `geometry-mesh-optimize`, `geometry-uv-pack` |
| "Build a procedural furniture ornament with Geometry Script primitives and bevels" | `procedural_mesh_construction` | `ue-procedural-asset-generation`, `ue-procedural-generation`, `ue-procedural-mesh-engineering` | `procedural-mesh-authoring`, `native-geometry-script-authoring` |
| "Model a smooth union SDF of a vase and extract an isosurface mesh" | `sdf_volumetric_modeling` | `ue-procedural-mesh-engineering`, `ue-sdf-volumetric-modeling` | `geometry-sdf-mesh`, `native-geometry-script-authoring` |
| "Simulate hydraulic erosion on a heightmap with thermal talus relaxation" | `terrain_erosion_simulation`, `terrain_and_geology_authoring` | `ue-geological-terrain-authoring`, `ue-procedural-generation`, `ue-terrain-erosion-simulation` | `terrain-erosion-simulate`, `terrain-hydrology-analyze`, `landscape-native-import` |
| "Author a geological landscape with strata, hydrology and watershed drainage" | `terrain_and_geology_authoring` | `ue-geological-terrain-authoring`, `ue-procedural-generation` | `terrain-hydrology-analyze`, `landscape-native-import` |
| "Generate a procedural architecture building facade with storeys, mullions and gable roof" | `procedural_architecture` | `ue-architectural-intelligence`, `ue-procedural-architecture-generation` | `architectural-layout-design`, `geometry-architecture-generate` |

## Automated routing tests

- Rust unit tests (in `crates/sdk-capabilities/src/lib.rs`): `arc02_departments_route_to_installed_specialist_skills` (7 prompts; asserts department, expected specialist skill, and that every selected skill is installed) and `watertight_and_watershed_do_not_trigger_shader_department` (2 negative prompts + 1 positive water/shader prompt).
- Python release-binary test (`tests/test_terrain_geometry_engineering.py::test_router_activates_arc02_skills_via_release_binary`): repeats the 7 prompts against `target/release/uesdk.exe --sdk-root <repo> native route`, asserts selected skills ⊆ registry skills and the water false-positive fix.
- Existing skills and exact route assertions in `crates/sdk-cli/tests/integration_tests.rs` and `tests/test_epic_native_engineering.py` remain in place and pass.
- Cross-skill coordination names were checked against the installed registry: the previously stale `ue-landscape-and-foliage` references were removed from the top-level orchestrator skill and replaced by `ue-procedural-generation` and the new terrain specialists.

Routing accuracy on the 7 representative ARC 02 prompts: **7/7 expected department + specialist skill matches**; **0/2** watertight/watershed prompts wrongly matched shader/GPU after the fix.
