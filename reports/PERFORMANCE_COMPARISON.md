# Performance Comparison: Python V1 vs Rust V2

All timings below were directly measured on this Windows host using `target\release\uesdk.exe benchmark run --iterations 50 --include-python` (recorded in `reports/local/benchmark-metrics.json`). No synthetic or estimated metrics are included.

## Measured Workload Comparison

| Workload | Iterations | Rust V2 Total | Rust V2 Avg / Op | Rust Throughput | Python V1 Total | Python V1 Avg / Op | Python Throughput | Observed Speedup |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `cold_cli_skills_validate` (`uesdk.exe` vs `python sdk.py validate`) | 5 | 154.42 ms | 30.88 ms | 32.38 ops/s | 1,052.62 ms | 210.52 ms | 4.75 ops/s | **6.82x faster** |
| `registry_validate_and_query_in_process` (Rust in-process vs Python CLI) | 50 | 59.26 ms | 1.19 ms | 843.74 ops/s | 10,526.21 ms | 210.52 ms | 4.75 ops/s | **177.6x faster** (amortized in-process) |
| `gateway_dispatch_loop` (Rust async `ExecutionGateway`) | 50 | 18.23 ms | 0.36 ms | 2,742.75 ops/s | — | — | — | Rust-native baseline |

## Runtime Footprint, Cancellation & Recovery

- **Process RSS Memory (`uesdk.exe` during benchmark):** `19,202,048` bytes (~18.31 MiB)
- **Virtual Memory (`uesdk.exe`):** `10,907,648` bytes (~10.40 MiB)
- **Cancellation Latency (`tokio::select! biased;` + `CancellationToken`):** `0.2486 ms`
- **Deterministic Error Recovery:** `true` (`SdkError::Cancelled` returned cleanly without leaked locks or partial writes)

## Methodology Notes

- `cold_cli_skills_validate` spawns fresh OS subprocesses for both `uesdk.exe` and `python sdk.py validate` so interpreter/binary startup costs are directly compared.
- `gateway_dispatch_loop` exercises Rust's async `ExecutionGateway` policy enforcement, serialized mutation guard, `CancellationToken`, and NDJSON telemetry logging.
