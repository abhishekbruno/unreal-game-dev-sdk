---
name: ue-mesh-topology-and-uv-engineering
description: "Plan and verify UV atlases, lightmap UVs, LOD chains, welding and vertex-cache ordering with deterministic offline packing and native Unreal Geometry Script UV tools."
---

# UE Mesh Topology and UV Engineering

## Antigravity & SDK Execution Contract

- **Studio:** `world-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Owns practical UV layout/atlas budgets, lightmap UV policy, topology repair sequencing and LOD chain construction. Consumes `ue-computational-geometry-core` diagnostics as its measurement layer.
- **Associated Capability IDs:** `geometry-uv-pack`, `geometry-mesh-optimize`
- **Execution Route:** `RUST_NATIVE` for offline shelf packing and optimization; `UNREAL_CPP` / Geometry Script (`AutoGenerateXAtlasMeshUVs`, `SetMeshUVsFromBoxProjection`, `ApplySimplifyToTolerance`) for native baking and asset save.
- **Primary MCP Tools:** `geometry_uv_pack`, `geometry_mesh_optimize`, `geometry_mesh_inspect`
- **Offline Maturity:** L2 actionable knowledge + L3 executable kernel + L4 offline component verification. L5 live Unreal certification **not claimed**.
- **Coordinates with:** `ue-computational-geometry-core` (diagnostics), `ue-procedural-mesh-engineering` (mesh authoring), `ue-asset-detailing` (UV/collision/LOD checklist), `ue-hard-surface-modeling` (bevels/seams), `blender-uv-texturing` (DCC-side unwrap), `ue-procedural-architecture-generation` (modular kit texel consistency), `ue-asset-import-validation`.

## When To Activate

Activate for UV atlas, UV packing, UV layout/unwrap/UV islands, UV channel or lightmap UV questions, texel density targets, UV seam planning, vertex welding, cluster LODs, LOD chain budgets, vertex-cache/ACMR tuning, and topology cleanup of props or architecture kits.

## Decision Guide: Offline Packer vs Native Unreal UVs

| Need | Use | Notes |
| --- | --- | --- |
| Deterministic atlas layout for rectangular islands (trim sheets, lightmap panels, modular kit panels, decals, signs) | `geometry_uv_pack` | Exact placement receipt, repeatable across machines, no editor or GPU |
| Organic/hard-surface 3D cutting of UV seams and unwrapping arbitrary surfaces | Native `UDynamicMesh` + `AutoGenerateXAtlasMeshUVs` (XAtlas is compiled into UE's Geometry Script) | Kernel packer only arranges rectangles you supply; it does not cut seams |
| Projection UVs for fast blockouts or trim mapping | Native `SetMeshUVsFromBoxProjection` or DCC box projection | Kernel does not project 3D surfaces |
| Final UV channels on a saved `.uasset` | Editor Geometry Script / StaticMeshTools / asset re-import | Kernel returns layout data only; apply via operator-approved script |
| Curvature-aware production decimation | Native `ApplySimplifyToTolerance` / Modeling Mode | `geometry_mesh_optimize` cluster simplify is a fast deterministic LOD pre-pass, not a quadric decimator |

## UV Atlas Standards (UE 5.8.4)

- **Channel 0 (`UV0`):** tiling/unique textures. **Channel 1 (`UV1`):** lightmap UVs; no overlapping islands, keep islands 4–8 px inside the 0–1 border for target lightmap resolution.
- **Texel density:** choose a project target (e.g. 10.24 px/cm = 512 px/m, or 20.48 px/cm = 1024 px/m for hero props) and keep modular pieces on the same density so trim sheets line up.
- **Padding:** in `geometry_uv_pack`, `padding` is in the same units as island `width`/`height` and must be `0..=0.25`. Express islands in metres or UV fractions of the atlas; avoid raw pixel values, where 4 px padding would exceed the limit. Example: islands in metres with `padding: 0.004` at a final 1 m atlas on a 1024 px texture ≈ 4 px gutter.
- **Rotation:** `allow_rotation: true` rotates islands with `height > width` by 90° (`rotated: true`) before shelf packing; keep `false` when text/logos must stay upright.
- **Power of two:** set `power_of_two: true` for console/streaming friendly textures; `min_atlas_size` sets a floor (default `1.0`; e.g. `1.0` m or a UV fraction).
- **Channel packing/detail:** use `ue-surface-imperfections` and `ue-asset-detailing` for the actual texture strategy; this skill only guarantees layout validity.

## UV Packing Algorithm (`geometry_uv_pack`)

- Input: `islands: [{width, height}]` (1..=4096, finite positive, `<= 65536` each), `padding` (`0..=0.25`), `allow_rotation`, `power_of_two`, `min_atlas_size` (`>0..=65536`, default `1.0`).
- Each island is optionally rotated so `width >= height`; islands sort by height descending, then width descending, then original index; shelves are filled left-to-right with a gutter of `padding` around and between islands.
- Candidate bin widths from the next power of two of the widest island (or the widest island if not power-of-two) through a single-shelf width; each is shelf-packed.
- Winner minimizes atlas area, then longest side (prefers square over thin strips), then atlas height, then width. With `power_of_two`, both bin width and resulting height round up to powers of two and respect `min_atlas_size`.
- Placements are returned sorted by original island index with `x`, `y`, `width`, `height`, `rotated`; `occupied_area_ratio` = sum of input island areas ÷ atlas area.
- Normalise placements to 0–1 UV: `u = (x + local_x) / atlas_width`, `v = (y + local_y) / atlas_height` (flip V if your texture convention requires it).

## Topology and LOD Workflow

1. Inspect with `geometry_mesh_inspect`: verify closed/watertight for hard-surface shells; note boundary edges on intended open cards.
2. Weld and clean with `geometry_mesh_optimize` (`weld_epsilon`), then re-inspect.
3. Build LODs: LOD0 full detail; LOD1/LOD2 with `simplify_ratio` (e.g. `0.5`, `0.25`) or native decimation for hero silhouettes; verify each LOD's triangle count and closedness.
4. Reorder index buffers for the vertex cache (`cache_size` 16–64; compare `acmr_before`/`acmr_after`).
5. Pack any rectangular UV islands; export the SVG preview for quick operator review.
6. Native handoff: create `UDynamicMesh`, append buffers, apply/replace UV channel 0 or 1, call `CreateNewStaticMeshAssetFromMeshLODs` for the LOD chain in an operator-approved fixture.

## Quality Gates

| Gate | Pass condition |
| --- | --- |
| Hard-surface shell | `closed && watertight && outward_orientation == true` |
| LOD budget | `output_inspection.triangle_count <= target_triangles` or documented coarse-geometry fallback |
| Index locality | `cache.acmr_after <= cache.acmr_before` (or reorder rejected with reason) |
| UV atlas | All placements inside atlas bounds, no overlap, `occupied_area_ratio` recorded |
| Lightmap UV1 | No overlap, padding >= 4 px at target lightmap resolution, channel present on every LOD |
| Native asset | `.uasset` exists on disk, reopened with expected LOD/triangle counts |

## Troubleshooting

| Problem | Likely cause | Fix |
| --- | --- | --- |
| `padding must be in 0..=0.25` | Islands given in pixels | Convert islands/padding to metres or UV fractions (e.g. `px / atlas_px`) |
| Atlas is a thin strip `1 x 8` | Equal-area layouts tie on area | The kernel prefers the smallest longest side; if still strip-like, split into two atlases or adjust island sizes |
| Lightmap seams/blotches | Overlapping or tight UV1 islands | Regenerate UV1 with padding `>= 4 px`, keep UV1 islands non-overlapping, check lightmap resolution |
| LOD holes after clustering | Thin features collapsed | Lower target ratio, raise base tessellation, or use native feature-preserving simplification |
| Simplify returns triangle count above target | Coarse/regular mesh cannot partially cluster | Accept as fallback (check `achieved_ratio`) or use native decimator |
| UVs stretched on curved prop | Rectangular packer used as unwrapper | Cut seams and unwrap with XAtlas/Blender first, then pack or import |

## References

- [UV atlas and lightmap standards](references/uv-atlas-and-lightmap-standards.md)
- [Topology and LOD troubleshooting](references/topology-and-lod-troubleshooting.md)
- [Provenance and licenses](references/provenance-and-licenses.md)
- [UV layout and LOD chain workflow](workflows/uv-layout-and-lod-chain.md)
- [UV pack request template](templates/uv-pack-request.json)
- [SVG atlas preview template](templates/uv_layout_svg.py)
- [UV pack request schema](schemas/uv-pack-request.schema.json)
