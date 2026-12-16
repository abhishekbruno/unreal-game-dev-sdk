---
name: ue-asset-version-management
description: "Preserve Git as primary VCS while optionally evaluating Epic's Rust-based Lore binary checkpoint tool without automatic repo migration."
---

# ue-asset-version-management

- **Studio:** `production-studio`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `MIT` (EPIC-R07 Lore + crates/sdk-unreal-adapter/src/diagnostics.rs)
- **Associated Capability ID:** `vcs-git-and-lore-probe`

## Purpose & Scope
Preserve Git as primary VCS while optionally evaluating Epic's Rust-based Lore binary checkpoint tool without automatic repo migration.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `probe_debugging_and_vcs_tools`
- **MCP Tools:** `none (knowledge/reference-assisted)`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** uesdk native toolchain-status confirms git=true, lore_auto_migrate=false.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Lore CLI binary must be built/installed separately before optional binary checkpoint usage.
