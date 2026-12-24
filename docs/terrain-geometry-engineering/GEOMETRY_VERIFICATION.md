# ARC 02 geometry and terrain verification

Scope: offline Rust kernel (`crates/sdk-geometry`), MCP tool registration, MCP stdio CLI integration, Python template tools, registry/vault consistency and release-binary routing. Native Unreal Editor certification (L5) is **not** claimed; see [LIMITATIONS.md](LIMITATIONS.md).

## Crates and tools

`crates/sdk-geometry` (pure Rust; dependencies `serde`, `serde_json`, `sdk-core`, `sdk-security`):

| Module | Responsibility | MCP tool |
| --- | --- | --- |
| `src/mesh.rs` | Validation, inspection, welding, vertex-cache reorder, cluster simplification, optimize pipeline | `geometry_mesh_inspect`, `geometry_mesh_optimize` |
| `src/uv.rs` | Rectangle shelf packing with rotation/padding/power-of-two/min atlas size | `geometry_uv_pack` |
| `src/sdf.rs` | SDF primitives/CSG + grid evaluation + Surface Nets extraction | `geometry_sdf_mesh` |
| `src/terrain.rs` | Hydraulic droplet erosion, thermal talus relaxation, priority-flood fill + D8 accumulation | `terrain_erosion_simulate`, `terrain_hydrology_analyze` |
| `src/architecture.rs` | Parametric building massing/facade shells + inspection | `geometry_architecture_generate` |

Registered in `crates/sdk-mcp/src/lib.rs` with a shared JSON `document` input (4 MiB cap decoded in `sdk-mcp`); registered dependencies include `sdk-geometry` in `crates/sdk-mcp/Cargo.toml` and workspace membership in `Cargo.toml`.

## Kernel unit/integration tests (`crates/sdk-geometry/tests/geometry.rs`, 16 passing)

- Mesh (7): `cube_is_closed_outward_and_manifold`, `inspect_detects_open_nonmanifold_degenerate_and_duplicate_faces`, `inspect_rejects_invalid_mesh_input`, `weld_merges_duplicate_and_nearby_vertices_then_compacts`, `vertex_cache_reorder_improves_misses_and_preserves_triangles`, `cluster_simplify_hits_target_and_is_deterministic`, `optimize_pipeline_combines_weld_simplify_and_cache_reorder`.
- SDF (3): `sdf_sphere_surface_net_is_closed_and_volume_accurate`, `sdf_csg_union_and_subtraction_are_closed`, `sdf_torus_has_genus_one_and_validation_rejects_bad_inputs`.
- Architecture (2): `facade_building_is_closed_with_expected_windows_and_floors`, `roof_variants_are_watertight_and_auto_bays_apply`.
- UV (1): `uv_packing_handles_rotation_and_stays_in_atlas`.
- Terrain (3): `hydrology_fills_depressions_and_routes_d8_accumulation`, `hydraulic_erosion_is_deterministic_and_changes_relief`, `thermal_erosion_relaxes_spike_and_conserves_mass`.

A deterministic sphere check (radius 1 on a 16³ grid) in the CLI fixture bounds relative signed-volume error below 20%; the unit test asserts closedness/genus/accuracy expectations with tight local tolerances.

## Workspace verification (final local run)

| Check | Result |
| --- | --- |
| `cargo fmt --all -- --check` | passed (after `cargo fmt --all`) |
| `cargo test --workspace` | **79 passed, 0 failed** across all crates/tests; includes 16 `sdk-geometry` tests, 2 new `sdk-capabilities` router tests, and 7 `sdk-cli` integration tests |
| `cargo test -p sdk-mcp -p sdk-cli` | passed; 7/7 CLI integration tests, including the MCP stdio fixture calling all 7 new tools (`ids 29–36`, valid + invalid UV pack) |
| `cargo clippy --workspace --all-targets` | passed (see release report for final status) |
| `python -m pytest -q tests` | passed (45 baseline + 8 new terrain/geometry tests) |
| Release binary `skills validate` | 180 skills valid |
| Release binary `capabilities list` / route checks | 285 capabilities; 7 ARC 02 prompts routed as documented in [ROUTING_VERIFICATION.md](ROUTING_VERIFICATION.md) |

## Integration fixture coverage details (`crates/sdk-cli/tests/integration_tests.rs`)

The MCP stdio fixture initializes the server, lists tools (asserting the seven new tool names are present), and exercises:

1. `geometry_mesh_inspect` on a closed cube (closed/manifold/orientation assertions).
2. `geometry_mesh_optimize` (before/after inspection consistency and triangle count).
3. `geometry_sdf_mesh` on a sphere (closed, node count 1, volume error < 0.2).
4. `terrain_erosion_simulate` hydraulic run on an 11×11 hill (kind, relief change > 0, 121 heights, 64-hex SHA-256 fingerprint).
5. `terrain_hydrology_analyze` on a 5×5 pit (1 depression cell filled to 5.0, max accumulation 4, top hotspot index 0, accumulation array length 25).
6. `geometry_architecture_generate` 2-storey 4×3-bay building (28 window openings, closed, triangles = component shells × 12).
7. `geometry_uv_pack` on four 1×1 islands with `power_of_two: true` and default `min_atlas_size` (now 1.0) → 2×2 atlas, 4 placements; invalid empty islands returns an error.

The UV default fix: `d_min_size()` was changed from `16.0` to `1.0` to match the UV-space document/schema/template (`min_atlas_size` default `1.0`), resolving the earlier integration mismatch where a 1×1-island request produced a 4×16 atlas instead of 2×2.

## Python template verification (`tests/test_terrain_geometry_engineering.py`)

| Template | Test behavior |
| --- | --- |
| `ue-mesh-topology-and-uv-engineering/templates/uv_layout_svg.py` | Reads MCP-wrapped `geometry_uv_pack` report, writes deterministic SVG with atlas background, one rect per placement, rotation label, caption |
| `ue-terrain-erosion-simulation/templates/heightmap_png.py` | Writes 16-bit grayscale PNG from erosion report with fixed `--min-height/--max-height`, `--verify` roundtrip, mapping metadata; rejects NaN height input with non-zero exit |
| `ue-geological-terrain-authoring/templates/terrain_derived_masks.py` | Reads hydrology report with `filled_heights` + `accumulation`; verifies river cell count, mask lengths and normalized ranges |

## Evidence boundary (L3/L4 vs L5)

- **Verified offline (L3/L4):** kernel algorithms, MCP transport/tools, CLI integration, Python templates, registry/router/schema consistency, release-binary routing. These are component-verified offline, not live engine-verified.
- **Not verified (L5):** creating/saving a native `UStaticMesh` or `ALandscape` from these templates in an authorized UE 5.8.4 editor project, PCG/Water integration, and visual/DerivedData correctness. Native headers were signature-checked read-only, but no C++ template was compiled against the engine in this ARC and no `.uasset` was produced by the SDK.
