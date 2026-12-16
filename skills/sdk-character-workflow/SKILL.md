---
name: sdk-character-workflow
description: "Plan or inspect character assets, skeletons, rigs and animation compatibility."
---

# Character Engineering Director (Dynamic Skill Router)

Use this router before loading detailed Character Studio skills. Select only the minimal approved skills compatible with UE `5.8.4` and available dependencies (`uesdk character check-deps`).

## Dynamic Intent Routing Table

| User Request Intent | Routed Skills (Ordered) | Required Rust / Adapter Checks | License & Dependency Guardrails |
|---|---|---|---|
| **Convert video to realistic character animation** | `ue-video-motion-reconstruction`, `ue-foot-contact-locking`, `ue-motion-cleanup`, `ue-facial-blendshapes`, `ue-blender-character-pipeline`, `ue-character-certification` | `uesdk character check-deps`, `uesdk character validate-motion`, `uesdk assets validate` | `VideoIntoBlenderModel` (Apache-2.0) requires `opencv-python` + `mediapipe`; `FreeMoCap` (AGPL-3.0) optional external export only. Never synthesize gaps silently (`missing_joints`). |
| **Make MetaHuman speak using provided audio** | `ue-lip-synchronization`, `ue-facial-animation`, `ue-metahuman-pipeline`, `ue-metahuman-dna`, `ue-riglogic`, `ue-character-certification` | `uesdk character lipsync-audit`, `uesdk character inspect-dna` | `OpenFaceFX` (`MIT`, numpy-only) is ready locally. Speech lip-sync != full emotional facial acting. |
| **Natural walking, running, stairs & slopes** | `ue-human-locomotion`, `ue-motion-matching`, `ue-character-movement`, `ue-animation-system`, `ue-foot-contact-locking`, `ue-character-certification` | `uesdk character locomotion-select`, `uesdk character physics-check` | Primary: UE 5.8 `PoseSearch` + `Project Jatra` (MIT). `GASP-Refactored` is optional alternative (Content EULA boundary). `Learned Motion Matching UE5` is quarantined/disabled by default. |
| **MetaHuman DNA & RigLogic inspection** | `ue-metahuman-dna`, `ue-riglogic`, `ue-metahuman-pipeline`, `ue-character-certification` | `uesdk character inspect-dna`, `uesdk character profiles` | Prefer `OpenRigLogic` (MIT). Legacy `MetaHuman-DNA-Calibration` is quarantined proprietary. Apply RTX 2050 4GB VRAM profile (`balanced`/`high`). |
| **Blender rigged character / morph FBX export** | `ue-blender-character-pipeline`, `ue-ue-guarded-asset-import`, `ue-character-certification` | `uesdk assets blender-check`, `uesdk assets validate` | Verify Kaydara FBX Binary (`7400+`) or glTF v2 GLB and `Z-up` centimeter scale before guarded Unreal import. |

## Core Principles

1. Identify skeletal mesh, skeleton, bone hierarchy, and scale before retargeting.
2. Validate `CharacterMotionClip` (`registry/schemas/character_motion_v1.schema.json`) before Blender or Unreal import.
3. Never promote offline or Blender-verified routes to `LIVE_UNREAL_VERIFIED` without live Unreal Engine execution and screenshot/PIE evidence.
4. Respect quarantine boundaries (`CE-R08`, `CE-R09`, `CE-R10`) and AGPL isolation (`CE-R06`).

