# Author SDF CSG and Extract a Watertight Mesh

## 1. Compose the SDF graph

Start from `templates/sdf-csg-request.json`. All values are metres and the graph tags use `"op"` with snake_case values:

```json
{
  "min": [-2.5, -2.5, -2.0],
  "max": [2.5, 2.5, 2.0],
  "resolution": [40, 40, 32],
  "iso": 0.0,
  "root": {
    "op": "subtract",
    "base": {
      "op": "union",
      "children": [
        { "op": "box", "center": [0, 0, 0], "half_extents": [1.2, 0.7, 0.9] },
        { "op": "cylinder", "center": [0, 0, 0.5], "radius": 0.55, "half_height": 0.7 }
      ]
    },
    "cutter": { "op": "sphere", "center": [0, 0, 0.3], "radius": 0.48 }
  }
}
```

Design rules:

- Every primitive's `center` is in metres; `box` half extents and all radii > 0.
- Bounds must contain the entire solid with margin; a surface touching a bound is clipped open.
- Max 128 nodes, depth 12, 1-64 children per union/intersect.
- Hard union/intersect/subtract only; no smooth blend node.

## 2. Evaluate with MCP

Call `geometry_sdf_mesh` with `document` = the JSON string above. Confirm JSON-RPC success, then read:

- `node_count`, `resolution`, `iso`, `sampled_cells`, `surface_cells`
- `triangle_count`, `vertex_count`
- `inspection.closed`, `inspection.watertight`, `inspection.outward_orientation`
- `inspection.boundary_edges`, `inspection.non_manifold_edges`, `inspection.degenerate_triangles`
- `inspection.signed_volume`, `inspection.bounding_box_min/max`

If open: expand bounds first, then raise resolution. If degenerate/thin features: raise resolution or thicken. If huge output: lower resolution, tighten bounds, or split component into separate requests.

## 3. Optional LOD and clean-up

- Run `geometry_mesh_optimize` with `{ "mesh": <report.mesh>, "weld_epsilon": 0.0, "cache_size": 16 }` to reorder triangle cache without changing positions.
- For LOD1/LOD2, re-extract at lower resolution (for example `resolution/2`) instead of simplifying LOD0.
- Always retain LOD0 extracted JSON as the source of truth; record the request JSON hash.

## 4. Native Unreal asset handoff

1. Vertices are metres: multiply by `100.0` for cm.
2. Fill `FGeometryScriptSimpleMeshBuffers` (`Vertices`, `Triangles` as `FIntVector`) and call `AppendBuffersToMesh`.
3. Optional hard-surface polish: `ApplyMeshBevelSelection`; optional voxel polish: `ApplyMeshMorphology` / `ApplyMeshSolidify` (re-check bounds and triangle count).
4. `RecomputeNormals`, `AutoGenerateXAtlasMeshUVs` (or planned trim UVs), `CreateNewStaticMeshAssetFromMesh` under `/Game/SDK/...`.
5. Reopen the saved `.uasset`, verify bounds, triangle count, material slots, collision and on-disk path; record evidence.

See `templates/sdf_to_static_mesh.cpp` for a function skeleton and `docs/terrain-geometry-engineering/GEOMETRY_VERIFICATION.md` for ARC 02 kernel-level evidence.
