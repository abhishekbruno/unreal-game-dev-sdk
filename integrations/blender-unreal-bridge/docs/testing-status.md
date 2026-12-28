# Testing Status

This is the authoritative separation of what has been **implemented**, what has been
**tested through MCP / automated tests**, what is **blocked by missing dependencies**, and
what remains **unverified** because the real application was never executed. Nothing in
this repository should be described as end-to-end verified until the manual steps in
section 6 have actually been run and produced real Blender and Unreal evidence.

Last full run in this environment (Windows):

- `python -m pytest -q` → **314 passed** (73 pre-existing + 241 new).
- `python scripts/stage_antigravity_plugin.py` → staged bundle validated with
  `agy plugin validate build/antigravity/blender-bridge --strict --json` → **0 errors,
  0 warnings, 0 findings**.
- Smoke script `<temp>/pipeline_smoke.py` →
  `ALL SMOKE OK` (fake gateways, temporary library; not checked into the repo).

Environment at the time of testing:

| Item | Value |
|---|---|
| OS | Windows |
| Python | 3.12.10 |
| pytest | 8.4.2 |
| `mcp` package | 2.4.0 |
| Antigravity CLI | `agy` 1.6.4 (`agy plugin validate <dir> --strict --json`) |
| Blender | **No Blender 5.2+ `AI Bridge` session reachable** (Blender 4.5 detected locally with a non-matching add-on on port 9876 that closes connections with `empty_response`) |
| Unreal Engine | UE 5.8.4 present locally, **no editor running**, no live MCP endpoint |
| Existing Unreal MCP | `unreal-antigravity-bridge` fail-closed read-only inspection gateway; exposes **no import tool** |

## 1. Automated test inventory

| Test module | Tests | What it actually covers |
|---|---:|---|
| `tests/test_protocol.py`, `test_client.py`, `test_paths.py`, `test_tools.py` | 73 | Pre-existing suite (unchanged): bridge screening, TCP client framing/timeouts/errors, workspace path rules, original 126 tool request shapes/validation/descriptions. |
| `tests/test_pipeline_core.py` | 73 | Config resolution/validation/env overrides; profiles and Nanite eligibility; directory layout and path-traversal refusal; manifest creation/validation/aggregation; FBX/GLB/PNG/JPEG header checks; texture role classification; naming rules; Blender payload → rule evaluation. |
| `tests/test_pipeline_export.py` | 17 | FBX/GLB/glTF export through a **fake Blender gateway**; texture packaging/renaming/dedup/JPEG; material descriptors; refusal on validation failure; refusal when Blender is unreachable (`blocked`); corrupt export header rejection; fingerprint changes; stale Unreal state invalidation. |
| `tests/test_pipeline_unreal.py` | 24 | Import planning (destinations, folders, mesh options, textures, materials, LODs, collision policy, Nanite opt-in, skeletal characters, parent materials); request validation; request/script writing; generated script executed against `SimulatedUnrealModule` (in-memory fake `unreal` module): verified, warning, skipped-unchanged, overwrite refused, force reimport, dirty package, missing `unreal` module, material instances, missing parent, mesh failure, save failure, Nanite, skeletal. |
| `tests/test_pipeline_feedback.py` | 42 | Rule/issue mapping and ownership; auto-fixable subset; correction-request grouping; report normalization; semantic report checks; `FeedbackLoop` pass / warnings / awaiting verification / needs correction / retry exhaustion / hard cap / blocked. |
| `tests/test_pipeline_unreal_gateway.py` | 21 | Import tool selection from `tools/list` schemas; request statuses (`not_configured`, `blocked_by_gateway`, `failed`, `import_requested`); broken gateways; `StdioMcpGateway` against a scripted subprocess (initialize → initialized → tools/list → tools/call, JSON-RPC errors, `isError`, non-JSON stdout, timeout, EOF with stderr tail, spawn failure, idempotent close). |
| `tests/test_pipeline_orchestrator.py` | 32 | `AssetPipeline`: status offline/probed/broken; manifest/get/list; happy path through a scripted gateway running the generated script against the simulated module; read-only gateway → `blocked_by_gateway`; gateway tool failure; stale report not ingested; report ingestion variants; validation-blocked; feedback-loop pass, auto-fix transforms, auto-fix UV projection, no auto-fix, retry exhaustion, hard cap, `max_retries=0`, planned-only, unconfigured gateway, Unreal failure retries, Blender unreachable; JSONL logs. |
| `tests/test_pipeline_tools.py` | 21 | MCP tool registration: 135 unique tools, 9 `pipeline_*`, descriptions and typed schemas with field descriptions/defaults/ranges; domain error mapping; unexpected errors propagate; lazy env-based pipeline; no process spawn before probe; fresh engine per call. |
| `tests/test_antigravity_plugin.py` | 11 | Plugin source: manifest keys/values, `mcp_config.json` (single `blender` server, launcher path), skill frontmatter + tool-surface coverage + honesty vocabulary, rule trigger/size, no private absolute paths; staging: self-contained bundle, launcher `--check`, refusal to overwrite non-stage dirs, CLI flags, `--install` refused when validation skipped; **real `agy plugin validate --strict --json`** on the staged bundle (0 findings); **real MCP stdio handshake** with the staged launcher (`initialize`, `tools/list` → 135 tools / 9 pipeline, `pipeline_status` → `ok: true`, workspace-local library, offline). |

All Blender and Unreal interactions in these tests use injected fakes (`FakeBlender`,
`FakeUnrealGateway`, `SimulatedUnrealModule`, scripted stdio processes). They prove the
pipeline's own logic, file handling, protocol construction and status reporting — they
do **not** prove Blender or Unreal behavior.

## 2. Implemented

- Pipeline core (`server/blender_asset_mcp/pipeline/`): config, profiles, rules,
  directories, naming, manifest, validators, logging, Blender gateway wrapper, export
  pipeline, Unreal import planner + generated script, Unreal stdio gateway, feedback
  loop, orchestrator.
- 9 additive MCP tools in `server/blender_asset_mcp/tools/pipeline.py` (server total
  135), registered with the existing server instance.
- Antigravity plugin source `antigravity/blender-bridge/` (manifest, logo, MCP config,
  launcher, skill + 3 references, safety rule) and staging script
  `scripts/stage_antigravity_plugin.py`.
- Documentation: `docs/reference-repository-analysis.md`, `docs/implementation-plan.md`,
  `docs/architecture.md`, `docs/blender-unreal-pipeline.md`, this file; README section;
  server `INSTRUCTIONS` addition.

## 3. MCP-tested (real protocol, fake applications)

- The **actual** Blender Asset MCP server starts over real stdio from the staged plugin
  launcher and serves all 135 tools; `pipeline_status` returns valid JSON without
  touching Blender or Unreal.
- The **actual** Antigravity CLI validator accepts the staged `blender-bridge` plugin
  in strict mode (components: 1 MCP server, 1 skill, 1 rule; zero findings).
- The pipeline's Unreal stdio gateway client was exercised against scripted subprocesses
  and against real MCP JSON-RPC message shapes; no live third-party Unreal MCP was
  called.
- The generated Unreal script was compiled and executed against an in-memory fake
  `unreal` module inside the test suite (not inside Unreal Engine).

## 4. Blocked by missing dependencies

| Item | Blocker | Current evidence |
|---|---|---|
| Live Blender bridge handshake (`ping_blender`, `get_bridge_status`) | Blender is not installed (and must not be auto-installed) | None; all Blender calls in tests use `FakeBlender` |
| Blender-side validation against a real scene (`pipeline_validate_asset`) | Same | Only payload-evaluation tests with synthetic analysis/validation responses |
| Real FBX/GLB/glTF export and texture packaging from Blender | Same | Export logic tested with fake Blender responses + synthetic binary fixtures |
| Live auto-fix (`apply_transforms`, `smart_uv_project`) | Same | Tested only against the fake gateway |
| Antigravity skill discovery with a live Blender session | Same | Plugin passes `agy` validation; skill text reviewed only statically |

When Blender becomes available, follow section 6 before claiming Blender-dependent
functionality works.

## 5. Unverified (real Unreal Engine execution)

| Item | Why it is unverified |
|---|---|
| Running the generated `<asset>.unreal_import.py` inside a real Unreal Editor | No editor was launched and the script was never executed in Unreal. Its API usage mirrors the SDK's previously verified `benchmarks/industrial-realism/scripts/import_blender_assets.py` (`AssetImportTask`, `FbxImportUI`, `import_materials=False`, `import_textures=False`, `auto_generate_collision=False`, `one_convex_hull_per_ucx=True`, `StaticMeshReductionOptions`/`set_lods`, `set_convex_decomposition_collisions`, `EditorAssetLibrary.save_asset`), but that has not been re-confirmed in this workspace. |
| FBX import options, texture settings, `FbxImportUI`/Interchange behavior in UE 5.8 | Never executed against the engine. |
| GLB/glTF import via the Interchange path | Never executed; the script branches on the Interchange pipeline when `mesh.format != "fbx"`, which is untested in real Unreal. |
| Static-mesh LOD generation (`set_lods`), convex-decomposition collision fallback, Nanite enablement | Only against `SimulatedUnrealModule`. |
| Skeletal mesh import/animations (`character`) | Only against `SimulatedUnrealModule`. |
| Material instance creation/assignment and texture parameter wiring | Only against `SimulatedUnrealModule`; requires parent material paths supplied by the operator. |
| Live call through the **existing Unreal MCP** (`pipeline_request_unreal_import` → `tools/call`) | No Unreal MCP endpoint was running; the existing `unreal-antigravity-bridge` gateway is fail-closed read-only and exposes no import tool, so the honest live result is `blocked_by_gateway` (`import_not_allowed_by_gateway`). |
| Automatic ingestion of a report produced by a live import tool call | Only with scripted gateways/fake reports. |
| Antigravity plugin installation (`--install`) and in-app skill activation | Staging + `agy plugin validate --strict` were run; `agy plugin install` was **not** run. |

Consequently **production readiness is not claimed**. The pipeline is implemented and
covered by automated tests, but no real end-to-end asset has been generated, exported,
imported and validated in Blender + Unreal yet.

## 6. Known compatibility gaps and limitations

- **Blender version skew.** The Antigravity SDK's verified pipeline used Blender 4.5.9;
  this repository's add-on targets Blender 5.2+ (extension format). The pipeline does not
  depend on Blender version specifics (it consumes tool responses), but the combination
  of this add-on with a real Blender release has not been exercised here.
- **Read-only existing Unreal MCP.** The available Unreal MCP
  (`unreal-antigravity-bridge`) intentionally allowlists read
  tools only. The pipeline reports `blocked_by_gateway` and produces operator artifacts;
  a live `tools/call` import requires an existing Unreal MCP that actually exposes an
  import-capable tool with a `request_path` or object payload argument.
- **No auto-install.** Blender, Unreal, the add-on and Python dependencies are never
  installed or launched by the pipeline. The plugin launcher requires `python` with
  `mcp>=2.2` available in Antigravity's environment.
- **Material wiring is conservative.** Material descriptors record only image nodes
  Blender reported; slot wiring is not inferred. Material instances in Unreal are
  created only for materials with an explicitly supplied `parent_materials` entry.
- **Skeletal LODs and collision** are not synthesized by the pipeline
  (`lods.count = 1`, `collision.mode = not_configured`).
- **Texture compression settings** are applied best-effort; failures are reported as
  `texture_settings_warning`, not errors.
- **Official upstream Blender lab MCP** (`projects.blender.org/lab/blender_mcp`) could
  not be inspected during research (HTTP 403), recorded as a gap in
  `docs/reference-repository-analysis.md`.

## 7. Manual live verification procedure

Only after these steps produce real evidence may the corresponding rows above be
changed to verified.

1. **Blender prerequisite.** Install Blender 5.2+ with this repo's `ai_bridge` extension
   enabled, press **N** → **AI Bridge** → **Start Bridge**. In the MCP client
   environment set `BLENDER_MCP_WORKSPACE` and (if used) `BLENDER_MCP_TOKEN`.
2. **Reachability.** Call `pipeline_status(check_blender=true)`. Expect `blender.ok:
   true`. Then create/validate a throwaway asset with the existing typed tools, call
   `render_preview` and look at the returned image.
3. **Real validation and export.** Call `pipeline_validate_asset` and
   `pipeline_export_asset` with explicit `objects=[...]`. Check the packaged
   `Meshes/`, `Textures/`, `Materials/` files and inspect the manifest.
4. **Unreal prerequisite.** Open the target project in Unreal Engine 5.x with Python
   Editor Scripting available. If an existing Unreal MCP exposes an import tool, set
   `BLENDER_ASSET_UNREAL_MCP_COMMAND`/`_ARGS`; otherwise keep it unset.
5. **Import.** Call `pipeline_request_unreal_import`. If `blocked_by_gateway` or
   `not_configured`, run the generated script inside the editor:
   `py "<library>/Assets/<Category>/<asset>/Manifests/<asset>.unreal_import.py"`.
   Inspect the assets under `/Game/GeneratedAssets/<Category>/<asset>/` and the written
   `<asset>.unreal_report.json`.
6. **Record and verify.** Call `pipeline_record_import_result(asset_name, asset_type)`.
   Expect `status: verified` (or `failed` with owned issues). Optionally run
   `pipeline_run_feedback_loop` end-to-end with the real Blender session and live
   Unreal MCP.
7. Update this file with the Blender version, Unreal version, exact commands and
   observed statuses. Do not mark anything verified from mock results.
