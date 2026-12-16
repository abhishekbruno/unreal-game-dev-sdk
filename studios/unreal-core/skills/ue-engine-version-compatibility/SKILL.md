---
name: ue-engine-version-compatibility
description: "Compare Build.version manifests across engine installs and upstream archives to flag 5.8.4 vs 5.9.0 API skew before coding."
---

# ue-engine-version-compatibility

- **Studio:** `unreal-core`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK (check_engine_version_compatibility))
- **Associated Capability ID:** `native-engine-version-compat`

## Purpose & Scope
Compare Build.version manifests across engine installs and upstream archives to flag 5.8.4 vs 5.9.0 API skew before coding.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `check_engine_version_compatibility`
- **MCP Tools:** `native_discover_engine`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** cargo test -p sdk-unreal-adapter detects 5.9.0 vs 5.8.4 skew.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Semantic header signature diffs require per-class header inspection when minor versions differ.
