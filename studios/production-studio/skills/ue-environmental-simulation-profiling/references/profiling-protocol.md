# Profiling protocol for environmental simulation (UE 5.8.4)

## Targets and interpretation

- 30 FPS = 33.33 ms per frame; 60 FPS = 16.67 ms. On the target laptop (i5-11400H, RTX 2050 4 GB VRAM, 16 GB RAM), treat 30 FPS @ 1920×1080 as an initial goal, not a guaranteed result. Report pass/fail with actual numbers.
- A single frame-time average hides stutters. Prefer per-frame samples over a measurement window and report p50/p95/p99, plus max and count of frames over target. Frame time = 1000 / FPS per frame.
- GPU vs CPU attribution: if game/render threads are near the total frame time, it is CPU-bound (gameplay ticks, draw calls, physics, Niagara CPU, PCG regeneration); if GPU pass time is near frame time, it is GPU-bound (fog, translucency, shadows, foliage overdraw, Lumen, cloud marching). `stat unit` shows Frame/Game/Draw/GPU times.
- VRAM: RTX 2050 has 4 GB total (some reserved by OS/driver/desktop). Keep budget headroom (target <= ~3.2-3.6 GB used by app or less depending on display); watch texture streaming pool overage warnings. VRAM pressure can reduce FPS and cause hitches even when averages look okay.
- Laptop caveats: thermal throttling, power mode (performance vs balanced), hybrid graphics, display resolution/scaling, background apps. Record conditions; let hardware stabilise between runs.

## Unreal tools and commands

- Console/stat commands (enable via `-ExecCmds=...` or `~` console in build/PIE): `stat fps`, `stat unit`, `stat unitgraph`, `stat gpu`, `stat rhi`, `stat scenerendering`, `stat streaming`, `stat game`, `stat niagara`, `stat levels`, `stat engine`.
- Unreal Insights: run with `-trace=cpu,gpu,frame,bookmark,loading` (and channels as needed), `-tracehost=...` or write `.utrace` locally (`-tracefile=`); analyze frame timing, timers, counters, GPU work. Large traces stay in `.local/`.
- CSV profiler: `-csvCaptureFrames=<n> -csvGpuStats` (or `csvprofile` console commands) producing CSVs with frame/game/render/GPU times; parse with `benchmark_ledger.py`.
- `stat` dump to log: `-ExecCmds="stat fps,stat unit,stat gpu,stat rhi"` at launch; log output can be parsed. For automated fixtures, capturing a deterministic window after warm-up is key.
- `ProfileGPU`/`ProfileGPU -nogpu` or RenderDoc if available: pass breakdown for GPU-bound scenes.
- `MemReport -full` / `obj list` / `stat memory` for memory; `stat rhi`/`stat streaming` for VRAM/streaming.
- ConsoleVariables.ini or `-ExecCmds` to set cvars (quality tiers, scalability groups, fog/cloud/foliage/particles toggles). Record exact cvars used.

## Experiment design

1. **Baseline**: minimal scene or all-off toggles (terrain + lighting only), same camera/time/weather.
2. **Feature isolation**: add one system at a time (foliage, weather/VFX, fog/clouds, water/ocean, snow, weathering/RVT, disturbance PCG).
3. **Tier/resolution matrix**: Low/Medium/High/Cinematic/Offline × 1280×720 and 1920×1080. Offline can be a high-quality/capture/precompute tier not bound to real-time.
4. **Warm-up**: stand/wait 3-10 s (or scripted) to compile shaders/stream textures; then sample 10-30 s or N frames (e.g., 600 frames). Repeat 3 runs where feasible.
5. **Repeatability**: compare runs; report median and spread; investigate outliers (first-run shader compile, background update, thermal).
6. **Optimise loop**: identify dominant cost -> make one change -> re-measure same config -> visual check -> record before/after delta. Prefer quality-neutral savings first.
7. **Record**: raw log/trace/CSV in `.local/`; summary ledger (real p50/p95/p99, pass/fail, cvars, camera, hardware, date) tracked in docs/skill evidence; note failures honestly.

## Quality tier design hints (RTX 2050 4 GB)

- Low: reduced foliage density/shadow casting, particles capped/off for distant, fog/cloud reduced or off, ocean 4-8 waves, no expensive reflections/tessellation, RVT updates minimal.
- Medium: moderate foliage, near-camera particles, cheap volumetric fog/clouds with short distance, ocean 8 waves, 720p-optimised.
- High: fuller foliage/weather, volumetric fog/clouds bounded, ocean 8-12 waves, 1080p target with measurement.
- Cinematic: hero density/quality, captures/sequences, may run below real-time on RTX 2050.
- Offline: precompute/cinematic render/high-res stills; not a real-time tier.

## Reporting honesty

- If a feature/fixture cannot run headless/RHI or benchmark cannot be collected, state the method failure and what was attempted; mark metrics NOT_MEASURED rather than inventing values.
- Distinguish editor/PIE vs standalone/packaged runs, and micro-fixture vs full-game performance.
- Report visual trade-offs and unresolved defects alongside numbers.
