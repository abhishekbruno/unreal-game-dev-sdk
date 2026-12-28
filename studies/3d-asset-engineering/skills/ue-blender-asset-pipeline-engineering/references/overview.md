# Pipeline Overview

Blender-to-Unreal 5.8 asset pipeline. Deterministic, scriptable, verifiable.

## Stages

1. **Author in Blender** — model, rig, texture, name per conventions.
2. **Preflight** (`scripts/preflight.py`) — validate scene readiness before any export.
3. **Mesh validation** (`scripts/validate_mesh.py`) — manifold, normals, UVs, polycount, naming.
4. **Material validation** (`scripts/validate_materials.py`) — Principled BSDF, texture refs, slot count.
5. **Collision preparation** (`scripts/prepare_collision.py`) — UCX/UBX/USP/UCP hulls.
6. **LOD generation** (`scripts/prepare_lods.py`) — decimate-based LODs with screen-size thresholds.
7. **Export** (`scripts/export_asset.py`) — FBX/glTF/USD per export profile.
8. **Unreal import** — via `unreal-mcp` MCP server / Antigravity bridge.
9. **Validation report** (`templates/validation-report.md`) — machine-checkable evidence.

## Entry points

- Static mesh: `workflows/static-mesh-export.md`
- Skeletal/rigged mesh: `workflows/skeletal-mesh-export.md`
- Full pipeline: `workflows/full-pipeline-validation.md`

## Conventions (load on demand)

- `references/naming-conventions.md` — SM_ / SK_ / UCX_ / UBX_ / USP_ / UCP_ / UM_ prefixes
- `references/unreal-import-conventions.md` — axes, units, import settings
- `references/collision-conventions.md` — collision hull rules
- `references/lod-conventions.md` — LOD screen-size thresholds
- `references/material-conventions.md` — Principled BSDF, texture naming
- `references/mcp-backends.md` — Blender MCP + Unreal MCP backend selection
- `references/blender-mcp-tools.md` — Blender MCP tool catalog
- `references/unreal-mcp-tools.md` — Unreal MCP tool catalog

## NOT VERIFIED

Blender is not installed on this host and the Antigravity bridge endpoint is not reachable. All Blender- and Unreal-dependent stages are NOT VERIFIED until Blender is installed and a running Unreal Editor exposes the bridge endpoint.