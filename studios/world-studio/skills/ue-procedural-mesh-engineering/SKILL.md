---
name: ue-procedural-mesh-engineering
description: "Author parametric furniture, ornaments, trim and hard-surface kits with UE 5.8.4 Geometry Script primitives, sweeps, revolves, extrusions and bevels, using the Rust geometry kernel as an optional deterministic diagnostic and LOD pre-pass."
---

# UE Procedural Mesh Engineering

## Antigravity & SDK Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`, headers inspected in `D:\UE_5.8`)
- **Role:** Authoring hub for procedural/parametric meshes and detailed props. Owns the choice between native Geometry Script authoring and the offline Rust kernel, and the recipes for furniture, architectural ornaments, moldings and hard-surface detail.
- **Associated Capability IDs:** `procedural-mesh-authoring` (extended existing), `native-geometry-script-authoring` (knowledge-only), `geometry-mesh-inspect`, `geometry-mesh-optimize`
- **Execution Route:** `UNREAL_CPP` / Editor Python Geometry Script for authoring and `.uasset` creation; `RUST_NATIVE` for deterministic offline diagnostics, weld, cluster-LOD pre-pass and cache ordering.
- **Primary MCP Tools:** `geometry_mesh_inspect`, `geometry_mesh_optimize`
- **Offline Maturity:** L2 actionable specialist knowledge for native authoring; L3/L4 for the two supporting Rust tools. Live editor execution is **not certified by ARC 02**.
- **Coordinates with:** `ue-procedural-asset-generation` (base asset pipeline), `ue-procedural-generation` (placement/grammar), `ue-computational-geometry-core` (mesh diagnostics), `ue-mesh-topology-and-uv-engineering` (UV/LOD), `ue-procedural-architecture-generation` (facades and massing), `ue-sdf-volumetric-modeling` (blended forms), `ue-hard-surface-modeling` and `blender-hard-surface` (DCC modeling), `ue-asset-detailing` and `ue-architectural-intelligence` (detail and structural plausibility), `ue-shader-engineering` (material IDs and trim sheets).

## When To Activate

Activate for procedural mesh, dynamic mesh, Geometry Script, parametric mesh, primitive composition, furniture generation, ornaments, balusters, columns, moldings, railings, trims, paneling, slats, pipes, sweeps, lofts, revolves, 2D-profile extrusion, boolean cutouts, beveling, or when deciding whether to use native Unreal or the Rust geometry kernel.

## Decision Guide: Native Unreal vs Rust Kernel

| Need | Use | Reason |
| --- | --- | --- |
| Create, edit or save a mesh as a `.uasset`; bevels, booleans, UVs, normals, collision, Nanite | Native UE 5.8.4 Geometry Script (`UDynamicMesh`) in Editor C++ or Editor Python | Owns the asset pipeline, tangents, materials and package save |
| Interactive runtime-generated simple geometry (no saved asset) | `UDynamicMeshComponent` or `UProceduralMeshComponent` | Native runtime components; keep generation cheap and bounded |
| Deterministic pre-import QA, repeated batch checks, mesh repair evidence | `geometry_mesh_inspect` | Stable numbers without editor state |
| Deterministic weld, coarse cluster-LOD pre-pass, triangle cache reordering | `geometry_mesh_optimize` | Reproducible transforms independent of Geometry Script version |
| Curvature-aware production decimation, attribute-preserving simplification, bevels | Native `ApplySimplifyToTolerance` / Modeling Mode / `ApplyMeshBevelSelection` | Kernel cluster simplify is only a fast LOD pre-pass |
| Seam-cut UV unwrap on arbitrary 3D geometry | Native `AutoGenerateXAtlasMeshUVs` or Blender | Kernel only shelf-packs rectangular islands you supply |

**Units rule:** kernel data and all skill specs are **metres**; Unreal is **centimetres**. Multiply positions by `100.0` when passing kernel output to `FGeometryScriptSimpleMeshBuffers`. Never let the kernel write `Content/`.

## Native Authoring Pipeline (UE 5.8.4)

1. **Start with a `UDynamicMesh`.** `NewObject<UDynamicMesh>(GetTransientPackage())`; call `Reset()` before appending. Add module dependencies `GeometryFramework`, `GeometryCore`, `GeometryScriptingCore`, `GeometryScriptingEditor`, `DynamicMesh` to the editor/game `.Build.cs`.
2. **Append profiles and primitives** with `UGeometryScriptLibrary_MeshPrimitiveFunctions`:
   - `AppendBox`, `AppendSphereLatLong`, `AppendCapsule`, `AppendCylinder`, `AppendCone`, `AppendTorus`
   - `AppendRevolvePolygon` for lathed forms (legs, columns, vases, lamps, balusters)
   - `AppendSweepPolyline` for linear profiles along a path (crown molding, baseboards, handrails, pipes, trims)
   - `AppendSimpleExtrudePolygon` for 2D panel/slat/ornament silhouettes
   - `AppendDelaunayTriangulation2D` for flat triangulated plates
3. **Cut, join and thicken** with `ApplyMeshBoolean`, `ApplyMeshSelfUnion`, `ApplyMeshPlaneCut`, `ApplyMeshMirror`; after any boolean run `RepairMeshDegenerateGeometry`, `ResolveMeshTJunctions`, `WeldMeshEdges`, `RemoveSmallComponents`, `FillAllMeshHoles` as needed.
4. **Bevel intentional edges** with `ApplyMeshBevelSelection` (or `ApplyMeshBevelEdgeSelection`) using `FGeometryScriptMeshBevelSelectionOptions`; never bevel production hard-surface edges below the rust-roughness visual scale.
5. **Assign materials** per append call (`MaterialID`) or per polygroup/triangle; `AppendBuffersToMesh` also accepts `FGeometryScriptSimpleMeshBuffers` with `Triangles : TArray<FIntVector>`, optional `Normals`, `UV0..UV7`, `VertexColors`.
6. **Normals / UVs / LODs:** `RecomputeNormals` or `SetPerFaceNormals`, `AutoGenerateXAtlasMeshUVs` or `SetMeshUVsFromBoxProjection`; use `ApplySimplifyToTolerance` for feature-preserving LODs or pre-validate ratios with `geometry_mesh_optimize`.
7. **Save the asset** with `UGeometryScriptLibrary_CreateNewAssetFunctions::CreateNewStaticMeshAssetFromMesh` (or `...FromMeshLODs` for an explicit LOD chain) using `FGeometryScriptCreateNewStaticMeshAssetOptions`: `bEnableRecomputeNormals`, `bEnableRecomputeTangents`, `bEnableCollision`, `bEnableNanite`, `NaniteSettings`.
8. **Read back and validate** the on-disk `.uasset` in an operator-approved fixture before reporting success.

Exact verified header locations and signatures: [native Geometry Script reference](references/native-unreal-geometry-script.md).

## Detail Recipes (Furniture, Ornaments, Trim)

| Asset | Generative recipe | Detail controls |
| --- | --- | --- |
| Table / chair leg | Revolve a stepped 2D profile with `AppendRevolvePolygon`; mirror for symmetric pairs | Profile length, radius steps, taper ratio, ring/bead count; bevel small edges |
| Baluster / newel / column | Stack base, shaft and capital via revolve + box/cylinder primitives; add rings with torus/cylinder | Base/shaft/capital height ratios; flute count; keep min feature >= 1 cm at game scale |
| Crown molding / skirting / chair rail | `AppendSweepPolyline` a closed profile along spline/line segments; close ends or cap with `FillAllMeshHoles` | Profile depth/height, corner miter handling, segment count along curves |
| Wall panel / louver / shutter | `AppendSimpleExtrudePolygon` or box slats inside a frame; use boolean for openings | Frame width, slat count/pitch, recess depth, panel thickness >= 2 cm |
| Ornament / medallion / bracket | 2D ornament polygon extruded; or revolve rosette; optionally boolean-subtract from wall panel | Relief depth, symmetry count, minimum bridge thickness, bevel |
| Pipe / handrail / conduit | `AppendSweepPolyline` along spline with circular/rectangular profile; `AppendCylinder` joints | Radius, bend steps, joint collars, wall thickness if hollow via shell |
| Lattice / screen | Repeated `AppendBox` or extruded bars clipped by frame; keep intersections flush | Bar width/thickness, cell pitch, weld overlaps before save |
| Thin decorative shell | Author single-sided profile then `ApplyMeshShell`/offset; close edges | Thickness >= 0.5 cm for visible thin metal, >= 1 cm for wood/plaster |

## Optimization and Realistic Geometry Standards

- **Silhouette first:** spend triangles on silhouette-breaking bevels, moldings and handles; tiny surface waviness belongs to normal maps and decals, not geometry.
- **Bevels:** 1-3 segments on hero edges; 1 segment on distant LODs. Bevel width should be readable at the intended camera distance; do not bevel hidden contact faces.
- **Booleans:** use only where the cut changes silhouette or topology; after each boolean repair and re-inspect. Avoid chained booleans on high-poly meshes when a kit-bashed intersection gives the same result.
- **Nanite vs LOD:** on the RTX 2050 4 GB target, use Nanite for dense static hero kits only after profiling; otherwise author LOD0 plus LOD1/LOD2 and keep material slots non-increasing.
- **UVs and lightmaps:** unique UV0 for trim sheets/atlases; non-overlapping UV1 with padding for baked lighting; see `ue-mesh-topology-and-uv-engineering`.
- **Collision:** use simple boxes/capsules/convex hulls for props; avoid complex-as-simple on procedural meshes.
- **Determinism:** every generator must use fixed seeds or explicit parameters; record the spec JSON and the resulting triangle/vertex counts.

## Quality Gates

| Gate | Pass condition |
| --- | --- |
| Closed solid prop | `geometry_mesh_inspect`: `closed == true`, `watertight == true`, `outward_orientation == true`, zero degenerate faces |
| Non-manifold / winding | `non_manifold_edges == 0`, `inconsistent_winding_edges == 0`, `duplicate_triangles == 0` |
| Units | Unreal asset bounds match intended size in cm; kernel reports in metres |
| Budget | Per-asset triangle budget defined before authoring; LOD totals fit project memory budget |
| Native asset | `.uasset` exists on disk and reopens with expected LOD/triangle/material-slot counts |
| Pipeline safety | Mutations only in SDK-owned paths under operator approval; no edits to user packages |

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `AppendBuffersToMesh` produces inside-out or black faces | Kernel data treated as cm, or winding flipped | Scale by 100, keep triangle order; call `RecomputeNormals` in editor and re-check orientation |
| Mesh looks like a pile of overlapping boxes | Primitives added without planning joins/cuts | Weld, remove interior faces or use boolean union/kit-bash rules; keep construction history in spec |
| Boolean fails or leaves holes | Open input, inconsistent winding, non-manifold edge | Repair inputs first; use `geometry_mesh_inspect` or Geometry Script repair sequence, retry |
| Bevel spikes/self-intersections | Bevel too wide for local face size | Reduce `BevelDistance`, simplify intersecting geometry first, or bevel before boolean |
| `CreateNewStaticMeshAssetFromMesh` fails | Missing module, invalid package path, or running outside editor | Check `.Build.cs`, use `/Game/SDK/...`, run in editor/commandlet with asset creation enabled |
| Kernel refine has no effect on a cube | Cluster simplifier cannot partially cluster regular geometry | Accept `achieved_ratio`, use native `ApplySimplifyToTolerance` for feature-preserving decimation |
| Thin trim loses shadow | Single-sided geometry | Use `ApplyMeshShell` or author thickness; verify normals and lightmap UVs |

## References

- [Native Geometry Script API map](references/native-unreal-geometry-script.md)
- [Procedural detail and optimization standards](references/procedural-detail-standards.md)
- [Provenance and licenses](references/provenance-and-licenses.md)
- [Furniture and ornament workflow](workflows/author-furniture-and-ornament.md)
- [Geometry Script primitive recipe template](templates/dynamic_mesh_primitives.cpp)
- [Furniture/ornament spec template](templates/furniture-ornament-spec.json)
- [Furniture/ornament spec schema](schemas/furniture-ornament-spec.schema.json)
