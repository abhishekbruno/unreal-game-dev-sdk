---
name: ue-computational-geometry-core
description: "Diagnose, weld, simplify and cache-reorder triangle meshes with deterministic Rust MCP tools, then hand the verified mesh to Unreal Geometry Script for native StaticMesh asset creation."
---

# UE Computational Geometry Core

## Antigravity & SDK Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`, verified from installed `D:\UE_5.8` headers)
- **Role:** Deterministic offline mesh analysis and optimization for import, LOD pre-pass and asset QA; authoritative routing hub for mesh-topology questions.
- **Associated Capability IDs:** `geometry-mesh-inspect`, `geometry-mesh-optimize`, `geometry-uv-pack`
- **Execution Route:** `RUST_NATIVE` for analysis and transforms; `UNREAL_CPP` / Editor Python Geometry Script for native `.uasset` handoff (not executed by this crate).
- **Primary MCP Tools:** `geometry_mesh_inspect`, `geometry_mesh_optimize`, `geometry_uv_pack`
- **Offline Maturity:** L2 actionable knowledge + L3 executable kernel + L4 offline component verification. L5 live Unreal certification is **not claimed**.
- **Coordinates with:** `ue-procedural-mesh-engineering` (builds meshes), `ue-mesh-topology-and-uv-engineering` (UV/LOD pipeline), `ue-sdf-volumetric-modeling`, `ue-procedural-architecture-generation`, `ue-asset-detailing`, `ue-hard-surface-modeling`, `ue-procedural-generation`, `ue-asset-import-validation`.

## When To Activate

Activate when a prompt mentions mesh inspection/analysis/repair, non-manifold or boundary edges, watertight or closed meshes, winding/outward normals, Euler characteristic or genus, degenerate/duplicate triangles, vertex welding, cluster LOD or triangle-ratio simplification, vertex-cache ACMR, mesh optimization, or when any generated mesh (procedural, SDF, architecture, terrain-derived) must be validated before becoming a StaticMesh asset.

## Decision Guide: Rust Geometry Kernel vs Native Unreal

| Situation | Use | Why |
| --- | --- | --- |
| Pre-import QA, reproducible receipts, batch/triage of many meshes, deciding whether a mesh is safe to boolean or lightmap | `geometry_mesh_inspect` via `uesdk mcp-serve` | Deterministic numbers, SHA-stable behavior, no editor or GPU needed, works in CI on 16 GB RAM |
| Deterministic weld/simplify/cache-order before handoff, cluster LOD budgets, test fixtures | `geometry_mesh_optimize` | Reproducible target-ratio search and LRU cache reorder; independent of editor state |
| Interactive editing, final bevels, normal/UV recompute, Nanite/lightmap build settings, saving packages | Native UE 5.8.4 Modeling Mode or Geometry Script C++/Python | Kernel output is data only; it never mutates an editor world or creates `.uasset` files |
| Simple one-off weld/fill inside editor on an already-open mesh | Native `UGeometryScriptLibrary_MeshRepairFunctions::WeldMeshEdges` / `FillAllMeshHoles` | No round trip; use the kernel only when you need measured before/after evidence |

**Hard rule:** the Rust kernel works in **metres**, Unreal works in **centimetres**. Multiply positions by `100.0` at the handoff boundary and preserve triangle winding. Never let the kernel write into `Content/` directly; commits to `.uasset` happen through an operator-approved editor script or adapter.

## What `geometry_mesh_inspect` Measures

- **Degenerate triangle:** repeated vertex index or area `<= 1e-14 m²`; excluded from topology, area and volume.
- **Duplicate face:** same three vertex indices ignoring winding order.
- **Edge counts:** each undirected edge counts forward/backward half-edges. `1` total = boundary; `> 2` = non-manifold; `2` with both half-edges in the same direction = inconsistent winding.
- **Components:** union-find over non-degenerate triangles' vertices.
- **Euler characteristic:** `used_vertices - unique_edges + non_degenerate_triangles`; `total_genus = components - euler/2` only when closed and even.
- **Closed / manifold / watertight:** closed = no boundary, no non-manifold, no degenerate, no inconsistent winding, at least one face; watertight additionally requires at least one component.
- **Outward orientation:** sign of signed volume (divergence theorem). Positive = outward for a closed shell.
- **Centroid:** area-weighted surface centroid (falls back to vertex mean when area is zero).

## Deterministic Optimization Pipeline (`geometry_mesh_optimize`)

1. Optional **weld** (`weld_epsilon >= 0`): vertices in the same epsilon grid cell merge at their arithmetic mean; collapsed/zero-area triangles drop; unreferenced vertices compact. Use `0.0` for exact-bit welding of duplicated vertices.
2. Optional **cluster simplify** (`simplify_ratio` strictly between `0` and `1`): vertices snap to an axis-aligned grid of `R³` cells (cell centroid), collinear/collapsed triangles drop, and the densest resolution at or below `ceil(triangles * ratio)` wins. A plain cube cannot partially cluster, so the sparsest result above target may be returned; check `achieved_ratio`. This is a fast LOD **pre-pass**, not a curvature-preserving quadric decimator.
3. Optional **vertex-cache reorder** (`cache_size` in `4..=128`): greedy LRU heuristic maximizes cache hits without changing positions or winding; `acmr_before/after` (misses per triangle) are reported.
4. Pipeline refuses meshes containing degenerate triangles before reorder; run `weld` first. Output is re-inspected in `output_inspection`.

## Limits & Failure Modes

| Limit | Value | Symptom when exceeded |
| --- | --- | --- |
| Vertices / triangles per mesh | `120,000` / `240,000` | `mesh exceeds vertex or triangle limit` |
| MCP document size | `4 MiB` JSON | MCP invalid-params error; split the mesh or reduce precision |
| `cache_size` | `4..=128` | validation error |
| `weld_epsilon` | finite, `>= 0` | validation error |
| `simplify_ratio` | `0 < r < 1` | validation error; ratio `1.0` is rejected (no-op is caller's choice) |
| UV islands / padding | `4096` / `0..=0.25` | validation error |
| Empty mesh | valid for inspect only | optimize requires at least one triangle |

## Troubleshooting

| Finding | Meaning | Action |
| --- | --- | --- |
| `boundary_edges > 0` | Open surface or missing cap | `FillAllMeshHoles` natively or regenerate the generator step |
| `non_manifold_edges > 0` | Edge shared by 3+ faces or bow-tie | Split shells, repair with native `WeldMeshEdges` + `RepairMeshDegenerateGeometry`, then re-inspect |
| `inconsistent_winding_edges > 0` | Neighboring faces disagree; booleans and volume unreliable | Flip flagged faces in DCC/Geometry Script or regenerate with consistent winding |
| `outward_orientation == false` | Closed shell winds inward | Flip winding before Boolean/export; do not trust negative volume |
| `degenerate_triangles > 0` | Zero-area faces present | Weld with a small epsilon or use native `FillAllMeshHoles`/`RepairMeshDegenerateGeometry`; optimize refuses until clean |
| Simplify hits target poorly | Geometry is too coarse for the clustering metric | Reduce ratio or use native `ApplySimplifyToTolerance` for feature-preserving decimation |

## Completing the Asset in Unreal Engine 5.8.4

The kernel returns the mesh JSON (`output_inspection` plus `mesh.vertices` / `mesh.triangles`). To produce a native `.uasset`:

1. Scale vertices by `100.0` to centimetres; optionally omit normals and let Geometry Script compute them.
2. In C++, fill `FGeometryScriptSimpleMeshBuffers` (`Vertices`, `Triangles` as `FIntVector`, optional `Normals`/`UV0`) and call `UGeometryScriptLibrary_MeshBasicEditFunctions::AppendBuffersToMesh`.
3. Optionally call `RecomputeNormals`, `AutoGenerateXAtlasMeshUVs`, or `ApplySimplifyToTolerance` on the `UDynamicMesh`.
4. Create the package with `UGeometryScriptLibrary_CreateNewAssetFunctions::CreateNewStaticMeshAssetFromMesh` (options: `bEnableRecomputeNormals`, `bEnableRecomputeTangents`, `bEnableCollision`, `bEnableNanite`, `NaniteSettings`).
5. Verify the asset exists on disk and reopen it; record the fixture evidence.

See [native Unreal boundary](references/native-unreal-geometry-boundary.md) for verified header paths and function signatures, and [workflow](workflows/inspect-repair-and-optimize.md) for the step-by-step loop.

## Quality Standards

- Never claim a mesh is watertight without `closed == true`, `watertight == true`, zero degenerate/duplicate faces and `outward_orientation == true`.
- For lighting/lightmap UV and boolean work require manifold closed shells per component; reserve open meshes for cloth/decal/foliage cards with explicit intent.
- Record input and output triangle/vertex counts and `acmr_before`/`acmr_after` in the asset note or evidence JSON.
- For a 4 GB RTX 2050 / 16 GB RAM target, keep one-off offline geometry documents well under the 4 MiB MCP cap and process kits in batches rather than one giant mesh.

## References

- [Native Unreal geometry boundary](references/native-unreal-geometry-boundary.md)
- [Algorithms and numeric limits](references/algorithms-and-limits.md)
- [Provenance and licenses](references/provenance-and-licenses.md)
- [Inspect, repair and optimize workflow](workflows/inspect-repair-and-optimize.md)
- [Optimize request template](templates/mesh-optimize-request.json)
- [UDynamicMesh handoff template](templates/udynamic_mesh_handoff.cpp)
- [Optimize request schema](schemas/mesh-optimize-request.schema.json)
