# Architecture

The Blender Asset Bridge adds an Antigravity-native pipeline on top of the existing
Blender Asset MCP server and the existing Unreal MCP. It never replaces either
server, never launches Blender or Unreal, and never bypasses the Unreal gateway's
policy.

## 1. Component overview

```mermaid
flowchart LR
    subgraph AG["Antigravity"]
        SK["skill: blender-asset-specialist<br/>rules: blender-pipeline-safety"]
        UMCP["existing Unreal MCP"]
    end

    subgraph BR["blender-bridge plugin (MCP server key: blender)"]
        SVC["existing 126 Blender tools<br/>(unchanged)"]
        PT["9 pipeline_* tools<br/>tools/pipeline.py"]
        ORCH["AssetPipeline<br/>pipeline/pipeline.py"]
        VAL["validators + naming + profiles"]
        EXP["export_pipeline.py"]
        MAN["manifest.py / directories.py"]
        UIMP["unreal_import.py<br/>plan + generated UE Python script"]
        UGW["unreal_gateway.py<br/>JSON-RPC stdio client"]
        FB["feedback.py<br/>issues, corrections, bounded loop"]
    end

    subgraph BL["Blender 5.2+ (AI Bridge add-on)"]
        BEXT["bridge.py listener"]
        BDISP["dispatch -> handlers (main thread)"]
    end

    subgraph UE["Unreal Engine"]
        SCRIPT["generated <asset>.unreal_import.py"]
        PYAPI["unreal.AssetImportTask etc."]
    end

    SK --> PT
    SK --> SVC
    SVC -->|"TCP 127.0.0.1:9876 (unchanged)"| BEXT --> BDISP
    PT --> ORCH
    ORCH --> VAL & EXP & MAN & UIMP & UGW & FB
    ORCH -. "in-process call of the same existing tool functions" .-> SVC
    UIMP -->|"request JSON + script"| SCRIPT
    SCRIPT --> PYAPI
    UGW -->|"probe / one tools/call"| UMCP
    UMCP -. "operator or allowlisted import tool runs the script" .-> SCRIPT
    SCRIPT -. "verification report JSON" .-> ORCH
    UMCP -. "existing gateway policy (fail-closed)" .-> UGW
```

Responsibilities:

| Component | Path | Role |
|---|---|---|
| Plugin manifest | `antigravity/blender-bridge/plugin.json` | Antigravity plugin metadata (`blender-bridge`, logo, prompts). |
| MCP config | `antigravity/blender-bridge/mcp_config.json` | Declares the single `blender` server, launched through `${PLUGIN_ROOT}/scripts/run_server.py`. |
| Launcher | `antigravity/blender-bridge/scripts/run_server.py` | Diagnoses Python/`mcp`/bundled server and starts the unchanged server from the staged `server/` folder. |
| Skill + rules | `skills/blender-asset-specialist/`, `rules/blender-pipeline-safety.md` | Operator instructions: workflow, honesty rules, Unreal handoff, troubleshooting; safety rules. |
| Existing MCP server | `server/blender_asset_mcp/` | All 126 original tools unchanged + 9 additive `pipeline_*` tools (`tools/pipeline.py`). |
| Orchestrator | `server/blender_asset_mcp/pipeline/pipeline.py` | `AssetPipeline`: status, validate, export, plan/request import, ingest report, bounded loop, manifest/library queries. |
| Existing Blender gateway | `pipeline/blender_gateway.py` | Wraps the existing MCP tool callables in-process; tests inject a fake gateway. |
| Config | `pipeline/config.py` | Env + JSON config, validated, no hardcoded absolute paths. |
| Profiles | `pipeline/profiles.py` | `prototype`, `standard`, `high`, `cinematic` budgets and Nanite eligibility inputs. |
| Library layout | `pipeline/directories.py` | Validated names, per-asset folders, path confinement. |
| Manifest | `pipeline/manifest.py` | Versioned manifest, atomic writes, per-stage rule results, history. |
| Validators | `pipeline/validators.py`, `naming.py`, `rules.py` | Blender analysis aggregation, budgets, transforms, UVs, materials, texture files/headers/roles, naming; FBX/GLB/PNG/JPEG header checks. |
| Exporter | `pipeline/export_pipeline.py` | Validate → existing `export_fbx`/`export_glb`/`export_gltf` → package files → fingerprint → manifest. |
| Import planner | `pipeline/unreal_import.py` | Builds deterministic import request, validates it, renders the guarded Unreal Python script. |
| Gateway | `pipeline/unreal_gateway.py` | Probes existing Unreal MCP, selects an import-capable tool, calls it once with the request; never bypasses policy. |
| Feedback | `pipeline/feedback.py` | Issue classification with owners, correction requests, bounded loop (hard cap 5). |
| Logging | `pipeline/logging_utils.py` | JSONL events at `<library_root>/Logs/pipeline.jsonl`; logging failures never break a run. |
| Staging | `scripts/stage_antigravity_plugin.py` | Builds a self-contained plugin folder (plugin + bundled server) and validates it with `agy plugin validate --strict --json`. |

## 2. End-to-end flow

```mermaid
sequenceDiagram
    autonumber
    participant AG as Antigravity agent
    participant P as AssetPipeline (MCP server)
    participant B as Blender (AI Bridge)
    participant U as Existing Unreal MCP
    participant UE as Unreal Editor

    AG->>P: pipeline_status(check_blender=true, check_unreal=true)
    P->>B: ping_blender (existing tool)
    P->>U: initialize, tools/list
    AG->>B: existing tools: model, materials, UVs, LODs, UCX, render_preview
    AG->>AG: read preview image, fix, re-render
    AG->>P: pipeline_validate_asset(asset_name, asset_type, profile, objects)
    P->>B: analyze_game_asset + validate_game_asset
    P->>P: profile rules, texture file checks, naming; write manifest + validation JSON
    alt validation failed or blocked
        P-->>AG: status failed/blocked, failing_rules, correction_requests
    else passed / warning
        AG->>P: pipeline_export_asset(...)
        P->>B: export_fbx / export_glb / export_gltf (selected objects)
        P->>P: header-verify, package Meshes/Textures/Materials, fingerprint, manifest
        AG->>P: pipeline_request_unreal_import(...)
        P->>P: write Manifests/<asset>.unreal_import.json + .unreal_import.py
        P->>U: initialize, tools/list, select import tool, tools/call once
        alt tool accepted
            U->>UE: runs generated script (e.g. via AssetImportTask)
            UE-->>P: report at Manifests/<asset>.unreal_report.json
            P->>P: ingest report, classify issues
        else not configured / blocked by gateway
            P-->>AG: executed=false, status not_configured / blocked_by_gateway
            AG->>UE: operator runs `py <asset>.unreal_import.py`
            UE-->>AG: report JSON written
            AG->>P: pipeline_record_import_result(...)
        end
        P->>P: verify + correction requests + bounded loop (<= 5 retries)
        P-->>AG: final status, issues, correction_requests, next_step
    end
```

## 3. Trust boundaries and invariants

**Antigravity → MCP server.** The plugin registers exactly one MCP server (`blender`),
reusing the existing server package. No second Blender server and no new Unreal server
are introduced. The server still talks to Blender over the unchanged TCP bridge
(`127.0.0.1:9876`, JSON-lines, optional token).

**Pipeline → Blender.** `ExistingMcpBlenderGateway` calls the existing typed MCP
functions in-process (`ping_blender`, `analyze_game_asset`, `validate_game_asset`,
`export_fbx`, `export_glb`, `export_gltf`, `apply_transforms`, `smart_uv_project`).
It does not add Blender protocol actions. Blender must already be running with the AI
Bridge enabled; if it is not, results are `blocked` with owner `environment`, never
`passed`.

**Pipeline → Unreal.** The pipeline core never imports `unreal`. Its only live Unreal
interaction is `StdioMcpGateway`, a JSON-RPC stdio client that:
1. initializes a configured existing MCP server and lists its tools;
2. selects an import-like tool that declares a `request_path` string argument or an
   `import_request`/`request`/`payload` object argument (dict payload preferred);
3. calls it at most once with the generated request;
4. ingests a verification report only when it was produced during that call.

If no command is configured → `not_configured`. If the gateway is fail-closed (no
import tool, unrecognized arguments, unreachable, error) → `blocked_by_gateway` /
`failed`; the pipeline never tries another route (no HTTP shortcut, no process
injection, no second server).

**Generated Unreal script.** Self-contained Python executed inside the editor. It
reads the schema-checked request JSON (`blender_asset_unreal_import_request/1`),
refuses to touch a destination that contains dirty packages or already holds assets
when `allow_overwrite` is false, imports with
`AssetImportTask` / `FbxImportUI` (`import_materials=False`, `import_textures=False`,
`auto_generate_collision=False`, `one_convex_hull_per_ucx=True`), imports textures
separately, builds material instances when a parent material was supplied, configures
static/skeletal settings, LODs (`StaticMeshReductionOptions`/`set_lods`), collision
(`set_convex_decomposition_collisions` fallback when no `UCX_`), opt-in Nanite only
when eligible, saves only assets it created, and writes a verification report
(`blender_asset_unreal_import_report/1`). These API calls mirror the previously
verified pattern in the Antigravity SDK's `import_blender_assets.py`, but have only
been executed here against an in-memory fake `unreal` module (see
[testing-status.md](testing-status.md)).

**Two-way validation.** Blender-side rules live in the manifest under
`validation.<stage>` and are produced by `validators.py`, `naming.py` and
`export_pipeline.py`. Unreal-side rules come from report ingestion
(`feedback.evaluate_import_report`), which cross-checks mesh/texture existence,
material instances, collision, LOD counts, fingerprint match and save failures.
Blocking issues are mapped to an owner (`blender`, `unreal`, `environment`) and grouped
into correction requests naming the target MCP and suggested tools.

**Bounded correction.** `FeedbackLoop` runs at most `1 + max_retries` attempts, with
`max_retries` restricted to 0..5 by both config and the tool schema. When only safe
Blender fixes are requested (`apply_transforms` for transform rules,
`smart_uv_project` for missing UVs) and `auto_fix=true`, those tools are called on the
exact reported objects. Non-auto-fixable, Unreal-owned or environment issues stop the
loop.

## 4. State on disk

```
<library_root>/                              (default <workspace>/library)
  Assets/
    <Category>/                              Environment | Characters | Props
      <asset_name>/
        Materials/       <M_*.json> material descriptors
        Textures/        packaged PNG/JPEG copies (T_<asset>_<Role>.*)
        Meshes/          exported mesh (fbx | glb | gltf)
        Exports/         staging copies of exports
        Manifests/       <asset>.manifest.json
                         <asset>.unreal_import.json
                         <asset>.unreal_import.py
                         <asset>.unreal_report.json   (written only inside Unreal)
        Validation/      <asset>.blender_validation.json
                         <asset>.unreal_validation.json
                         <asset>.feedback_loop.json
  Logs/
    pipeline.jsonl       structured events (tool calls never fail because of logging)
```

The manifest (`Manifests/<asset>.manifest.json`) is the single source of truth; see
[blender-unreal-pipeline.md](blender-unreal-pipeline.md#manifest) for its schema.
Writes are atomic (temp file + replace). Manifest-relative paths are resolved through
`AssetPaths.absolute()`, which rejects absolute paths, drive letters and `..`.

## 5. Design constraints

- **No new runtime dependencies.** Pipeline modules use only the Python standard
  library; the server still depends only on `mcp>=2.2` (the `mcp` package is also used
  by the test suite for the stdio handshake test).
- **No edits to existing behavior.** `server/server.py` and the original 126 tools
  are untouched; the only server change is registering `tools/pipeline.py` alongside
  them. Install scripts and the add-on are unchanged.
- **Configuration over hardcoding.** All paths come from `PipelineConfig`, which reads
  defaults derived from `BLENDER_MCP_WORKSPACE`, an optional JSON config file and
  `BLENDER_ASSET_*` environment variables.
- **Honest status vocabulary.** `passed`, `passed_with_warnings`, `warning`, `failed`,
  `blocked`, `awaiting_verification`, `needs_corrections`, `retries_exhausted`,
  `blocked_by_validation`, `not_configured`, `blocked_by_gateway`, `report_missing`,
  `skipped_unchanged`. `blocked`, `not_configured`, `blocked_by_gateway` and
  `awaiting_verification` are never reported as success.
