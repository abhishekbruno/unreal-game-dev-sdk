---
name: ue-send-to-unreal
description: "Transfer Blender FBX/GLB assets to UE 5.8 using guarded overwrite protection, Z-up cm scaling, and binary header validation."
---

# ue-send-to-unreal

- **Studio:** `asset-production-studio`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `MIT` (EPIC-R02 BlenderTools + character_sdk/blender_tools_adapter.py)
- **Associated Capability ID:** `asset-blender-guarded-transfer`

## Purpose & Scope
Transfer Blender FBX/GLB assets to UE 5.8 using guarded overwrite protection, Z-up cm scaling, and binary header validation.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `inspect_fbx_header`
- **MCP Tools:** `blender_status, inspect_exported_asset`
- **Execution Route:** `EXTERNAL_TOOL`
- **Verification Criteria:** blender_tools_adapter.py + Blender 4.5.9 FBX 7400 verified.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Overwrite requires explicit allow_overwrite=true operator opt-in.
