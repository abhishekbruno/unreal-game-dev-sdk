---
name: ue-legacy-dna-compatibility
description: "Enforce strict compatibility and proprietary quarantine boundaries for legacy MetaHuman DNA Calibration workflows."
---

# ue-legacy-dna-compatibility

- **Studio:** `character-studio`
- **Intelligence Level:** `QUARANTINED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `QUARANTINED_PROPRIETARY_BOUNDARY` (EPIC-R09 MetaHuman-DNA-Calibration audit)
- **Associated Capability ID:** `metahuman-legacy-dna-guard`

## Purpose & Scope
Enforce strict compatibility and proprietary quarantine boundaries for legacy MetaHuman DNA Calibration workflows.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `discover_metahuman_native_stack`
- **MCP Tools:** `character_inspect_dna`
- **Execution Route:** `NONE`
- **Verification Criteria:** EPIC-R09 LICENSE classified PROPRIETARY_LOCAL_ONLY; use MIT OpenRigLogic instead.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Legacy calibration scripts remain excluded from public SDK redistribution.
