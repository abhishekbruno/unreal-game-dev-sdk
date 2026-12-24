# Topology and LOD Troubleshooting

## Diagnosing topology findings

| Observation | Interpretation | Action |
| --- | --- | --- |
| `boundary_edges > 0` on a box/prop | Missing face or unwelded seam | Weld or regenerate; open sheets are only valid for cards/decals/cloth |
| `non_manifold_edges > 0` | Three or more faces share an edge (T-junction, overlapping shells, bow-tie) | `ResolveMeshTJunctions` natively, remove internal faces, then re-inspect |
| `inconsistent_winding_edges > 0` | Adjacent faces disagree on front side | Recompute/flip in Geometry Script or fix generator winding before inspecting |
| `duplicate_triangles > 0` | Coincident faces (z-fighting risk) | Delete duplicates in authoring tool or source generator |
| `isolated_vertices > 0` | Vertices not referenced by any non-degenerate triangle | Weld compacts them; otherwise harmless but inflates buffers |
| `outward_orientation == false` | Closed shell windings inverted | Flip all faces; signed volume becomes positive |

## Weld and simplify behaviour

- Weld merges vertices inside the same epsilon grid cell to their arithmetic mean; large epsilon shifts corners and collapses small bevels. Start at 0.0001 m (0.1 mm) and raise only for visibly cracked meshes.
- Cluster simplify snaps vertices to grid cells and averages representatives; it ignores UV/normal seams and can close thin gaps. Use it for LOD1+ or distant instanced props; keep LOD0 untouched.
- The simplifier returns the best resolution at or below the target, or the sparsest candidate above target when the geometry cannot partially cluster (for example a 12-triangle cube cannot become 6 triangles). Always assert on reported `output_triangles` rather than the requested ratio.
- Vertex-cache reorder preserves triangle winding and vertex indices; topology and volume are unchanged. Only the triangle order changes.

## LOD chain standards

| LOD | Typical ratio | Notes |
| --- | --- | --- |
| LOD0 | 1.0 | Full detail; inspect closed/watertight |
| LOD1 | 0.5 | Small silhouette features preserved; same UV channels |
| LOD2 | 0.25 | Distant; can drop tiny bevels; verify no holes |
| LOD3 (optional) | 0.1 | Impostor/billboard alternative for far foliage/props |

- Keep material slot counts non-increasing across LODs.
- For Nanite-enabled assets LODs may be unnecessary; decide before build and record the choice.
- Verify `acmr_after <= acmr_before`; a cache reorder that does not improve misses should be discarded.

## Native repair order (UE 5.8.4 Geometry Script)

1. `RepairMeshDegenerateGeometry`
2. `ResolveMeshTJunctions` (when T-junctions are reported)
3. `WeldMeshEdges` with `FGeometryScriptWeldEdgesOptions`
4. `RemoveSmallComponents` (delete floating debris)
5. `FillAllMeshHoles` (reports `NumFilledHoles`, `NumFailedHoleFills`)
6. `RecomputeNormals` / `SetPerFaceNormals` as appropriate
7. Re-run `geometry_mesh_inspect` on the exported result to confirm.
