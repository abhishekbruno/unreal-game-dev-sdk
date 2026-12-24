---
name: ue-sdf-volumetric-modeling
description: "Compose signed-distance-field CSG (sphere, box, cylinder, torus, union, intersect, subtract), extract a watertight Surface Nets mesh with deterministic Rust MCP tools, and hand it to Unreal Geometry Script for native StaticMesh and voxel/morphology polish."
---

# UE SDF Volumetric Modeling

## Antigravity & SDK Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Deterministic implicit-surface blockouts and CSG assets: blended/organic base forms, cavities, cutters and voxel-style hard-surface shapes. The Rust kernel is a bounded offline evaluator, not a replacement for Unreal's own voxel and modeling tools.
- **Associated Capability IDs:** `geometry-sdf-mesh`, `geometry-mesh-inspect`, `native-geometry-script-authoring`
- **Execution Route:** `RUST_NATIVE` for SDF evaluation and Surface Nets extraction; `UNREAL_CPP` / Geometry Script for native `.uasset` creation, morphological polish and mesh-to-volume conversion.
- **Primary MCP Tools:** `geometry_sdf_mesh` (optional follow-ups: `geometry_mesh_inspect`, `geometry_mesh_optimize`)
- **Offline Maturity:** L2 actionable knowledge + L3 executable SDF tool + L4 offline component verification. L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-computational-geometry-core` (diagnostics/handoff), `ue-procedural-mesh-engineering` (native authoring), `ue-mesh-topology-and-uv-engineering` (UV/LOD), `ue-sdf-volumetric-modeling` pairs with `ue-procedural-architecture-generation` for carved ornaments and with `ue-procedural-mesh-engineering` for furniture/ornamental base shapes.

## When To Activate

Activate for SDF, signed distance field/function, implicit surface, isosurface, Surface Nets, marching cubes, voxel sculpt/blockout, volumetric modeling, mesh union/intersect/subtract CSG, blended blobs, cavities, hard-surface cutouts, or distance-field texture baking.

## Decision Guide: Kernel SDF vs Native Unreal

| Need | Use | Notes |
| --- | --- | --- |
| Reproducible CSG blockout from explicit primitives, offline, no editor | `geometry_sdf_mesh` | Deterministic Surface Nets, bounded resolution, closed watertight output in metres |
| Blended organic forms with smooth union/fillet | Native UE voxel/modeling tools or SDF authoring in DCC; or combine primitives then natively polish | Kernel boolean union is hard `min`, no smooth-min blend parameter |
| Thicken/voxel-wrap an existing mesh into a solid | Native `ApplyMeshSolidify` (`MeshVoxelFunctions.h`) | Uses generalized winding number and marching-cubes-style search |
| Dilate/contract an existing mesh via SDF | Native `ApplyMeshMorphology` (`MeshVoxelFunctions.h`) | Offset/dilate/contract on an SDF grid |
| Convert a `AVolume` to a mesh or mesh to volume | Native Modeling Mode `UVolumeToMeshTool` / `UMeshToVolumeTool` | Useful for level blocking volumes; editor tool workflow |
| Render a signed-distance volume texture | Native `BakeSignedDistanceToVolumeTexture` (`VolumeTextureBakeFunctions.h`) | Needs an existing `UVolumeTexture`; editor-side bake |
| Interactive remesh/sculpt brush work | Modeling Mode / Dynamic Mesh sculpt tools | Kernel is batch/offline, not interactive |

**Hard boundaries:** kernel output is a JSON triangle mesh in **metres**, not a `.uasset`, `.uasset` is created only in an operator-approved Unreal editor/commandlet. The kernel does not perform smooth CSG blends, UV generation, tangents, LOD generation, collision cooking or Nanite builds.

## SDF Graph Semantics (`geometry_sdf_mesh`)

- Input: `{ "min": [x,y,z], "max": [x,y,z], "resolution": [rx,ry,rz], "iso": 0.0, "root": <SdfNode> }`. All in metres; `max > min` per axis; resolution per axis in `4..=96`.
- `field < iso` is inside the solid; the extracted surface is `field = iso`. Default `iso` is `0.0`.
- Primitives: `sphere {center, radius}`, `box {center, half_extents}`, `cylinder {center, radius, half_height}` (axis Z), `torus {center, major_radius, minor_radius}` (axis Z).
- Operators: `union {children:[...]}` (min), `intersect {children:[...]}` (max), `subtract {base, cutter}` (max(base, -cutter)), `translate {offset, child}` (shifts the child by offset).
- Graph limits: at most `128` nodes, depth `<= 12`, operator children `1..=64`; all numbers must be finite and primitives positive.
- Result fields: `vertex_count`, `triangle_count`, `node_count`, `resolution`, `iso`, `sampled_cells`, `surface_cells`, `inspection` (`MeshReport`), `mesh` (`vertices` in metres + `triangles`).
- Surface Nets extraction produces a closed watertight triangle mesh when the iso-surface is fully inside the sampled bounds and does not touch the boundary. Out-of-bounds clipping shows up as `boundary_edges > 0`.

## Authoring Workflow

1. **Block out with primitives** in metres. Keep bounds tight around the shape (about 10-20% margin) so voxel size is spent on the object, not empty space.
2. **Choose resolution by feature size:** start at `16-32` per axis for shape iteration; `48-64` for final blockout; `96` only for small bounds or silhouette-critical forms. Higher res grows memory/JSON response quadratically and can be slow on 16 GB RAM; avoid `96` on all three axes unless needed.
3. **Construct with intent:** `union` for merged solids, `subtract` for holes/cavities, `intersect` for trimming to a region, `translate` for repeated parts. Hard CSG creases are expected; polish with native bevels after extraction for hard-surface assets.
4. **Call `geometry_sdf_mesh`** with the JSON document string via MCP. Check `inspection.closed`, `watertight`, `outward_orientation`, `boundary_edges`, `degenerate_triangles`, and compare `inspection.signed_volume` with expected volume.
5. **Iterate:** if open at bounds -> expand `min`/`max`; if thin features disappear -> raise resolution or enlarge feature; if too dense -> lower resolution or split the object into parts.
6. **Optional cleanup:** pass `report.mesh` to `geometry_mesh_optimize` with a small `weld_epsilon` if needed, or generate a lower LOD with `simplify_ratio`; inspect again.
7. **Native handoff:** multiply vertices by `100.0` (m -> cm), append to `UDynamicMesh` with `AppendBuffersToMesh`, run `ApplyMeshMorphology`/`ApplyMeshSolidify` only if additional polish is required, recompute normals, unwrap UVs (`AutoGenerateXAtlasMeshUVs`), then `CreateNewStaticMeshAssetFromMesh`. Verify on disk and read back.

## Optimization and Realism Guidance

- Use SDF blockouts for forms where silhouette blending matters, then add crisp bevels, seams, fasteners and surface detail natively or in a DCC.
- Hard-surface CSG in SDF tends to show voxel stair-stepping on near-planar cuts at low resolution; either raise resolution locally, align cuts to axes, or boolean-cut the final mesh natively.
- Keep graph reusable: parameterize primitive centers/radii and resolution in the spec; record the JSON document hash.
- For distant LODs, extract at lower resolution rather than simplifying the high-res result: a 24^3 extraction may be a cleaner LOD1 than cluster-simplifying a 64^3 mesh.
- Do not enable Nanite on tiny props just because the form is dense; decimate and use conventional LODs per `ue-procedural-mesh-engineering` budgets.

## Quality Gates

| Gate | Pass condition |
| --- | --- |
| Watertight solid | `inspection.closed == true && inspection.watertight == true && boundary_edges == 0` |
| Orientation | `outward_orientation == true` and positive signed volume |
| Clean topology | `degenerate_triangles == 0`, `duplicate_triangles == 0`, `non_manifold_edges == 0` |
| Resolution sanity | Feature size >= 2 voxels at chosen resolution; no tiny disconnected islands |
| Native asset | `.uasset` exists on disk, reopened, materials/UVs/normals verified |
| Determinism | Re-running same request yields identical mesh and inspection |

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `boundary_edges > 0` | Surface clipped by `min`/`max` bounds | Expand bounds with margin or move object inside |
| `boundary_edges > 0` with full bounds | Thin feature thinner than voxel gap | Raise resolution or thicken feature |
| Hollow or inside-out | Wrong operator or `iso` sign | Field negative inside; check `subtract` base/cutter order |
| Two separate shells from union | Primitives do not overlap or touch | Overlap primitives by >= 2 voxels at target resolution |
| `SDF graph exceeds node or depth limit` | Too many primitives/nesting | Flatten `union` children; combine repeated parts in native mesh instancing |
| `SDF resolution must be in 4..=96 per axis` | Resolution out of range | Clamp to 4..=96; split the volume if higher detail is needed |
| Too many triangles / huge JSON | High resolution on 3 axes | Lower to 24-48, tighten bounds, or split into separate parts |
| Stair-stepped cuts | Low-resolution SDF evaluation | Raise resolution, align cutters to axes, or finish with native booleans |

## References

- [Native Unreal volumetric API map](references/native-unreal-volumetric-api.md)
- [SDF modeling and resolution standards](references/sdf-modeling-standards.md)
- [Provenance and licenses](references/provenance-and-licenses.md)
- [Author SDF CSG and extract workflow](workflows/author-sdf-csg-and-extract.md)
- [CSG request template](templates/sdf-csg-request.json)
- [Native handoff recipe template](templates/sdf_to_static_mesh.cpp)
- [SDF request schema](schemas/sdf-mesh-request.schema.json)
