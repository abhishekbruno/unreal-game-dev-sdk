---
name: ue-compute-shaders
description: "Author and validate HLSL cs_6_0 compute shaders (numthreads, RWStructuredBuffer/UAV bindings) prior to RDG integration."
---

# ue-compute-shaders

- **Studio:** `visual-studio`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK + EPIC-R03 DXC SM6)
- **Associated Capability ID:** `shader-compute-cs6-validation`

## Purpose & Scope
Author and validate HLSL cs_6_0 compute shaders (numthreads, RWStructuredBuffer/UAV bindings) prior to RDG integration.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `validate_hlsl_shader`
- **MCP Tools:** `shader_validate_hlsl`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** cs_6_0 RWStructuredBuffer compute test compiled cleanly with dxc.exe 1.8.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Dispatch occupancy and wave-size GPU timing require live GPU profiling in Unreal Insights / RenderDoc.
