---
name: ue-video-motion-reconstruction
description: "Reconstruct body pose, hand articulation, and 52 ARKit face channels from authorized video using Apache-2.0 VideoIntoBlenderModel contracts."
---

# ue-video-motion-reconstruction

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `Apache-2.0`
- **Source Provenance:** CE-R02 VideoIntoBlenderModel (Apache-2.0)
- **Capability ID:** `character-video-mocap-preflight`

## Purpose & Scope
Coordinate monocular video-to-3D motion capture for body pose, 30-bone hands, and ARKit face blendshapes using **VideoIntoBlenderModel** (`CE-R02`, Apache-2.0).

## Integrity & Dependency Rules
- Always verify `uesdk character check-deps` before claiming video tracking is runnable locally.
- Preserve `occluded: true` and `missing_joints` arrays honestly; NEVER synthesize hidden frames silently (`synthesized_gap_fill=false`).
- Run `uesdk character validate-motion` before retargeting or Blender export.
