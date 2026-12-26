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

## Advanced Geometry & Terrain Coordination (ARC 02)

- `geometry_architecture_generate` produces deterministic massing/facade blockouts with parameterized wall thickness (0.05-0.6 m), plinths, storey heights and roofs; it is not a structural solver and does not validate load paths.
- Use it as a starting geometry for structural review and native Geometry Script detailing (beams, lintels, bracing, connections); coordinate with [`ue-architectural-intelligence`](../ue-architectural-intelligence/SKILL.md) and [`ue-procedural-architecture-generation`](../ue-procedural-architecture-generation/SKILL.md).
- Terrain context (slope, alluvium, water) for foundations/siting comes from `terrain_hydrology_analyze` via [`ue-geological-terrain-authoring`](../ue-geological-terrain-authoring/SKILL.md).


## Structural Failure Coordination (ARC 03)

- This skill covers structural *asset authoring and validation design*; **failure behaviour** (where and how a structure collapses) is owned by `ue-structural-failure-engineering` (gameplay-studio).
- Offline load-path analysis: `physics_structure_analyze` (connectivity, unsupported clusters, load tracing, redundancy, bridges/articulation points) ? planning estimates, not FEA.
- Collapse sequencing feeds Chaos authoring: anchors = supports, critical members = strain hotspots, break pacing via `PerAdvanceBreaksAllowed` (`ue-chaos-destruction-engineering`).
- Fracture generation for structural members: `ue-fracture-engineering`; material strength classes: `ue-material-physics-engineering`.
- Persistent structural damage: `ue-world-simulation-state` (rest transforms + broken/anchored sets per cell).
