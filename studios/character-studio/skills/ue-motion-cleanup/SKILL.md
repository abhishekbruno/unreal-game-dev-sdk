---
name: ue-motion-cleanup
description: "Normalize axes, enforce unit quaternions, check monotonic frame timing, and preserve tracking gaps honestly."
---

# ue-motion-cleanup

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `SDK-ORIGINAL`
- **Source Provenance:** original SDK (registry/schemas/character_motion_v1.schema.json)
- **Capability ID:** `character-motion-schema-validation`

## Purpose & Scope
Enforce the versioned `CharacterMotionClip v1.0.0` contract before passing motion into Blender or Unreal Engine.

## Hard Guarantees
- Rejects non-unit quaternions (`|norm - 1.0| > 0.05`), NaN/Inf values, invalid parent bones, and non-monotonic timestamps.
- Rejects `synthesized_gap_fill: true` so failed capture segments remain transparently logged.
