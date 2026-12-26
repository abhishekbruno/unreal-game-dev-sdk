---
name: ue-structural-failure-engineering
description: "Author staged failure and persistent damage for fictional Unreal Engine props with Chaos Geometry Collections and offline connectivity checks."
---

# Unreal Structural Failure Engineering

Use this skill for fictional set pieces with authored triggers, ordered damage phases and a bounded debris budget. Use abstract fixture graphs to check connectivity and distinguish intentionally released clusters from authoring mistakes.

1. Assign stable IDs to authored clusters and define intact, damaged and released states.
2. Use `physics_structure_analyze` on a synthetic graph to check connectivity and anchor coverage. Treat load estimates as game-design diagnostics.
3. Use `physics_fracture_propagate` to compare synthetic fragment counts with the preview budget.
4. Author the selected Geometry Collection and its anchors in a disposable Unreal 5.8.4 fixture. Trigger the staged transition from an explicit game event.
5. Validate state transitions, awake fragments, collision and performance. Store stable IDs and damage stages through `ue-world-simulation-state`.

- [Authored phase workflow](workflows/plan-progressive-collapse.md)
- [Native integration](references/native-structural-integration.md)
- [Connectivity checks](references/structural-analysis-principles.md)
- [ARC 03 specialist validation](references/arc03-external-skill-validation.md)
