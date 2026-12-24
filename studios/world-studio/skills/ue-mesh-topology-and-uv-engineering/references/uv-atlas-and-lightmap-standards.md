# UV Atlas and Lightmap Standards

## Units and scaling

`geometry_uv_pack` treats island sizes and padding in one consistent unit. Two practical conventions:

1. **Metres (recommended for world kits):** each island is the real width/height in metres of the surface it covers at the chosen texel density. Example: a 2 m × 1 m wall panel at 10.24 px/cm (1024 px per 2 m) is `width: 2.0, height: 1.0`; `padding: 0.004` is 4 mm ≈ 2 px at that density — use `0.008` (≈ 4 px at 1024 px/2 m).
2. **UV fractions of a target atlas:** island widths/heights are the fraction of the final atlas they should occupy (e.g. `0.25 × 0.125`); padding like `0.004`–`0.016` is then directly the UV gutter (4–16 px at 1024).

Do **not** pass raw pixel dimensions: padding is capped at `0.25` input units, so 4 px padding would be rejected.

After packing, convert to texture coordinates per island:

```
u = (placement.x + local_x) / atlas_width
v = (placement.y + local_y) / atlas_height
```

If your material samples with V down, use `1 - v`; keep the convention identical for all islands.

## Atlas budgets

| Atlas use | Guidance |
| --- | --- |
| Trim sheet / tiling set | Rectangular strips pack well; keep texel density constant across strips |
| Modular architecture kit | Pack per material family; power-of-two atlas (`1024`/`2048` typical on RTX 2050 4 GB) |
| Lightmap UV1 | Never rotate along diagonal seams; keep 4–8 px border at target lightmap resolution; no overlap |
| Decals / signs | `allow_rotation: false` when text orientation matters |
| Small props batch | Group by shared material; prefer one 1024 atlas over several 512s when VRAM streaming matters |

## Preview and verification

Use `templates/uv_layout_svg.py` on the `geometry_uv_pack` report JSON to produce a deterministic SVG with atlas border, placements, padding and rotated/island labels. Record `occupied_area_ratio`; ratios below ~0.55 usually mean the island set should be split or re-authored.

## Native Unreal UV functions (UE 5.8.4)

| Task | Function |
| --- | --- |
| Generate channel UVs with XAtlas inside editor | `UGeometryScriptLibrary_MeshUVFunctions::AutoGenerateXAtlasMeshUVs(UDynamicMesh*, int UVSetIndex, FGeometryScriptXAtlasOptions, UGeometryScriptDebug*)` |
| Planar/box projection | `UGeometryScriptLibrary_MeshUVFunctions::SetMeshUVsFromBoxProjection(...)` |
| Inspect UV area/bounds/validity | `MeshUVFunctions.h` UV-set dimension/area query functions |
| Assign material per UV region | `AppendBuffersToMesh` per material ID or per-triangle material IDs |

The kernel packer output is layout data; bake it into a `UDynamicMesh` via Geometry Script or the DCC before saving the StaticMesh asset.
