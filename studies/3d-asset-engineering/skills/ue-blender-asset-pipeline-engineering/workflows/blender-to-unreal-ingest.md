# Blender-to-Unreal Ingest Workflow

Ingest a Blender-authored asset into the Unreal 5.8 pipeline.

## Prerequisites

- Blender 4.5.9+ installed with Blender MCP server running
- Antigravity bridge endpoint reachable with `unreal-mcp` registered
- Asset spec defined (`templates/asset-spec.md`)

## Steps

1. **Author in Blender** — model, rig, texture per `references/naming-conventions.md`, `references/material-conventions.md`.
2. **Apply transforms** — location/rotation/scale baked into geometry.
3. **Run preflight** (`scripts/preflight.py`) — scene readiness check.
4. **Run mesh validation** (`scripts/validate_mesh.py`) — manifold, normals, UVs, polycount, naming.
5. **Run material validation** (`scripts/validate_materials.py`) — Principled BSDF, texture refs, slot count.
6. **Prepare collision** (`scripts/prepare_collision.py`) — UCX/UBX/USP/UCP hulls.
7. **Generate LODs** (`scripts/prepare_lods.py`) — decimate-based LODs.
8. **Export** (`scripts/export_asset.py`) — FBX/glTF/USD per export profile.
9. **Import into Unreal** — via `unreal-mcp` / bridge endpoint with `unreal-import-conventions.md` settings.
10. **Validate import** — verify hull count, scale, smoothing, LODs, materials.
11. **Record report** (`templates/validation-report.md`).

## Entry condition

Asset spec complete; Blender scene authored; Blender MCP running.

## Exit condition

Asset imported into Unreal; validation report recorded; all stages pass.

## NOT VERIFIED

Blender not installed; bridge endpoint not reachable. Steps 1–10 NOT VERIFIED until Blender is installed and a running Unreal Editor exposes the bridge.
