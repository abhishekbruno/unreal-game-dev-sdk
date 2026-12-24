---
name: ue-native-source-intelligence
description: "Index and query local Unreal Engine 5.8.4 modules, plugins, and public UCLASS/USTRUCT/UENUM headers without exporting restricted source."
---

# ue-native-source-intelligence

- **Studio:** `unreal-core`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK + EPIC-R01/R002 local indexing design)
- **Associated Capability ID:** `native-engine-module-discovery`

## Purpose & Scope
Index and query local Unreal Engine 5.8.4 modules, plugins, and public UCLASS/USTRUCT/UENUM headers without exporting restricted source.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `discover_engine_modules_and_plugins`
- **MCP Tools:** `native_discover_engine`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** uesdk native discover-engine --engine D:\UE_5.8; native_source_index.py indexed 755 modules & 894 plugins.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Restricted UE source text and SQLite index remain strictly inside gitignored .local/resource-vault/indexes/.

## Advanced Geometry & Terrain Coordination (ARC 02)

- ARC 02 native API references were verified against installed UE 5.8.4 headers (Geometry Script primitives/booleans/UV/voxel/asset creation, Landscape import, PCG component, Modeling Mode volume tools). Re-check signatures in the local engine headers before compiling handoff templates; only names/signatures, never EULA source, are recorded in skills.
- See [`native-unreal-geometry-boundary.md`](../../../world-studio/skills/ue-computational-geometry-core/references/native-unreal-geometry-boundary.md), [`native-architecture-and-detail-api.md`](../../../world-studio/skills/ue-procedural-architecture-generation/references/native-architecture-and-detail-api.md), and [`native-landscape-layer-and-pcg-api.md`](../../../world-studio/skills/ue-geological-terrain-authoring/references/native-landscape-layer-and-pcg-api.md).
- Kernel-to-Unreal templates are reference skeletons (not compiled in CI); live editor validation requires an operator-approved project fixture.
