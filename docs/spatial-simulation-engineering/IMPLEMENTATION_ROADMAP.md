# Implementation roadmap

| Phase | Review exit condition | Proposed work |
| --- | --- | --- |
| Acquisition gate | Operator approves selected archives and scope | Acquire only the high-value missing references in [the shortlist](PRIORITY_RESOURCES.md); existing vault items need no acquisition. |
| P0 | Exact results match an independent scan and resource ceilings hold | Implement bounded grid, update/radius/nearest/zone operations and a baseline benchmark in existing SDK crates. |
| P0 | Same fixture transcript and digest across admitted execution orders | Implement the integer clock, keyed random fixture and event validation/replay skeleton. Bind verified checkpoints to tick boundaries. |
| P1 | Conflict-free ready waves, bounded queues and reliable cancellation | Extend the orchestrator plan and deterministic reduction; add per-stage diagnostics and simulated budget tests. |
| P1 | Authorized UE 5.8.4 component evidence | Validate one Mass/NavMesh workload and game-thread data boundary in a disposable project. Collect Insights traces. |
| P2 | Workload evidence demonstrates a distinct requirement | Compare R*-tree or BVH for variable extents, CPU parallelism for valid isolated jobs, richer events and profiling. |
| P3 | Multiplayer is separately authorized and profiled | Evaluate native interest and replication scheduling with controlled network conditions. |

Plan CPU and memory budgets up front. Retain a serial oracle and versioned golden results at each phase. Use the existing verification tiers; research design is documentation maturity.
