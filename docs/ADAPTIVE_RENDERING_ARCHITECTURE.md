# Adaptive Rendering Architecture (SDK V2.2)

## Purpose
Deliver hardware-aware rendering profiles (`Eco`, `Performance`, `Balanced`, `Quality`, `Ultra`, `Cinematic`, `Adaptive`, `Custom`) and a hysteresis-guarded adaptive optimization engine in **Production Studio** (`sdk-rendering`).

## Adaptive Loop
1. **Inputs:** Target FPS (e.g. `40+` native at `1080p`), output resolution, minimum visual floor, VRAM budget (e.g. `4096 MiB` on RTX 2050), max frame latency, and preferred upscaler.
2. **Bottleneck Identification:** Compares `gpu_frame_ms`, `game_thread_ms`, `render_thread_ms`, and `vram_used_mb / vram_budget_mb` to classify `GPU_BOUND`, `VRAM_BOUND`, `CPU_GAME_BOUND`, `CPU_RENDER_BOUND`, or `ON_TARGET`.
3. **Guarded Adjustments & Hysteresis:**
   - Applies one ordered tuning step at a time (e.g., `r.ScreenPercentage` / TSR quality → volumetric fog grid resolution → shadow/VSM pool → Lumen trace detail → texture pool size) with deadband (`±3 FPS`) and minimum dwell window so settings never oscillate.
   - Never mutates restart-required engine settings (`r.AllowStaticLighting`, RHI changes) silently without surfacing `restart_required: true`.
   - Saves a timestamped checkpoint before any guarded write (`uesdk rendering apply` / `optimize`) and rolls back automatically if FPS or visual floor regresses (`uesdk rendering rollback`).
