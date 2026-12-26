---
name: ue-chaos-engineering
description: "Architect Unreal 5.8 Chaos rigid bodies, Geometry Collections, constraints, and destruction while keeping Blast/MPM optional offline references."
---

# ue-chaos-engineering

- **Studio:** `gameplay-studio`
- **Intelligence Level:** `REFERENCE_ASSISTED`
- **Supported Unreal Versions:** `5.8.4` (`D:\UE_5.8`)
- **License / Provenance:** `SDK-ORIGINAL (MIT)` (original SDK + R034 Blast / R025 Rapier reference comparison)
- **Associated Capability ID:** `physics-chaos-architecture`

## Purpose & Scope
Architect Unreal 5.8 Chaos rigid bodies, Geometry Collections, constraints, and destruction while keeping Blast/MPM optional offline references.

## Activation Triggers & Inputs / Outputs
- **Triggers:** Matched automatically via `uesdk native route --prompt "<objective>"` or `native_route_skills` MCP tool.
- **Inputs:** Verified local `.uproject`, `D:\UE_5.8` engine path, HLSL source, log text, or FBX/GLB artifact paths inside the opened workspace boundary.
- **Outputs:** Deterministic JSON diagnostic/validation reports, SHA-256 hashes, or guarded Unreal Editor operations.

## Required Tools, Execution Workflow & Verification
- **Rust Handler:** `documentation-and-python-assisted`
- **MCP Tools:** `none (knowledge/reference-assisted)`
- **Execution Route:** `NONE`
- **Verification Criteria:** UE 5.8 Chaos modules indexed; primary physics standard enforced.

## Security, License Boundaries & Fallbacks
- Never publish Unreal Engine EULA source files (`EPIC-R01`), proprietary MetaHuman DNA Calibration scripts (`EPIC-R09`), or private credentials/Drive links to Git.
- Never claim unexecuted live Unreal runtime performance without actual PIE telemetry.
- **Known Limitations & Fallbacks:** Runtime fracture behavior must be verified in live UE PIE on target collision geometry.

## Detailed Guidance (ARC 03 expansion)

- **Solver configuration:** see `references/chaos-solver-configuration.md` — verified
  `FChaosSolverConfiguration` fields (iterations, depenetration, destruction break pacing,
  generated-data/filter settings), event dispatch, async breaking, caching and determinism notes.
- **Destruction authoring and runtime** now lives in the dedicated specialist
  `ue-chaos-destruction-engineering` (Geometry Collection pipeline, strain/damage APIs, anchors,
  event filters, debris budgets, persistence). This skill remains the solver/rigid-body architecture entry point.
- **Fracture generation:** `ue-fracture-engineering`; **collapse planning:** `ue-structural-failure-engineering`;
  **constraints/joints/ropes:** `ue-physics-constraints-engineering`;
  **material response:** `ue-material-physics-engineering`;
  **performance gates:** `ue-physics-performance-validation`.
- Offline planning kernels (`physics_structure_analyze`, `physics_fracture_propagate`,
  `physics_budget_estimate`, `physics_consistency_verify`) produce estimates only; native profiling certifies.
