---
name: ue-native-debugging
description: "Diagnose UBT C++/linker errors, Blueprint Accessed None runtime faults, shader failures, plugin errors, and crash dumps cleanly."
---

# ue-native-debugging

- **Studio:** `production-studio`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK + EPIC-R06 RAD Debugger probe)
- **Associated Capability ID:** `diagnostics-unreal-log-parser`

## Purpose & Scope
Diagnose UBT C++/linker errors, Blueprint Accessed None runtime faults, shader failures, plugin errors, and crash dumps cleanly.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `analyze_unreal_log`
- **MCP Tools:** `native_diagnose_log`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** cargo test -p sdk-unreal-adapter tests 5 error classes; uesdk native diagnose-log & toolchain-status.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** RAD Debugger CLI automation flags are not invented; GUI launch or cdb.exe is used for PDB callstacks.
