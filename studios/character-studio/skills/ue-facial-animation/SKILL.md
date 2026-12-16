---
name: ue-facial-animation
description: "Drive and validate blink, brow, jaw, lip, cheek, and head animation curves without overclaiming emotional acting or FACS muscle simulation."
---

# ue-facial-animation

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `MIT`
- **Source Provenance:** CE-R05 OpenFaceFX & UE5 ControlRig/LiveLink
- **Capability ID:** `character-facial-animation-audit`

## Purpose & Scope
Manage facial animation curve channels (blinks, brows, jaw, lips, head orientation) across Blender shape keys and Unreal Engine `AnimSequence` morph curves.

## Verification Rule
- Only report anatomical FACS or emotional muscle fidelity if explicitly implemented and verified in UE.
