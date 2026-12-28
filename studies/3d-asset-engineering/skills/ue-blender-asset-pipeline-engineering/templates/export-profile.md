# Export Profile Template

Copy and fill for each export target. Validate with `tests/test_export_profile.md`.

```json
{
  "format": "fbx|glb|usd",
  "apply_unit_scale": <bool>,
  "apply_scale_options": "FBX_SCALE_ALL|FBX_SCALE_UNIFORM",
  "bake_space_transform": <bool>,
  "object_types": [ "MESH", "ARMATURE", "EMPTY" ],
  "use_mesh_modifiers": <bool>,
  "mesh_smooth_type": "FACE|EDGE|NONE",
  "use_armature_deform_only": <bool>,
  "bake_anim": <bool>,
  "bake_anim_use_all_bones": <bool>,
  "bake_anim_use_nla_strips": <bool>,
  "bake_anim_use_all_actions": <bool>,
  "bake_anim_force_startend_keying": <bool>,
  "embed_textures": <bool>,
  "path_mode": "COPY|RELATIVE|ABSOLUTE|STRIP",
  "axis_forward": "-Z|Z",
  "axis_up": "Y|Z",
  "export_format": "GLB|GLTF_SEPARATE|EMBEDDED",
  "export_apply": <bool>,
  "export_materials": "EXPORT|NONE",
  "export_image_format": "AUTO|PNG|JPEG",
  "export_yup": <bool>,
  "export_animations": <bool>,
  "export_morph": <bool>,
  "export_skins": <bool>,
  "export_normals": <bool>,
  "export_tangents": <bool>,
  "texture_max_res": <max-texture-resolution>,
  "texture_format": "PNG|JPEG",
  "variants": [ "usdc|usd|usda|usdz" ]
}
```

## Format-specific notes

### FBX (game engines)

Set `bake_space_transform: true`, `axis_forward: -Z`, `axis_up: Y`, `embed_textures: true`, `path_mode: COPY`.

### glTF / GLB (web, AR)

Set `export_yup: true`, `export_format: GLB`, `export_apply: true`.

### USD (VFX)

Set `use_instancing: true`, `export_textures: true`. Variant `.usdc` binary default.

## Example (FBX for Unreal static mesh)

```json
{
  "format": "fbx",
  "apply_unit_scale": true,
  "apply_scale_options": "FBX_SCALE_ALL",
  "bake_space_transform": true,
  "object_types": [ "MESH", "ARMATURE", "EMPTY" ],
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

## Validation rules

- `format` must be `fbx`, `glb`, or `usd`.
- `axis_up` must be `Y` or `Z`.
- `axis_forward` must be `-Z` or `Z`.
