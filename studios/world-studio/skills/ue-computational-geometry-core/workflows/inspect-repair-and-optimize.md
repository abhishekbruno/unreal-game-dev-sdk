# Inspect → Repair → Optimize → Native Handoff

Prerequisite: `uesdk.exe` built (`cargo build --release` or `cargo build`), which exposes `uesdk mcp-serve` (rmcp stdio server). All geometry tools take one JSON string argument `document`.

## 1. Inspect the source mesh

Send a `tools/call` for `geometry_mesh_inspect` with:

```json
{"name":"geometry_mesh_inspect","arguments":{"document":"{\"vertices\":[[0,0,0],[1,0,0],[1,1,0],[0,1,0]],\"triangles\":[[0,1,2],[0,2,3]]}"}}
```

Read: `boundary_edges`, `non_manifold_edges`, `inconsistent_winding_edges`, `degenerate_triangles`, `closed`, `watertight`, `outward_orientation`, `signed_volume`, `connected_components`, `total_genus`.

Decision:

- Open sheet/terrain cloth with `boundary_edges > 0` may be acceptable for decals/foliage cards; record it as intentional.
- Hard-surface prop/architecture shell must have `closed == true` and `watertight == true` before booleans, collision or lightmap baking.
- `non_manifold_edges > 0` or `inconsistent_winding_edges > 0`: repair in the generator or with native Geometry Script (`WeldMeshEdges`, `RepairMeshDegenerateGeometry`) and re-inspect. Do not ship.

## 2. Weld and clean

Call `geometry_mesh_optimize` with only `weld_epsilon` set (for example `0.0001` m = 0.1 mm):

```json
{"mesh":{"vertices":[...],"triangles":[...]},"weld_epsilon":0.0001}
```

Check `weld.dropped_triangles` and re-run `output_inspection`. If cracks remain, the mesh needs native hole filling (`FillAllMeshHoles`).

## 3. Simplify and/or reorder for runtime

- LOD pre-pass: add `"simplify_ratio": 0.5` (or lower for distant LODs). Confirm `output_inspection.triangle_count <= simplification.target_triangles` when clustering lands below target. If the achieved ratio is far above the requested ratio (coarse geometry), reduce ratio or use native `ApplySimplifyToTolerance`.
- Static-mesh import order: add `"cache_size": 16` (try 32 or 64 for larger meshes) and compare `cache.acmr_before` with `cache.acmr_after`. Keep the reorder only if `acmr_after <= acmr_before`.

## 4. Hand off to Unreal (operator-approved)

1. Take `report.mesh.vertices` / `report.mesh.triangles`.
2. Multiply every coordinate by `100.0` (metres → centimetres).
3. In an editor C++ helper (or Python Geometry Script equivalent), fill `FGeometryScriptSimpleMeshBuffers` and call `AppendBuffersToMesh` on a `UDynamicMesh`.
4. Call `RecomputeNormals`, `AutoGenerateXAtlasMeshUVs` (or apply the UVs from `geometry_uv_pack`) as needed.
5. Call `CreateNewStaticMeshAssetFromMesh` with `/Game/SDK/Geometry/<Name>`; enable collision/Nanite per asset intent.
6. Verify the `.uasset` on disk, reopen it, and record triangle count, bounds and disk path in the evidence JSON.

## 5. Evidence to record

- Before/after `MeshReport` JSON (or hashes of the document and report).
- For optimize: `weld`, `simplification`, `cache` sub-reports.
- For native handoff: project path, imported asset object path, readback triangle count/bounds, command log.

See `crates/sdk-cli/tests/integration_tests.rs` (`geometry_mesh_inspect` / `geometry_mesh_optimize` calls) for a tested MCP fixture, and `docs/terrain-geometry-engineering/GEOMETRY_VERIFICATION.md` for ARC 02 measured evidence.
