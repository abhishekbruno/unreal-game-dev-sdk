# Benchmark and optimize workflow

1. **Freeze scenario**: disposable map/build, fixed camera(s)/FOV, fixed time-of-day/weather state, fixed resolution/window mode, engine build, driver, power mode. Save scenario spec.
2. **Define matrix**: resolution 1280×720 and 1920×1080; tiers Low/Medium/High/Cinematic/Offline; isolation toggles/base. Decide run length (e.g., 600 frames or 20 s) and warm-up.
3. **Instrument**: enable `stat` commands and/or Insights/CSV trace; ensure per-frame times are captured to real logs/CSVs under `.local/`. Verify logging works on a short run before the full matrix.
4. **Run**: collect baseline + isolation + tiers; repeat where feasible; note anomalies (thermal, shader compile, background). Keep raw logs.
5. **Parse**: run `python templates/benchmark_ledger.py --self-test`, then parse each real CSV/log into p50/p95/p99, avg FPS, slow-frame counts, pass/fail vs 33.33 ms target. Save only real parsed summaries (with source file reference/hash) to tracked ledger/docs.
6. **Diagnose**: compare game/render/GPU times (`stat unit`), pass costs (`stat gpu`), draw calls/triangles, VRAM/streaming, Niagara/volumetric/RVT. Use isolation deltas to attribute cost.
7. **Optimise**: pick highest-cost feature; apply quality-safe change(s) (distance/LOD, density, particle caps, update rate, RVT resolution, wave count, material instructions, shadow policy, tier cvars). Update tier config.
8. **Re-measure & visual check**: identical config before/after; record delta and whether visual quality held (`ue-environmental-visual-assessment`).
9. **Document**: update `templates/hardware-profile.json`/benchmark report with actual measured values, pass/fail (including any failing targets), hardware/conditions, unresolved risks, next steps.
10. **Never fabricate**: if rendering/benchmarking cannot run, report the failure and keep metrics NOT_MEASURED.
