---
name: ue-render-dependency-graph
description: "Design UE 5.8 RDG passes, RHI global shaders, and GPU resource lifetime transitions safely without modifying Engine shaders."
---

# ue-render-dependency-graph

- **Studio:** `visual-studio`
- **Intelligence Level:** `REFERENCE_ASSISTED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK + UE 5.8 Public RDG/RenderCore patterns)
- **Associated Capability ID:** `rendering-rdg-pass-guidance`

## Purpose & Scope
Design UE 5.8 RDG passes, RHI global shaders, and GPU resource lifetime transitions safely without modifying Engine shaders.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `documentation-and-python-assisted`
- **MCP Tools:** `none (knowledge/reference-assisted)`
- **Execution Route:** `NONE`
- **Verification Criteria:** D:\UE_5.8 RenderCore/RHI modules discovered by native_source_index.py.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** C++ RDG shader plugins require UBT compilation inside an Unreal project.
