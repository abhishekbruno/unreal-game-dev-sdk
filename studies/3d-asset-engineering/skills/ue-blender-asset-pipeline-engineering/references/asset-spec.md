# Asset Specification Reference

Defines every asset before authoring. Use `templates/asset-spec.md` as the fillable template.

## Required fields

| Field | Description | Example |
|-------|-------------|---------|
| `asset_id` | Unique identifier | `prop_chair_01` |
| `asset_type` | `static_mesh`, `skeletal_mesh`, `prop`, `environment_piece` | `static_mesh` |
| `name` | Unreal asset name with prefix | `SM_Chair_01` |
| `mesh_stats_budget` | Max verts / faces / tris | `{verts: 50000, faces: 100000}` |
| `material_policy` | Principled BSDF only; texture slots | `principled_bsdf, max_slots: 8` |
| `collision_policy` | `none`, `simple`, `complex`, `custom` | `custom` |
| `collision_prefix` | `UCX_` / `UBX_` / `USP_` / `UCP_` | `UCX_` |
| `lod_policy` | `none` / count + screen sizes | `{count: 4, screens: [0.5, 0.25, 0.1, 0.05]}` |
| `export_format` | `fbx`, `glb`, `usd` | `fbx` |
| `axis_up` | `Y` or `Z` | `Y` |
| `axis_forward` | `-Z` or `Z` | `-Z` |
| `units` | `meters` or `centimeters` | `meters` |
| `unreal_import_settings` | combine meshes, auto collision, LOD gen | `{combine: false, auto_collision: false, lod_gen: false}` |
| `output_path` | Export file path | `/exports/SM_Chair_01.fbx` |

## Optional fields

| Field | Description |
|-------|-------------|
| `rig_policy` | For skeletal meshes: bone count, weight limit |
| `animation_policy` | Actions to bake, frame range |
| `texture_max_res` | Max texture resolution (e.g. 2048) |
| `normal_map_policy` | Bake high-poly to normal map on low-poly cage |
| `uv_channels` | Required UV channels and purposes |
| `vertex_color_policy` | Use vertex colors? channels? |
| `tags` | Free-form tags for filtering |

## Example (static mesh)

```json
{
  "asset_id": "prop_chair_01",
  "asset_type": "static_mesh",
  "name": "SM_Chair_01",
  "mesh_stats_budget": { "verts": 50000, "faces": 100000 },
  "material_policy": { "shader": "principled_bsdf", "max_slots": 8 },
  "collision_policy": "custom",
  "collision_prefix": "UCX_",
  "collision_count": 3,
  "lod_policy": { "count": 4, "screen_sizes": [0.5, 0.25, 0.1, 0.05] },
  "export_format": "fbx",
  "axis_up": "Y",
  "axis_forward": "-Z",
  "units": "meters",
  "unreal_import_settings": { "combine_meshes": false, "auto_collision": false, "generate_lods": false },
  "output_path": "/exports/SM_Chair_01.fbx",
  "tags": [ "furniture", "prop", "static" ]
}
```

## Validation

The asset spec is validated by `tests/test_asset_spec.py`. All required fields must be present; `name` must match its prefix convention; `export_format` must be one of `fbx`, `glb`, `usd`; `units` must be `meters` (Unreal default).