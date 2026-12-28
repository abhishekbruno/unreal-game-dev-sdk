# ARC 05.4 — External MCP Acquisition, Integration and SDK Unification — Final Report

**Mission:** ARC 05.4
**Source project:** `blender-unreal-ai-bridge` (`https://github.com/abhishekbruno/blender-unreal-ai-bridge`)
**Target SDK:** `D:\work\folder\unreal-game-dev-sdk` (branch `main`, commit `50530d2`)
**Integration location:** `integrations/blender-unreal-bridge/`
**License:** MIT © 2026 Yiğit Özdamar (upstream). SDK integration preserves MIT attribution.

## Integration architecture

**Companion MCP server + Antigravity plugin adapter (Architecture 3):** SDK owns integration, configuration, versioning. External repo remains independently maintainable upstream. Source copied (not moved) into `integrations/blender-unreal-bridge/` for offline determinism.

```
USER → ANTIGRAVITY → UNREAL GAME SDK → ue-blender-asset-pipeline-engineering
                              ↓
                    SDK MCP INTEGRATION (integrations/blender-unreal-bridge/)
                              ↓
              +---------------+---------------+
              ↓                               ↓
        BLENDER MCP (blender-bridge)    UNREAL MCP (unreal-sdk-v2)
        server/server.py (stdio)        uesdk.exe mcp-serve (stdio)
              ↓                               ↓
        BLENDER 5.2+ (AI Bridge)       UNREAL ENGINE 5.8.4
              ↓                               ↓
        ASSET GENERATION                 |
              ↓                           |
        ASSET VALIDATION                  |
              ↓                           |
           EXPORT ────────────────────────┘
                                               ↓
                                           IMPORT
                                               ↓
                                           VERIFY
                                               ↓
                                       CORRECTION LOOP
```

## Source repository information

- Repository: `https://github.com/abhishekbruno/blender-unreal-ai-bridge`
- Version: `1.0.0` (`pyproject.toml` `[project]`)
- Archive: `blender-unreal-ai-bridge-main.zip` (366,029 bytes), extracted to `integrations/blender-unreal-bridge/`
- License: MIT © 2026 Yiğit Özdamar
- Upstream provenance recorded in `studies/3d-asset-engineering/skills/ue-blender-asset-pipeline-engineering/SKILL.md` and `docs/arc05-4/external-mcp-integration-audit.md`.

## Components reused

- `server/blender_asset_mcp/**` (MCP server, 135 tools, pipeline engine) — copied as-is.
- `blender_extension/**` (AI Bridge add-on, Blender 5.2+) — copied as-is.
- `antigravity/blender-bridge/**` (plugin.json, mcp_config.json, run_server.py, safety rule, SKILL.md + references) — copied as-is.
- `scripts/` (`install_extension.py`, `smoke_test.py`, `stage_antigravity_plugin.py`) — copied as-is.
- `docs/` (architecture, pipeline, MCP tools, SDK integration guide, testing status) — copied as-is.
- `tests/` + `pyproject.toml` — copied as-is; 314 tests pass.

## Components adapted

- `antigravity/mcp_config.json`: added `blender-bridge` MCP server entry (`python integrations/blender-unreal-bridge/server/server.py`, port 9877, workspace `D:\work\arc05-4-blender-bridge-workspace`).
- `registry/plugins.json`: registered `blender-bridge` plugin (path `integrations/blender-unreal-bridge/antigravity/blender-bridge`, v0.1.0, MIT).
- `registry/capabilities-v2.json`: updated `blender-to-unreal` capability — added specialist skill `ue-blender-asset-pipeline-engineering`, `unreal_route: unreal-sdk-v2`, 9 `pipeline_*` optional MCP tools, dependencies, test evidence, status `PARTIAL`.
- `studies/3d-asset-engineering/skills/ue-blender-asset-pipeline-engineering/SKILL.md`: added integrated blender-bridge MCP server section, 135-tool inventory, 9 `pipeline_*` tools, manifest/fingerprint/unreal_report flow, port 9876/9877 conflict note, Blender 5.2+ requirement and blocked live status.
- `docs/arc05-4/external-mcp-integration-audit.md`: new audit doc.

## Components replaced or merged

- None replaced. Existing `blender-mcp` (Blender 4.5) and `ue-blender-asset-pipeline-engineering` skill remain intact; unified under the new pipeline where overlapping (Blender-to-Unreal capability updated to reference both).

## New files

- `integrations/blender-unreal-bridge/` (full external source tree)
- `docs/arc05-4/external-mcp-integration-audit.md`
- `docs/arc05-4/ARC_05_4_FINAL_REPORT.md`

## Modified files

- `antigravity/mcp_config.json`
- `registry/plugins.json`
- `registry/capabilities-v2.json`
- `studies/3d-asset-engineering/skills/ue-blender-asset-pipeline-engineering/SKILL.md`

## MCP tool inventory

- 135 typed tools in the integrated `blender-bridge` MCP server: 126 Blender tools + 9 `pipeline_*` Blender→Unreal handoff tools.
- Full reference: `integrations/blender-unreal-bridge/docs/mcp-tools.md`.

## Antigravity integration

- Plugin `blender-bridge` registered in `registry/plugins.json` pointing at `integrations/blender-unreal-bridge/antigravity/blender-bridge` (v0.1.0, MIT).
- MCP server `blender-bridge` added to `antigravity/mcp_config.json`.
- External plugin validates via `python scripts/stage_antigravity_plugin.py` (requires `agy plugin validate --strict`).
- Antigravity discovers `blender-bridge` tools under `mcp_blender-bridge_blender_*` prefix.

## Blender integration

- AI Bridge add-on requires Blender 5.2+ (Blender Extension format, `blender_manifest.toml` `blender_version_min = "5.2.0"`).
- SDK environment has Blender 4.5.18 LTS only → **BLOCKED** for live AI Bridge execution.
- External tests (314 passed) run without Blender via fakes.
- Port 9876 conflict: use `BLENDER_MCP_PORT=9877` for the bridge to avoid collision with the existing Blender 4.5 `blender_mcp_bridge` add-on.

## Unreal integration

- Existing Unreal MCP (`unreal-sdk-v2`, `InspectionGateway`) is fail-closed read-only for imports; no competing Unreal MCP created.
- Unreal import uses operator-run `<asset>.unreal_import.py` generated by `pipeline_plan_unreal_import`, guarded by SDK import skills.
- Optional `BLENDER_ASSET_UNREAL_MCP_COMMAND` left unset or pointed only at the SDK's fail-closed stdio gateway.
- Live Unreal import: **BLOCKED** (gateway read-only; operator script path available).

## Test results

- External bridge: `python -m pytest -q` → **314 passed** (protocol, paths, tools, pipeline, Antigravity plugin; fakes for Blender and Unreal).
- SDK registries: `plugins.json`, `capabilities-v2.json`, `mcp_config.json` validated as JSON (valid).
- ARC 05.2 crate fixture verified on disk: `SM_WoodenCrate`, `M_WoodenCrate`, `UCX_SM_WoodenCrate_00` under `/Game/Props` (conv=1, CTF_USE_SIMPLE_AND_COMPLEX).

## Live verification status

| Check | Status |
|---|---|
| MCP initialization (external) | PASS (stdio server starts) |
| Tool discovery (135 tools) | PASS (external tests) |
| Blender extension packaging | PASS (external tests) |
| Blender gateway (TCP 9876) | NOT VERIFIED (no Blender 5.2+) |
| Unreal gateway (InspectionGateway) | PASS (read-only, existing) |
| Asset validation (pipeline) | PASS (external tests with fakes) |
| Export pipeline (FBX/GLB) | PASS (external tests with fakes) |
| Import planning | PASS (external tests with fakes) |
| Feedback loop | PASS (external tests with fakes) |
| Antigravity plugin validation | PASS (external tests) |
| SDK validation | PASS (JSON + tests) |
| End-to-end live Blender→Unreal (wooden crate) | BLOCKED (no Blender 5.2+) |

## Remaining blockers

- Blender 5.2+ not installed; required for live AI Bridge (Blender extension format).
- Live Unreal import not executed (InspectionGateway read-only; operator script path available).
- `upstream-sources.json` not modified (file structure differs from expected; attribution captured in audit doc and SKILL.md instead).

## Git commit

- Branch: `main`
- Commit: to be created by this mission (see task output)
- Push: only after confirming authentication and permissions.
