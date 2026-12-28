# LOD Generation Workflow

Generate level-of-detail meshes from a base LOD 0 mesh.

## Prerequisites

- `SM_*`- or `SK_*`-prefixed base mesh authored with applied transforms
- LOD policy defined in asset spec (`count`, `screen_sizes`, `deviation`)

## Steps

1. **Duplicate base mesh** for each LOD level (LOD 1 … LOD N-1).
2. **Apply decimate modifier** (collapse) to each LOD, reducing face count per screen-size tier.
3. **Preserve UVs and materials** across all LODs.
4. **Run `scripts/prepare_lods.py`** — verify LOD count, decreasing screen sizes, valid manifold mesh per LOD, materials preserved.
5. **Export** with LODs embedded in FBX via `scripts/export_asset.py`.
6. **Import into Unreal** with `generate_lods: false` (Blender-generated LODs used).
7. **Verify in Unreal** — LODs present, screen sizes correct, no pop.
8. **Record validation report**.

## Screen sizes

Decreasing thresholds: LOD 0 > LOD 1 > … > LOD N-1. Example: `[0.5, 0.25, 0.1, 0.05]`.

## NOT VERIFIED

Blender not installed. LOD generation NOT VERIFIED until Blender is installed.
