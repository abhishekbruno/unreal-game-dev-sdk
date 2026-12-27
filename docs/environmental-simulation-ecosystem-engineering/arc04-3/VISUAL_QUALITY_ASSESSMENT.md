# Visual Quality Assessment (ARC 04.3)

## Methodology

Visual quality inspection uses the `ue-environmental-visual-assessment` specialist skill methodology:

1. Capture rendered screenshots at consistent camera positions and lighting
2. Evaluate against defect catalog (Section 46 of ARC directive)
3. Identify visible defects
4. Apply corrective iterations using appropriate specialists
5. Re-render and compare before/after
6. Maintain before-and-after evidence

## Defect catalog

| Category | Defects to detect |
|---|---|
| Geometry | Excessively smooth assets, insufficient geometric detail |
| Textures | Blurry textures, texture streaming artifacts |
| Materials | Repetitive materials, incorrect material response |
| Scale | Incorrect physical scale |
| Water | Incorrect water direction, artificial rainfall, unrealistic movement |
| Wind | Unnatural wind motion |
| Lighting/Reflections | Incorrect reflections, weak ambient occlusion, excessive bloom, poor exposure, flat lighting, incorrect shadow behavior |
| Atmospheric | Excessive fog, incorrect atmospheric depth |
| Temporal | Temporal flickering, ghosting, aliasing, LOD popping |
| Particles | Particle overdraw |
| Composition | Unrealistic environmental composition |
| Vegetation | Repetitive vegetation |

## Correction workflows

For each defect category, the `ue-environmental-visual-assessment` skill provides:
- Detection criteria (what to look for)
- Root cause analysis (likely source)
- Correction workflow (which specialist skill to apply)
- Verification method (how to confirm fix)

## Visual evidence status

**NO VISUAL EVIDENCE CAPTURED in this session.** The UE Editor cannot launch in this headless environment. No screenshots, rendered sequences, or before/after comparisons are available.

Visual quality assessment will be performed when an editor session is available, using:
- Fixture maps A-J at consistent camera positions
- `ue-environmental-visual-assessment` specialist skill
- Unreal Insights for rendering diagnostics
- Consistent lighting conditions across iterations

## Integration with skill library

Visual quality assessment is integrated with:
- `ue-environmental-visual-assessment` (production-studio) — defect detection and correction
- `ue-profiling-and-optimization` (production-studio) — performance impact of visual fixes
- All 14 environmental specialists — each provides realism standards for their domain
