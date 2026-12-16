# VRAM and Performance Report (SDK V2.2)

**Evidence Sources:**
- Live 1080p Standalone Telemetry: [Evidence/Rendering/upscaling_benchmark.json](../Evidence/Rendering/upscaling_benchmark.json)
- Rust Analyzer Output: [Evidence/Performance/performance_report.json](../Evidence/Performance/performance_report.json)
- Rust CLI vs Python Parity Benchmark: [Evidence/Runtime/cli_benchmark_run.json](../Evidence/Runtime/cli_benchmark_run.json)
- Baseline Comparison: [Evidence/Performance/industrial_outpost_metrics.json](../Evidence/Performance/industrial_outpost_metrics.json)

## 1. Unreal Engine 1080p Frame & Thread Budget (`NVIDIA GeForce RTX 2050`, 4 GB VRAM)

From `uesdk.exe performance analyze` over the 7 Standalone `-game` passes:

- **Aggregate Native FPS:** `51.25 FPS` (`min pass 47.07 FPS`, `max pass 59.93 FPS`)
- **Lowest Observed 1% Low Across Passes:** `36.15 FPS` (`TSR_Quality_85`); `47.25 FPS` on recommended `TSR_Balanced_77` (`p1_low_native_fps: 47.07` over pass means)
- **Mean GPU Frame Time:** `19.61 ms` (`16.57 ms` at `TSR_Performance_67` to `21.37 ms` at `DynamicResolution_TSR`)
- **Mean Game Thread Time:** `3.32 ms` (`2.97 ms`–`3.70 ms` — CPU headroom well clear of 16.6 ms / 25 ms budgets)
- **Mean Render Thread Time:** `20.08 ms`
- **Target Compliance (`meets_40fps_1080p_target`):** **`true`** (`bottleneck: ON_TARGET`)
- **Process Physical Memory (Standalone `-game`):** `2,830`–`2,953 MB` (vs `4,106,686,464` bytes / `3.82 GiB` editor working set in `IndustrialOutpost`)
- **Texture Streaming Pool Configured (`DefaultEngine.ini`):** `r.Streaming.PoolSize=1400` MB against `4096 MB` dedicated VRAM (`3906 MB` free before launch; Lumen HWRT kept disabled)

### Editor Background vs Standalone Measurement Integrity

During unfocused in-editor PIE (`PlayMode_InViewPort`), Unreal's background editor CPU throttling constrained rendering to `3.39 FPS` (`295.18 ms` render thread, `3,636 MB` physical RAM), proving why V2.2 strictly distinguishes unfocused editor viewport pacing from Standalone `-game` / packaged-game telemetry.

## 2. Rust SDK Runtime Efficiency (`uesdk.exe`)

From `uesdk.exe benchmark run --iterations 5 --include-python`:

- **Rust Process Working Set (`rust_memory_bytes`):** `17,588,224` bytes (`~16.77 MiB`), virtual `9,129,984` bytes (`~8.71 MiB`)
- **Cancellation Latency:** `0.8817 ms` (`error_recovery_passed: true`)
- **In-Process Registry Validation & Query (`5` iterations):** Rust `1.33 ms/op` (`754.1 ops/s`) vs Python `175.02 ms/op` (`5.71 ops/s`)
- **Cold CLI `skills validate` (`5` iterations):** Rust `60.01 ms/op` (`16.66 ops/s`) vs Python `175.02 ms/op`
- **Rust Gateway Dispatch Loop (`5` iterations):** `0.734 ms/op` (`1,361.6 ops/s`)
