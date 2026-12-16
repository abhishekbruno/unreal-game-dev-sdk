---
name: ue-structural-engineering
description: "Combine architectural tolerances, geometry collision bounds, Chaos structural constraints, and destruction safety checks for environments."
---

# ue-structural-engineering

- **Studio:** `world-studio`
- **Intelligence Level:** `REFERENCE_ASSISTED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK + R019 IfcOpenShell / R026 Parry / R034 Blast reference concepts)
- **Associated Capability ID:** `world-structural-validation-design`

## Purpose & Scope
Combine architectural tolerances, geometry collision bounds, Chaos structural constraints, and destruction safety checks for environments.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `documentation-and-python-assisted`
- **MCP Tools:** `none (knowledge/reference-assisted)`
- **Execution Route:** `NONE`
- **Verification Criteria:** 57-archive reference synthesis without GPL/LGPL source contamination.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Finite-element or BIM IFC parsing is reference-only until optional external adapters are explicitly enabled.
