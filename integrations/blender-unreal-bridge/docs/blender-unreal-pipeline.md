# Blender → Unreal Asset Pipeline

Reference for the additive `pipeline_*` tools registered on the Blender Asset MCP
server, their configuration, artifacts and the Unreal handoff contract. For the
component-level view see [architecture.md](architecture.md); for what has and has
not been executed see [testing-status.md](testing-status.md).

The pipeline is **additive**: the 126 original Blender tools are unchanged, and the
9 new tools call them in-process. Unreal is only ever reached through an existing
Unreal MCP that you configure (optional) or through operator-run artifacts.

## 1. Enable it

The pipeline ships inside the existing server. Nothing extra is installed.

- **Run the server directly** (unchanged entry point):
  `python server/server.py` (or the installed `blender-asset-mcp` executable).
- **Run it as an Antigravity plugin** (`blender-bridge`, MCP server key `blender`):

  ```bash
  python scripts/stage_antigravity_plugin.py            # build + validate (agy --strict)
  python scripts/stage_antigravity_plugin.py --install  # only after validation passes
  ```

  Staging writes `build/antigravity/blender-bridge/` containing the plugin files
  (`plugin.json`, `mcp_config.json`, `assets/`, `skills/`, `rules/`, `scripts/run_server.py`)
  plus a bundled `server/` copy. `--install` runs `agy plugin install <staged dir>`; it
  never writes `~/.gemini/config` by hand. The staged launcher can be checked without
  Antigravity: `python build/antigravity/blender-bridge/scripts/run_server.py --check`.

Prerequisites for live Blender work are unchanged: **Blender 5.2+** with the **AI
Bridge** extension enabled and the bridge started (3D viewport → **N** → **AI Bridge** →
**Start Bridge**), plus Python 3.10+ with `mcp>=2.2` for the server. The pipeline never
installs Blender, never auto-starts Blender, and reports `blocked` when Blender is
unreachable.

## 2. Configuration

Resolution order (later wins): built-in defaults → optional JSON config file →
environment variables.

| Setting | JSON key | Environment variable | Default |
|---|---|---|---|
| Library root | `library_root` | `BLENDER_ASSET_LIBRARY` | `<workspace>/library` |
| Unreal content root | `unreal_content_root` | `BLENDER_ASSET_UNREAL_CONTENT_ROOT` | `/Game/GeneratedAssets` |
| Default profile | `default_profile` | `BLENDER_ASSET_DEFAULT_PROFILE` | `standard` |
| Feedback retries | `max_retries` | `BLENDER_ASSET_MAX_RETRIES` | `2` (allowed 0..5) |
| Export timeout (s) | `export_timeout_s` | `BLENDER_ASSET_EXPORT_TIMEOUT` | `240` |
| Unreal MCP command | `unreal.command` | `BLENDER_ASSET_UNREAL_MCP_COMMAND` | unset |
| Unreal MCP args | `unreal.args` (array) | `BLENDER_ASSET_UNREAL_MCP_ARGS` (JSON array) | `[]` |
| Unreal MCP timeout (s) | `unreal.timeout_s` | `BLENDER_ASSET_UNREAL_MCP_TIMEOUT` | `60` |
| Config file path | — | `BLENDER_ASSET_PIPELINE_CONFIG` | `<workspace>/pipeline_config.json` if present |

`<workspace>` is the existing `BLENDER_MCP_WORKSPACE` (default
`~/blender-asset-mcp/workspace`). Relative `library_root` values in the JSON file are
resolved against the workspace. `workspace_root` itself is not configurable in the JSON
file.

`pipeline_config.json` example:

```json
{
  "library_root": "library",
  "unreal_content_root": "/Game/GeneratedAssets",
  "default_profile": "standard",
  "max_retries": 2,
  "export_timeout_s": 240,
  "unreal": {
    "command": "python",
    "args": ["C:/tools/existing-unreal-mcp/server.py"],
    "timeout_s": 60
  }
}
```

Validation rules: `unreal_content_root` must start with `/Game/` and use only
`A-Z a-z 0-9 _ -` per segment; profiles must be one of the four names;
`max_retries` is an integer 0..5; timeouts must be positive numbers; unknown keys in the
config file are ignored. Invalid configuration becomes an `invalid_request` tool result
naming the problem. `pipeline_status` returns the resolved `config` (no secrets).

### Connecting the existing Unreal MCP

The pipeline does not create, install, modify or restart an Unreal MCP. If you already
have one that speaks MCP over stdio (newline-delimited JSON-RPC: `initialize`,
`notifications/initialized`, `tools/list`, `tools/call`), point `unreal.command`,
`unreal.args` and `unreal.timeout_s` at it. The pipeline uses it read-only for probing
and calls at most one import tool per request, only when that tool is advertised as
accepting an import request. A fail-closed or read-only gateway (such as the
`inspection_gateway.py` in `<unreal-antigravity-bridge>`) is
respected: the result is `blocked_by_gateway` with `executed=false` and the operator
runs the generated script instead. There is no direct HTTP path and no fallback that
bypasses the gateway.

## 3. Quality profiles

`pipeline_status` returns these live under `profiles`; `profiles.py` is authoritative.

| Name | Display | Max triangles | Max vertices | Max materials | Max texture | Max LODs | n-gons | Collision required | Nanite allowed |
|---|---|---:|---:|---:|---:|---:|---|---|---|
| `prototype` | Prototype | 5,000 | 8,000 | 2 | 1024 | 1 | allowed | no | no |
| `standard` | Standard | 25,000 | 40,000 | 3 | 2048 | 3 | forbidden | yes | no |
| `high` | High Quality | 100,000 | 160,000 | 4 | 4096 | 4 | forbidden | yes | yes (opt-in) |
| `cinematic` | Cinematic | 500,000 | 800,000 | 8 | 8192 | 5 | allowed | yes | yes (opt-in) |

All profiles require UVs, applied rotation/scale and at least one material. Nanite is
never enabled automatically: `nanite=true` must be requested, the asset must be a static
mesh, the profile must allow it, and (when supplied) `ue_version` must be 5+ and
`rendering_api` must be Nanite-capable (`dx12`, `d3d12`, `vulkan`, `metal`, `sm6`, `sm5`, ...).

## 4. Library layout

```
<library_root>/
  Assets/
    Environment/<asset_name>/     asset_type "environment"
    Characters/<asset_name>/      asset_type "character" (skeletal)
    Props/<asset_name>/           asset_type "prop"
      Materials/   <material>.json descriptors (name, unreal_name, parameters/textures)
      Textures/    T_<asset>_<Role>.png|jpg packaged copies
      Meshes/      <asset>.fbx | .glb | .gltf
      Exports/     exporter staging copies
      Manifests/   <asset>.manifest.json
                   <asset>.unreal_import.json
                   <asset>.unreal_import.py
                   <asset>.unreal_report.json      (only after the Unreal script runs)
      Validation/  <asset>.blender_validation.json
                   <asset>.unreal_validation.json
                   <asset>.feedback_loop.json
  Logs/
    pipeline.jsonl
```

`asset_name` must match `^[a-z][a-z0-9_]{1,63}$`. `asset_type` accepts `prop`,
`environment`, `character` (plus documented aliases such as `props`, `level`,
`skeletal`, `static_mesh`). All paths derived from manifest entries are resolved inside
the asset directory; absolute paths, drive letters and `..` are rejected.

Every asset keeps its own copy of the six folders, so the layout is always
`Assets/{Environment,Characters,Props}/<asset>/{Materials,Textures,Meshes,Exports,Manifests,Validation}`.

## 5. Manifest

`Manifests/<asset>.manifest.json` (schema version 1) is the single source of truth,
updated atomically after validation, export, plan/request, report ingestion and each
feedback loop run.

```json
{
  "schema_version": 1,
  "asset_name": "wooden_crate_01",
  "asset_type": "prop",
  "category": "Props",
  "source_application": "blender",
  "export_format": "fbx",
  "quality_profile": "standard",
  "created_at": "2026-01-01T00:00:00Z",
  "updated_at": "2026-01-01T00:05:00Z",
  "source": {
    "application": "blender",
    "blender_version": "5.2.2",
    "objects": ["SM_wooden_crate_01", "UCX_SM_wooden_crate_01_01"],
    "analysis": { "...": "raw response from analyze_game_asset" },
    "blender_validation": { "...": "raw response from validate_game_asset" }
  },
  "files": {
    "mesh": "Meshes/wooden_crate_01.fbx",
    "textures": [
      {
        "name": "T_wooden_crate_01_BaseColor",
        "source_name": "wood_basecolor",
        "role": "basecolor",
        "path": "Textures/T_wooden_crate_01_BaseColor.png",
        "format": "png",
        "width": 1024, "height": 1024, "bytes": 12345, "sha256": "..."
      }
    ],
    "materials": [
      {
        "name": "M_wood",
        "unreal_name": "M_wood",
        "path": "Materials/M_wood.json"
      }
    ]
  },
  "validation": {
    "geometry":  { "status": "passed", "rules": [ { "rule": "...", "status": "passed", "message": "...", "details": {} } ] },
    "uv":        { "status": "passed", "rules": [] },
    "materials": { "status": "passed", "rules": [] },
    "textures":  { "status": "passed", "rules": [] },
    "naming":    { "status": "warning", "rules": [] },
    "export":    { "status": "passed", "rules": [] },
    "overall": "warning"
  },
  "unreal": {
    "import_status": "verified",
    "destination": "/Game/GeneratedAssets/Props/wooden_crate_01",
    "mesh_object_path": "/Game/GeneratedAssets/Props/wooden_crate_01/Meshes/SM_wooden_crate_01",
    "import_request": "Manifests/wooden_crate_01.unreal_import.json",
    "import_script": "Manifests/wooden_crate_01.unreal_import.py",
    "fingerprint": "<deliverable fingerprint>",
    "imported_fingerprint": "<deliverable fingerprint>",
    "nanite": { "requested": false, "eligible": false, "enabled": false, "reason": "..." },
    "gateway": { "status": "not_configured", "executed": false },
    "result": { "report_status": "verified" },
    "issues": [],
    "last_attempt_at": "2026-01-01T00:05:00Z"
  },
  "fingerprint": "<sha256>",
  "history": [ { "at": "...", "event": "validation_completed", "overall": "warning", "ok": true } ],
  "feedback": { "at": "...", "status": "passed_with_warnings", "attempts": 1, "max_retries": 2 },
  "issues": [ "...optional top-level mirror of open issues..." ]
}
```

Field notes:

- **Required keys** validated on load: `asset_name`, `asset_type`, `category`,
  `source_application`, `export_format`, `files{mesh,textures,materials}`,
  `validation{geometry,uv,materials,textures}`, `unreal{import_status,destination}`.
- **`validation.overall`** aggregates stage statuses: `failed` > `blocked` > `warning` >
  `passed` > `skipped`. Stage rule results carry `rule`, `stage`, `status`, `message`,
  `details`, `owner`, `suggested_tools`, `remediation`.
- **`unreal.import_status`** moves through `not_requested` → `planned` →
  `import_requested` / `not_configured` / `blocked_by_gateway` / `failed` → (after report
  ingestion) `verified` / `failed` / `blocked` / `skipped_unchanged`. `planned` plus a
  matching `imported_fingerprint` is reported as `verified` by a re-plan.
- **`fingerprint`** is a SHA-256 over the sorted relative paths and bytes of the exported
  mesh, packaged textures and material descriptors. A new export changes it; any
  previous import state and stale report are invalidated at plan time.
- **`history`** records validation start/completion, export completion, plan, request,
  report ingestion and feedback loop completion. It is append-only.

## 6. The 9 pipeline tools

All tools return a JSON object. Domain errors are returned as structured results:
`status: invalid_request` (`error_type: invalid_parameter`) for bad names, types,
profiles, formats, configs or manifests; `status: not_ready` (`import_plan_error`) for
missing mesh/texture/descriptor files or bad `parent_materials`; `status: invalid_report`
for malformed reports. Unexpected internal errors are not swallowed.

| Tool | Contacts Blender | Contacts Unreal | Purpose |
|---|---|---|---|
| `pipeline_status` | only if `check_blender=true` | only if `check_unreal=true` | Config, profiles, library count, optional live probes. |
| `pipeline_validate_asset` | yes | no | Analyze + validate + profile/texture/naming rules; writes manifest and Blender validation JSON. |
| `pipeline_export_asset` | yes | no | Validate then export/package/fingerprint; refuses on failed/blocked validation. |
| `pipeline_plan_unreal_import` | no | no | Write import request JSON + Unreal script and update manifest. |
| `pipeline_request_unreal_import` | no | via configured gateway only | Plan, then probe gateway and call one import tool if allowed; auto-ingest a fresh report. |
| `pipeline_record_import_result` | no | no | Ingest and verify a report JSON (inline `report` or `report_path`). |
| `pipeline_run_feedback_loop` | yes | maybe (`execute_unreal`) | Bounded validate → export → request → verify → (safe auto-fix) loop. |
| `pipeline_get_manifest` | no | no | Read manifest + paths for one asset. |
| `pipeline_list_assets` | no | no | List assets (optionally by category) with status/fingerprint summary. |

### `pipeline_status(check_blender=False, check_unreal=False)`

Returns `ok`, `config`, `profiles`, `library_layout`, `log_file`, `assets`,
`unreal_policy`, and when probed: `blender: {ok, error, error_type}` and
`unreal: {ok, policy, error_type, error, tool_names}`. `unreal.policy` is `discovered`,
`unavailable` or `not_configured` (and the whole `unreal` key is absent when not probed).
Read-only; offline by default.

### `pipeline_validate_asset(asset_name, asset_type, profile=None, objects=None)`

Calls `analyze_game_asset` and `validate_game_asset` with the profile constraints, then
derives pipeline rules:

- geometry: mesh presence, triangle/vertex budgets, applied transforms, negative scale,
  non-manifold, n-gons (failed when forbidden), degenerate faces and loose vertices
  (warnings).
- UVs: `uv.uv_maps`.
- materials: assignment and material budget.
- textures: referenced file exists, decodes as PNG/JPEG, resolution budget; packed or
  generated images are warnings (`textures.packed_not_verified`), never verified files.
- naming: `naming.*` warnings for mesh/collision/LOD/material/texture conventions.
- When Blender is unreachable the result is `overall: blocked` with
  `blender.connection` failed (owner `environment`).

`objects` is passed through to the Blender analysis; omit it to analyse the current
selection, or the whole scene when nothing is selected. **Pass `objects` explicitly in
scenes with cameras, lights, helpers or other assets.**

The result contains `ok`, `status` (= overall), `overall`, `stages` (per-stage status),
`failing_rules`, `warning_rules`, `manifest_path`, `validation_report_path`, and when
`ok` is false `correction_requests` plus `message`. Validation does not export;
`validation.export` is `skipped` after a validation-only run.

### `pipeline_export_asset(asset_name, asset_type, profile=None, asset_format="fbx", objects=None, export_animations=None, export_tangents=None, overwrite=True)`

Runs validation on the same scope first; returns `status: failed` or `blocked` without
exporting when validation is not `passed`/`warning`. Otherwise:

1. ensures textures referenced by materials resolve to readable PNG/JPEG files (missing
   files block before export);
2. calls `export_fbx`, `export_glb` or `export_gltf` (selected objects only) with
   Unreal-friendly options; `export_animations` defaults to `true` for characters,
   `export_tangents` defaults to `true` when a normal map is referenced;
3. verifies the exported file's header (binary/ASCII FBX, GLB magic, glTF JSON) and size;
4. copies the mesh to `Meshes/`, copies/renames textures to `T_<asset>_<Role>` in
   `Textures/` (deduplicated by content), writes `<material>.json` descriptors to
   `Materials/`;
5. recomputes the fingerprint, invalidates stale Unreal state if the deliverable
   changed, writes validation JSONs and manifest.

Result keys: `ok`, `status` (validation overall), `message`, `asset_name`, `asset_type`,
`category`, `quality_profile`, `export_format`, `manifest_path`, `files`, `fingerprint`,
`validation` (per-stage status), `failing_rules`, `warning_rules`, `unreal`.

### `pipeline_plan_unreal_import(...)` / `pipeline_request_unreal_import(...)`

Shared parameters: `asset_name`, `asset_type`, `profile=None`, `ue_version=None`,
`rendering_api=None`, `nanite=False` (opt-in), `parent_materials=None` (map of manifest
material `name` → existing `/Game/...` parent material), `allow_overwrite=True`,
`force_reimport=False`, `build_lods=True`.

Both refuse with `status: blocked_by_validation`, `error_type: validation_not_passed`
when the manifest validation overall is not `passed`/`warning`. They write:

- `Manifests/<asset>.unreal_import.json` — schema `blender_asset_unreal_import_request/1`
- `Manifests/<asset>.unreal_import.py` — generated, event-driven Unreal Python script

and update `manifest.unreal` (`import_status: planned` or `verified` when the fingerprint
already matches `imported_fingerprint`, `destination`, `mesh_object_path`,
`import_request`, `import_script`, `fingerprint`, `nanite`, `plan`).

`pipeline_plan_unreal_import` never contacts Unreal. Its result: `ok`, `status:
planned`, `import_status`, `already_imported`, `manifest_path`, `message`, the plan
summary (`destination`, `folders`, `mesh`, `textures`, `materials`, `lods`, `collision`,
`nanite`, `fingerprint`, `request_path`, `script_path`, `report_path`,
`allow_overwrite`) and the full `request`.

`pipeline_request_unreal_import` additionally probes the configured gateway and, if an
import tool is allowed, calls it **once**. Result keys: `ok`, `executed`, `status`,
`request_path`, `script_path`, `report_path`, `destination`, `fingerprint`,
`asset_name`, `asset_type`, `import_status`, `ingest`, `manifest_path`, plus `tool`,
`result` or `error`/`error_type`/`tool_names` as applicable.

| `status` | `executed` | Meaning |
|---|---|---|
| `import_requested` | true | Gateway tool accepted the request. If a fresh verification report was written during the call it is ingested automatically (`ingest` non-null, top-level `issues`/`correction_requests`/`report_status` set). Otherwise call `pipeline_record_import_result` after the import completes. |
| `failed` | true | The import tool was called and reported failure (`error_type`, `tool`); manifest records an `import_failed` issue owned by `unreal`. |
| `blocked_by_gateway` | false | Gateway reachable but fail-closed or errored. `error_type`: `import_not_allowed_by_gateway`, `gateway_unreachable`, or `gateway_error`. Nothing was sent to Unreal. |
| `not_configured` | false | No Unreal MCP command configured. Artifacts are ready. |
| `blocked_by_validation` | — | Validation overall is not `passed`/`warning`. |

Gateway policy details: the probe uses `initialize` → `notifications/initialized` →
`tools/list`. A tool is a candidate when its name looks import-related (`import`,
`import_asset`, `import_asset_task`, `import_file`, `ingest`, ...), it is not obviously
read-only, and its `inputSchema.properties` declares `request_path` (string) or
`import_request` / `request` / `payload` (object). When both shapes exist the object
payload is preferred; otherwise the request path is passed. If no candidate exists, the
gateway is treated as fail-closed (`import_not_allowed_by_gateway`).

### `pipeline_record_import_result(asset_name, asset_type, report=None, report_path=None)`

Pass the verification report (inline `report` dict, or `report_path`). Without either,
the tool reads `Manifests/<asset>.unreal_report.json`. Relative `report_path` values are
resolved against the asset directory. A missing file returns `status: report_missing`.
Malformed reports return `status: invalid_report`.

The report is cross-checked (`evaluate_import_report`):

- report `fingerprint` must equal the manifest fingerprint → else environment issue
  `report_fingerprint_mismatch`;
- mesh imported, mesh asset exists at the expected object path;
- each expected texture exists and was imported; material instances created/assigned
  when a parent material was requested; collision present when the request expected it;
  LOD count matches the requested policy;
- `save_failures` / blocking report issues are errors; warnings stay warnings.

Outcome `status`/`import_status` is `verified` (possibly with warnings → `overall:
warning`), `failed` (blocking issues), `blocked` (environment/operator block) or
`skipped_unchanged`. On `verified`/`skipped_unchanged`, `unreal.imported_fingerprint` is
set and `unreal.verified_at` recorded. Result keys: `ok`, `status`, `import_status`,
`overall`, `report_status`, `report_fingerprint`, `manifest_fingerprint`, `destination`,
`issues`, `blocking_issue_count`, `warning_count`, `correction_requests`, `report_path`,
`manifest_path`, `imported_fingerprint`, `message`; also writes
`Validation/<asset>.unreal_validation.json`.

Issue ownership (`issues[].owner`, `target_mcp` in correction requests):

| Owner | Target MCP | Examples |
|---|---|---|
| `blender` | `blender` | geometry/UV/material/texture validation rules, `texture_missing_on_disk`, `mesh_empty_geometry`, `source_mesh_missing`, `source_texture_missing`, missing collision from a `from_ucx_in_fbx` request |
| `unreal` | `unreal-mcp` | `mesh_import_failed`, `texture_import_failed`, `mesh_missing_after_import`, `texture_missing_after_import`, `material_instance_missing`, `material_assign_failed`, `lod_setup_failed`, `collision_fallback_failed`, `asset_save_failed`, `import_failed`, `nanite_enable_failed`, `texture_settings_warning` |
| `environment` | none | `report_fingerprint_mismatch`, `destination_not_clean`, `destination_has_dirty_packages`, `material_parent_missing`, `unreal_python_unavailable`, `report_invalid` |

### `pipeline_run_feedback_loop(...)`

Parameters: `asset_name`, `asset_type`, `profile=None`, `asset_format="fbx"`,
`objects=None`, `max_retries=None` (0..5, default from config), `auto_fix=False`,
`execute_unreal=True`, plus the plan/export options (`ue_version`, `rendering_api`,
`nanite`, `parent_materials`, `allow_overwrite`, `force_reimport`, `build_lods`,
`export_animations`, `export_tangents`, `overwrite`).

Per attempt: validate + export → plan/request import (if `execute_unreal=true`) → verify
report. Classification:

- `passed` / `passed_with_warnings`: no blocking issues (warnings only vs none).
- `awaiting_verification`: export + plan succeeded but no live Unreal verification
  happened (`execute_unreal=false` → `planned_only`, or gateway `not_configured` /
  `blocked_by_gateway`, or the tool was accepted without a report). `next_step` explains
  what to do; the loop stops (no retry).
- `needs_corrections`: blocking issues remain and either `auto_fix=false` or no safe
  auto-fix could be applied. Stops with `correction_requests`.
- Retry: only when `auto_fix=true` and at least one blocking issue is in the safe subset
  (`apply_transforms` on the reported objects for `geometry.transforms_applied` /
  `geometry.negative_scale`; `smart_uv_project` for `uv.uv_maps`). Attempts are at most
  `1 + max_retries`.
- `retries_exhausted`: budget used and blocking issues remain.
- `blocked`: Blender unreachable, validation/export blocked, or environment/operator
  issues (non-retryable).
- `failed`: non-retryable non-environment failure from the loop itself.

Result keys: `ok`, `status`, `attempts`, `max_retries`, `retry_budget_remaining`,
`stopped_reason`, `issues`, `correction_requests`, `history`, `asset_name`,
`asset_type`, `import_status`/`report_status` (when a report was ingested), `next_step`
(when awaiting verification), `report_path` (`Validation/<asset>.feedback_loop.json`),
`manifest_path`. The manifest gets `feedback` summary and a history entry.

### `pipeline_get_manifest(asset_name, asset_type=None)` and `pipeline_list_assets(category=None)`

Read-only. `pipeline_get_manifest` returns `ok`, `asset_name`, `asset_type`, `category`,
`manifest`, `manifest_path`, `asset_dir`; with `asset_type` omitted it searches all
categories. `pipeline_list_assets` returns `ok`, `assets[]` (each with `asset_name`,
`category`, `asset_dir`, `manifest_path`, `asset_type`, `quality_profile`,
`export_format`, `validation_overall`, `import_status`, `destination`, `fingerprint`,
`mesh`, `texture_count`, `material_count`, or `manifest_error`), `count`,
`library_root`. `category` accepts `Environment`, `Characters` or `Props`.

## 7. Generated Unreal script contract

`Manifests/<asset>.unreal_import.py` is self-contained (stdlib + `unreal` only, provided
by the editor). It is validated with `compile()` before being written.

**Running it** (inside the Unreal Editor Python environment only):

```text
py "<library>/Assets/Props/<asset>/Manifests/<asset>.unreal_import.py"
py "<library>/Assets/Props/<asset>/Manifests/<asset>.unreal_import.py" "<path/to/request.json>"
```

Request resolution: explicit `argv[1]` → sibling `<script>.json` (i.e.
`<asset>.unreal_import.json`) if present → the embedded default path. The request must
have schema `blender_asset_unreal_import_request/1`. The script writes its report to the
request's `report_path` (default `Manifests/<asset>.unreal_report.json`) via a temp file
and atomic replace. Exit codes: `0` for `verified`/`warning`/`skipped_unchanged`, `1`
for `failed`/`blocked`, `2` when the `unreal` Python module is unavailable.

**Behaviour**:

1. Loads and validates the request. If the destination folder already holds any assets
   and `allow_overwrite` is false → `blocked` with `destination_not_clean`. If it holds
   unsaved dirty packages → `blocked` with `destination_has_dirty_packages`. With
   `allow_overwrite=true` (the tool default) it replaces assets inside this asset's own
   destination folder only; nothing outside `<destination root>` is listed, saved or
   deleted.
2. Idempotency: if there are existing assets in the destination, `force_reimport` is
   false and `fingerprint == imported_fingerprint`, it writes `skipped_unchanged`
   without importing.
3. Imports textures individually into `Textures/` with sRGB on for `basecolor`/
   `emissive` and off for data maps; applies compression settings when supported.
4. Imports the mesh into `Meshes/` with `AssetImportTask`: FBX uses `FbxImportUI`
   (`import_materials=False`, `import_textures=False`, `auto_generate_collision=False`,
   `one_convex_hull_per_ucx=True`, skeletal for characters, animations for characters);
   GLB/glTF use the Interchange pipeline path. Only `<Category>/<asset>/` destinations
   are touched.
5. Static meshes: builds LODs with the static-mesh editor subsystem from the request's
   LOD levels (`percent_triangles`, `screen_size`) when `lods.enabled`; skips for
   skeletal meshes and `prototype`.
6. Collision: `from_ucx_in_fbx` and `convex_fallback` call
   `set_convex_decomposition_collisions` when available (fallback failure is reported as
   an issue). Skeletal meshes are `not_configured`.
7. Materials: for each material whose request entry has `parent_material`, creates a
   `MaterialInstanceConstant` at `Materials/MI_<Name>`, sets texture parameters, assigns
   it to matching mesh slots. Materials without a parent are reported as
   `material_parent_unconfigured` (environment) so nothing is invented.
8. Nanite: enabled only when `request.nanite.enabled` is true and the mesh is eligible;
   failure is reported (`nanite_enable_failed`).
9. Saves only assets it created or modified via `EditorAssetLibrary.save_asset`, records
   `saved_assets` and `save_failures`.
10. Writes the report: `schema` (`blender_asset_unreal_import_report/1`), `asset_name`,
    `status`, `fingerprint`, `executed_at`, `request_path`, `mesh` (`imported`,
    `object_path`, `resolved_object_path`, collision summary), `textures[]`,
    `materials[]`, `lods`, `existing_assets`, `saved_assets`, `save_failures`, `issues[]`
    (`code`, `message`, `owner`, `severity`, `details`).

The script never saves the level, never deletes assets outside the asset's own
destination, and never edits the request JSON.

## 8. Fingerprints, idempotency and stale state

- The fingerprint is computed from the packaged mesh, textures and material
  descriptors. Re-exporting byte-identical files keeps the same fingerprint.
- A verified import with the same fingerprint: re-planning sets `import_status:
  verified` / `already_imported: true`; the script returns `skipped_unchanged`. No
  duplicate import.
- A different fingerprint invalidates previous import state; an old report on disk is
  removed at plan time so it cannot be attributed to the new deliverable. Report
  ingestion also rejects mismatched fingerprints.
- `force_reimport=true` bypasses the skip only for operators who explicitly need it.
- `pipeline_request_unreal_import` only auto-ingests a report whose mtime changed during
  that call; a stale report is never ingested by accident.

## 9. Structured logs

`<library_root>/Logs/pipeline.jsonl` receives one JSON object per event from the
orchestrator and exporter: `validation_completed`, `export_completed` /
`export_failed`, `unreal_import_planned`, `unreal_import_request`, `auto_fix`,
`feedback_attempt`, `unreal_report_ingested`, `feedback_loop_finished`, etc., each with
`ts`, `event`, `asset` and event-specific fields (statuses, counts, tool names, error
types). Tokens and environment dumps are never logged. Log writes are best-effort and
cannot fail a pipeline run; the log file is size-rotated.

## 10. Worked example (no live Blender required to read)

```jsonc
// 1. confirm reachability and resolved config
pipeline_status({"check_blender": true, "check_unreal": true})

// 2. validate the asset (explicit object scope)
pipeline_validate_asset({"asset_name": "wooden_crate_01", "asset_type": "prop",
                         "profile": "standard",
                         "objects": ["SM_wooden_crate_01", "UCX_SM_wooden_crate_01_01"]})
// → {"ok": true, "status": "passed", "stages": {"geometry": "passed", ...}, ...}

// 3. export FBX + package textures/materials
pipeline_export_asset({"asset_name": "wooden_crate_01", "asset_type": "prop",
                       "profile": "standard", "asset_format": "fbx",
                       "objects": ["SM_wooden_crate_01", "UCX_SM_wooden_crate_01_01"]})
// → {"ok": true, "status": "passed", "fingerprint": "…", "files": {...}, ...}

// 4. request the import through the existing Unreal MCP (if configured & allowed)
pipeline_request_unreal_import({"asset_name": "wooden_crate_01", "asset_type": "prop"})
// → {"executed": false, "status": "blocked_by_gateway",
//    "error_type": "import_not_allowed_by_gateway", "script_path": "…unreal_import.py", ...}

// 5. operator runs the generated script inside Unreal:
//    py "<library>/Assets/Props/wooden_crate_01/Manifests/wooden_crate_01.unreal_import.py"

// 6. record the verification report
pipeline_record_import_result({"asset_name": "wooden_crate_01", "asset_type": "prop"})
// → {"ok": true, "status": "verified", "import_status": "verified", "overall": "passed", ...}

// or run the bounded loop instead of steps 2-6 when auto_fix is acceptable:
pipeline_run_feedback_loop({"asset_name": "wooden_crate_01", "asset_type": "prop",
                            "objects": ["SM_wooden_crate_01", "UCX_SM_wooden_crate_01_01"],
                            "max_retries": 2, "auto_fix": false})
```

Final statuses are the only basis for claims: `verified` means a verification report
was produced inside Unreal and matched the manifest fingerprint; `awaiting_verification`,
`not_configured`, `blocked_by_gateway`, `needs_corrections`, `retries_exhausted` and
`blocked` mean the asset is not verified end-to-end. See
[testing-status.md](testing-status.md) for the current live status of this flow.
