# Simulation kernel delivery

Baseline was 173 skills, 263 capabilities, 50 native Rust entries, eight studios, 12 crates and 69 local archives. Earlier uncommitted spatial/replay work and other operator changes remain in the worktree. Six capabilities were added and the existing spatial capability extended. No new studios, skills, crate or external dependency was introduced. Registry totals are 173 skills, 269 capabilities and 56 native Rust entries.

| Area | Implementation | Offline MCP |
| --- | --- | --- |
| Adaptive grid | `sdk-core/src/spatial.rs`, bounded scatter lookup, dense scan and stable sorting | `spatial_query_batch` adds optional strategy and telemetry |
| Philox | `sdk-core/src/simulation_random.rs`, deterministic keyed counter | `simulation_random_sample` |
| Replay | `sdk-core/src/replay.rs`, V1 checkpoint delta reconstruction and first mismatch | `simulation_replay_verify` |
| Scheduling | `sdk-orchestrator/src/simulation.rs`, guarded serial DAG | `simulation_schedule_fixture` |
| Events | `sdk-orchestrator/src/simulation/events.rs`, typed bounded event queue | `simulation_route_events` |
| Workload | `sdk-rendering/src/simulation_budget.rs`, shared profile policy | `simulation_workload_budget` |
| Navigation | `sdk-unreal-adapter/src/navigation.rs`, native capture validator | `simulation_navigation_validate` |

Existing Mass, world-state, threading, gameplay messaging, optimization and navigation skills were extended. The router and existing registries expose implemented tools. Rust owns standalone data and integer computation. Unreal C++ remains the future engine-owned adapter layer. No Lua, HLSL, native Unreal module or paid service was needed.

Read the [resource review](RESOURCE_ACQUISITION_REPORT.md), [algorithm provenance](ALGORITHM_PROVENANCE.md), [adaptive benchmark](ADAPTIVE_SPATIAL_BENCHMARK.md) and [verification report](VERIFICATION_REPORT.md). Project Ironvale was untouched. No Unreal certification or remote push was performed. Additional expenditure was ₹0.
