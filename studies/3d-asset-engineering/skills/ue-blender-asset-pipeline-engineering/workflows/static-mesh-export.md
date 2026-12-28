# Static Mesh Export Workflow

Export a static mesh from Blender to Unreal 5.8.4.

## Prerequisites

- Asset spec with `asset_type: static_mesh`
- Export profile with `format: fbx` (recommended) or `glb`/`usd`
- `SM_`-prefixed render mesh authored in Blender

## Steps

1. **Apply transforms** on the `SM_*` render mesh.
2. **Recompute normals** — Edit Mode → select all → Normals → Make Consistent (outside).
3. **Remove doubles** — threshold 0.0001.
4. **Run `scripts/validate_mesh.py`** — manifold, normals, UVs, polycount budget, `SM_` naming.
5. **Run `scripts/prepare_collision.py`** — generate `UCX_SM_*` hulls (or `UBX_`/`USP_`/`UCP_`).
6. **Run `scripts/prepare_lods.py`** — LOD levels per `lod_policy`.
7. **Run `scripts/export_asset.py`** with FBX export profile:
   - `axis_up='Y', axis_forward='-Z'`
   - `bake_space_transform=True`
   - `embed_textures=True, path_mode='COPY'`
   - `use_mesh_modifiers=True, mesh_smooth_type='FACE'`
   - `bake_anim=False` (static)
8. **Verify output** — file exists, nonempty, size within budget.
9. **Import into Unreal** via `unreal-mcp` — `auto_collision: false`, `generate_lods: false`, `combine_meshes: false`.
10. **Record validation report**.

## Export profile (FBX for Unreal static mesh)

See `references/export-profile.md` — FBX section.

## NOT VERIFIED

Blender not installed; bridge endpoint not reachable. All steps NOT VERIFIED until Blender is installed and Unreal Editor is running with the bridge.
