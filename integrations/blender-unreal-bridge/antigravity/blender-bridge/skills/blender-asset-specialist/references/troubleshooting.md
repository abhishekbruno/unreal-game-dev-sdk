# Troubleshooting

## Status and error types

| What you see | Meaning | What to do |
|---|---|---|
| `pipeline_status` -> `blender.ok=false`, `error_type: bridge_unreachable` | The MCP server cannot reach the Blender add-on. Blender may not be open, the AI Bridge extension may be disabled, or the bridge was not started. | Ask the user to open Blender 5.2+, enable **AI Bridge**, press **N** in the 3D viewport, open the **AI Bridge** tab and click **Start Bridge**. Check port 9876 and `BLENDER_MCP_TOKEN`. Do not install Blender. |
| `bridge_unreachable` / `timeout` during validation | Same as above, or Blender is busy. | The pipeline returns `status: blocked`, owner `environment`; nothing was exported. Resolve Blender, re-run. |
| `unauthorized` | Access token mismatch between add-on and server. | Set the same token in Blender's add-on preferences and `BLENDER_MCP_TOKEN` for the MCP server. |
| Tool result `status: invalid_request`, `error_type: invalid_parameter` | Bad `asset_name` (not lowercase snake_case 2-64), unknown `asset_type`, unknown profile, invalid format, bad `unreal_content_root`, bad config, corrupt manifest, or `max_retries` outside 0..5. | Fix the parameter named in `error`. |
| `status: not_ready`, `error_type: import_plan_error` | Import planning could not proceed: no exported mesh, missing mesh/texture file, missing fingerprint, unknown parent material, or generated script failed to compile. | Re-export; check `error` for the missing file or material. Parent materials must be keys that exist in manifest `files.materials`. |
| `status: blocked_by_validation`, `error_type: validation_not_passed` | Tried to plan/request an import while validation overall is not `passed`/`warning`. | Fix Blender-side blocking rules, re-export, then plan again. |
| `status: invalid_report`, `error_type: invalid_report` | Report JSON is not an object, has no valid `status`, or is structurally invalid. | Use the report written by the generated script; do not hand-edit. |
| `status: report_missing` | No report file at the canonical path or supplied path. | The script has not run inside Unreal yet. Run it via the existing Unreal MCP or the operator flow, then call `pipeline_record_import_result`. |
| `status: not_configured` | No Unreal MCP command is configured for the pipeline. | Use the operator flow, or configure `BLENDER_ASSET_UNREAL_MCP_COMMAND` / `ARGS` (or `unreal` in `pipeline_config.json`). |
| `status: blocked_by_gateway`, `error_type: import_not_allowed_by_gateway` | The configured existing Unreal MCP is reachable but exposes no import tool that accepts a request. Fail-closed gateways are working as intended. | Do not bypass the gateway. Run the generated script through the existing operator flow, then record the report. |
| `status: blocked_by_gateway`, `error_type: gateway_unreachable` / `gateway_error` | The configured Unreal MCP process could not be started, closed its output, timed out, or returned a JSON-RPC error. | Check the command/args, that the server's Python dependencies are installed, and its stderr. The pipeline never starts replacements. |
| `status: failed` on a request with `executed: true` | The Unreal MCP import tool was called and returned an error. | Read `error` and `tool`. The manifest records an `import_failed` issue owned by `unreal`. Retry through the bounded loop or fix Unreal. |
| `import_status: failed`, report status `failed` | Unreal ran the script and verification found blocking issues. | Follow `issues[].owner` and `correction_requests`. Blender-owned -> fix and re-export; Unreal-owned -> re-import/fix in Unreal; environment -> operator. |
| `import_status: blocked` | The script refused to continue (dirty/foreign destination, missing Unreal module, etc.). | No automatic retry. Clean the destination or resolve the environment issue, then re-run. |
| `report_fingerprint_mismatch` | The report belongs to a different export than the current manifest. | Re-run the import with the current request/script, or re-export and plan again. Never edit the fingerprint. |
| `status: needs_corrections` | Feedback loop stopped with correction requests. Common with `auto_fix=false`. | Act on each correction request (owner + suggested tools), or re-run with `auto_fix=true` if only safe fixes remain. |
| `status: awaiting_verification` | Import artifacts exist but no live Unreal verification happened (`execute_unreal=false`, gateway not configured/blocked, or the tool was accepted without a report yet). | Read `next_step`. Run the script or record the report, then record/verify. |
| `status: retries_exhausted` | The bounded loop used all retries without reaching verification. | It will not retry further. Read issues, `correction_requests` and `stopped_reason`; fix the root cause and start a new run. |
| `status: blocked` in the feedback loop | Blender unreachable, or the loop hit an environment block. | Resolve Blender/gateway first. |

## Validation rules you will likely meet

| Rule code | Stage | Meaning | Fix |
|---|---|---|---|
| `geometry.transforms_applied` | geometry | One or more objects have unapplied rotation/scale. | `apply_transforms(names=[...], location=false, rotation=true, scale=true)` - auto-fixable when blocking. |
| `geometry.negative_scale` | geometry | Negative scale flips normals. | Fix scale, then apply transforms - auto-fixable when blocking. |
| `uv.uv_maps` | uv | Mesh has no UVs. | `smart_uv_project(names=[...])` - auto-fixable when blocking. |
| `materials.assignment` / `materials.material_budget` | materials | Missing material assignment or more materials than the profile allows. | Assign/create materials or merge them; raising the profile is a user decision. |
| `geometry.triangle_budget` / `geometry.vertex_budget` / `geometry.ngons` / `geometry.non_manifold` | geometry | Over budget or topology the profile forbids. | Reduce geometry, triangulate, repair non-manifold edges. |
| `textures.missing_file` / `textures.unreadable` / `textures.resolution_budget` | textures | Referenced image does not exist, cannot be decoded, or exceeds the profile `max_texture_size`. | Provide/replace the file or downscale it. |
| `textures.not_packaged` / `textures.packed_not_verified` / `textures.packaged_resolution` | textures | An image was packed/generated and cannot be verified as a file during validation, or the packaged copy is over the resolution budget. | Save the image as PNG/JPEG in the workspace, reconnect it, re-validate/export; downscale if over budget. |
| `naming.*` | naming | Convention warnings only. | Rename using the conventions; does not block export. |
| `export.not_attempted` | export | Shown after a failed validation when export did not run. | Fix the blocking failures first. |

## Environment and diagnostics

- `python antigravity/blender-bridge/scripts/run_server.py --check` (or the
  staged copy) reports Python version, `mcp` package version, plugin root and
  the server directory it resolves. Useful when Antigravity reports that the
  `blender` MCP server failed to start.
- The bundled server requires Python 3.10+ and `mcp>=2.2` in the Python that
  `python` resolves to on PATH. The plugin does not install dependencies.
- Structured pipeline events are appended to `<library_root>/Logs/pipeline.jsonl`
  (write failures are swallowed so logging never breaks a run).
