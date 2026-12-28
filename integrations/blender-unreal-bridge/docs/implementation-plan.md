# Implementation Plan — Antigravity → Blender Asset Specialist → Blender MCP → Export Pipeline → Existing Unreal MCP → Unreal Engine

Status legend: **DONE** (implemented and covered by static/mock tests), **BLOCKED** (requires missing
dependency), **UNVERIFIED** (requires live Unreal execution), **OUT OF SCOPE / UNTOUCHED**.

## 0. Inspected baseline (Stage 1)

| Item | Finding |
|---|---|
| Workspace | `<repo-root>` = local checkout extending `yi00it/blender-asset-mcp` (MIT), 73 tests passing before pipeline additions |
| Existing Blender MCP | `server/blender_asset_mcp` (stdio MCP, 126 tools) → TCP `127.0.0.1:9876` JSON-lines → `blender_extension/` add-on |
| Existing Unreal MCP | `<unreal-antigravity-bridge>` — plugin `unreal-antigravity-bridge`, stdio fail-closed `InspectionGateway` (`READ_TOOLS` allowlist) in front of Unreal's native loopback MCP; writes via operator-reviewed scene plans |
| Existing Antigravity SDK | `<unreal-game-dev-sdk>` — Rust `uesdk` CLI/MCP, 207 skills, `antigravity/` plugin packaging, verified UE 5.8.4 + Blender 4.5.9 pipeline precedent |
| Antigravity runtime | `agy` 1.6.4; installed plugins: `unreal-antigravity-bridge`, `unreal-sdk-specialists`, `gdrive`, `data-agent-kit-plugin` (disabled) |
| Blender | **not installed** (`blender` not on PATH, no install dir, `uesdk assets blender-check` → `installed:false`) |
| Unreal Engine | UE 5.8.4 (CL 58902052) installed; no editor running; no live MCP endpoint |
| Baseline tests | `python -m pytest -q` → **73 passed** |

## 1. Target architecture (Stage 2)

```
Antigravity (plugin: blender-bridge)
  skills/blender-asset-specialist/SKILL.md   rules/blender-pipeline-safety.md
        │
        ├── MCP server "blender"  (existing Blender Asset MCP + tools/pipeline.py)
        │        │  existing TCP bridge (unchanged)
        │        ▼
        │   Blender (AI Bridge add-on)  — create / material / UV / render / validate / export
        │        │
        │        ▼
        │   pipeline/  (new, pure Python stdlib)
        │     config → directories → manifest → validators → export_pipeline
        │                                         │
        │                                         ▼
        │                         unreal_import planner + generated UE Python script
        │                                         │
        └── MCP server "unreal-mcp" (existing Unreal MCP, untouched)  ◄── import request / operator review
                  │  loopback Streamable HTTP
                  ▼
             Unreal Engine 5.8  → verification evidence → pipeline/feedback.py (bounded loop)
```

Hard boundaries:
- The existing Blender MCP server keeps every one of its 126 tools; the 9 `pipeline_*` tools are
  additive (135 total).
- The existing Unreal MCP is never replaced, forked, restarted or bypassed. If its gateway denies
  an import tool call, the pipeline reports `blocked_by_gateway`
  (`error_type: import_not_allowed_by_gateway` / `gateway_unreachable` / `gateway_error`) and
  supplies the operator-approved artifacts (import request JSON + UE Python script) instead of
  routing around it.
- Pipeline core imports no `bpy`, no `unreal`, no extra third-party packages.

## 2. Stages

### Stage 3 — Blender Asset Specialist + skill registration — **DONE (static), BLOCKED (live)**

All plugin sources live under `antigravity/blender-bridge/` (the plugin name matches the folder):

- [x] `antigravity/blender-bridge/skills/blender-asset-specialist/SKILL.md` — when to use Blender,
      how to call the Blender MCP, modelling/material/UV/LOD/collision workflow, validation gates,
      export, Unreal handoff, failure handling, honesty rules.
- [x] `antigravity/blender-bridge/skills/blender-asset-specialist/references/{asset-workflow,unreal-handoff,troubleshooting}.md`.
- [x] `antigravity/blender-bridge/rules/blender-pipeline-safety.md` — `model_decision` guardrails.
- [x] `antigravity/blender-bridge/plugin.json`, `mcp_config.json` (`blender-bridge` / server
      `blender` launching `${PLUGIN_ROOT}/scripts/run_server.py`), `assets/logo.svg`.
- [x] `scripts/stage_antigravity_plugin.py` — builds a self-contained Antigravity plugin (bundles
      the MCP server + launcher into `build/antigravity/blender-bridge/`), validates with
      `agy plugin validate --strict --json` (0 errors, 0 warnings), optional `--install` via
      `agy plugin install` only after validation passes.
- [x] `server/blender_asset_mcp/tools/pipeline.py` — 9 pipeline tools registered on the existing
      MCP server (135 total).
- [ ] Live skill discovery inside Antigravity + real Blender calls — **BLOCKED** (Blender absent;
      plugin installed validation + MCP stdio handshake against the staged launcher are tested).

### Stage 4 — Export infrastructure — **DONE (static/mock)**

- [x] `pipeline/config.py`, `pipeline/profiles.py` — env/config-file driven; no hardcoded absolute
      paths; quality profiles `prototype`, `standard`, `high`, `cinematic`.
- [x] `pipeline/directories.py` — per-asset layout
      `Assets/{Environment,Characters,Props}/<asset_name>/{Materials,Textures,Meshes,Exports,Manifests,Validation}`
      under the configured library root; strict name/path confinement; Unreal content mapping.
- [x] `pipeline/manifest.py` — versioned manifest, atomic writes, validation statuses, issues,
      Unreal section, fingerprints.
- [x] `pipeline/validators.py` — Blender analysis/validation aggregation, profile budget mapping,
      file header checks (FBX binary/ASCII, GLB, PNG, JPEG), texture-role classification + missing
      texture detection, naming rules → PASS/WARN/FAIL per stage.
- [x] `pipeline/export_pipeline.py` — validate → export through existing Blender MCP tools
      (`export_fbx`/`export_glb`/`export_gltf`) → collect/copy exports and textures → manifest →
      validation report; never reports success unless the file exists and passes header checks.
- [x] `pipeline/blender_gateway.py` — `BlenderGateway` protocol wrapping the existing `send()`.

### Stage 5 — Existing Unreal MCP integration — **DONE (static/mock), UNVERIFIED (live)**

- [x] `pipeline/unreal_gateway.py` — JSON-RPC stdio client for the existing inspection gateway,
      capability discovery (no mutation), structured errors.
- [x] `pipeline/unreal_import.py` — `plan_import(manifest)` → deterministic `UnrealImportPlan`:
      destination folders, texture/mesh/material tasks, FBX `FbxImportUI` settings, GLB via
      Interchange, LOD list, collision policy, explicit Nanite opt-in only, idempotency fingerprint.
- [x] Generated Unreal Python import script (self-contained, reads the import request JSON, dirty
      package guard, destination-scoped saves, read-back verification report).
- [x] Duplicate avoidance: unchanged fingerprint + already imported → plan is skipped.
- [ ] Actual import inside a running Unreal Editor — **UNVERIFIED** (no editor/endpoint;
      existing gateway read-only for imports).

### Stage 6 — Two-way validation and correction loop — **DONE (static/mock), BLOCKED/UNVERIFIED (live)**

- [x] `pipeline/feedback.py` — `Issue` ownership classification (`blender`, `unreal`, `environment`),
      correction requests naming the target MCP and candidate tools, `FeedbackLoop` with bounded
      `max_retries` (default 2, hard cap 5) and final report, no infinite loops.
- [x] `pipeline/pipeline.py` — orchestrator tying Blender validation, export, manifest, import
      planning, result ingestion and feedback together, with structured JSONL event log.
- [x] `pipeline_record_import_result` MCP tool consumes a generated Unreal verification report.

### Stage 7 — Tests and documentation — **DONE**

- [x] Unit/static/mock tests for config, profiles, directories, manifest, validators, export,
      import planning, generated script against an in-memory fake `unreal` module, gateways,
      feedback/retries, MCP tools, plugin bundle (`agy plugin validate --strict`) and a real MCP
      stdio handshake against the staged launcher.
- [x] Live Blender and live Unreal verification are **not automated** (Blender is absent; no
      Unreal Editor or live import-capable MCP endpoint is running). Manual verification steps and
      the exact blocked/unverified status are recorded in `docs/testing-status.md`.
- [x] `docs/architecture.md`, `docs/blender-unreal-pipeline.md`, `docs/testing-status.md`,
      `docs/reference-repository-analysis.md`, this plan.

## 3. Acceptance-critical honesty rules

- A stage is only `passed` when backed by real data (Blender tool response, verified file header,
  recorded Unreal evidence). Missing dependencies produce `blocked`, never `passed`.
- Nothing in this repo claims that Blender or Unreal executed when the dependency was absent.
- `docs/testing-status.md` is the authoritative separation of Implemented / MCP-tested /
  Blocked / Unverified.
