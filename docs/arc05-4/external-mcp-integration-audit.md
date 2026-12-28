# ARC 05.4 — External MCP Integration Audit

**Source project:** `blender-unreal-ai-bridge` (`https://github.com/abhishekbruno/blender-unreal-ai-bridge`)
**Archive:** `blender-unreal-ai-bridge-main.zip`
**Integration location:** `integrations/blender-unreal-bridge/`
**SDK target:** `D:\work\folder\unreal-game-dev-sdk` (commit `50530d2`, branch `main`)
**MIT License © 2026 Yiğit Özdamar**

## Existing SDK functionality

- **Unreal Game Development SDK** (Rust `uesdk` CLI + Python tooling) at commit `50530d2` "Implement ARC 05.1 ue-blender-asset-pipeline-engineering specialist skill".
- **Specialist skill:** `studies/3d-asset-engineering/skills/ue-blender-asset-pipeline-engineering/` (`SKILL.md` + references/scripts/tests/workflows). KNOWLEDGE_ONLY, HIGH priority; UE 5.8.4 targeted.
- **Registries:** `registry/skills-v2.json`, `registry/capabilities-v2.json`, `registry/plugins.json`, `registry/upstream-sources.json`, `registry/skill-provenance.json`.
- **Antigravity plugin:** `antigravity/plugins/unreal-game-development-sdk/`; `antigravity/mcp_config.json` mounts `unreal-sdk-v2` (`target/release/uesdk.exe mcp-serve`, 60s timeout).
- **Empty integration directories:** `integrations/blender/`, `integrations/unreal-bridge/`, `integrations/adapters/` (placeholders, no content).
- **Previous verified work (ARC 05.2):** Blender 4.5.18 + `blender-mcp-server` + UE 5.8.4 end-to-end; `SM_WoodenCrate`, `M_WoodenCrate`, `UCX_SM_WoodenCrate_00` verified on disk under `/Game/Props`. Blender MCP keep-alive fixed; editor MCP on port 8000 unreliable (auto-quits).
- **Live test fixtures verified:** crate FBX exports, headless UE import via `AssetImportTask` (UCX geometry embedded as convex hulls), collision via `EditorStaticMeshLibrary`, material assignment, bounds ±50 cm / 24 verts / 12 tris.

## External MCP functionality

The archive `blender-unreal-ai-bridge-main` (MIT, version `1.0.0`, `requires-python >=3.10`, dep `mcp>=2.2`) provides:

- **MCP server** (`server/blender_asset_mcp/`): `app.py` (`MCPServer("Blender Asset MCP", 1.0.0)`), `client.py` (TCP client), `paths.py` (workspace confinement), `tools/` (135 typed tools: 126 Blender tools + 9 `pipeline_*` Blender→Unreal handoff tools), `pipeline/` (pure stdlib handoff engine: `config.py`, `profiles.py`, `directories.py`, `manifest.py`, `validators.py`, `export_pipeline.py`, `unreal_import.py`, `unreal_gateway.py`, `feedback.py`, `pipeline.py`).
- **Blender extension** (`blender_extension/`): `blender_manifest.toml` (Blender Extension format, min Blender 5.2.0), `bridge.py`, `dispatch.py`, `protocol.py`, `workspace.py`, `handlers/*` (18 modules). AI Bridge add-on; TCP listener on `127.0.0.1:9876`, newline-delimited JSON, optional `_token`.
- **Antigravity plugin** (`antigravity/blender-bridge/`): `plugin.json` (`blender-bridge`, v0.1.0), `mcp_config.json` (one `blender` MCP server → `scripts/run_server.py`), `scripts/run_server.py`, `rules/blender-pipeline-safety.md`, `skills/blender-asset-specialist/` (`SKILL.md` + references: asset-workflow, troubleshooting, unreal-handoff), `assets/logo.svg`.
- **Pipeline:** profile validation, FBX/GLB packaging with manifest + SHA-256 fingerprint, Unreal import planning (`<asset>.unreal_import.json` + `<asset>.unreal_import.py`), optional existing-Unreal-MCP probe (`pipeline_request_unreal_import`), verification report (`<asset>.unreal_report.json`), bounded correction loop (max 5 retries, safe auto-fixes).
- **Docs:** `docs/architecture.md`, `docs/blender-unreal-pipeline.md`, `docs/mcp-tools.md` (135-tool reference), `docs/sdk-integration-guide.md` (Kilo handoff), `docs/testing-status.md`, `docs/AGENT_GUIDE.md`, `docs/reference-repository-analysis.md`.
- **Tests:** `tests/` — 314 passed (`python -m pytest -q`). Fakes for Blender (`unreal` module mock) and Unreal; generated Unreal script executed against in-memory fake `unreal`. Real Blender AI Bridge execution and live Unreal import unverified in their environment.
- **Scripts:** `scripts/install_extension.py`, `scripts/smoke_test.py`, `scripts/stage_antigravity_plugin.py`.

## Overlapping components

| External | Existing SDK / ARC 05.2 | Decision |
|---|---|---|
| `server/blender_asset_mcp/` MCP server (135 tools) | `blender-mcp-server` (`mrwan84/blender-mcp-server`, 78 tools) at `D:\work\arc05-2-blender-mcp\` | Keep separate (distinct MCP server key `blender-bridge` vs `blender-mcp`). Route pipeline work to `blender-bridge`; keep existing `blender-mcp` intact. |
| `blender_extension/` AI Bridge (Blender 5.2+, ext format) | `%APPDATA%\Blender Foundation\Blender\4.5\scripts\addons\blender_mcp_bridge\` (Blender 4.5.18) | Different Blender major (5.2 vs 4.5). External extension requires Blender 5.2+; not compatible with SDK's Blender 4.5.18. Keep separate; do not replace existing add-on. |
| 9 `pipeline_*` Blender→Unreal tools | None equivalent in SDK | Integrate as authoritative pipeline tooling under `blender-bridge` MCP server. |
| Unreal import via `unreal_gateway.py` (stdio MCP) | `unreal-antigravity-bridge` (`InspectionGateway`, read-only + REVIEW_TOOLS, no FBX import) on port 8000 | Reuse SDK's Unreal MCP for inspection/verification. External gateway is fail-closed (`blocked_by_gateway`) when read-only; falls back to generated `<asset>.unreal_import.py` operator script. |
| `antigravity/blender-bridge` plugin + `blender-asset-specialist` skill | `ue-blender-asset-pipeline-engineering` specialist + Antigravity plugin config | Merge knowledge: update existing specialist to reference integrated MCP; stage external plugin as companion (`blender-bridge`), not a duplicate registration. |
| MCP server mounts | `antigravity/mcp_config.json` (`unreal-sdk-v2`) | Add `blender-bridge` entry pointing at `integrations/blender-unreal-bridge/server/server.py`. |

## Missing functionality

- SDK has no companion Blender 5.2+ AI Bridge add-on installed.
- SDK has no Blender→Unreal manifest/fingerprint/unreal_report pipeline tooling.
- Existing Unreal MCP (`InspectionGateway`) lacks FBX import tooling; imports must use operator-run `<asset>.unreal_import.py` guarded by SDK import skills.
- No Antigravity `blender-bridge` plugin registered in SDK plugin registry.

## Integration conflicts

1. **Port 9876:** Both the existing Blender 4.5 `blender_mcp_bridge` add-on and the external AI Bridge default to `127.0.0.1:9876`. Mitigation: distinct `BLENDER_MCP_PORT`; disable conflicting add-on when running external bridge.
2. **Blender version skew:** External extension requires Blender 5.2+ (Blender Extension format). SDK's verified Blender is 4.5.18 LTS. Mitigation: external bridge targets Blender 5.2+ for live bridge work; existing 4.5.18 MCP stays for legacy crate work. Do not claim Blender 4.5 support for the external extension.
3. **MCP server key collision:** `blender-mcp` vs `blender-bridge`. Mitigation: distinct keys; SDK skills route explicitly.
4. **Unreal MCP recursion/bypass:** `BLENDER_ASSET_UNREAL_MCP_COMMAND` must point only at SDK's fail-closed stdio gateway, or remain unset (operator script path). Never bypass `InspectionGateway`.
5. **Duplicate Unreal MCP:** External plugin does not add a second Unreal MCP; it probes the existing one. Confirmed: no conflict.

## Dependency conflicts

- External MCP server: Python >=3.10, `mcp>=2.2`. SDK environment has Python 3.12.10 and `mcp` importable. No conflict.
- External Blender extension: Blender 5.2+. SDK has Blender 4.5.18. Not installable into existing Blender; requires separate Blender 5.2+ for live external bridge tests.
- No `uvx`/`uv` dependency mandated; server runs via `python server/server.py`. No dependency on uncontrolled local OpenCode installation.
- Pipeline uses Python stdlib only.

## Recommended architecture

**Architecture 3 — SDK-owned companion MCP server + Antigravity plugin adapter**, mounted under `integrations/blender-unreal-bridge/`:

```
USER → ANTIGRAVITY → UNREAL GAME SDK → ue-blender-asset-pipeline-engineering specialist
                                            ↓
                                    SDK MCP INTEGRATION (integrations/blender-unreal-bridge/)
                                            ↓
                          +-----------------+-----------------+
                          ↓                                   ↓
                    BLENDER MCP                         UNREAL MCP
              (blender-bridge, server/server.py)   (unreal-sdk-v2, uesdk.exe mcp-serve)
                          ↓                                   ↓
                        BLENDER 5.2+                    UNREAL ENGINE 5.8.4
                          ↓                                   ↓
                    ASSET GENERATION                      |
                          ↓                               |
                    ASSET VALIDATION                      |
                          ↓                               |
                       EXPORT ───────────────────────────┘
                                                          ↓
                                                       IMPORT
                                                        ↓
                                                    VERIFY
                                                        ↓
                                               CORRECTION LOOP
```

- SDK owns integration, configuration, versioning, and plugin registration.
- External repo remains independently maintainable upstream; source copied into `integrations/blender-unreal-bridge/` for offline determinism.
- Existing `blender-mcp` (Blender 4.5) and `ue-blender-asset-pipeline-engineering` skill remain intact; unified under the new pipeline where overlapping.

## Files that can be reused directly

- `server/blender_asset_mcp/**` (MCP server + tools + pipeline) — copy as-is.
- `blender_extension/**` — copy as-is (requires Blender 5.2+ for live use).
- `antigravity/blender-bridge/**` — copy as-is; stage via `scripts/stage_antigravity_plugin.py`.
- `scripts/` — `install_extension.py`, `smoke_test.py`, `stage_antigravity_plugin.py`.
- `docs/` — keep as reference; `docs/sdk-integration-guide.md` describes SDK wiring.
- `tests/` + `pyproject.toml` — run as-is (314 passed).
- `LICENSE`, `README.md`, `.gitignore`.

## Files that need adaptation

- `antigravity/mcp_config.json` — add `blender-bridge` MCP server entry.
- `registry/upstream-sources.json` — add `abhishekbruno/blender-unreal-ai-bridge` repo entry (MIT license, source archive path).
- `registry/plugins.json` — register `blender-bridge` Antigravity plugin companion.
- `studies/3d-asset-engineering/skills/ue-blender-asset-pipeline-engineering/SKILL.md` + references — update to reference integrated MCP, manifest/fingerprint/unreal_report pipeline, and Blender 5.2+ AI Bridge; remove contradictory instructions.
- `docs/arc05-4/` — new: audit doc + final report.

## Recommended registry updates

- `upstream-sources.json`: add repo `abhishekbruno/blender-unreal-ai-bridge`, category companion MCP, MIT license.
- `plugins.json`: register `blender-bridge` plugin (path `integrations/blender-unreal-bridge/antigravity/blender-bridge`).
- `capabilities-v2.json`: reference `blender-bridge` MCP server + `pipeline_*` tool family.
- `skills-v2.json`: keep `ue-blender-asset-pipeline-engineering`; add pointer to integrated Blender MCP.

## Conclusion

Integrate via companion MCP server under `integrations/blender-unreal-bridge/`, mount `blender-bridge` in `antigravity/mcp_config.json`, register in registries, update the existing specialist skill, run external tests (314 passed), and certify live end-to-end where Blender 5.2+ + UE 5.8.4 are available. Live Blender 5.2+ bridge execution is **BLOCKED** in this environment (only Blender 4.5.18 present).
