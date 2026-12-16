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
| `Native_100` | `0` | `100.0%` | `150` | `59.68` | `44.92` | `16.76` | `16.41` | `2879` | `0.00%` |
| `FXAA_100` | `1` | `100.0%` | `158` | `63.07` | `53.51` | `15.85` | `15.71` | `2890` | `+5.68%` |
| `TAA_100` | `2` | `100.0%` | `153` | `60.79` | `49.09` | `16.45` | `16.33` | `2898` | `+1.86%` |
| `TSR_Quality_85` | `4` | `85.0%` | `137` | `54.67` | `47.00` | `18.29` | `18.34` | `2901` | `-8.39%` |
| `TSR_Balanced_77` | `4` | `77.0%` | `151` | **`60.34`** | **`52.44`** | `16.57` | `16.51` | `2906` | **`+1.11%`** |
| `TSR_Performance_67` | `4` | `67.0%` | `170` | **`67.80`** | `47.63` | `14.75` | `14.41` | `2901` | **`+13.61%`** |
| `DynamicResolution_TSR` | `4` | `85.0%` | `144` | `57.40` | `47.18` | `17.42` | `17.31` | `2902` | `-3.82%` |

## 3. Observations

- **Hardware-Constrained Target Met Even With Volumetric Clouds & Local Fog Active:** Every tested mode cleared the `>= 40.0` native rendered FPS target at 1080p (`54.67` to `67.80 FPS`) with `VolumetricCloud_IndustrialDeck` and `2` `ALocalFogVolume` actors running.
- **TSR Overhead Crossover on RTX 2050:** At `85%` internal scale (`TSR_Quality_85`), TSR compute pass cost (`18.34 ms` GPU) slightly trails un-upscaled `Native_100` (`16.41 ms` GPU). Dropping internal resolution to **`TSR_Balanced_77` (`60.34 FPS`, `1% low 52.44 FPS`)** or **`TSR_Performance_67` (`67.80 FPS`, `+13.61%`)** yields crisp 60+ FPS headroom without Frame Generation (unsupported on Ampere RTX 2050).
- **DLSS / FSR / XeSS:** Not benchmarked live because vendor UE plugins are absent (`GPU_COMPATIBILITY_MATRIX.md`); no synthetic vendor numbers are reported.
