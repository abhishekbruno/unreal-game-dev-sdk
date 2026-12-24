# Specialist skill gap matrix

| Work | Existing skill or workflow | Proposed action after approval |
| --- | --- | --- |
| Point indexing, hierarchy, nearby relevance | `ue-mass-entity`, `ue-world-level-streaming` | Add focused spatial query and zone workflows. Split into a new skill only if the reusable SDK query surface needs independent activation across multiple studios. |
| Fixed step, deterministic random streams and replay | `ue-world-simulation-state`, `ue-mass-entity` | Extend the state package with binding between ticks, inputs and checkpoints; use Mass guidance for native determinism boundaries. |
| Dependency graphs, priorities and worker limits | `ue-async-threading`, `sdk-production-workflow` | Add scheduling/admission workflow and reference existing execution gateway. |
| Typed events and replay | `ue-gameplay-tags-messaging`, `ue-world-simulation-state` | Add event contract examples and cursor/checkpoint integration guidance. |
| Navigation, avoidance and LOD | `ue-ai-navigation`, `ue-mass-entity`, `ue-state-trees` | Add crowd workload fixtures and dynamic obstacle workflows. |
| Observability, budgets and scaling | `ue-profiling-and-optimization` | Add comparable benchmark and telemetry recipes. |
| Authoritative network state | `ue-networking-replication` | Optional future extension with Iris/project constraints. |

No new skill is justified before the planned SDK interfaces and reusable workflows are measured. Keep routing registry unchanged through this gate.
