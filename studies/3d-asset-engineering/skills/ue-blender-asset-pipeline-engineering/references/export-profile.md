# Export Profile Reference

Defines export settings per target format. Use `templates/export-profile.md` as the fillable template.

## FBX (game engines — Unreal, Unity)

| Setting | Recommended value | Notes |
|---------|-------------------|-------|
| `apply_unit_scale` | `true` | Bake scene units into geometry |
| `apply_scale_options` | `FBX_SCALE_ALL` | |
| `bake_space_transform` | `true` | Applies rotation to mesh (critical) |
| `object_types` | `MESH, ARMATURE, EMPTY` | |
| `use_mesh_modifiers` | `true` | Evaluate modifiers |
| `mesh_smooth_type` | `FACE` | Smoothing groups |
| `use_armature_deform_only` | `true` | Deform bones only |
| `bake_anim` | `true` | Bake animation |
| `bake_anim_use_all_bones` | `true` | |
| `bake_anim_use_nla_strips` | `true` | |
| `bake_anim_use_all_actions` | `true` | |
| `bake_anim_force_startend_keying` | `true` | |
| `embed_textures` | `true` | Embed textures into FBX |
| `path_mode` | `COPY` | Copy textures alongside |
| `axis_forward` | `-Z` | Unreal convention |
| `axis_up` | `Y` | Unreal convention |

## glTF / GLB (web, AR, general)

| Setting | Recommended value | Notes |
|---------|-------------------|-------|
| `export_format` | `GLB` | Single-file binary preferred |
| `export_apply` | `true` | Apply modifiers |
| `export_materials` | `EXPORT` | |
| `export_image_format` | `AUTO` | PNG; AUTO falls back to JPEG |
| `export_yup` | `true` | Y-up convention |
| `export_animations` | `true` | Toggle off for static |
| `export_morph` | `true` | Shape keys |
| `export_skins` | `true` | Armatures + weights |
| `export_normals` | `true` | |
| `export_tangents` | `false` | Skip unless target needs them |

## USD (VFX pipeline)

| Setting | Recommended value | Notes |
|---------|-------------------|-------|
| `export_animation` | `true` | |
| `export_uvmaps` | `true` | |
| `export_normals` | `true` | |
| `export_materials` | `true` | |
| `use_instancing` | `true` | |
| `export_textures` | `true` | |
| `overwrite_textures` | `true` | |
| Variant: `.usdc` binary (default), `.usd` text, `.usda` ASCII, `.usdz` zipped |

## Texture settings

| Setting | Recommended value |
|---------|-------------------|
| `texture_max_res` | `2048` |
| `texture_format` | `PNG` |
| `color_space` | `sRGB` for color, `Non-Color` for data |
| `embed_textures` | `true` (FBX) |

## Example (FBX for Unreal static mesh)

```json
{
  "format": "fbx",
  "apply_unit_scale": true,
  "apply_scale_options": "FBX_SCALE_ALL",
  "bake_space_transform": true,
  "object_types": ["MESH", "ARMATURE", "EMPTY"],
  "use_mesh_modifiers": true,
  "mesh_smooth_type": "FACE",
  "use_armature_deform_only": true,
  "bake_anim": false,
  "embed_textures": true,
  "path_mode": "COPY",
  "axis_forward": "-Z",
  "axis_up": "Y",
  "texture_max_res": 2048
}
```

## Validation

The export profile is validated by `tests/test_export_profile.py`. `format` must be one of `fbx`, `glb`, `usd`; `axis_up` must be `Y` or `Z`; `axis_forward` must be `-Z` or `Z`.