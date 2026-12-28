# Full Pipeline Validation Workflow

End-to-end validation of the Blender-to-Unreal asset pipeline.

## Prerequisites

- Complete asset authored in Blender
- Asset spec and export profile defined
- Blender MCP server running
- Antigravity bridge endpoint reachable with `unreal-mcp`

## Steps

1. **Run `scripts/preflight.py`** — full scene readiness.
2. **Run `scripts/validate_mesh.py`** — manifold, normals, UVs, polycount, naming.
3. **Run `scripts/validate_materials.py`** — Principled BSDF, texture refs, slot count.
4. **Run `scripts/prepare_collision.py`** — collision hulls validated.
5. **Run `scripts/prepare_lods.py`** — LODs validated.
6. **Run `scripts/export_asset.py`** — FBX/glTF/USD exported.
7. **Verify export output** — file exists, nonempty, size within budget.
8. **Import into Unreal** via `unreal-mcp` — import settings per `unreal-import-conventions.md`.
9. **Validate import in Unreal** — hull count, scale, smoothing, LODs, materials.
10. **Record validation report** (`templates/validation-report.md`).

## Pass criteria

- All validation scripts pass (exit 0)
- Export file exists and is nonempty
- Unreal import succeeds
- Validation report recorded with all pass/fail stages

## NOT VERIFIED

Blender not installed; bridge endpoint not reachable. All steps NOT VERIFIED until Blender is installed and a running Unreal Editor exposes the bridge.
