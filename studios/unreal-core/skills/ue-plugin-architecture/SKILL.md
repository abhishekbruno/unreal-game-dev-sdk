---
name: ue-plugin-architecture
description: "Inspect Unreal 5.8.4 .uplugin descriptors, module LoadingPhase boundaries, and dependency graphs safely."
---

# ue-plugin-architecture

- **Studio:** `unreal-core`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK + EPIC-R003/R010 official plugin patterns)
- **Associated Capability ID:** `native-uplugin-audit`

## Purpose & Scope
Inspect Unreal 5.8.4 .uplugin descriptors, module LoadingPhase boundaries, and dependency graphs safely.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `discover_engine_modules_and_plugins`
- **MCP Tools:** `native_discover_engine, inspect_project`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** 894 Engine .uplugin files discovered under D:\UE_5.8.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Plugin binary compilation still requires Visual Studio / UBT on Windows.
