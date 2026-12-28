# ARC 05.1 Final Report — ue-blender-asset-pipeline-engineering Specialist Skill

**ARC:** 05.1
**Skill:** `ue-blender-asset-pipeline-engineering`
**Studio:** `asset-production-studio`
**Path:** `studies/3d-asset-engineering/skills/ue-blender-asset-pipeline-engineering/`
**Research record:** `REPO_RESEARCH_AND_IMPLEMENTATION.md`
**Date:** 2026-12-28
**Status:** COMPLETE (knowledge-only; NOT VERIFIED for live Blender/Unreal)

---

## Summary

Built a new SDK V2 specialist skill connecting Blender 3D asset creation with Unreal Engine 5.8.4 through Antigravity orchestration, Blender MCP, and Unreal MCP. The skill covers the full pipeline: Blender authoring → mesh/material/collision validation → LOD generation → FBX/glTF/USD export → Unreal import → validation reporting.

**Registry impact:** `skills-v2.json` 207 → 208 skills; `capabilities-v2.json` 311 → 312 capabilities. `uesdk.exe skills validate` reports `valid: true`.

---

## Investigated Repositories (10 total)

| # | Repository | License | Commits | Decision |
|---|-----------|---------|---------|----------|
| A | `EpicGames/BlenderTools` | MIT | 688 | ACCEPTED_KNOWLEDGE_ADAPTATION |
| B | `xavier150/Blender-For-UnrealEngine-Addons` | GPL-3.0 | 1831 | REJECTED (license incompatible) |
| C | `mrwan84/blender-mcp-server` | MIT | 1 | ACCEPTED_REFERENCE_ONLY |
| D | `kleer001/blender-mcp` | MIT | 15 | ACCEPTED_REFERENCE_ONLY |
| E | `soozs1/Blender-MCP` | MIT | 2 | ACCEPTED_REFERENCE_ONLY |
| F | `gofQ/b2ue` | GPL-3.0 | 3 | REJECTED (license incompatible) |
| G | `ruykin/blender-asset-pipeline` | MIT | 10 | ACCEPTED_KNOWLEDGE_ADAPTATION |
| H | `AiverReaver/blender-unreal-pipeline-skill` | MIT | 6 | ACCEPTED_REFERENCE_ONLY |

All accepted repositories are MIT-licensed. Knowledge adapted (not copied verbatim). No GPL-3.0 code included. Full disposition details in `REPO_RESEARCH_AND_IMPLEMENTATION.md`.

---

## Deliverables

### SKILL.md (execution contract)
- Antigravity & SDK V2.3 execution contract
- MCP backend guidance (Blender MCP + Unreal MCP)
- Pipeline stages, naming conventions, axis/units, common pitfalls, verification

### References (11 files)
- `overview.md`, `mcp-backends.md`, `blender-mcp-tools.md`, `unreal-mcp-tools.md`
- `asset-spec.md`, `export-profile.md`, `unreal-import-conventions.md`
- `collision-conventions.md`, `lod-conventions.md`, `material-conventions.md`, `naming-conventions.md`

### Workflows (7 files)
- `blender-to-unreal-ingest.md`, `static-mesh-export.md`, `skeletal-mesh-export.md`
- `collision-preparation.md`, `lod-generation.md`, `material-preparation.md`
- `full-pipeline-validation.md`

### Templates (3 files)
- `asset-spec.md`, `export-profile.md`, `validation-report.md`

### Python scripts (6 files)
- `preflight.py`, `validate_mesh.py`, `validate_materials.py`
- `prepare_collision.py`, `prepare_lods.py`, `export_asset.py`

### Tests (3 files) — all passing
- `test_asset_spec.py` (10 tests)
- `test_mesh_validation.py` (6 tests)
- `test_export_profile.py` (8 tests)

---

## Verification Status

| Stage | Status |
|-------|--------|
| Asset spec validation (tests) | PASSED |
| Mesh validation logic (tests) | PASSED |
| Export profile validation (tests) | PASSED |
| JSON registry validity | VALID |
| SDK `skills validate` | VALID (true) |
| Blender-dependent stages | NOT VERIFIED (Blender not installed) |
| Unreal import stages | NOT VERIFIED (bridge endpoint not reachable) |

**Host limitations:** Blender is not installed on this system; UE Editor is not running headless; Antigravity bridge endpoint is not reachable. All Blender- and Unreal-dependent pipeline stages are marked NOT VERIFIED until Blender is installed and a running Unreal Editor exposes the bridge.

---

## Registry Entries

**skills-v2.json:** `ue-blender-asset-pipeline-engineering` — `asset-production-studio`, `ACTIVE_V2`, `KNOWLEDGE_ONLY`, capability `ue-blender-asset-pipeline-engineering`, 11 references.

**capabilities-v2.json:** `ue-blender-asset-pipeline-engineering` — `asset-production-studio`, Unreal 5.8.4, `UNREAL_PYTHON` route, `KNOWLEDGE_ONLY`, `HIGH` priority, 3 test evidence files.

---

## Next Steps (post-ARC)

1. Install Blender 4.5.9+ and register a Blender MCP server in the global MCP config.
2. Start Unreal Editor 5.8.4 with the Antigravity bridge (`unreal-mcp`) reachable.
3. Run live validation: `scripts/preflight.py` → export → Unreal import → validation report.
4. If live validation succeeds, promote status from `KNOWLEDGE_ONLY` to `ACTIVE_V2`/verified.
