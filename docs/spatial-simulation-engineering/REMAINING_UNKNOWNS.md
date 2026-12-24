# Map of unknowns

The kernel adds component evidence for adaptive point queries and offline simulation. Remaining implementation gaps include native adapter testing, subsystem-level divergence attribution, durable event offsets, parallel hazard-aware scheduling, larger production traces, workload-profile calibration and a process-level MCP memory ceiling. Direct runtime mutations remain under the existing bridge review policy.

| Unknown | Evidence needed | Decision affected |
| --- | --- | --- |
| Density, cell size and update churn across representative worlds | Profile uniform, clustered, elongated and cell-boundary distributions against scan | Uniform grid parameters and whether a BVH/R*-tree becomes justified |
| Production coordinate-frame policy | UE 5.8.4 DTO capture across origin shifts, large coordinates and unloaded cells | Quantization error and origin/generation handshake |
| Numerical replay tolerance | Exact Rust fixtures and repeat native traces on supported hardware | Scope of reproducibility claims |
| Stable per-system seed identities | Test renamed adapters, hot reload, parallel reductions, compatible schema versions | Long-term replay migrations |
| Workload budget contention | Unreal Insights and process measurements with rendering and streaming active | Worker count and P0 thresholds |
| Durability and backlog behavior | Crash injection at commit/offset boundaries and full-queue admission tests | Durable retries, retention and recovery time |
| Plugin/API availability | Disposable UE 5.8.4 validation of Mass/ZoneGraph/NavMesh/Iris configuration | Native adapter implementation scope |
| Source/package staleness | Operator ZIPs compared against approved commits and file-level license notices | Acquisition and any dependency approval |
| Multiplayer requirement | Actual multiplayer budget and authority model | Whether to proceed beyond native research |

No external repository was acquired as an archive, built or run for this phase. No live Unreal verification or performance comparison was performed.
