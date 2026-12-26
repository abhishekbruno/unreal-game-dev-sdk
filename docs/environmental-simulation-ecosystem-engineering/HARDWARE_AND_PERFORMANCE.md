# Hardware and performance

The target is an i5-11400H, RTX 2050 4 GB, 16 GB RAM, Windows and UE 5.8.4. Profile a controlled flight path with Unreal Insights and GPU timings, recording active foliage instances, draw calls, Niagara counts, p95 frame and GPU time, and peak committed memory and VRAM. Use these starting tiers as estimates.

| Tier | Starting choice |
| --- | --- |
| Low | Baked drainage and vegetation masks, distant canopy culling, near-camera rain and inexpensive cloud material. |
| Medium | Add local splash emitters, seasonal material updates and tiled foliage with tested HLOD settings. |
| High | Measure shadow and cloud budget before extending foliage range or adding fluid interaction. |
| Cinematic | Use bounded camera volumes, higher particle and cloud quality and render-specific settings. |
| Offline | Bake erosion, catchments and tree variants, then import bounded derived results for runtime. |

Use lower environmental tick rates than rendering and keep storage chunked. Capture one variable per comparison. No hardware performance measurements were taken for ARC 04.
