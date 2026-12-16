---
name: ue-human-locomotion
description: "Select and enforce a single primary UE 5.8 locomotion stack (Project Jatra PoseSearch primary vs optional GASP-Refactored) plus physical step/slope bounds."
---

# ue-human-locomotion

- **Studio:** `character-studio`
- **Target Engine:** Unreal Engine `5.8.4`
- **License:** `MIT`
- **Source Provenance:** CE-R03 Project Jatra (UE 5.8 MIT) & CE-R04 GASP-Refactored comparison
- **Capability ID:** `character-locomotion-architecture`

## Purpose & Scope
Enforce our clean locomotion architecture decision for Unreal Engine `5.8.4`:
- **Primary Stack**: UE `5.8` native `PoseSearch` + `MotionTrajectory` + `MotionWarping` + `AnimationWarping` guided by `Project Jatra` (`CE-R03`, MIT, native `5.8` plugins, zero bundled `.uasset` redistribution conflicts).
- **Optional Alternative**: `GASP-Refactored` (`CE-R04`, MIT C++ over `Mover 2.0` + `NetworkPrediction`, with `.uasset` Fab boundary kept external).
- **Hard Rule**: Never install both Project Jatra and GASP-Refactored as mandatory overlapping frameworks (`uesdk character locomotion-select --dual-mandatory` blocks this).
