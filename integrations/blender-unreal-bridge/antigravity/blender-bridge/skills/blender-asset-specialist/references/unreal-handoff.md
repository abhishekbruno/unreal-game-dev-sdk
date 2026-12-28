# Unreal handoff

## Destination layout

```
<unreal_content_root>/<Category>/<asset_name>/
  Meshes/     SM_<asset_name> (static) or SK_<asset_name> (skeletal)
  Textures/   T_<name>
  Materials/  MI_<Name> (material instances) or script-created materials
```

`<unreal_content_root>` defaults to `/Game/GeneratedAssets` and is configurable
(`BLENDER_ASSET_UNREAL_CONTENT_ROOT` or the pipeline config file). It must start
with `/Game/` and may contain only letters, digits, `_` and `-` per segment.

The generated Unreal script only saves assets it owns and excludes everything
outside the asset's destination folders. It refuses to run when that folder
contains unsaved dirty packages, or when it already holds assets and
`allow_overwrite` is false. With `allow_overwrite=true` (default) it replaces
assets inside this asset's own destination folder only. It never saves the level.

## Artifacts written by `pipeline_plan_unreal_import` / `pipeline_request_unreal_import`

| File | Purpose |
|---|---|
| `Manifests/<asset>.unreal_import.json` | Machine-readable request: asset identity, fingerprint, folders, mesh task and options, texture tasks (role, object path, sRGB, compression hints), material tasks, LOD levels, collision policy, Nanite decision, overwrite/force flags, script/report paths. |
| `Manifests/<asset>.unreal_import.py` | Self-contained Unreal Python script that reads the request, imports, verifies and writes the report. |
| `Manifests/<asset>.unreal_report.json` | Written by the script **inside Unreal**; absent until the script actually runs. |

Import request schema id: `blender_asset_unreal_import_request/1`.
Report schema id: `blender_asset_unreal_import_report/1`.

Key request fields:

- `mesh`: `format` (`fbx`/`glb`/`gltf`), `source_path`, `destination_path`,
  `object_name`, `object_path`, `import_pipeline` (`fbx` or `interchange`),
  `import_as_skeletal`, `import_animations`, and `options`
  (`combine_meshes`, `auto_generate_collision=false`, `import_materials=false`,
  `import_textures=false`, `one_convex_hull_per_ucx=true`).
- `textures[]`: `name`, `role`, `source_path`, `object_path`,
  `srgb` (true for basecolor/emissive, false for data maps) and settings hints.
- `materials[]`: `name`, `unreal_name`, descriptor path, optional resolved
  `parent_material` (only if supplied in `parent_materials`), texture
  assignments.
- `lods`: static-mesh LOD levels derived from the profile LOD budget when
  `build_lods=true`; count 1 (disabled) for skeletal meshes, prototype, or
  `build_lods=false`.
- `collision`: `mode` is `from_ucx_in_fbx`, `convex_fallback`, `none` or
  `not_configured` (skeletal). `auto_generate_collision` is always false.
- `nanite`: `{requested, eligible, enabled, reason}` - `enabled` is true only
  when the caller explicitly requested it **and** the asset is static, the
  profile allows it, the UE major version is 5+ (when supplied) and the
  rendering API is a Nanite-capable one (when supplied).
- `allow_overwrite`, `force_reimport`: passed through to the script.

## Running the generated script

Two supported channels, both owned by the existing Unreal workflow:

1. **Through the existing Unreal MCP** - `pipeline_request_unreal_import` calls
   an allowed import tool when the configured gateway exposes one. The
   pipeline's `StdioMcpGateway` speaks newline-delimited JSON-RPC over stdio
   (`initialize`, `notifications/initialized`, `tools/list`, `tools/call`). An
   import tool is recognized when its name looks import-related and its input
   schema has `request_path` (string) or `import_request` / `request` /
   `payload` (object). A dict payload is preferred when both exist; tool order
   is respected. `not_configured` and `blocked_by_gateway` are normal, honest
   outcomes when the existing MCP is absent or fail-closed (for example a
   read-only inspection gateway).
2. **Operator flow** - run the script inside the Unreal Editor (console:
   `py "<path>/<asset>.unreal_import.py"`, optionally followed by the request
   path). A sibling `unreal_import.json` next to the script takes precedence
   over the embedded default request path. This is the intended route when the
   gateway does not allow imports.

After either channel produces a report, call
`pipeline_record_import_result(asset_name, asset_type, report_path=...)` (or
pass the report inline as `report=`).

## Configuration for the existing Unreal MCP

By default the pipeline has **no** Unreal MCP command configured; it still
writes the request and script. To let `pipeline_request_unreal_import` call an
existing Unreal MCP stdio server, set one of:

`<workspace>/pipeline_config.json`:

```json
{
  "unreal": {
    "command": "python",
    "args": ["C:/path/to/existing/unreal/mcp_server.py"],
    "timeout_s": 60
  }
}
```

or environment variables:

```powershell
$env:BLENDER_ASSET_UNREAL_MCP_COMMAND = "python"
$env:BLENDER_ASSET_UNREAL_MCP_ARGS = '["C:/path/to/existing/unreal/mcp_server.py"]'
$env:BLENDER_ASSET_UNREAL_MCP_TIMEOUT = "60"
```

The pipeline does not create, install, restart or modify that server. If the
existing MCP is an HTTP endpoint, point the command at the existing stdio
gateway/bridge that fronts it; do not expose ad-hoc direct HTTP calls in this
pipeline.

## Unreal verification report

The script writes JSON with `status` in `verified`, `warning`, `failed`,
`blocked` or `skipped_unchanged`, plus `fingerprint`, `executed_at`, `mesh`
(imported flag, object path, collision summary), `textures[]`, `materials[]`,
`lods`, `saved_assets`, `save_failures`, `existing_assets` and `issues[]`.

The pipeline then classifies issues by owner:

| Owner | Typical codes | Who acts |
|---|---|---|
| `blender` | geometry/UV/material/texture rule codes, `texture_missing_on_disk` | Blender repair, re-export, re-import |
| `unreal` | `mesh_import_failed`, `mesh_missing_after_import`, `texture_missing_after_import`, `material_instance_missing`, `collision_missing_after_import`, `lod_missing_after_import`, `save_failed`, warning codes | existing Unreal MCP / operator; re-import |
| `environment` | `report_fingerprint_mismatch`, `destination_not_clean`, blocked/missing Unreal module or report | operator/environment; not automatically retried |

## Idempotency and fingerprints

- The manifest `fingerprint` is a SHA-256 over the sorted relative paths and
  bytes of the exported mesh, packaged textures and material descriptors.
- Re-planning with an unchanged fingerprint after a verified import marks the
  plan `verified`/`already_imported` and the script yields
  `skipped_unchanged` instead of re-importing.
- A new export changes the fingerprint; the old report no longer matches and
  is discarded at plan time so a stale report cannot be mistaken for the new
  deliverable.
- `force_reimport=true` bypasses the skip for operators who really need to
  re-import the same bytes.
