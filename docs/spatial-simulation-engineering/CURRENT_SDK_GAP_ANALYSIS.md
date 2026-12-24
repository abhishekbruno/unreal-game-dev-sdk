# Current SDK gap analysis

Reviewed branch `codex/world-simulation-persistence` at `fe027ba2537e3c8a3bf7c3629e445f771bc6a099`. The existing inventory has 67 archives and 65 recorded unique SHA-256 hashes. The V2 registries contain 173 skills, 260 capabilities, eight studios and 47 native Rust capabilities. Cargo declares 12 workspace crates. The previous verification report records 40 Rust and 45 scoped Python tests plus Antigravity validation. Those are historical test results at the implementation baseline.

| Area | Existing SDK entry point | Gap |
| --- | --- | --- |
| World state | `sdk_core::world_state`, V2 MCP handlers and SQLite template. Normalization, delta, reconstruction and corruption rejection are covered by offline tests. | No input recording, replay sequencing or checkpoint-to-tick binding. |
| Spatial and entity | Mass, level streaming and spatial-partition guidance in existing skills. Unreal adapter checks project and bridge identity. | No reusable offline point index, zone admission or brute-force oracle. |
| Orchestration | `ExecutionGateway::topo_sort_steps` checks prerequisites and cycles and emits a serial order. The gateway applies security policy and supports checkpoints. | No dedicated simulation phase plan, conflict groups, bounded queue, cooperative cancellation or adaptive workload policy. |
| Events | Gameplay Tags and messaging guidance, checkpoint/delta contracts. | No SDK event envelope, bounded journal, consumer offsets or retry policy. |
| Navigation | `ue-ai-navigation`, Mass and StateTree coverage. | No controlled load fixture, nav traversal assertions or crowd measurements. |
| Telemetry | `sdk-telemetry` audit records, process metrics and scoped timer. `sdk-rendering` analyzes performance samples. | No simulation stage contract, reproducible spatial benchmark comparisons or budget enforcement. |
| Networking | `ue-networking-replication` skill and guarded bridge. | No multiplayer state runtime. Optional post-acquisition extension. |

## Existing resource integration

MassSample, Unreal-Flecs, Flecs and EnTT informed native Mass selection and ECS guidance. SPUD informed actor identity, lifecycle and tombstones. redb remains reference-only; the SDK uses a standard-library SQLite template for offline persistence. rkyv and FlatBuffers informed validation and format decisions; SDK interchange remains JSON. Zstandard and LZ4 were compared in a synthetic benchmark; the shipped MCP wire path remains JSON. None of those ten archives became a required SDK dependency. Three SDK-owned checkpoint MCP tools were implemented separately. [Previous capability matrix](../world-simulation-engineering/CAPABILITY_MATRIX.md) · [Archive audit](../world-simulation-engineering/RESOURCE_AUDIT.md)

A separately named Map of Unknowns was absent from the tracked workspace search. The [previous remaining gaps](../world-simulation-engineering/REMAINING_GAPS.md) and [current unknowns](REMAINING_UNKNOWNS.md) provide the available evidence. Existing changes in six operator paths were left in place.
