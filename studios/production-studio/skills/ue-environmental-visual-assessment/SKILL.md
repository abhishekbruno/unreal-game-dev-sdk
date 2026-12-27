---
name: ue-environmental-visual-assessment
description: "Assess environmental rendering and simulation visuals in Unreal Engine 5.8 with repeatable capture protocols, domain rubrics for water, snow, vegetation, weather, atmosphere and weathering, defect taxonomy and evidence-backed verdicts."
---

# Environmental Visual Assessment

## Execution Contract

- **Studio:** `production-studio`
- **Target Engine:** Unreal Engine `5.8.4` (`++UE5+Release-5.8`)
- **Role:** Visual quality assessor for environmental scenes: inspection protocol, objective defect taxonomy, paired before/after captures, evidence manifests and honest pass/fail verdicts (never claim quality from code or logs alone).
- **Capability IDs:** `environmental-visual-assessment` (knowledge-only); reuses `visual-quality-certification`, `visual-critique-inspection`; complements automated fidelity checks.
- **Execution Route:** `EVIDENCE_CAPTURE` (manual/editor/PIE/automation screenshots) + offline checklist/rubric templates; optional screenshot comparison script.
- **Offline Maturity:** L2 knowledge + L3 rubric/evidence templates; visual verdicts require actual rendered captures inspected by an operator/agent.
- **Coordinates with:** `ue-visual-certification`, `ue-visual-critique`, `ue-lighting-and-lumen`, `ue-rendering-benchmark`, `ue-surface-water-and-capillarity`, `ue-ocean-and-coastal-simulation`, `ue-snow-ice-cryosphere`, `ue-weathering-and-decay-simulation`, `ue-computational-botany`, `ue-volumetric-clouds`, `ue-dynamic-weather`, `ue-environmental-simulation-profiling`, `ue-exposure-and-color-grading`.

## Activation Conditions

Activate for: reviewing rendered rain/snow/ocean/forest/fog/weathering screenshots or sequences, checking whether environmental simulation looks believable, comparing before/after fixes, creating visual QA evidence, evaluating screenshots across quality tiers/cameras, diagnosing visual defects like plastic water, snow on walls, floating trees, harsh fog, noise. Do not activate for automated code/registry validation (use tests), performance measurement alone (use profiling skill), or non-environmental character/prop critique (use `ue-visual-critique`).

## Required Inputs

1. Captures: actual rendered images/sequences at documented resolution (e.g., 1280×720, 1920×1080), fixed camera transforms, FOV, lighting/time-of-day, weather state/time, map + build commit, quality tier/cvars, capture method.
2. Scenario intent: environment description, expected states (e.g., dry→rain→drying), reference photography/mood (licence-safe), physics/scale expectations.
3. Evidence context: logs (for errors), frame-time reading, known limitations of the build; whether capture is from live editor/PIE, game build, or unavailable.
4. Rubric scope: which domains apply (surface water, ocean, weather/sky, snow, vegetation, terrain, weathering, integration).

## Principles

- **Look before you judge; evidence before verdict.** A skill or code path existing is not visual quality. Verdicts require inspected images with known provenance. If no capture exists, report NOT_VERIFIED, not pass.
- **Compare like with like.** Fixed cameras, fixed exposure/post-process and same resolution/quality tier (or explicitly paired tiers). Auto-exposure can mask brightness changes; note exposure settings and time so comparisons are valid.
- **Assess at multiple scales and times.** Full frame for composition/readability, 100% crop for aliasing/tiling/material detail, sequence for motion/continuity (rain onset, waves travelling, snow accumulating, wind sway), wide/near for consistency. A single beauty shot can hide broken seams and popping.
- **Physics plausibility outweighs prettiness.** Water flows downhill and sits in basins; waves move coherently and foam at shores/crests; snow lies on up-facing surfaces, not undersides; trees root in ground; fog has depth/light scattering; wet surfaces darken/gloss; smoke/steam drift with wind. Visual beauty with physical contradictions is a defect.
- **Domain-specific defect taxonomy.** Score separately: placement/attachment, scale/proportion, motion/temporal continuity, material/lighting response, edge/aliasing/tiling, integration with weather/lighting/time, and performance visual side-effects.
- **Honest severity and priorities.** Severity levels: Blocker (breaks immersion/credibility or bug e.g., water through terrain, snow on unsheltered underside, missing render), Major (obvious artefact e.g., repeated tiling, plastic water, floating trees), Minor (localised/under specific view), Note (improvement). Avoid grade inflation; report unknown as unknown.
- **Before/after evidence.** When fixing a defect, capture the same camera/state before and after; report what changed and whether new defects appeared. Save evidence metadata in a manifest, not just image names.
- **No fabricated captures/measurements.** Only reference files that actually exist; mark untested scenarios as unverified in maturity reporting.

## Algorithm Selection

| Need | Method | Notes |
| --- | --- | --- |
| Repeatable still comparison | Fixed camera + fixed exposure/time + same resolution; pairs before/after/quality tiers | Use console commands or sequence capture; record camera transform/FOV |
| Temporal behaviour review | Short sequences/frame strips (e.g., 2–10 s) at fixed camera: rain onset, wave cycle, snow melt, wind gust | Check motion coherence/popping; extract key frames |
| Multi-view coherence | Ground close-up, oblique/mid, wide/aerial at same world time | Detects seams, mismatched LODs, floating assets |
| Objective defect logging | Structured checklist per domain with severity and evidence reference | Template `templates/assessment-sheet.md` |
| Image diff/utility checks | Pixel diff stats, luminance/clipping histogram, edge/noise diagnostics via `scripts/capture_review.py` | Supporting only; not a substitute for visual judgment |
| Expert/reference comparison | Side-by-side with licensed reference photo or target render | Do not copy reference content; note differences |
| Performance-safe verdict | Pair visuals with measured frame time from profiling | Visual pass at 2 FPS is not shippable on target tier |

## Native Unreal 5.8.4 Workflow

1. Define scope and scenario matrix (states × cameras × quality tiers). Record build commit, map, agent/editor version, cvars, resolution, time-of-day.
2. Prepare capture setup in the disposable fixture: fixed camera actors/transforms, locked exposure (`AutoExposure` bias/min/max or manual), consistent post-process, requested weather state/time. Capture via PIE/editor/movie render or automation; keep output under `.local/` (untracked).
3. Capture sequences for dynamic phenomena; capture stills at 100% crops for materials (window droplets, snow surface, bark/leaves, rust/moss, foam at shoreline).
4. Inspect each capture against the domain rubric (surface water, ocean/coast, snow/ice, vegetation/botany, atmosphere/volumetrics, weathering, geospatial integration, weather coupling). Log defect ID, severity, location in frame, state, evidence file reference, suspected cause and skill owner.
5. Check cross-camera/state consistency and continuity: same state matches between wide/close; transitions steady; weather coupled to wetness/snow/ocean; persistence after save/load if tested.
6. Check technical rendering quality: no major shader errors/missing materials, black/white frames, severe banding/noise, obvious tiling, aliasing, texture streaming blur, Lumen/Nanite/Volumetric artefacts, exposure blowouts.
7. Triage defects by severity; propose fixes with owning specialist skill; re-capture paired after fixes; verify no regression in other domains.
8. Fill `templates/evidence-manifest.json` with real capture metadata and checksum; only record what exists. Write verdict per scenario: PASS / PASS_WITH_NOTES / FAIL / NOT_VERIFIED with rationale and limits.
9. Link findings to `ue-environmental-simulation-profiling` measurements; do not certify hardware performance from visuals.
10. Deliver summary report with strongest evidence, unresolved defects and honest maturity.

## Domain Rubric (quick reference)

| Domain | Check for | Typical major defects |
| --- | --- | --- |
| Rain & wet surfaces | Rain streaks direction/occlusion, wet darkening/gloss, puddle placement, window droplets sliding | Puddles on walls/ridges, no shelter, black wet materials, static drops |
| Ocean & coast | Wave direction/scale, steepness/no loops, shoreline foam on waterline, depth tint, horizon | Looping crests, foam on dry land/uniform foam, ocean plane through cliffs |
| Snow & ice | Snow on up-facing/sheltered shapes, soft fresh vs icy wet, trails, melt puddles, cool shadows | Snow on undersides/walls, uniform white coat, no melt wetness |
| Vegetation/botany | Rooted trees, varied crowns, plausible species proportions, LOD/alpha, wind sway | Floating trees, fractal clones, blobby leaf cards, wrong species shapes |
| Weather & atmosphere | Cloud/fog depth, light direction, lightning/rain timing, wind consistency, sky/reflection | Flat fog, visible volume bounds, clouds lit wrong, weather not coupled |
| Weathering/decay | Streaks under ledges, moss in damp shade, rust trails, layered progression | Noise dirt everywhere, moss on dry sunlit walls, upward streaks |
| Terrain/geospatial | Landform plausibility, imagery alignment, 1:1 scale, water in valleys, tile seams | Floating/sunk sites, mirrored map, obvious tile cracks, wrong scale |

## Key Parameters and Starting Ranges

| Item | Value |
| --- | --- |
| Capture resolutions | 1280×720 and 1920×1080 minimum for benchmark-linked review; 2560×1440 optional |
| Cameras per scenario | 3–5: near/close-up, mid oblique, wide/overview, detail crop, optional reverse/underwater |
| Sequence length | 3–10 s at 30–60 fps, or 6–12 state stills for slow cycles (snow/melt/decay) |
| Exposure | Fixed manual or locked auto (min = max bias); record EV/compensation |
| FOV | 60–90° typical gameplay; wide overviews 45–60°; macro detail 30–50° |
| Cvars/config | Record `r.*` quality cvars, scalability group, Lumen/Nanite/volumetric settings |
| Evidence retention | Keep raw captures in `.local/`; commit only lightweight manifests/hashes/descriptions, no huge images |
| Severity | Blocker / Major / Minor / Note; require evidence reference for each |

## Realism Standards

- Scene reads as a coherent physical place: water, snow, vegetation, terrain, sky and structures agree on gravity, wind, sun, scale and climate.
- Materials show expected wet/dry/frozen/aged transitions with plausible roughness and darkening; no constant plastic look.
- Motion is continuous and causally linked to weather/time; no popping, teleporting or obvious simulation/visual desync.
- Edges and transitions hold at 100%: shorelines, canopy silhouettes, fog boundaries, tile seams, LOD transitions.
- Weather/time progression and save/load produce consistent environments from multiple camera views.

## Common Mistakes and Troubleshooting

| Symptom | Likely cause | Fix / owner |
| --- | --- | --- |
| Passing a scene from one pretty shot | No temporal/multi-view sampling | Require sequence + near/wide captures; check seams/LODs/transitions |
| Judging brightness between auto-exposed shots | Auto exposure varying | Lock exposure or report settings; compare histograms carefully |
| Claiming certification with zero captures | No evidence | Mark NOT_VERIFIED; record actual gap and next step |
| Vague defect notes | No camera/state/time reference | Defect ID + evidence file + frame location + repro state |
| Only listing subjective taste | Missing physics/placement checks | Apply domain rubric and physical-plausibility checks first |
| No performance context | Visuals at unstable frame rate | Pair with measured frame times/quality tier from profiling |
| Raw large screenshots committed to repo | No evidence hygiene | Store in `.local/`; commit manifests with hashes/small excerpts |

## Performance and Hardware Notes

- Capture at actual target resolutions and quality tiers on the RTX 2050/i5-11400H machine; do not rely on high-end workstation renders for laptop assessment.
- Rendering captures can be slow on 4 GB VRAM; keep resolution and warm-up reasonable, avoid simultaneous heavy applications, and record actual frame times alongside.
- Visual improvements (higher wave counts, temporal AA settings, volumetric density, virtual textures, dense foliage) often cost frame time/VRAM; flag trade-offs to performance owner.
- Keep evidence storage bounded (PNG/JPEG sequences can grow quickly on 16 GB RAM/limited disk); retain key frames and manifest.

## Verification

1. Self-check: evidence manifest validates against `templates/evidence-manifest.json`; every referenced capture exists; each verdict cites actual evidence; required scenarios marked NOT_VERIFIED if not tested.
2. Run `scripts/capture_review.py` on capture metadata/synthetic test images for luminance/clipping/hash checks; confirm deterministic.
3. Re-capture after fixes at identical camera/exposure; confirm defect status changes and no new blockers.
4. Cross-check with `ue-environmental-simulation-profiling` measurements and fixture verification logs; reconcile discrepancies.
5. Report honestly: tested vs untested domains, screenshots vs sequences, views, hardware, limitations.

## Provenance and Licensing

Original SDK guidance. Research background: Filament README (Apache-2.0; PBR/material/visual reference concepts), FidelityFX SDK docs (AMD binary-only licence; consulted only for understanding temporal upscaling/denoiser artefacts, no code adapted), Game Development Constitution Niagara/PCG guidance (CC BY 4.0). No images or upstream code copied. Native context: UE 5.8.4 post-process/lighting/capture APIs; see references. See [references/visual-rubric.md](references/visual-rubric.md), [templates/assessment-sheet.md](templates/assessment-sheet.md), and [workflows/visual-inspection-workflow.md](workflows/visual-inspection-workflow.md).
