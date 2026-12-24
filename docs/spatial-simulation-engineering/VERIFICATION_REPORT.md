# Kernel verification

Baseline branch `codex/world-simulation-persistence` was at `fe027ba2537e3c8a3bf7c3629e445f771bc6a099` with uncommitted first-wave implementation and operator changes. The baseline workspace suite had 46 passing tests. The kernel suite has 55. The SDK scoped Python suite has 45 passing tests.

| Check | Evidence |
| --- | --- |
| Spatial correctness | 36,000 randomized query comparisons retained. Added sparse/dense differential checks for AUTO, GRID and FULL_SCAN, including strategy selection, occupied-cell counts and forced cell-budget rejection. |
| Adaptive benchmark | Nine population/distribution cases, two baselines, p50/p95/p99 and mutation, memory and selection overhead measurements. [Results](ADAPTIVE_SPATIAL_BENCHMARK.md) |
| Random streams | Three published Philox4x32-10 vectors, parallel reorder and independent entity address tests, invalid tick rejection. |
| Replay | Synthetic rainfall/wetness/friction checkpoint reconstructs exactly. Missing event count and corrupt transcript are rejected. A mismatched expected hash reports the first divergent tick. |
| Scheduling | Dependency order, priority, cycle/missing dependency rejection, shared serial writes, queue exhaustion, bounded work, cancellation and failure propagation. |
| Events | Stable ordering and routing, duplicate and stale rejection, count and byte backpressure, invalid payload and offline end-to-end fixture. |
| Profiles and navigation | Budget boundary checks, stale generation, complete path endpoints and unsupported partial results. |
| MCP and registry | The stdio integration exercises the six new tools, forced scan and telemetry. The CLI validated 173 skills, 269 capabilities and 56 native Rust entries. |
| General checks | `cargo fmt --check`, `cargo check --workspace`, `cargo test --workspace`, `cargo clippy --workspace --all-targets`, scoped Python regression tests, legacy strict Antigravity validation and strict validation of the six affected V2 skills. |
| Bridge working directory | Enabled plugin launcher pinned to the SDK path. A synthetic launcher probe from a different directory and the installed gateway's help command preserved the existing invocation and operator-review flag. No live Unreal connection was used. |

## Kernel code and integration paths

- `crates/sdk-assets/Cargo.toml` declares an existing schema feature needed for standalone builds.
- `crates/sdk-core/src/lib.rs`, `spatial.rs`, `replay.rs` and `simulation_random.rs` hold core contracts and algorithms. `crates/sdk-core/tests/spatial.rs` and `crates/sdk-core/examples/spatial_bench.rs` hold oracle tests and the benchmark.
- `crates/sdk-orchestrator/src/lib.rs`, `simulation.rs` and `simulation/events.rs` expose serial task and event execution.
- `crates/sdk-rendering/src/lib.rs` and `simulation_budget.rs` extend existing profile naming.
- `crates/sdk-unreal-adapter/src/lib.rs` and `navigation.rs` add a native capture contract.
- `crates/sdk-mcp/src/lib.rs`, `crates/sdk-capabilities/src/lib.rs` and `crates/sdk-cli/tests/integration_tests.rs` expose, route and test the new tools.
- V2 skill/capability registries, the vault summary, the Antigravity root skill, six specialist skill packages, SDK README, changelog and ARC ledger describe the new scope. The source manifest and prior acquisition evidence remain in place. Kernel provenance and benchmark artifacts live in this documentation folder.

No files are staged or pushed. The prior uncommitted work remains in the worktree. Live UE 5.8.4 navigation, Mass/Chaos behavior, hardware certification and real-time scheduling remain unverified. Additional expenditure was ₹0.
