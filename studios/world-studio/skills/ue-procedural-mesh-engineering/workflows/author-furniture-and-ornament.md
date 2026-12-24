# Author Furniture, Ornaments and Trim with Geometry Script

## 0. Preconditions

- Unreal Editor 5.8.4 project opened in an authorized workspace; SDK-owned content path `/Game/SDK/Procedural/`.
- Editor module depends on `GeometryFramework`, `GeometryCore`, `GeometryScriptingCore`, `GeometryScriptingEditor`, `DynamicMesh`.
- Triangle/kit budget and material/UV strategy chosen before writing the generator.

## 1. Write a deterministic spec

Start from `templates/furniture-ornament-spec.json` and validate with `schemas/furniture-ornament-spec.schema.json`. Every dimension is in **metres**. Record:

- `kind`: `table`, `chair`, `column`, `baluster`, `molding`, `panel`, `ornament`, `rail`, `custom`.
- `dimensions`: bounding envelope and key proportions.
- `profile` / `path` for revolve or sweep; `points` for extruded polygons.
- `repeat`: counts, symmetry (`x`, `y`, `radial`) and spacing.
- `detail`: bevel widths, segments, material IDs, UV mode, LOD ratios, Nanite flag.

## 2. Build the base mesh natively

Use the recipe in `templates/dynamic_mesh_primitives.cpp` as the pattern:

1. `UDynamicMesh* Mesh = NewObject<UDynamicMesh>(GetTransientPackage()); Mesh->Reset();`
2. Append turned/revolved parts with `AppendRevolvePolygon`; linear trim with `AppendSweepPolyline`; ornaments with `AppendSimpleExtrudePolygon`; box/cylinder joints with primitives.
3. Scale all spec dimensions by `100.0f` when calling UE functions (cm).
4. For repeated elements, transform and append transforms; or create a single instanceable kit mesh if the result is one asset.

## 3. Clean, cut, bevel

1. `WeldMeshEdges`, `RepairMeshDegenerateGeometry`, `ResolveMeshTJunctions`, `RemoveSmallComponents`.
2. Apply openings/cutouts with `ApplyMeshBoolean`; repair again after each boolean.
3. Apply bevels with `ApplyMeshBevelSelection` on selected polygroup edges.
4. If a mesh must be validated offline before saving, export positions/triangles to JSON and call `geometry_mesh_inspect` through the MCP server. For hard-surface props require closed/watertight/outward; repeated connectives on ornaments should not create non-manifold edges.

## 4. UV, normals, materials

- `RecomputeNormals`; use `SetPerFaceNormals` only for intentionally faceted ornaments.
- UV0: `AutoGenerateXAtlasMeshUVs`, box projection, or apply UVs from `geometry_uv_pack` for trim-sheet islands.
- Assign material slots for wood, metal, stone, glass, fabric; keep count minimal and non-increasing across LODs.
- UV1 lightmap: no overlap, 4-8 px padding at target lightmap resolution for static-lit assets.

## 5. LODs and save

1. LOD0: full detail. LOD1/LOD2: native `ApplySimplifyToTolerance` or cluster pre-pass ratios from `geometry_mesh_optimize`; verify `outward_orientation` and triangle budgets.
2. Use `CreateNewStaticMeshAssetFromMesh` for a single mesh or `CreateNewStaticMeshAssetFromMeshLODs` for a chain.
3. Enable collision only with a simple shape policy; do not use complex-as-simple unless the design requires it.
4. Reopen the saved `.uasset` and record bounds cm, triangle counts per LOD, material slots, UV channels and package path in evidence JSON.

## 6. Failure handling

- If boolean fails: inspect inputs, run repair, simplify construction to non-overlapping kit pieces.
- If bevel fails: reduce bevel distance to under half the shortest incident edge, remove near-duplicate vertices, retry.
- If asset save fails: verify package directory, editor commandlet mode, and that no package with the same name exists.
