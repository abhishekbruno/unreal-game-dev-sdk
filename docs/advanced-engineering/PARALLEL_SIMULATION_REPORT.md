# Parallel simulation report

Release benchmark on Windows, Intel Core i5-11400H, 16 GB RAM. One warm-up and five timed repetitions per mode. Each run evaluates six million Philox samples across 48 partitions. Every result is compared with stable serial results. No Unreal or GPU calls occur from worker threads.

| Mode | Workers | Median ms | p95 ms | Samples/s | Empty dispatch median µs | Post-run working set bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| In-thread serial | 1 | 40.942 | 42.690 | 146,549,492 | 26.1 | 16,646,144 |
| Fixed | 2 | 30.913 | 33.420 | 194,092,472 | 490.3 | 17,989,632 |
| Fixed | 4 | 18.878 | 19.133 | 317,830,279 | 615.3 | 16,994,304 |
| Fixed | 8 | 10.192 | 10.335 | 588,702,793 | 696.7 | 18,075,648 |
| Hardware-selected | 8 | 10.242 | 10.380 | 585,851,682 | 688.6 | 19,025,920 |

The eight-worker median was 4.02× faster on this workload. Empty dispatch overhead favors the existing serial path. The working-set samples were collected after each run and are neither peak memory nor per-worker overhead. CPU utilization was not sampled for this run. Independent concurrent spatial queries match the single-worker oracle.

Use `cargo run --release -p sdk-orchestrator --example parallel_simulation`. Scoped threads use a one-entry task queue and one-entry result queue per worker. The ready wave is bounded to eight workers. Results publish in validated topological order. Dependency, budget, failure and cancellation tests cover rejection and blocked downstream work. This benchmark establishes deterministic integer computation. Cross-platform floating-point reductions and live Unreal gameplay remain outside its boundary.
