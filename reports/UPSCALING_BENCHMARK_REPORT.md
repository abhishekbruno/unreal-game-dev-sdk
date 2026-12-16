# Upscaling Benchmark Report (SDK V2.2)

**Measured Runtime:** Standalone UE 5.8.4 `-game` at `1920x1080` (`-ResX=1920 -ResY=1080 -windowed -NoVSync`)  
**Raw Unreal Evidence:** [Evidence/Rendering/upscaling_benchmark.json](../Evidence/Rendering/upscaling_benchmark.json)  
**Rust Analysis Output:** `uesdk.exe rendering benchmark` ([Evidence/Rendering/rust_benchmark_comparison.json](../Evidence/Rendering/rust_benchmark_comparison.json))

## 1. Methodology & Real CVar Verification

During an earlier unfocused Editor PIE run (`PlayMode_InViewPort`), Unreal's background CPU-throttling capped rendering at `3.39 FPS` (`295.18 ms` render thread) AND `ECVF_SetByGameSetting` was silently overridden by `ECVF_SetByProjectSetting` from `DefaultEngine.ini` (keeping `r.ScreenPercentage=85` and `r.AntiAliasingMethod=4`).

Both bugs were diagnosed and fixed:
1. Updated `USDKGraphicsSettingsSubsystem::ApplyCVars` (`ECVF_SetByConsole`) in both `unreal/Plugins/SDKVisualCore` and `benchmarks/industrial-realism/Plugins/SDKVisualCore` so runtime presets override `DefaultEngine.ini`.
2. Executed the 7-pass sweep (`1.2s` warmup + `2.5s` sample window per pass) in **Standalone `-game` at `1920x1080`** where background editor throttling is absent and every pass records `118–150` real frames.

## 2. Measured 1080p Pass Results (`NVIDIA GeForce RTX 2050`, 4 GB VRAM)

| Benchmark Pass | `r.AntiAliasingMethod` | `r.ScreenPercentage` | Samples | Avg Native FPS | 1% Low FPS | Avg Frame (ms) | Avg GPU (ms) | Process Phys RAM (MB) | Delta vs Native (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Native_100` | `0` | `100.0%` | `126` | `50.17` | `42.86` | `19.93` | `19.80` | `2830` | `0.00%` |
| `FXAA_100` | `1` | `100.0%` | `129` | `51.59` | `46.20` | `19.38` | `19.31` | `2834` | `+2.83%` |
| `TAA_100` | `2` | `100.0%` | `125` | `49.91` | `44.15` | `20.04` | `20.03` | `2906` | `-0.52%` |
| `TSR_Quality_85` | `4` | `85.0%` | `119` | `47.34` | `36.15` | `21.12` | `21.24` | `2920` | `-5.64%` |
| `TSR_Balanced_77` | `4` | `77.0%` | `132` | **`52.75`** | **`47.25`** | `18.96` | `18.92` | `2953` | **`+5.14%`** |
| `TSR_Performance_67` | `4` | `67.0%` | `150` | **`59.93`** | **`51.21`** | `16.69` | `16.57` | `2951` | **`+19.45%`** |
| `DynamicResolution_TSR` | `4` | `85.0%` | `118` | `47.07` | `40.82` | `21.24` | `21.37` | `2943` | `-6.18%` |

## 3. Observations

- **Hardware-Constrained Target Met Across All Modes:** Every tested mode exceeded the `>= 40.0` native rendered FPS target at 1080p (`47.07` to `59.93 FPS`).
- **TSR Overhead Crossover on RTX 2050:** At `85%` internal scale (`TSR_Quality_85`), TSR compute pass cost (`21.24 ms` GPU) slightly trails un-upscaled `Native_100` (`19.80 ms` GPU). Dropping internal resolution to **`TSR_Balanced_77` (`52.75 FPS`, `+5.14%`)** or **`TSR_Performance_67` (`59.93 FPS`, `+19.45%`)** offsets TSR fixed overhead and yields the strongest FPS and `1% low` gains without Frame Generation (unsupported on Ampere RTX 2050).
- **DLSS / FSR / XeSS:** Not benchmarked live because vendor UE plugins are absent (`GPU_COMPATIBILITY_MATRIX.md`); no synthetic vendor numbers are reported.
