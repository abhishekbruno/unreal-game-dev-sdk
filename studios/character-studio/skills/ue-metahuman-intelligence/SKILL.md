---
name: ue-metahuman-intelligence
description: "Audit MetaHuman Creator, Animator, RigLogic, HairStrands, Mutable, MLDeformer, and Chaos Cloth/Flesh plugins on UE 5.8.4."
---

# ue-metahuman-intelligence

- **Studio:** `character-studio`
- **Intelligence Level:** `OFFLINE_VERIFIED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK + EPIC-R08 OpenRigLogic)
- **Associated Capability ID:** `metahuman-native-stack-audit`

## Purpose & Scope
Audit MetaHuman Creator, Animator, RigLogic, HairStrands, Mutable, MLDeformer, and Chaos Cloth/Flesh plugins on UE 5.8.4.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `discover_metahuman_native_stack`
- **MCP Tools:** `native_metahuman_stack`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** uesdk native metahuman-stack tested against D:\UE_5.8.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Does not automate Epic account login or bypass cloud MetaHuman restrictions.
