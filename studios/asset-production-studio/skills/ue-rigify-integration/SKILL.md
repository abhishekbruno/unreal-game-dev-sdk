---
name: ue-rigify-integration
description: "Map Rigify control rigs to UE5 Mannequin skeletons cleanly inside Blender 4.5.9 LTS before FBX export."
---

# ue-rigify-integration

- **Studio:** `asset-production-studio`
- **Intelligence Level:** `REFERENCE_ASSISTED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `MIT` (EPIC-R02 BlenderTools (ue2rigify))
- **Associated Capability ID:** `asset-rigify-ue5-mapping`

## Purpose & Scope
Map Rigify control rigs to UE5 Mannequin skeletons cleanly inside Blender 4.5.9 LTS before FBX export.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `documentation-and-python-assisted`
- **MCP Tools:** `none (knowledge/reference-assisted)`
- **Execution Route:** `NONE`
- **Verification Criteria:** EPIC-R02 BlenderTools/ue2rigify inspected (MIT).

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Requires Blender Rigify addon enabled interactively when editing control rigs.
