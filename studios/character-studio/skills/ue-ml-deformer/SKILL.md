---
name: ue-ml-deformer
description: "Evaluate UE 5.8 MLDeformerFramework / NeuralMorphModel readiness and conditional Blender Alembic training-pose alternatives."
---

# ue-ml-deformer

- **Studio:** `character-studio`
- **Intelligence Level:** `EXPERIMENTAL`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `MIT` (EPIC-R04 MayaMLDeformer + UE 5.8 MLDeformerFramework)
- **Associated Capability ID:** `character-mldeformer-compat`

## Purpose & Scope
Evaluate UE 5.8 MLDeformerFramework / NeuralMorphModel readiness and conditional Blender Alembic training-pose alternatives.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `inspect_ml_deformer_workflow`
- **MCP Tools:** `native_metahuman_stack`
- **Execution Route:** `RUST_NATIVE`
- **Verification Criteria:** uesdk native metahuman-stack probes MLDeformerFramework.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Upstream EPIC-R04 requires Autodesk Maya; Blender Alembic cache generation is conditional and experimental.
