# Unreal Game Development SDK Integration Guide (Kilo Handoff)

This document is the technical handoff for integrating **`blender-unreal-ai-bridge`**
(`https://github.com/abhishekbruno/blender-unreal-ai-bridge`) with the **Unreal Game
Development SDK** (`uesdk` / Antigravity Unreal Bridge).

Keep this repository independently maintainable. Do **not** merge its source tree into
the Unreal SDK; connect to it as a companion MCP server or Antigravity plugin.

---

## 1. Project Architecture

```
MCP Client (Kilo / Antigravity / OpenCode / Claude Code)
     │  stdio (JSON-RPC 2.0, newline-delimited)
     ▼
server/blender_asset_mcp/          ← Python >=3.10, mcp>=2.2 (never imports bpy/unreal)
  ├── app.py                       ← MCPServer("Blender Asset MCP", version 1.0.0)
  ├── client.py                    ← Blocking TCP client to Blender (127.0.0.1:9876)
  ├── paths.py                     ← Workspace confinement (BLENDER_MCP_WORKSPACE)
  ├── tools/                       ← 135 typed MCP tools (126 Blender + 9 pipeline_*)
  └── pipeline/                    ← Pure-stdlib Blender → Unreal handoff engine
        ├── config.py              ← Env + JSON config (PipelineConfig)
        ├── profiles.py            ← Quality budgets (prototype/standard/high/cinematic)
        ├── directories.py         ← Per-asset library layout & path validation
        ├── manifest.py            ← Atomic schema-v1 manifest + SHA-256 fingerprint
        ├── validators.py          ← Geometry, UV, material, texture, header & naming rules
        ├── export_pipeline.py     ← Validate -> export -> package -> fingerprint
        ├── unreal_import.py       ← Import plan + self-contained <asset>.unreal_import.py
        ├── unreal_gateway.py      ← Optional stdio JSON-RPC client for existing Unreal MCP
        ├── feedback.py            ← Issue ownership + bounded retry loop (0..5)
        └── pipeline.py            ← AssetPipeline orchestrator
     │
     ├──► TCP 127.0.0.1:9876 (JSON-lines, optional _token)
     │      ▼
     │    blender_extension/ ("AI Bridge" add-on for Blender 5.2+)
     │      ├── bridge.py          ← Socket threads + queue.Queue (never calls bpy)
     │      └── dispatch.py        ← bpy.app.timers main-thread pump -> handlers/
     │
     └──► Optional stdio JSON-RPC (only when BLENDER_ASSET_UNREAL_MCP_COMMAND is set)
            ▼
          Existing Unreal MCP Gateway (e.g. unreal-antigravity-bridge)
            │  (fail-closed if read-only: returns blocked_by_gateway)
            ▼
          Unreal Engine 5.8+ (operator or allowed tool executes <asset>.unreal_import.py)
```

Two core design invariants:
1. **Separate processes**: The MCP server never imports `bpy` or `unreal`. Blender work
   is queued across TCP to Blender's main thread; Unreal work is either requested from an
   existing Unreal MCP over stdio or emitted as `<asset>.unreal_import.json` +
   `<asset>.unreal_import.py` for operator execution.
2. **Additive pipeline**: The 9 `pipeline_*` tools call the 126 original Blender tool
   functions in-process via `ExistingMcpBlenderGateway`; no second Blender server or
   second Unreal MCP server is created.

---

## 2. MCP Server Entry Point & Startup Commands

| Mode | Entry Point | Startup Command |
|---|---|---|
| Source checkout (direct) | `server/server.py` | `python server/server.py` |
| Python module | `server/blender_asset_mcp/__main__.py` | `PYTHONPATH=server python -m blender_asset_mcp` |
| Installed console script | `pyproject.toml` (`[project.scripts]`) | `blender-asset-mcp` |
| Ephemeral via `uvx` | Git repository | `uvx --from git+https://github.com/abhishekbruno/blender-unreal-ai-bridge blender-asset-mcp` |
| Antigravity plugin launcher | `antigravity/blender-bridge/scripts/run_server.py` | `python ${PLUGIN_ROOT}/scripts/run_server.py` |
| Launcher diagnostic check | `antigravity/blender-bridge/scripts/run_server.py` | `python antigravity/blender-bridge/scripts/run_server.py --check` |

Editable local installation:

```bash
python -m pip install -e .
```

---

## 3. Dependencies

- **Runtime (MCP server)**:
  - Python `>= 3.10`
  - `mcp >= 2.2` (pulls `pydantic`, `anyio`, etc.)
  - Pipeline core (`server/blender_asset_mcp/pipeline/`) uses **Python standard library only**.
- **Blender add-on (`blender_extension/`)**:
  - Blender **5.2.0+** (Blender Extension format, `blender_manifest.toml`), Python stdlib + `bpy`/`bmesh`/`mathutils`.
- **Unreal import script (`<asset>.unreal_import.py`)**:
  - Unreal Engine **5.x** Python Editor Script Plugin (`unreal` module + stdlib).
- **Development / testing**:
  - `pytest >= 8` (`python -m pip install -e ".[dev]"`).
  - Optional: Antigravity CLI (`agy`) for `scripts/stage_antigravity_plugin.py` strict plugin validation.

---

## 4. Transport Mechanism

1. **MCP Client ↔ `blender-asset-mcp` server**:
   - **Transport**: **stdio** (`mcp.run()`), JSON-RPC 2.0.
   - **Server name**: `"Blender Asset MCP"` (`version="1.0.0"`).
2. **`blender-asset-mcp` server ↔ Blender `AI Bridge` add-on**:
   - **Transport**: **TCP loopback** (`127.0.0.1:9876`, configurable via `BLENDER_MCP_PORT`).
   - **Framing**: Newline-delimited JSON objects (`\n`).
   - **Auth**: Optional constant-time `_token` field (`BLENDER_MCP_TOKEN` env var matching the add-on preference).
   - **Screening**: Add-on drops non-loopback peers and HTTP request lines (`GET`, `POST`, etc.) to prevent browser CSRF.
3. **`pipeline_*` ↔ Existing Unreal MCP (optional)**:
   - **Transport**: **stdio** (`StdioMcpGateway`, JSON-RPC 2.0 `MCP_PROTOCOL_VERSION = "2025-06-18"`).
   - **Handshake**: `initialize` → `notifications/initialized` → `tools/list` → single `tools/call` only if an import-capable tool with a `request_path` or `import_request`/`request`/`payload` parameter is exposed.
   - **Fail-closed**: Never opens HTTP sockets directly to Unreal; never spawns or replaces the Unreal MCP if unconfigured or read-only.

---

## 5. Blender Integration

- Implemented in `blender_extension/` (`__init__.py`, `bridge.py`, `dispatch.py`, `protocol.py`, `workspace.py`, `handlers/*`).
- Install via `python scripts/install_extension.py` (or `--zip-only` to generate `ai_bridge.zip` for **Edit → Preferences → Add-ons → Install from Disk…**).
- User starts the TCP listener inside Blender: **3D Viewport → N → AI Bridge → Start Bridge** (or enable auto-start in preferences).
- All `bpy` calls run on Blender's main thread via a persistent `bpy.app.timers` pump.
- All file outputs stay inside the shared workspace (`BLENDER_MCP_WORKSPACE`, default `~/blender-asset-mcp/workspace/{previews,checkpoints,exports,logs,temp}`).

---

## 6. Unreal Integration

The repository provides two integration layers without owning an Unreal Editor plugin:

1. **Manifest + Guarded Unreal Python Script (`pipeline_plan_unreal_import`)**:
   - Writes `<library>/Assets/<Category>/<asset>/Manifests/<asset>.unreal_import.json` (`blender_asset_unreal_import_request/1`) and `<asset>.unreal_import.py`.
   - The script runs inside UE Python (`py "<script_path>"`), checks for dirty packages and overwrite rules inside `<unreal_content_root>/<Category>/<asset>/` only, imports FBX (`FbxImportUI`) or GLB/glTF (`Interchange`), imports textures with role-based sRGB/compression, configures static-mesh LODs and `UCX_`/convex-decomposition collision, wires `MaterialInstanceConstant` only for operator-supplied `parent_materials`, enables Nanite only when explicitly requested and eligible, saves only created/modified assets, and writes `<asset>.unreal_report.json` (`blender_asset_unreal_import_report/1`).
2. **Optional Existing Unreal MCP Probe (`pipeline_request_unreal_import`)**:
   - When `BLENDER_ASSET_UNREAL_MCP_COMMAND` (or `unreal.command` in `pipeline_config.json`) is set, probes `tools/list` and invokes an allowlisted import tool if present.
   - If the SDK's Unreal MCP is fail-closed read-only (e.g. `InspectionGateway`), this cleanly returns `status: "blocked_by_gateway"`, `executed: false`, and hands the generated script to the operator/SDK review workflow.
3. **Verification & Bounded Feedback (`pipeline_record_import_result`, `pipeline_run_feedback_loop`)**:
   - Ingests `<asset>.unreal_report.json`, verifies fingerprint match and asset counts, assigns issue ownership (`blender`, `unreal`, `environment`), and supports bounded auto-fixes (`apply_transforms`, `smart_uv_project`) up to `max_retries` (hard cap `5`).

---

## 7. Tool Inventory (135 Tools)

- **126 Blender tools** across 16 modules: Health (5), Scene Inspection (11), Objects (15), Transforms (6), Meshes (8), Modifiers (14), Materials (11), Textures (5), UVs (7), Cameras (6), Lighting (6), Rendering (6), Save & Checkpoints (9), Export (5), Validation/Collision/LODs (6), Advanced/Operations (6).
- **9 Pipeline tools** in `tools/pipeline.py`:
  - `pipeline_status`
  - `pipeline_validate_asset`
  - `pipeline_export_asset`
  - `pipeline_plan_unreal_import`
  - `pipeline_request_unreal_import`
  - `pipeline_record_import_result`
  - `pipeline_run_feedback_loop`
  - `pipeline_get_manifest`
  - `pipeline_list_assets`

See [mcp-tools.md](mcp-tools.md) for every tool signature, parameter, and description.

---

## 8. Configuration

### Server & Bridge Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `BLENDER_MCP_WORKSPACE` | `~/blender-asset-mcp/workspace` | Shared Blender/MCP workspace root |
| `BLENDER_MCP_PORT` | `9876` | Loopback TCP port for Blender AI Bridge |
| `BLENDER_MCP_TOKEN` | *(unset)* | Optional shared access token |

### Pipeline Environment Variables & `pipeline_config.json`

| Env Var | JSON Key | Default |
|---|---|---|
| `BLENDER_ASSET_LIBRARY` | `library_root` | `<workspace>/library` |
| `BLENDER_ASSET_UNREAL_CONTENT_ROOT` | `unreal_content_root` | `/Game/GeneratedAssets` |
| `BLENDER_ASSET_DEFAULT_PROFILE` | `default_profile` | `standard` (`prototype`/`standard`/`high`/`cinematic`) |
| `BLENDER_ASSET_MAX_RETRIES` | `max_retries` | `2` (cap `0..5`) |
| `BLENDER_ASSET_EXPORT_TIMEOUT` | `export_timeout_s` | `240` |
| `BLENDER_ASSET_UNREAL_MCP_COMMAND` | `unreal.command` | *(unset)* |
| `BLENDER_ASSET_UNREAL_MCP_ARGS` | `unreal.args` | `[]` |
| `BLENDER_ASSET_UNREAL_MCP_TIMEOUT` | `unreal.timeout_s` | `60` |
| `BLENDER_ASSET_PIPELINE_CONFIG` | — | `<workspace>/pipeline_config.json` |

See `examples/pipeline_config.json`, `examples/.env.example`, `examples/opencode.json`, and `examples/antigravity-mcp-config.json`.

---

## 9. SDK Integration Requirements (for Kilo)

When wiring `blender-unreal-ai-bridge` into the Unreal Game Development SDK:

1. **Mount as a companion MCP server (do not vendor or merge)** under a distinct server key (e.g. `"blender"` or `"blender-bridge"`), pointing at `server/server.py` or the installed `blender-asset-mcp` executable (or stage `antigravity/blender-bridge/` via `scripts/stage_antigravity_plugin.py`).
2. **Preserve loopback-only & fail-closed rules**: Never bypass the Unreal SDK's `InspectionGateway` or expose raw HTTP execution to Unreal. If the SDK's Unreal MCP remains read-only for imports, configure the SDK's operator-review / guarded-import skill (`ue-guarded-asset-import` / `import_blender_assets`) to consume `Manifests/<asset>.unreal_import.json` or execute `Manifests/<asset>.unreal_import.py`, then call `pipeline_record_import_result`.
3. **Pass explicit `BLENDER_MCP_WORKSPACE` / `BLENDER_ASSET_LIBRARY`**: Point `BLENDER_ASSET_LIBRARY` to an SDK-controlled staging folder (outside `.git` / `Content/` until validated) and keep `BLENDER_ASSET_UNREAL_CONTENT_ROOT` under `/Game/...` (e.g. `/Game/GeneratedAssets`).
4. **Enforce single-writer / manifest truth**: Never hand-edit `<asset>.manifest.json` or `<asset>.unreal_report.json` from SDK scripts; treat `pipeline_*` tools and the generated Unreal script as the sole writers.

---

## 10. Existing SDK Functionality That Should Be Reused

Instead of duplicating Unreal capabilities in this bridge, reuse the SDK's existing layers:

- **`unreal-antigravity-bridge` (`InspectionGateway` + native UE5 loopback MCP)**: Use for live Unreal project inspection, readback verification, dirty-package checks, and PIE validation.
- **SDK Guarded Import & Validation Skills (`ue-guarded-asset-import`, `ue-asset-import-validation`, `ue-visual-certification`)**: Use as the Unreal-side executor/reviewer for the generated `<asset>.unreal_import.json` / `<asset>.unreal_import.py`.
- **SDK Asset Naming, LOD, Collision & Material Contracts**: Align SDK skills with this pipeline's `SM_`/`SK_`/`M_`/`MI_`/`T_`/`UCX_` conventions and profile budgets (`prototype`, `standard`, `high`, `cinematic`).
- **SDK `uesdk` CLI & Runtime Telemetry**: Reuse for GPU/VRAM budget checks, engine version compatibility (`5.8.4`), and headless UE command execution when appropriate.

---

## 11. Potential Conflicts with SDK-Native MCP & Mitigations

| Conflict Area | Description | Mitigation |
|---|---|---|
| **Port `9876` collision** | Other Blender MCP add-ons (e.g. an older `blender_mcp_bridge` in Blender 4.5) also default to `127.0.0.1:9876`. A mismatched add-on closes connections without replying (`empty_response`). | Disable conflicting Blender MCP add-ons on port `9876`, or set a dedicated `BLENDER_MCP_PORT` (and matching AI Bridge add-on port). |
| **Blender version skew (4.5 LTS vs 5.2+)** | `blender_extension/blender_manifest.toml` specifies `blender_version_min = "5.2.0"` (Blender Extension format), whereas some SDK pipelines target Blender 4.5.9 LTS. | Run Blender 5.2+ with `ai_bridge` for live bridge work, or test/backport extension packaging explicitly before claiming Blender 4.5 support. |
| **SDK-native `blender-mcp` MCP server** | The SDK environment may already register another `blender-mcp` MCP server (with tools like `run_python`, `export_model`, `import_model`). Running both under the same key or confusing their tool names causes ambiguity. | Keep distinct MCP server keys (e.g. `blender-bridge` vs `blender-mcp`) and route SDK skills explicitly to `pipeline_*` when using this bridge's manifest/handoff loop. |
| **Duplicate Unreal MCP / Gateway bypass risk** | If `BLENDER_ASSET_UNREAL_MCP_COMMAND` points back at a stdio server that recursively invokes this bridge or bypasses `InspectionGateway`, cycles or policy violations could occur. | Point `BLENDER_ASSET_UNREAL_MCP_COMMAND` only at the SDK's existing fail-closed stdio gateway (or leave it unset so the operator/SDK import skill runs the generated script explicitly). |
| **Workspace path divergence** | `blender-asset-mcp` defaults to `~/blender-asset-mcp/workspace`, while the SDK operates inside an active `.uproject` workspace boundary. | Explicitly set `BLENDER_MCP_WORKSPACE` and `BLENDER_ASSET_LIBRARY` per SDK session, and ensure the Blender add-on's **Workspace** preference matches (`get_bridge_status` detects mismatches). |
| **Antigravity plugin name & tool prefix** | Antigravity exposes `antigravity/blender-bridge` tools under `mcp_blender-bridge_blender_*`. | Reference the bare tool names in shared docs and configure SDK routing rules to match the mounted server key. |
