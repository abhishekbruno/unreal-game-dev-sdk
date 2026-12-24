# Simulation profiling

Extend `sdk-telemetry` with versioned per-system measurements. Record fixture seed, build/configuration, device, tick, stage, queue depth, admitted/deferred work, candidate and exact-hit counts, elapsed time, working set and allocation estimates separately. Measure update, query, merge and publication independently. Sample traces and counters to bound instrumentation overhead. Unreal Insights owns native task, frame, memory and game-thread timing. Runtime calls should carry a tick or correlation ID when connecting native traces to SDK measurements.

| Benchmark | Baseline | Controlled variations |
| --- | --- | --- |
| Spatial queries | Stable-ID whole-scene scan | 1k/10k/50k points; uniform, clustered, boundary-heavy; 0/5/30% churn; hit counts and cells visited |
| Orchestration | Single-thread serial topological run | Vary graph width, conflict density, cancellations, optional stage load and worker count |
| Replay | Single-worker fixture with ordered events | Repeat with changed thread count, submission order and frame partitioning |
| Native crowd | Existing Unreal fixture profile | Same representative scene, population, visibility, frame settings, nav rebuild cadence and capture duration |

Use release builds, deterministic fixtures, warm-up, repeated samples and a recorded hardware/software profile. Record p50/p95/p99 latency, throughput, maximum working set and misses. Compare regressions only on equivalent machines and configuration. Initial acceptance proposals for the i5-11400H are p95 ≤ 2 ms for the chosen offline 10k/64-query fixture and ≤ 32 MiB incremental spatial working set. Report failure honestly and tune thresholds against native contention. Keep CPU workers conservative, preserve RAM for Unreal within 16 GB, and leave the RTX 2050 available for rendering. Simulation quality changes must be explicit in traces and preserve ordering and persistence.

No new baseline or improvement was measured during this research-only cycle. [Unreal Insights](https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-in-unreal-engine)
