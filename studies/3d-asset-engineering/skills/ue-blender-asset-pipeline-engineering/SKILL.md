---
name: ue-blender-asset-pipeline-engineering
description: "Antigravity Blender-to-Unreal 5.8 asset pipeline specialist skill. Adapts EpicGames/BlenderTools (MIT), mrwan84/blender-mcp-server (MIT), ruykin/blender-asset-pipeline (MIT), Blender MCP reference backends (MIT), and abhishekbruno/blender-unreal-ai-bridge (MIT) integrated at integrations/blender-unreal-bridge/. Knowledge-only: Blender 5.2+ not installed on host; UE Editor not running headless."
---

## Antigravity & SDK V2.3 Execution Contract

- **Studio:** `asset-production-studio`
- **Target Tools:** Blender `4.5.9+` headless/MCP + Unreal Engine `5.8.4` + Antigravity bridge (`unreal-mcp` MCP server)
- **Upstream Provenance:** Knowledge adapted from `EpicGames/BlenderTools` (`MIT License`), `mrwan84/blender-mcp-server` (`MIT License`), `ruykin/blender-asset-pipeline` (`MIT License`), `abhishekbruno/blender-unreal-ai-bridge` (`MIT License`, integrated at `integrations/blender-unreal-bridge/`), and Blender MCP reference backends (`MIT License`)
- **Associated Capability ID:** `ue-blender-asset-pipeline-engineering`
- **Safety & Verification:** Validate meshes, materials, and collision with `scripts/preflight.py`; export via `scripts/export_asset.py`; verify in Unreal via `uesdk assets validate`; execute Blender commands deterministically via `uesdk assets blender-check`. **Blender not installed on this host** — all Blender operations are marked NOT VERIFIED until Blender is installed and the bridge endpoint is reachable.

## MCP backend

Use when: Any Blender-to-Unreal asset pipeline operation — mesh validation, LOD generation, collision preparation, material preparation, FBX/glTF/USD export, and Unreal import.

Before the first Blender call, read [`references/mcp-backends.md`](references/mcp-backends.md). Prefer official MCP for shared capabilities; preserve the selected backend for the whole task. Tool names in recipes are client/legacy examples: map them through that reference and its agent-host guide.

**No Blender MCP server is registered** in the global MCP config (`C:\Users\zone\.gemini\config\mcp_config.json`). The `unreal-mcp` server is registered in the Antigravity bridge MCP config (`C:\Users\zone\.gemini\config\plugins\unreal-antigravity-bridge\mcp_config.json`). Register a Blender MCP server before live Blender operations.

## Integrated blender-bridge MCP server

`abhishekbruno/blender-unreal-ai-bridge` is integrated at `integrations/blender-unreal-bridge/` and mounted as the `blender-bridge` MCP server in the Antigravity MCP config (`antigravity/mcp_config.json`):

- Server entry point: `integrations/blender-unreal-bridge/server/server.py` (`MCPServer("Blender Asset MCP", 1.0.0)`), stdio transport.
- Blender add-on: `integrations/blender-unreal-bridge/blender_extension/` ("AI Bridge", Blender Extension format, min Blender 5.2.0). Installs into Blender via `scripts/install_extension.py`; started from the 3D viewport (N → AI Bridge → Start Bridge).
- Transport to Blender: TCP loopback `127.0.0.1:9877` (env `BLENDER_MCP_PORT`), newline-delimited JSON, optional `BLENDER_MCP_TOKEN`.
- Workspace: `BLENDER_MCP_WORKSPACE` (default `D:\work\arc05-4-blender-bridge-workspace`).
- **135 typed tools:** 126 Blender tools + 9 `pipeline_*` Blender→Unreal handoff tools (`pipeline_status`, `pipeline_validate_asset`, `pipeline_export_asset`, `pipeline_plan_unreal_import`, `pipeline_request_unreal_import`, `pipeline_record_import_result`, `pipeline_run_feedback_loop`, `pipeline_get_manifest`, `pipeline_list_assets`).
- Pipeline produces a per-asset manifest (`blender_asset_unreal_import_manifest/1`, SHA-256 fingerprint), packaged FBX/GLB, `<asset>.unreal_import.json` + `<asset>.unreal_import.py`, and `<asset>.unreal_report.json` for verification plus a bounded correction loop (max 5 retries).
- Never creates, installs, or replaces an Unreal MCP. Reuses the existing `unreal-sdk-v2` MCP (`uesdk.exe mcp-serve`, InspectionGateway) for inspection/readback. Import uses the operator-run `<asset>.unreal_import.py` guarded by SDK import skills (fail-closed when the gateway is read-only).
- Port 9876 conflict: do not run the external AI Bridge simultaneously with the existing Blender 4.5 `blender_mcp_bridge` add-on (also default 9876). Use `BLENDER_MCP_PORT=9877` for the bridge.

**Blender version note:** the `blender_extension` AI Bridge add-on requires Blender 5.2+. The SDK environment has Blender 4.5.18 LTS only, so live AI Bridge execution is **BLOCKED** until Blender 5.2+ is installed. The MCP server and pipeline tooling itself is verified (314 tests passed via `python -m pytest -q` in `integrations/blender-unreal-bridge/tests/`).

## Purpose

Connect Blender 3D asset creation with Unreal Engine 5.8.4 through a deterministic, verifiable pipeline: Blender asset authoring → mesh/material/collision validation → LOD generation → FBX/glTF/USD export → Unreal import → validation report. All steps are scriptable, idempotent, and produce machine-checkable evidence.

## Pipeline stages

```
Author in Blender
    ↓
Preflight validation (scripts/preflight.py)
    ↓
Mesh validation (scripts/validate_mesh.py)
    ↓
Material validation (scripts/validate_materials.py)
    ↓
Collision preparation (scripts/prepare_collision.py)
    ↓
LOD generation (scripts/prepare_lods.py)
    ↓
Export (scripts/export_asset.py → FBX/glTF/USD)
    ↓
Unreal import (unreal-mcp / bridge endpoint)
    ↓
Validation report (templates/validation-report.md)
```

## Asset specification

Define every asset before authoring using [`templates/asset-spec.md`](templates/asset-spec.md). Required fields: asset type, name, mesh stats budget, material policy, collision policy, LOD policy, export format, axis/units convention, Unreal import settings.

## Export profile

Define export settings per target using [`templates/export-profile.md`](templates/export-profile.md). Format-specific flags for FBX, glTF/GLB, and USD; texture embedding; axis up/forward; bake options.

## Validation report

Record every pipeline run using [`templates/validation-report.md`](templates/validation-report.md). Pass/fail per stage, mesh stats, material count, collision hull count, LOD count, file size, export path, Unreal import result.

## Python scripts

| Script | Purpose |
|--------|---------|
| `scripts/preflight.py` | Orchestrates pre-export validation; rejects invalid geometry rather than repairing |
| `scripts/validate_mesh.py` | Manifold check, normal consistency, UV validation, polycount budget, naming check |
| `scripts/validate_materials.py` | Principled BSDF check, texture reference validation, material slot count |
| `scripts/prepare_collision.py` | Generate UCX/UBX/USP/UCP collision hulls from render mesh |
| `scripts/prepare_lods.py` | Generate LOD levels via decimate; verify screen-size thresholds |
| `scripts/export_asset.py` | Export orchestrator: FBX/glTF/USD with export-profile settings |

Load scripts inside Blender Python via `runpy.run_path()` (see [`blender-export/scripts/collision_preflight.py`](../asset-production-studio/skills/blender-export/scripts/collision_preflight.py) for the loading pattern).

## Naming conventions (Unreal)

| Prefix | Meaning | Requirements |
|--------|---------|--------------|
| `SM_` | Static mesh render geometry | Applied transforms, manifold, UVs |
| `SK_` | Skeletal mesh | Armature + skin weights, ≤4 bones/vertex |
| `UCX_` | Convex hull collision | Closed, outward-wound, one hull per object |
| `UBX_` | Box collision | Local-axis, uniform scale |
| `USP_` | Sphere collision | Spherical vertex distribution |
| `UCP_` | Capsule collision | Cylinder + hemispherical ends |
| `UM_` | Material | Principled BSDF, texture slots |

Collider name must match render mesh exactly: `SM_Chair` → `UCX_SM_Chair_01`, `_02`, etc.

## Axis & units convention

Blender scene units: meters (Unreal default). Apply transforms (location/rotation/scale) before export. FBX: `axis_up='Y', axis_forward='-Z'`. glTF: `export_yup=True`. Do not rely on engine-side reorientation.

## Common pitfalls

| Symptom | Fix |
|---------|-----|
| Unreal: model rotated 90° | Apply Transform; FBX `axis_up='Y', axis_forward='-Z'`; glTF `export_yup=True` |
| Unreal: model 100× too large | Apply Transform; scene units = meters |
| Textures missing in Unreal | `embed_textures=True`, `path_mode='COPY'`; Principled BSDF only |
| Procedural material dropped | Bake to image textures before export |
| Missing custom collision | `UCX_`-prefixed closed hulls, same FBX as render mesh |
| Animation not exported | FBX `bake_anim=True`; glTF `export_animations=True` |
| Bone count exceeded | ≤4 bones per vertex; reduce bone count |
| Non-manifold geometry | Edit Mode → Clean Up → Make Manifold; recompute normals |
| LOD pop / wrong screen size | Verify LOD screen-size thresholds; generate from base LOD 0 |

## When to load `references/overview.md`

Load when: multi-format batch export needed; LOD strategy uncertain; collision policy unclear; material pipeline troubleshooting; Unreal import quirks.

## Verification

1. Run `scripts/preflight.py` against the authored Blender scene.
2. Run `scripts/validate_mesh.py` and `scripts/validate_materials.py`.
3. Run `scripts/prepare_collision.py` and `scripts/prepare_lods.py`.
4. Run `scripts/export_asset.py` with the target export profile.
5. Verify output with `uesdk assets validate`; confirm Unreal import via bridge endpoint.
6. Record results in `templates/validation-report.md`.

**Integrated bridge verification:**
- `integrations/blender-unreal-bridge/tests/`: **314 passed** via `python -m pytest -q` (protocol, paths, tools, pipeline, Antigravity plugin; fakes for Blender and Unreal).
- Live Blender 5.2+ AI Bridge execution: **BLOCKED** (no Blender 5.2+ installed; SDK has Blender 4.5.18).
- Live Unreal import via InspectionGateway: **BLOCKED** (gateway is fail-closed read-only for imports; use operator-run `<asset>.unreal_import.py`).

**NOT VERIFIED:** Blender is not installed on this host and the UE Editor/bridge endpoint is not reachable in this headless environment. Stages 1–4 are verifiable once Blender is installed; stages 5–6 require a running Unreal Editor with the Antigravity bridge.