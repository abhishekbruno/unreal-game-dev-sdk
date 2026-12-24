# Language selection

| Language or format | Use | Adoption criterion |
| --- | --- | --- |
| Rust | Bounded spatial indexing, deterministic clock, validator, scheduler and telemetry | Use existing workspace crates and pure functions. Add a dependency only after review of demonstrated need and licenses. |
| Unreal C++ | Native world, Mass processors, scene queries, navigation and lifecycle adapters | Use engine facilities and make lifetime and thread ownership explicit. |
| Blueprints | Designer-authored simulation settings and debug controls | Native objects expose bounded, validated settings. |
| HLSL | Future throughput-oriented workloads | Enable only after GPU profiling and transfer costs justify it on the RTX 2050. |
| Python | Synthetic fixture generation, experiment aggregation and offline report generation | Keep engine runtime control in C++ and tested offline computation in Rust. |
| JSON | V1 contracts, fixtures and research manifests | Strict versions, byte and record budgets. Prefer existing world-state conventions. |
| Binary format | Future large state interchange | Demonstrate a measured bottleneck and validate every external buffer. |
| SQLite | Existing offline checkpoint and telemetry metadata patterns | Use authorized local storage and explicit durability/retention. |
