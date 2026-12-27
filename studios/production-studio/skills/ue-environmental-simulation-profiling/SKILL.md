---
name: ue-environmental-simulation-profiling
description: "Profile environmental simulations in Unreal Engine 5.8 on laptop-class hardware: GPU/CPU frame-time budgets, Unreal Insights/stat/CSV capture, Niagara/RVT/volumetric/foliage cost isolation, VRAM and streaming pressure, quality-tier benchmarks and evidence-backed optimization."
---

# Environmental Simulation Profiling

## Execution Contract

- **Studio:** `production-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Performance specialist for environmental features: establish measurable baselines, isolate GPU vs CPU costs, benchmark quality tiers/resolutions on real hardware, track 1280×720 and 1920×1080 targets and prevent unverified "optimised" claims.
- **Capability IDs:** `environmental-simulation-profiling` (knowledge-only); reuses `simulation-workload-budget`, `hardware-pressure-plan`, `performance-capture-compare`; coordinates with `ue-profiling-and-optimization`, `ue-vram-optimization`, `ue-rendering-benchmark`.
- **Execution Route:** Unreal Insights / `stat` commands / CSV profiler / ConsoleVariables.ini / automation scripts + offline benchmark ledger (`templates/benchmark_ledger.py`).
- **Offline Maturity:** L2 knowledge + L3 deterministic benchmark-ledger scripts; L5 requires real measured runs on target hardware recorded in evidence.
- **Coordinates with:** all environmental skills (`ue-dynamic-weather`, `ue-volumetric-clouds`, `ue-environmental-wind`, `ue-computational-botany`, `ue-ocean-and-coastal-simulation`, `ue-snow-ice-cryosphere`, `ue-surface-water-and-capillarity`, `ue-environmental-fluid-dynamics`, `ue-environmental-disturbance-recovery`, `ue-multiscale-environmental-simulation`), `ue-environmental-visual-assessment` (paired visual review), `ue-hardware-pressure-plan`.

## Activation Conditions

Activate for: measuring environmental scene frame time, optimizing dense forest/weather/volumetric fog/clouds on RTX 2050, diagnosing GPU vs CPU/tick bottlenecks, setting quality tiers/scalability, VRAM/RAM pressure, comparing before/after optimizations, benchmarking 720p/1080p, producing benchmark evidence, deciding which effect to cut on Low/Medium. Do not activate for generic non-environmental game profiling (use general profiling) or visual-only critique (use visual assessment).

## Required Inputs

1. Hardware and environment: GPU/VRAM (RTX 2050 4 GB target), CPU (i5-11400H), RAM (16 GB), driver, OS, power mode, background apps, engine build.
2. Scene/build: map/fixture, camera path, active systems (rain, clouds, fog, ocean, forest, snow, particles), time of day/weather state, quality tier/cvars, resolution.
3. Metrics needed: frame time p50/p95/p99 (ms), FPS, GPU vs CPU frame time, game/render/GPU thread times, VRAM used/budget, system RAM, draw calls, triangles, Niagara particle/sim counts, RVT updates/memory, light/shadow costs, tick times of simulation systems.
4. Acceptance: target 30 FPS (33.3 ms) @ 1080p on RTX 2050 as initial goal (not guaranteed); tier definitions; record whether target met.

## Principles

- **Measure on target hardware, not by intuition.** Laptop RTX 2050 4 GB behaves very differently from desktop GPUs; shared VRAM/thermal throttling and power limits matter. State actual hardware/conditions; repeat runs for variance.
- **Baseline → isolate → change one variable → re-measure.** Start with a deterministic camera/scene baseline; toggle one system/feature at a time (weather off, clouds off, fog off, foliage density, particles, fluid, RVT); attribute cost to systems; then optimise the dominant cost and re-run identical conditions.
- **Look at distributions and threads.** Report p50/p95/p99 frame times, not just average FPS. Separate CPU game thread, render thread, RHI thread and GPU time (Insights/stat unit); an environment can be CPU tick bound or GPU bound. Include worst frames/hitches (shader compiles, streaming, PCG regen, RVT updates).
- **Budget the frame.** At 1080p/30 FPS the frame is 33.3 ms; at 60 FPS 16.7 ms. Reserve for gameplay/UI/rendering; environment should fit its allocated slice. At 720p, CPU/game-thread cost may dominate while GPU scales down.
- **VRAM is the hard limit on 4 GB.** Track texture streaming pool, RVT, render targets, Niagara buffers, virtual textures, Lumen/Nanite/volumetric resources. Hitting the limit causes streaming blur/thrash/hitches even if average FPS "looks fine". Measure with `stat gpu`/`stat rhi`/MemReport or equivalent.
- **Scale by tier, not one setting.** Define Low/Medium/High/Cinematic/Offline (or engine scalability groups + custom cvars): adjust density, distance, particle counts, RVT resolution/updates, volumetric fog/cloud tracing, wave count, reflections, terrain tessellation, simulation update rates. Offline can precompute/capture without real-time constraint.
- **Quality per cost.** Each saving must be paired with visual check (`ue-environmental-visual-assessment`); cutting too far may destroy the effect. Use distance/LOD/foveation/temporal amortisation before blunt removal.
- **Consistency and evidence.** Record exact build/commit, map, cvars, resolution, camera, state, run count, metric source/commands, raw log files/hashes. Do not invent numbers; if a measurement failed or a feature couldn't be rendered/benchmarked, report the failure honestly.
- **Withheld claims.** 30 FPS @1080p is an initial target, not guaranteed on RTX 2050; certification requires meeting all defined gates with evidence. Distinguish micro/offline benchmark from full-game packaged performance.

## Algorithm Selection

| Need | Tool/method | Notes |
| --- | --- | --- |
| Quick frame stats in PIE/packaged with `-ExecCmds`/console | `stat fps`, `stat unit`, `stat unitgraph`, `stat gpu`, `stat scenerendering`, `stat rhi` | Lightweight; capture via log or screenshot |
| Frame time percentiles over run | Unreal Insights trace or CSV profiler + offline percentile script (`templates/benchmark_ledger.py`) | Best for p50/p95/p99 and thread breakdown; requires trace capture enabled |
| Single-subsystem attribution | Toggle one cvar/feature on/off, repeat identical camera run | Use paired ledger entries; check variance |
| Tick cost of C++/Blueprint environmental systems | `stat game`, custom `SCOPE_CYCLE_COUNTER`/CSV | CPU-side sim vs render thread |
| GPU pass costs | `stat gpu`, Insights GPU track, `ProfileGPU`/render doc if available | Identify shadows, fog, translucency, foliage, clouds |
| VRAM pressure | `stat rhi`, `stat streaming`, `MemReport -full`, texture streaming pool cvars | Check pool overage warnings in log |
| Automated run capture | Headless/commandlet/PIE automation with fixed camera and timed quit + log parsing | Feasible if RHI initialises headlessly; otherwise manual PIE with recorded capture |
| Repeatability check | 3+ runs per configuration; report median and range | Thermal/first-run shader compile effects |

## Native Unreal 5.8.4 Workflow

1. Lock a benchmark scenario: disposable map/build, fixed camera transform(s) and FOV, fixed time-of-day/weather state and duration, locked resolution/windowed-fullscreen mode, no editor overhead where possible, fixed game time (not paused unless deterministic capture), record engine build and driver.
2. Define the configuration matrix: resolutions 1280×720 and 1920×1080; tiers Low, Medium, High, Cinematic, Offline; systems toggled (all-on, foliage only, weather/clouds only, fog only, water/ocean only, base). Keep matrix manageable (e.g., 5 tiers × 2 resolutions + isolation toggles).
3. Establish logging: enable `-ExecCmds="stat fps,stat unit,stat gpu,stat rhi,stat scenerendering"` or ConsoleVariables; for percentiles capture Unreal Insights/CSV (`-trace=cpu,gpu,frame,bookmark`, `-csvCaptureFrames=` etc.) or log per-frame deltas; store raw logs/traces under `.local/` (untracked, large).
4. Warm up (compile shaders/stream textures) then capture the measurement window. Repeat ≥ 3 times per config if feasible; note thermal/power conditions.
5. Parse raw CSVs/logs with `templates/benchmark_ledger.py` to compute p50/p95/p99 frame time, average FPS, slow-frame count, GPU/CPU times where available, and fail/pass vs target (33.33 ms @ 30 FPS). Keep only real parsed numbers in tracked ledger; raw files remain local.
6. Attribute costs by toggling features: base (empty/lighting-only), +terrain, +foliage, +fog/clouds, +weather/VFX, +water, all-on. Record per-feature deltas and VRAM.
7. Identify bottleneck: if game/render thread near frame time → CPU (tick/PCG/draw calls/Niagara CPU); if GPU high → inspect pass breakdown (fog, translucency, shadows, overdraw, Lumen/reflections). If VRAM near 4 GB → cut textures/RVT/render targets/particles, enable streaming limits.
8. Optimise one change at a time: distance/LOD/fade, instance density, particle caps, volumetric/cloud settings, RVT resolution/update frequency, simulation tick rate, wave count, tessellation, shadow casting, material instructions. Re-measure identical config and re-inspect visuals.
9. Populate `templates/hardware-profile.json`/benchmark report with real measured values by resolution/tier, isolation runs, hardware/conditions, pass/fail against targets, and explicit failures (e.g., fixture couldn't render offscreen, tier still over budget).
10. Feed final tier defaults into the fixture/project docs and record residual risk; keep evidence manifest and limitations honest.

## Key Parameters and Starting Ranges

| Metric | Target / range | Notes |
| --- | --- | --- |
| Frame target | 33.3 ms (30 FPS) @ 1920×1080 initial goal | Not guaranteed; report measured |
| 720p target | Same/ better; CPU may dominate | Compare thread vs GPU |
| p95 frame time | ≤ 1.3–1.5× target ideally | Hitches matter more than average |
| p99 | ≤ 2× target; investigate spikes | Shader compile/streaming/PCG |
| GPU frame time | ≤ ~25–28 ms at 1080p for 30 FPS with gameplay headroom | Leave room for gameplay/UI |
| Game/render thread | ≤ 30 ms; ideally < 20 ms | CPU sim + draw calls |
| VRAM budget | ≤ 3.2–3.6 GB of 4 GB usable on RTX 2050 | Leave OS/driver headroom; monitor |
| System RAM | ≤ ~10–12 GB of 16 GB | Avoid unbounded grids/textures |
| Draw calls | Scene-dependent; keep < 3k–5k for foliage-heavy laptop scene, lower better | Instancing/HLOD/Nanite |
| Niagara particles | Near-camera flakes/splashes: 200–2000; sprays higher only focal | GPU sim preferred; measure |
| Volumetric fog/cloud | Low/Medium: reduced or off; High/Cinematic: limited view distance | Trade-off vs look |
| RVT updates | Event/low frequency; 512–1024 macro | Avoid per-frame full-region updates |

## Realism Standards (performance evidence quality)

- Every reported number is traceable to a real run on stated hardware/build/cvars; no estimates presented as measurements.
- Comparisons use identical scene/camera/resolution/warm-up; deltas outside run-to-run variance are highlighted.
- Bottleneck diagnosis names concrete evidence (thread times/pass costs/VRAM) and an owning skill; not "optimised shaders" hand-waving.
- Optimisations are validated visually and with paired benchmarks; regressions/new artefacts reported.
- Pass/fail against 30 FPS @1080p and tier budgets is explicit, including partial/offline-only validation and failed gates.

## Common Mistakes and Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Only average FPS reported | Hides hitches/spikes | Capture per-frame times; report p95/p99/hitches |
| Editor overhead skews numbers | PIE in editor with viewport/gizmos | Use standalone/packaged or minimal viewport; document mode |
| First-run numbers terrible | Shader compilation, texture streaming warm-up | Warm up then measure; note first-run separately |
| Different conditions between configs | Time-of-day/camera/weather drift | Freeze scenario/time/weather; same seed/camera |
| "GPU-bound" but CPU thread is the limit | Not checking `stat unit` threads | Compare game/render/GPU times; fix CPU first (draw calls/ticks) |
| VRAM over budget invisible in FPS | Streaming thrash/overage | Monitor `stat rhi`/streaming pool, reduce textures/RVT/targets |
| Optimisation broke look | Cut without visual review | Pair every change with visual assessment; find quality-neutral wins first |
| Headless rendering unavailable | No RHI/GPU context in commandlet | Fall back to unattended/PIE capture if possible; report offline-only limits honestly |
| Fabricated or copied numbers | Pressure to show 30 FPS | Report real (including failing) measurements; leave unverified gates marked |

## Performance and Hardware Notes

- Target machine (mission context): i5-11400H, RTX 2050 4 GB VRAM, 16 GB RAM, Windows. Laptop thermals/power mode can change sustained clocks; record run conditions and let hardware cool between long runs.
- 4 GB VRAM is the tightest constraint for environment: volumetric fog/cloud render targets, RVT, virtual textures, high-res landscape layers, dense foliage/lightmaps, Niagara fluid buffers. Budget these first.
- At 1080p pixel/fill cost (overdraw from foliage/particles/translucency, fog/cloud marching) dominates; at 720p CPU/game thread and draw calls may dominate.
- Prefer quality-neutral savings: visibility/distance culling, LOD/HLOD, instancing, texture compression/streaming, event-driven updates, reduced shader permutations, shadow casting off for small foliage, lower simulation update rate.
- Never promise 30 FPS @1080p before measuring; capture failures honestly and propose next optimisations.

## Verification

1. Offline self-test: `python templates/benchmark_ledger.py --self-test` validates percentile math, target pass/fail logic, schema and deterministic output on synthetic frames; `hardware-profile.json` schema-checked.
2. Evidence audit: each benchmark entry links to real raw log/trace path (local) or manifest hash; no missing/placeholder numbers.
3. Reproducibility: repeat baseline run if conditions allow; report variance. Compare before/after optimisation pairs.
4. Cross-check with `ue-environmental-visual-assessment` captures at each tier; confirm visual trade-offs acceptable.
5. Final report lists actual measured results per resolution/tier, unmet targets, offline-only caveats and next steps.

## Provenance and Licensing

Original SDK guidance; builds on existing SDK capabilities `simulation-workload-budget`, `hardware-pressure-plan`, `performance-capture-compare` and skills `ue-profiling-and-optimization`, `ue-vram-optimization`, `ue-rendering-benchmark` (SDK-original). Research context: Unreal Engine 5.8.4 profiling tools (Insights/stat/CSV) publicly documented; no Epic code copied. No third-party benchmark data reused. Templates original. See [references/profiling-protocol.md](references/profiling-protocol.md), [templates/benchmark_ledger.py](templates/benchmark_ledger.py), and [workflows/benchmark-and-optimize-workflow.md](workflows/benchmark-and-optimize-workflow.md).
