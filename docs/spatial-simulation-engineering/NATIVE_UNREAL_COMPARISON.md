# Unreal-native comparison

| Responsibility | SDK-owned offline design | Unreal authority |
| --- | --- | --- |
| Spatial query | Bounded point neighborhood, logical zone and scan oracle | Chaos scene queries, engine octree facilities where available, World Partition streaming |
| Entity workload | Workload diagnostics, seeded offline fixture | Mass fragments, queries, processors and representation |
| Scheduling | SDK DAG validation and offline admission policy | UE Tasks, game-thread continuations and Mass phase execution |
| Events | Stable envelope, replay and deduplication contracts | Mass signals, delegates, Gameplay Tags/messaging capabilities present in project |
| Navigation | Fixture validation, dirty-zone planning and metrics | Recast/NavMesh, Detour Crowd, Character Movement, Mass NPCs, ZoneGraph and StateTree where appropriate |
| Profiling | Normalized measurements and regression reports | Unreal Insights, stat/trace and native game/render thread metrics |
| Persistence | Existing versioned checkpoint / delta tools | UObjects, SaveGame, World Partition lifecycle and project schema |
| Network | Future replay and interest fixtures | Replication, Replication Graph or Iris |

Capture native inputs into bounded immutable DTOs at an authorized game-thread barrier. Off-thread workers receive values. Validate result generation and apply on the responsible thread. Reject stale results after teardown, cell transitions or schema changes. Use a disposable UE 5.8.4 project to check symbols and plugin availability. Public Epic pages can describe newer releases. [MassEntity overview](https://dev.epicgames.com/documentation/unreal-engine/overview-of-mass-entity-in-unreal-engine) · [World Partition](https://dev.epicgames.com/documentation/unreal-engine/world-partition-in-unreal-engine) · [UE Tasks](https://dev.epicgames.com/documentation/unreal-engine/tasks-systems-in-unreal-engine?lang=en-US)
