# Unreal Import Conventions

Conventions for importing Blender-exported assets into Unreal Engine 5.8.4.

## Axes & units

- Blender scene units: **meters** (Unreal default).
- Apply transforms (location/rotation/scale) before export.
- FBX: `axis_up='Y', axis_forward='-Z'`.
- glTF: `export_yup=True`.
- Do not rely on engine-side reorientation.

## Naming

| Prefix | Meaning |
|--------|---------|
| `SM_` | Static mesh render geometry |
| `SK_` | Skeletal mesh |
| `UCX_` | Convex hull collision |
| `UBX_` | Box collision |
| `USP_` | Sphere collision |
| `UCP_` | Capsule collision |
| `UM_` | Material |

Collider name matches render mesh exactly: `SM_Chair` → `UCX_SM_Chair_01`, `_02`, etc.

## Import settings

| Setting | Recommended value | Notes |
|---------|-------------------|-------|
| `combine_meshes` | `false` | Keep separate meshes |
| `auto_collision` | `false` | Use custom `UCX_` hulls |
| `generate_lods` | `false` | Use Blender-generated LODs |
| `convert_units` | `false` | Blender already in meters |
| `import_uniform_scale` | `1.0` | No rescaling |

## Content browser path

`/Game/Assets/[Category]/[AssetName]` — e.g. `/Game/Assets/Props/SM_Chair_01`.

## Validation

After import, verify in Unreal:
- Hull count matches `UCX_` count
- No openings / non-manifold collision
- Scale matches Blender (1 meter = 1 Unreal unit)
- Smoothing groups present (`mesh_smooth_type='FACE'`)
- LODs present and screen sizes correct
- Materials assigned (Principled BSDF → Unreal Material)
