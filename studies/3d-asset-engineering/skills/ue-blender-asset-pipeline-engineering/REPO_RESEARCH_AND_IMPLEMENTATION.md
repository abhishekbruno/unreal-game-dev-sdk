# Repository Research & Implementation Record

**Skill:** `ue-blender-asset-pipeline-engineering`
**Studio:** `3d-asset-engineering`
**ARC:** 05.1
**Target path:** `studies/3d-asset-engineering/skills/ue-blender-asset-pipeline-engineering/`
**Research date:** 2026-12-28
**Host state:** Blender NOT installed; UE Editor not running (headless); Antigravity bridge endpoint not reachable

---

## Investigated Repositories

| # | Repository | License | Commits | Decision | Rationale |
|---|-----------|---------|---------|----------|-----------|
| A | `EpicGames/BlenderTools` | MIT | 688 | ACCEPTED_KNOWLEDGE_ADAPTATION | Official Epic Blender-UE tooling; send2ue/ue2rigify addons; docs/scripts/tests structure. Used for naming, axis, collision, export conventions. |
| B | `xavier150/Blender-For-UnrealEngine-Addons` | GPL-3.0 | 1831 | REJECTED | GPL-3.0 incompatible with SDK-ORIGINAL/MIT distribution; code not copied. |
| C | `mrwan84/blender-mcp-server` | MIT | 1 | ACCEPTED_REFERENCE_ONLY | ~80 tools / 16 categories; Node.js + Python WebSocket RPC bridge. Referenced for MCP tool catalog only. |
| D | `kleer001/blender-mcp` | MIT | 15 | ACCEPTED_REFERENCE_ONLY | 175 tools / 25 domains; Blender 4.2 LTS focus. Referenced for MCP tool catalog only. |
| E | `soozs1/Blender-MCP` | MIT | 2 | ACCEPTED_REFERENCE_ONLY | Security-focused fork (token auth, telemetry removed). Referenced for security considerations only. |
| F | `gofQ/b2ue` | GPL-3.0 | 3 | REJECTED | GPL-3.0 incompatible; code not copied. |
| G | `ruykin/blender-asset-pipeline` | MIT | 10 | ACCEPTED_KNOWLEDGE_ADAPTATION | Blender-UE asset pipeline patterns; LOD/collision/export conventions adapted. |
| H | `AiverReaver/blender-unreal-pipeline-skill` | MIT | 6 | ACCEPTED_REFERENCE_ONLY | Claude Code plugin via Blender MCP + Unreal MCP. Referenced for MCP orchestration pattern only. |

## Rejected Repositories (license incompatibility)

- `xavier150/Blender-For-UnrealEngine-Addons` — GPL-3.0, 1831 commits. No code copied; conventions only documented where independently derived or MIT-licensed.
- `gofQ/b2ue` — GPL-3.0, 3 commits. No code copied.

## Licensing Decision

All accepted repositories are MIT-licensed. Knowledge is adapted (not copied verbatim) and the skill is distributed under SDK-ORIGINAL with upstream attribution in SKILL.md. No GPL-3.0 code is included.

## Implementation Scope

Files created under `studies/3d-asset-engineering/skills/ue-blender-asset-pipeline-engineering/`:

- `SKILL.md` — execution contract, pipeline stages, conventions, pitfalls, verification
- `references/overview.md` — pipeline overview
- `references/mcp-backends.md` — Blender MCP + Unreal MCP backend reference
- `references/blender-mcp-tools.md` — Blender MCP tool catalog
- `references/unreal-mcp-tools.md` — Unreal MCP tool catalog
- `references/asset-spec.md` — asset specification reference
- `references/export-profile.md` — export profile reference
- `references/unreal-import-conventions.md` — UE import conventions
- `references/collision-conventions.md` — UCX/UBX/USP/UCP collision conventions
- `references/lod-conventions.md` — LOD generation conventions
- `references/material-conventions.md` — material preparation conventions
- `references/naming-conventions.md` — asset naming conventions
- `workflows/blender-to-unreal-ingest.md` — ingest workflow
- `workflows/static-mesh-export.md` — static mesh export
- `workflows/skeletal-mesh-export.md` — skeletal mesh export
- `workflows/collision-preparation.md` — collision prep
- `workflows/lod-generation.md` — LOD generation
- `workflows/material-preparation.md` — material prep
- `workflows/full-pipeline-validation.md` — full pipeline validation
- `templates/asset-spec.md` — asset spec template
- `templates/export-profile.md` — export profile template
- `templates/validation-report.md` — validation report template
- `scripts/preflight.py` — pre-export validation orchestrator
- `scripts/validate_mesh.py` — mesh validation
- `scripts/validate_materials.py` — material validation
- `scripts/prepare_collision.py` — collision preparation
- `scripts/prepare_lods.py` — LOD generation
- `scripts/export_asset.py` — export orchestrator
- `tests/test_asset_spec.py` — asset spec tests
- `tests/test_mesh_validation.py` — mesh validation tests
- `tests/test_export_profile.py` — export profile tests

Registry entries added to `registry/skills-v2.json` and `registry/capabilities-v2.json`.

## Verification Status

| Stage | Verifiable on host? | Status |
|-------|---------------------|--------|
| Preflight validation | No (Blender not installed) | NOT VERIFIED |
| Mesh validation | No (Blender not installed) | NOT VERIFIED |
| Material validation | No (Blender not installed) | NOT VERIFIED |
| Collision preparation | No (Blender not installed) | NOT VERIFIED |
| LOD generation | No (Blender not installed) | NOT VERIFIED |
| Export (FBX/glTF/USD) | No (Blender not installed) | NOT VERIFIED |
| Unreal import | No (bridge endpoint not reachable) | NOT VERIFIED |
| Validation report | Yes (template only) | TEMPLATE_ONLY |

All Blender-dependent stages require Blender installation and a reachable Antigravity bridge endpoint before live validation.
