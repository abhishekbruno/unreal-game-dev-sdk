---
name: ue-asset-import-validation
description: "Enforce Unreal 5.8 pre-import naming, LOD, collision, scale, and material slot standards before modifying project Content."
---

# ue-asset-import-validation

- **Studio:** `asset-production-studio`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `MIT` (EPIC-R017 ue-asset-validator + EPIC-R02 BlenderTools)
- **Associated Capability ID:** `asset-preimport-standards-gate`

## Purpose & Scope
Enforce Unreal 5.8 pre-import naming, LOD, collision, scale, and material slot standards before modifying project Content.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `verify_disk_package`
- **MCP Tools:** `inspect_exported_asset`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** uesdk assets validate verified against Kaydara FBX 7400 and GLB v2.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** In-editor UE naming convention bulk fixes run inside Unreal Python only.

## Advanced engineering fixtures

- asset_geometry_quality — Inspect dimensions, triangle degeneracy, PBR metadata and detail evidence. Geometry and metadata receipt; does not certify artistic quality or collisions.

Use the existing operator-reviewed bridge for engine-owned operations. See the [architecture and evidence](../../../../docs/advanced-engineering/ARCHITECTURE_DECISION_RECORDS.md).

### Terrain & Geometry (ARC 02)

- Run `geometry_mesh_inspect` on JSON meshes from `geometry_architecture_generate`/`geometry_sdf_mesh`/`geometry_mesh_optimize` before native import; check closed/watertight, boundary/non-manifold edges, degenerate/duplicate triangles and bounds.
- For Landscape heightfields, `heightmap_png.py` writes deterministic 16-bit grayscale PNG with mapping/verify; native import stays in an operator-approved project. See [`ue-geological-terrain-authoring`](../../../world-studio/skills/ue-geological-terrain-authoring/SKILL.md).
- Offline kernel verification is L4 component evidence, not live Unreal certification; record actual `.uasset` import/readback evidence separately.
