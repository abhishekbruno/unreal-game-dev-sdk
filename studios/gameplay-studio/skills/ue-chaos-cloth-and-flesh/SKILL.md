---
name: ue-chaos-cloth-and-flesh
description: "Configure ChaosCloth and experimental ChaosFlesh assets within 4096 MB VRAM and RTX 2050 real-time budgets."
---

# ue-chaos-cloth-and-flesh

- **Studio:** `gameplay-studio`
- **Intelligence Level:** `REFERENCE_ASSISTED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK + UE 5.8 ChaosCloth/ChaosFlesh plugins)
- **Associated Capability ID:** `physics-cloth-flesh-budget`

## Purpose & Scope
Configure ChaosCloth and experimental ChaosFlesh assets within 4096 MB VRAM and RTX 2050 real-time budgets.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `discover_metahuman_native_stack`
- **MCP Tools:** `native_metahuman_stack`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** ChaosCloth and Experimental ChaosFlesh plugins inspected on D:\UE_5.8.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** ChaosFlesh is marked EXPERIMENTAL in UE 5.8.4.
