# Performance engineering

The new performance comparison requires matched fixture identifier, resolution, upscaler, VRAM budget and sample count. It checks chronological measurement validity and reuses the existing rendering analysis for bottlenecks and VRAM evidence. It compares native frame time p95 with a 2% margin and requires quality review before proposing retention. Regression and VRAM violations produce a rollback review proposal.

Use one controlled change and two reproducible captures from the same scene. The comparator's test exercises this contract with known sample data. Measured performance in this phase is the [parallel simulation](PARALLEL_SIMULATION_REPORT.md) and [standalone GPU](GPU_COMPUTE_BENCHMARK.md) evidence. Those workloads do not characterize UE game/render thread, streaming and shader costs together. Native Insights instrumentation and an actual apply/recapture/rollback loop need a separately reviewed live fixture.
