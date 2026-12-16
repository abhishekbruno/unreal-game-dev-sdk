---
name: ue-live-link-engineering
description: "Configure Unreal Live Link subjects, timecode sync, and ARKit/skeletal streaming without requiring commercial MotionBuilder."
---

# ue-live-link-engineering

- **Studio:** `character-studio`
- **Intelligence Level:** `REFERENCE_ASSISTED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `MIT` (EPIC-R05 MobuLiveLink + OpenFaceFX LiveLink CSV)
- **Associated Capability ID:** `character-livelink-contract`

## Purpose & Scope
Configure Unreal Live Link subjects, timecode sync, and ARKit/skeletal streaming without requiring commercial MotionBuilder.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `documentation-and-python-assisted`
- **MCP Tools:** `none (knowledge/reference-assisted)`
- **Execution Route:** `NONE`
- **Verification Criteria:** OpenFaceFX 61-column LiveLink CSV verified offline; Mobu C++ plugin is conditional on Maya/MotionBuilder license.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** MobuLiveLink C++ plugin requires licensed Autodesk MotionBuilder to execute inside MotionBuilder.
