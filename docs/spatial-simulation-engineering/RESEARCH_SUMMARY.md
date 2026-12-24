# Spatial intelligence and simulation orchestration research

This research cycle ends at operator acquisition review. The SDK can already validate a checkpoint, calculate a forward delta and reconstruct the target. The next useful addition is a bounded offline spatial query and replay fixture. It would give the SDK a reproducible way to decide which entities and systems need work before invoking engine-owned systems. A deterministic execution plan, event contracts and per-system diagnostics follow on the same data.

| Decision | Selected direction |
| --- | --- |
| Spatial | SDK-owned sparse uniform point grid, exact radius filtering and radius-bounded nearest queries. Compose with dyadic logical zones. Use existing Unreal collision, navigation and World Partition for engine authority. |
| Determinism | Rational fixed-step clock, stable sequencing, keyed random streams and checkpoint digests. Exact offline integer fixtures with an explicit tolerance policy for native gameplay observations. |
| Orchestration | Extend the existing DAG gateway with bounded planning and stage-level admission. Evaluate parallel execution only after deterministic merge and resource conflict checks. |
| Events | Typed, bounded batches with deterministic order and SDK-owned contracts. Use Unreal delegates, Mass signals or installed gameplay messaging where appropriate. |
| Navigation | Unreal Recast/NavMesh, ZoneGraph, Mass Crowd and StateTree as applicable. SDK validates routes, provides workload fixtures and reports performance. |
| Profiling | Extend existing telemetry and use Unreal Insights for CPU, memory and task traces. Measure a scan baseline before choosing any spatial backend. |
| Networking | Future reference work using Replication, Replication Graph or Iris subject to project configuration. |

The [current gap analysis](CURRENT_SDK_GAP_ANALYSIS.md) differentiates executable state tools from source references. The [repository shortlist](PRIORITY_RESOURCES.md) gives canonical links and the acquisition disposition for each selected reference. The [implementation designs](ORIGINAL_IMPLEMENTATION_DESIGNS.md) are proposals. No tooling or dependencies are implemented by this cycle.

The authorized follow-up is recorded separately in the [first-wave implementation report](IMPLEMENTATION_REPORT.md).

```mermaid
flowchart LR
    U[Authorized Unreal capture] --> F[Immutable world and tick inputs]
    F --> S[Spatial candidates and active zones]
    S --> P[Budgeted stage plan]
    P --> E[Ordered events and state changes]
    E --> C[Existing checkpoint and delta tools]
    E --> T[Per-system telemetry]
    C --> R[Replay and recovery fixtures]
```
