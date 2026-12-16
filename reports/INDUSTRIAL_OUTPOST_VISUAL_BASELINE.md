# IndustrialOutpost Visual Baseline Assessment (SDK V2.0)

**Benchmark Project:** `D:\work\skilltest\IndustrialOutpost.uproject` (Preserved unmodified as comparison baseline)  
**Human Visual Quality Rating:** `6 / 10`  
**Gameplay & Persistence Status:** Functional and verified (`15/15` ordered PIE markers, `0` runtime errors, clean reopen persistence)

## 1. Visual & Technical Weaknesses Observed in Baseline Evidence

Inspected from [Evidence/Before/yard_polished.png](../Evidence/Before/yard_polished.png), [Evidence/Before/hall_polished.png](../Evidence/Before/hall_polished.png), [Evidence/Before/vault_polished.png](../Evidence/Before/vault_polished.png), [Evidence/Before/pie_start_hud.png](../Evidence/Before/pie_start_hud.png), and [Evidence/Before/pie_victory_hud.png](../Evidence/Before/pie_victory_hud.png):

| Weakness Category | Observed Deficiency in IndustrialOutpost | Target Remediation in SDK V2.2 |
|---|---|---|
| **Geometry & Structural Detail** | Walls, roofs, bollards, crates, and consoles rely on unchamfered `/Engine/BasicShapes/Cube` and `Cylinder` primitives with sharp 90° edges and zero recessed panels, bolts, weld seams, louvers, or flanges. | Procedural beveled panels, structural I-beams, ceiling trusses, grated catwalks, flanged piping with valves, bolted door frames, and staircases with handrails. |
| **Material & Surface Realism** | `M_IndustrialPBR` uses scalar `BaseColor`, `Metallic`, and `Roughness` constants only — zero normal maps, zero roughness variation, zero AO maps, zero edge wear, and zero grime/oil/rust layering. | Tileable PBR texture sets (Albedo, Normal, ORM) + detail normals + procedural roughness/wear/dirt/oil masks calibrated by environmental context. |
| **Surface Depth & Contact** | Floors and walls appear flat and uniform; crates, bollards, and turbine bases meet floors without localized dirt decals, bevels, or strong contact shadows. | Material AO, distance-field/SSAO/Lumen indirect occlusion tuning, directional contact shadows, structural plinths/skirting, and grime decals. |
| **Lighting & Emissive Restraint** | `SpotLight_EntryDock` overexposed the entrance door; `MI_GlowCyan` (`8.5`), `MI_GlowAmber` (`6.5`), and `MI_GlowGreen` (`4.2`–`8.0`) cast overly saturated cyan/green bloom washes onto surrounding geometry. | Physically motivated light fixtures (caged bulkheads, bay housings, recessed strips) using realistic color temperatures (`3200K`–`5600K`), controlled exposure, and restrained emissives (`<= 2.5`). |
| **Environmental Storytelling** | Minimal props (`3` crates, `4` bollards, `2` turbine cylinders); lacks cable trays, wall conduits, control panels, floor drainage grates, safety signage, vents, and industrial wear paths. | Intentional primary/secondary/tertiary/micro detail hierarchy across exterior yard, airlock, machinery hall, maintenance corridor, power room, and control room. |
| **GPU & Frame-Time Telemetry** | [industrial_outpost_metrics.json](../Evidence/Performance/industrial_outpost_metrics.json) measured `pie_realtime_ratio: 0.909`, MCP round-trip (`333.33 ms`), and editor memory (`4.11 GB` working set), but lacked native GPU frame time, 1% low FPS, draw-call/VRAM budgets, and upscaling benchmarks. | Native UE 5.8 frame-time ring buffer (`Avg FPS`, `1% Low FPS`, `GPU/Game/Render ms`, `VRAM`), hardware discovery, and controlled upscaling comparison. |

## 2. Baseline Quantitative Telemetry

- **PIE Checks:** `6/6` gameplay checks passed, `15/15` log markers matched (`Evidence/Runtime/industrial_outpost_gameplay.json`).
- **Measured Simulation Pacing:** `3.333s` sim / `3.667s` wall (`0.909`), **not** a substitute for native rendered FPS.
- **Process Memory (`UnrealEditor.exe`):** `4,106,686,464` bytes working set (`3.82 GiB`), `6,728,810,496` bytes private (`6.27 GiB`).
- **Baseline Rubric Estimate (60 / 100):** High gameplay stability (`5/5` functional), weak geometry (`9/20`), flat materials (`8/20`), acceptable lighting (`9/15`), basic blockout architecture (`6/10`), basic fog (`6/10`), sparse storytelling (`2/5`), basic composition (`6/10`), default TSR (`4/5`), incomplete GPU telemetry (`3/5` — overall `56–60 / 100`, matching `6/10`).
