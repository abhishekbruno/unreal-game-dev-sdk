# ARC 02 capability integration matrix

Capabilities: **276 → 285** (+9). Seven `NATIVE_RUST` capabilities (`RUST_NATIVE`, `OFFLINE_VERIFIED`) wrap the new pure-Rust kernel `crates/sdk-geometry` through seven `sdk-mcp` tools; two `KNOWLEDGE_ONLY` capabilities (`UNREAL_CPP`) cover native asset creation and Landscape import guidance. Machine-readable copy: [`capability-matrix.json`](capability-matrix.json); registry: `registry/capabilities-v2.json`.

## New capabilities

| Capability ID | Status | Route | Primary skill | MCP tool(s) | Verification level | Maturity |
| --- | --- | --- | --- | --- | --- | --- |
| `geometry-mesh-inspect` | `NATIVE_RUST` | `RUST_NATIVE` | `ue-computational-geometry-core` | `geometry_mesh_inspect` | `OFFLINE_VERIFIED` | L4 offline component verified; not L5 |
| `geometry-mesh-optimize` | `NATIVE_RUST` | `RUST_NATIVE` | `ue-computational-geometry-core` | `geometry_mesh_optimize` | `OFFLINE_VERIFIED` | L4 offline component verified; not L5 |
| `geometry-uv-pack` | `NATIVE_RUST` | `RUST_NATIVE` | `ue-mesh-topology-and-uv-engineering` | `geometry_uv_pack` | `OFFLINE_VERIFIED` | L4 offline component verified; not L5 |
| `geometry-sdf-mesh` | `NATIVE_RUST` | `RUST_NATIVE` | `ue-sdf-volumetric-modeling` | `geometry_sdf_mesh` | `OFFLINE_VERIFIED` | L4 offline component verified; not L5 |
| `terrain-erosion-simulate` | `NATIVE_RUST` | `RUST_NATIVE` | `ue-terrain-erosion-simulation` | `terrain_erosion_simulate` | `OFFLINE_VERIFIED` | L4 offline component verified; not L5 |
| `terrain-hydrology-analyze` | `NATIVE_RUST` | `RUST_NATIVE` | `ue-geological-terrain-authoring` | `terrain_hydrology_analyze` | `OFFLINE_VERIFIED` | L4 offline component verified; not L5 |
| `geometry-architecture-generate` | `NATIVE_RUST` | `RUST_NATIVE` | `ue-procedural-architecture-generation` | `geometry_architecture_generate` | `OFFLINE_VERIFIED` | L4 offline component verified; not L5 |
| `native-geometry-script-authoring` | `KNOWLEDGE_ONLY` | `UNREAL_CPP` | `ue-procedural-mesh-engineering` | none | — | L2 actionable native guidance; not L5 |
| `landscape-native-import` | `KNOWLEDGE_ONLY` | `UNREAL_CPP` | `ue-geological-terrain-authoring` | none | — | L2 actionable native guidance; not L5 |

All nine are `studio: world-studio`, priority `HIGH`, permissions `read_only` (native filesystem writes require a separate operator-approved UE project workflow). The seven native capabilities declare `dependencies: ["sdk-core", "sdk-geometry", "sdk-mcp"]` and `test_evidence: ["docs/terrain-geometry-engineering/GEOMETRY_VERIFICATION.md", "crates/sdk-geometry/tests/geometry.rs"]`. Knowledge-only capabilities declare `supported_unreal_versions: ["5.8.4"]` and `dependencies: ["ue-procedural-mesh-engineering"]` / `["ue-geological-terrain-authoring"]`.

## Kernel tools, schemas and input contracts

Each MCP tool accepts `{"document": "<JSON string>"}` (≤4 MiB, decoded and schema-validated) and returns a structured deterministic report; all seven are registered in `crates/sdk-mcp/src/lib.rs` and exercised by `crates/sdk-cli/tests/integration_tests.rs`.

| MCP tool | Request (document JSON) | Core output | Principal limits |
| --- | --- | --- | --- |
| `geometry_mesh_inspect` | Mesh vertices + triangles | Closed/manifold/orientation report, components, Euler characteristic, boundary edges, degenerate/duplicate faces, signed volume | ≤120,000 vertices, ≤240,000 triangles; finite coordinates |
| `geometry_mesh_optimize` | Mesh + weld epsilon, cache size, simplify ratio | Before/after inspection, welded/reordered/simplified mesh | Mesh limits; cache size 4..=128; ratio in (0,1) |
| `geometry_uv_pack` | Rectangular islands + padding/rotation/pow2/min atlas size | Atlas width/height, placements (x, y, width, height, rotated), fill ratio | 1..=4096 islands; padding 0..=0.25; min atlas size in (0,65536]; island dims ≤65536 |
| `geometry_sdf_mesh` | SDF CSG graph + bounds + resolution + iso | Extraction report with mesh, closedness/manifold diagnostics, volume | Resolution 4..=96 per axis; ≤128 nodes; depth ≤12; CSG children 1..=64 |
| `terrain_erosion_simulate` | Kind `hydraulic` or `thermal` + heightfield params | Eroded heights, stats, deterministic SHA-256 fingerprint | Width/height 2..=257 (≤66,049 cells); hydraulic droplets 1..=100,000, droplets×lifetime ≤2,000,000, radius 1..=8, lifetime 4..=128; thermal iterations 1..=200 and cells×iterations×8 ≤20,000,000 |
| `terrain_hydrology_analyze` | Heightfield + optional accumulation, top_k, river threshold | Filled heights, D8 flow accumulation, river cells, top accumulation hotspots, SHA-256 fingerprint | Width/height 2..=257; top_k 0..=64 |
| `geometry_architecture_generate` | `BuildingSpec`: dimensions, storeys, bays, wall, plinth, windows/mullions, roof | Mesh, component shells, inspection diagnostics, stats | Width/depth 1..=200 m; storeys 1..=40; storey height 2..=8 m; plinth 0..=3 m; wall 0.05..=0.6 m; bays 0..=24 (auto 0); storeys × perimeter bays ≤2400; mullions ≤4; roof rise 0.2..=25 m where applicable |

## Native-vs-Rust boundary

| Concern | Rust kernel (`sdk-geometry`, L3/L4) | Native Unreal (L2 guidance; L5 not certified) |
| --- | --- | --- |
| Authoring triangle data | Generates/optimizes/inspects bounded triangle arrays in JSON | `UDynamicMesh` via Geometry Script buffers/primitives, Native Modeling Tools, Blueprints |
| Result persistence | Never writes files; JSON response only | Operator-approved C++/editor scripting creates and saves `.uasset` StaticMesh (e.g. `CreateNewStaticMeshAssetFromMeshLODs`) |
| UVs | Packs supplied island rectangles; no seam cutting | `AutoGenerateXAtlasMeshUVs`, `SetMeshUVsFromBoxProjection`, Lightmap UV channel setup |
| Booleans/bevels | SDF hard CSG only; mesh optimize does not boolean | Geometry Script mesh boolean, `ApplyMeshBevelSelection`, `ApplyMeshSolidify`, `ApplyMeshMorphology` |
| Terrain | Bounded 257×257 heightfield erosion/hydrology; 16-bit PNG export script | `ALandscapeProxy::Import`, Landscape material layers, splines, PCG, Water plugin, Landscape erosion editor tools |
| Architecture | Parametric massing/facade shells in metres | Geometry Script detail pass, modular kits, Nanite/LOD/collision, material slots |
| Determinism | Rust tests + SHA-256 heightfield fingerprints + deterministic ordering | Unreal-side behavior depends on editor/asset state; requires live fixture verification |

## Component verification wiring

- `crates/sdk-geometry/Cargo.toml` added to workspace; dependencies restricted to `serde`, `serde_json`, `sdk-core`, `sdk-security`.
- `crates/sdk-mcp` depends on `sdk-geometry`, registers all 7 tools and decodes the common `document` JSON wrapper with a 4 MiB cap.
- `crates/sdk-cli/tests/integration_tests.rs` verifies tool listing plus end-to-end MCP stdio tool calls for all seven tools (valid requests and error handling).
- `crates/sdk-capabilities/src/lib.rs` wires seven router departments (`computational_geometry`, `procedural_mesh_construction`, `sdf_volumetric_modeling`, `terrain_erosion_simulation`, `terrain_and_geology_authoring`, `procedural_architecture`, `uv_and_topology_engineering`).
- `tests/test_terrain_geometry_engineering.py` verifies registry/vault totals, skill files/frontmatter, capability metadata, provenance, documentation sanitization, Python templates and release-binary routing.
- No capability is marked `LIVE_VERIFIED`; the 7 native ones are `OFFLINE_VERIFIED` only.
