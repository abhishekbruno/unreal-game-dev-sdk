---
name: ue-human-motion-intelligence
description: "Coordinate body mocap, foot-contact auditing, PoseSearch locomotion, LiveLink streaming, and CharacterMotionClip v1.0.0 validation."
---

# ue-human-motion-intelligence

- **Studio:** `character-studio`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK unifying R014/R044/R045/R048/R049)
- **Associated Capability ID:** `character-motion-orchestration`

## Purpose & Scope
Coordinate body mocap, foot-contact auditing, PoseSearch locomotion, LiveLink streaming, and CharacterMotionClip v1.0.0 validation.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `route_native_engineering_prompt`
- **MCP Tools:** `character_validate_motion, native_route_skills`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** CharacterMotionClip v1.0.0 & dynamic skill router verified.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Video pose extraction on host awaits opencv-python + mediapipe install.
