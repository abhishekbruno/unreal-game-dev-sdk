# Skeletal Mesh Export Workflow

Export a rigged/animated skeletal mesh from Blender to Unreal 5.8.4.

## Prerequisites

- Asset spec with `asset_type: skeletal_mesh`
- Export profile with `format: fbx`
- `SK_`-prefixed skeletal mesh with armature authored in Blender

## Steps

1. **Apply transforms** on the `SK_*` mesh and armature.
2. **Verify skin weights** — ≤4 bones per vertex (Unreal limit).
3. **Run `scripts/validate_mesh.py`** — manifold, normals, UVs, polycount, `SK_` naming, bone count.
4. **Run `scripts/prepare_collision.py`** — `UCX_SK_*` hulls for the base pose.
5. **Bake animation** — NLA strips, all actions, force start/end keying.
6. **Run `scripts/export_asset.py`** with FBX export profile:
   - `axis_up='Y', axis_forward='-Z'`
   - `bake_space_transform=True`
   - `object_types: MESH, ARMATURE, EMPTY`
   - `use_mesh_modifiers=True, use_armature_deform_only=True`
   - `bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=True, bake_anim_force_startend_keying=True`
   - `embed_textures=True, path_mode='COPY'`
7. **Verify output** — file exists, nonempty, animation present.
8. **Import into Unreal** via `unreal-mcp` — skeletal mesh import, animation imported.
9. **Record validation report**.

## Bone limit

Unreal supports ≤4 bone influences per vertex. Exceeding this causes weight clamping or import failure.

## NOT VERIFIED

Blender not installed; bridge endpoint not reachable. All steps NOT VERIFIED until Blender is installed and Unreal Editor is running with the bridge.
