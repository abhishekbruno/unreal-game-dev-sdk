# Asset Specification Template

Copy and fill for each asset. Validate with `tests/test_asset_spec.py`.

```json
{
  "asset_id": "<unique-id>",
  "asset_type": "static_mesh|skeletal_mesh|prop|environment_piece",
  "name": "<SM_|SK_>-prefixed Unreal asset name",
  "mesh_stats_budget": {
    "verts": <max-verts>,
    "faces": <max-faces>
  },
  "material_policy": {
    "shader": "principled_bsdf",
    "max_slots": <max-material-slots>
  },
  "collision_policy": "none|simple|complex|custom",
  "collision_prefix": "UCX_|UBX_|USP_|UCP_",
  "collision_count": <num-hulls>,
  "lod_policy": {
    "count": <num-lods>,
    "screen_sizes": [<lod0>, <lod1>, ...]
  },
  "export_format": "fbx|glb|usd",
  "axis_up": "Y|Z",
  "axis_forward": "-Z|Z",
  "units": "meters|centimeters",
  "unreal_import_settings": {
    "combine_meshes": <bool>,
    "auto_collision": <bool>,
    "generate_lods": <bool>
  },
  "output_path": "<absolute-export-path>",
  "tags": [ "<tag>", ... ]
}
```

## Required fields

`asset_id`, `asset_type`, `name`, `mesh_stats_budget`, `material_policy`, `collision_policy`, `export_format`, `axis_up`, `axis_forward`, `units`, `output_path`.

## Naming rules

- `name` must start with the correct prefix for `asset_type`.
- `collision_prefix` must be one of `UCX_`, `UBX_`, `USP_`, `UCP_` (or omitted when `collision_policy` is `none`).

## Example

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
