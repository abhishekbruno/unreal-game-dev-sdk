# Validation Report Template

Copy and fill after each pipeline run. Machine-checkable evidence record.

## Run metadata

| Field | Value |
|-------|-------|
| `run_id` | `<unique-run-id>` |
| `timestamp` | `<ISO-8601>` |
| `asset_id` | `<from-asset-spec>` |
| `asset_name` | `<from-asset-spec>` |
| `blender_version` | `<version-or-NOT_INSTALLED>` |
| `unreal_version` | `5.8.4` |
| `bridge_endpoint` | `<reachable-or-NOT_REACHABLE>` |
| `export_format` | `<fbx|glb|usd>` |
| `export_path` | `<absolute-path>` |
| `export_size_mb` | `<size-or-0>` |
| `overall_status` | `PASS|FAIL|NOT_VERIFIED` |

## Stage results

| Stage | Script | Status | Notes |
|-------|--------|--------|-------|
| Preflight | `scripts/preflight.py` | PASS/FAIL/NOT_VERIFIED | |
| Mesh validation | `scripts/validate_mesh.py` | PASS/FAIL/NOT_VERIFIED | |
| Material validation | `scripts/validate_materials.py` | PASS/FAIL/NOT_VERIFIED | |
| Collision preparation | `scripts/prepare_collision.py` | PASS/FAIL/NOT_VERIFIED | |
| LOD generation | `scripts/prepare_lods.py` | PASS/FAIL/NOT_VERIFIED | |
| Export | `scripts/export_asset.py` | PASS/FAIL/NOT_VERIFIED | |
| Unreal import | `unreal-mcp` | PASS/FAIL/NOT_VERIFIED | |

## Mesh stats

| Metric | Value |
|--------|-------|
| Vertices | `<count>` |
| Faces | `<count>` |
| Materials | `<count>` |
| Collision hulls | `<count>` |
| LOD levels | `<count>` |

## Errors

```
<error-messages-or-none>
```

## Sign-off

```
Validator: <name>
Date: <date>
Status: PASS|FAIL|NOT_VERIFIED
```
