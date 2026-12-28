# Asset workflow, budgets and naming

## Quality profiles

Budgets are code-defined in `blender_asset_mcp/pipeline/profiles.py` and always
reported live by `pipeline_status` under `profiles`. The table below matches
the current implementation; when it and `pipeline_status` disagree, trust the
tool output.

| Profile | Display name | Max triangles | Max vertices | Max materials | Max texture | Max LODs | n-gons | Collision required | Nanite allowed |
|---|---|---:|---:|---:|---:|---:|---|---|---|
| `prototype` | Prototype | 5,000 | 8,000 | 2 | 1024 | 1 | allowed | no | no |
| `standard` | Standard | 25,000 | 40,000 | 3 | 2048 | 3 | forbidden | yes | no |
| `high` | High Quality | 100,000 | 160,000 | 4 | 4096 | 4 | forbidden | yes | yes (opt-in) |
| `cinematic` | Cinematic | 500,000 | 800,000 | 8 | 8192 | 5 | allowed | yes | yes (opt-in) |

All four profiles require UVs, applied transforms and at least one material by
default. `standard` is the default profile unless configuration overrides it.

Guidance:

- Start from the profile the user asked for. If none was named, use the
  pipeline default reported by `pipeline_status`.
- Never silently raise the profile to pass validation. Say which budget is
  exceeded and let the user decide between reducing the asset and changing the
  profile.
- Avoid repeated exports/imports: check the manifest fingerprint first. A
  verified import with an unchanged fingerprint is skipped on purpose.

## Naming conventions

| Kind | Convention | Example |
|---|---|---|
| Asset name (library) | lowercase snake_case, 2-64 chars, starts with a letter | `wooden_crate_01` |
| Static mesh object / Unreal asset | `SM_<asset_name>` | `SM_wooden_crate_01` |
| Skeletal mesh object / Unreal asset | `SK_<asset_name>` | `SK_hero_01` |
| Material | `M_<Name>` or `MI_<Name>` | `M_wood` |
| Texture | `T_<asset_name>_<Role>` | `T_wooden_crate_01_BaseColor` |
| Texture role suffixes | `BaseColor`, `Normal`, `Roughness`, `Metallic`, `AO`, `ORM`, `Height`, `Emissive`, `Opacity` | `T_crate_Normal` |
| LOD | `<mesh>_LOD<n>` | `SM_crate_01_LOD1` |
| Collision | `UCX_` convex, `UBX_` box, `UCP_` capsule, `USP_` sphere, `UBS_` convex-block | `UCX_SM_crate_01_01` |

The pipeline's `naming.*` rules are warnings, not export blockers, but naming
mismatches make Unreal assets harder to find and may cause texture-role
heuristics to miss a texture. The asset_name itself is strictly validated and
rejects path separators, dots, spaces and upper-case letters.

Textures are classified by suffix/token heuristics (`BaseColor`/`Albedo`/
`Diffuse`/`Color`, `Normal`, `Roughness`, `Metallic`, `AO`, `ORM`, `Height`,
`Emissive`, `Opacity`). Unrecognized names become role `unknown` and do not
block export, but they are not wired to automatic sRGB/compression settings.

## Asset types and library categories

| `asset_type` | Category folder | Unreal mesh class | Animations |
|---|---|---|---|
| `prop` | `Props` | StaticMesh | no by default |
| `environment` | `Environment` | StaticMesh | no by default |
| `character` | `Characters` | SkeletalMesh | yes by default |

Accepted aliases are documented in `directories.py` (`props`, `environments`,
`level`, `skeletal`, `static_mesh`, ...). Prefer the canonical three.

## Library layout

```
<library_root>/
  Assets/
    Props/<asset_name>/
      Materials/    material descriptors (M_<name>.json)
      Textures/     packaged PNG/JPEG copies (T_<asset>_<Role>.png|jpg)
      Meshes/       exported mesh (fbx | glb | gltf)
      Exports/      exporter staging copies
      Manifests/    <asset>.manifest.json, <asset>.unreal_import.json,
                    <asset>.unreal_import.py, <asset>.unreal_report.json
      Validation/   <asset>.blender_validation.json,
                    <asset>.unreal_validation.json, <asset>.feedback_loop.json
    Environment/<asset_name>/...
    Characters/<asset_name>/...
  Logs/
    pipeline.jsonl  structured events (rotated by size)
```

Default `<library_root>` is `<BLENDER_MCP_WORKSPACE>/library`; the workspace
defaults to `~/blender-asset-mcp/workspace`. Nothing is hardcoded to an absolute
machine path.

## Blender workflow checklist

1. `begin_operation` (checkpoint created) and `get_scene_info`.
2. Model with typed tools; keep the mesh clean (no loose geometry, no n-gons
   when the profile forbids them, consistent normals).
3. PBR materials and saved PNG/JPEG textures named `T_<asset>_<Role>`.
4. UVs on every mesh.
5. LODs via `create_lod` within `max_lods`; collision via
   `create_box_collision` or `create_convex_collision` (which produce `UCX_`
   objects).
6. Apply rotation and scale; put the origin at the intended pivot; keep scale
   in metres.
7. `render_preview`, read the image, fix, render again.
8. `end_operation` / `save_blend` when appropriate.
9. `pipeline_validate_asset` -> fix -> `pipeline_export_asset` (both with
   explicit `objects`).
10. Unreal handoff (see `unreal-handoff.md`).
